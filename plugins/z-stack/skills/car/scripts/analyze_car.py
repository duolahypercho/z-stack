# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.24", "Pillow>=10", "scipy>=1.10"]
# ///
"""Compare independent photo views against renders. See references/analyzer.md."""

import argparse
import base64
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import repair_loop
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

VIEWS = [
    "front_left",
    "front",
    "front_right",
    "left",
    "top",
    "right",
    "rear_left",
    "rear",
    "rear_right",
]
REVIEWS = [
    "surface",
    "streamlines",
    "headlights",
    "taillights",
    "mechanisms",
    "materials",
    "independent",
]
PROFILES = {"left", "right"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(x, low=0, high=math.inf):
    require(
        type(x) in (int, float) and math.isfinite(x) and low <= x <= high,
        f"Expected a finite number in [{low}, {high}], got {x!r}",
    )
    return float(x)


def points(raw, box, minimum=2):
    p = np.asarray(raw, dtype=float)
    require(
        p.ndim == 2
        and p.shape[1] == 2
        and len(p) >= minimum
        and (p >= box[:2]).all()
        and (p < box[2:]).all(),
        "Invalid points or points outside crop",
    )
    return p


def load_image(path, media):
    with Image.open(path) as im:
        require(im.format in ("PNG", "JPEG", "WEBP"), "Use PNG, JPEG or WebP")
        require(
            im.getexif().get(274, 1) == 1, "Use an upright image without EXIF rotation"
        )
        data = path.read_bytes()
        key = hashlib.sha256(data).hexdigest()
        if key not in media:
            media[key] = (
                f"data:{Image.MIME[im.format]};base64,"
                + base64.b64encode(data).decode()
            )
        return key, np.asarray(im.convert("RGBA"))


def frame(spec, base, media, profile):
    key, pixels = load_image(base / spec["image"], media)
    h, w = pixels.shape[:2]
    box = spec.get("crop", [0, 0, w, h])
    x, y, r, b = box
    require(
        all(type(i) is int for i in box) and 0 <= x < r <= w and 0 <= y < b <= h,
        "Invalid crop",
    )
    anchors = points(spec["anchors"], box)
    span = np.linalg.norm(anchors[1] - anchors[0])
    require(span >= 10, "Choose two distinct anchors at least ten pixels apart")
    center = anchors[:2].mean(axis=0)
    if profile:
        require(
            abs(anchors[1, 0] - anchors[0, 0]) > 0.98 * span,
            "Level the side view first",
        )
        center[1] = number(spec["ground"], max(anchors[:2, 1]), b)
    tile = pixels[y:b, x:r]
    mode = spec.get("mode", "alpha")
    info = {
        "key": key,
        "size": [w, h],
        "crop": box,
        "mode": mode,
        "anchors": anchors.tolist(),
        "origin": center.tolist(),
        "span": float(span),
    }
    if mode == "alpha":
        mask = tile[:, :, 3] >= 128
    elif mode == "mask":
        path = base / spec["mask"]
        with Image.open(path) as im:
            require(
                im.size == (w, h) and im.mode in ("1", "L"),
                "Mask must match image and be grayscale",
            )
            mask = np.asarray(im.convert("L"))[y:b, x:r] >= 128
        info["mask_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    elif mode == "dark":
        require(profile, "Dark studio estimation is for profiles only")
        cutoff = number(spec["cutoff"], 1, 254)
        mask = tile[:, :, :3].min(axis=2) < cutoff
        mask[int(center[1]) - y :] = False
        info["cutoff"] = cutoff
    else:
        raise ValueError(f"Unknown mask mode {mode}")
    require(
        mask.any() and not mask.all(), "Empty or opaque frame. Provide a clean mask"
    )
    labels, _ = ndimage.label(mask, np.ones((3, 3)))
    sizes = np.bincount(labels.ravel())[1:]
    main = labels == (1 + sizes.argmax())
    require(
        main.sum() >= 0.90 * mask.sum(), "Fragmented silhouette. Inspect mask or crop"
    )
    mask = ndimage.binary_fill_holes(main)
    require(
        not (
            mask[0].any()
            or mask[:, [0, -1]].any()
            or (mode != "dark" and mask[-1].any())
        ),
        "Clipped silhouette or background in mask",
    )
    rows, cols = np.nonzero(mask)
    if mode == "dark":
        lo, hi = spec["bumper_band"]
        require(y <= lo < hi < center[1], "Bumper band must exclude the ground")
        cols = cols[(rows + y >= lo) & (rows + y < hi)]
        require(cols.size, "Empty bumper band")
        info["bumper_band"] = [lo, hi]
    left, right = cols.min() + x, cols.max() + x + 1
    top, bottom = rows.min() + y, rows.max() + y + 1
    if profile:
        require(
            left < min(anchors[:2, 0]) and max(anchors[:2, 0]) < right,
            "Axles outside body extent",
        )
        if mode != "dark":
            require(
                abs(bottom - center[1]) <= max(2, 0.01 * span),
                "Check ground against tire contacts",
            )
    ridge = np.column_stack(
        (np.arange(left, right) + 0.5, y + mask[:, left - x : right - x].argmax(axis=0))
    )
    ridge[:, 1] = ndimage.median_filter(ridge[:, 1], size=3, mode="nearest")
    border = mask & ~ndimage.binary_erosion(mask)
    contour = np.argwhere(border)[:, ::-1] + [0.5 + x, 0.5 + y]
    info["bounds"] = [int(v) for v in (left, top, right, bottom)]
    return info, ridge, contour


def sample(array):
    return array[:: max(1, math.ceil(len(array) / 4000))].round(2).tolist()


def compare(name, view, base, media, limits):
    profile = name in PROFILES
    a, roof_a, edge_a = frame(view["reference"], base, media, profile)
    b, roof_b, edge_b = frame(view["model"], base, media, profile)
    require(a["key"] != b["key"], "Reference and model are the same file content")
    pa, pb = np.array(a["anchors"]), np.array(b["anchors"])
    require(pa.shape == pb.shape, "Anchor counts differ")
    require(
        np.dot(pa[1] - pa[0], pb[1] - pb[0]) > 0,
        "Opposite orientations. Match cameras first",
    )
    span = a["span"]
    scale = span / b["span"]
    offset = np.array(a["origin"]) - scale * np.array(b["origin"])
    error = np.linalg.norm(pb * scale + offset - pa, axis=1)
    tolerance = number(view.get("uncertainty_px", 1))
    camera = view.get("camera", "estimated")
    require(camera in ("estimated", "calibrated"), "Unknown camera status")
    if camera == "calibrated":
        require(
            len(pa) >= 3
            and view.get("calibration", "").strip()
            and all(len(np.unique(arr, axis=0)) == len(arr) for arr in (pa, pb)),
            "Supply calibration evidence and a holdout anchor",
        )
    issues = []
    if error.max() > span * limits["alignment"] / 100:
        issues.append("Anchor mismatch. Recheck camera and ground before editing")
    if camera != "calibrated":
        issues.append("Perspective unverified")
    partial = "dark" in (a["mode"], b["mode"])
    if partial:
        issues.append("Estimated upper edge and bumper band only")
    if (
        tolerance
        > span * min(limits["outline"], limits["landmark"], limits["alignment"]) / 100
    ):
        issues.append("Image uncertainty exceeds target precision")
    out = {
        "view": name,
        "reference": a,
        "model": b,
        "camera": camera,
        "partial": partial,
        "scale": scale,
        "offset": offset.tolist(),
        "anchor_errors_px": error.tolist(),
        "uncertainty_px": tolerance,
        "issues": issues,
        "metrics": [],
        "marks": [],
    }

    def metric(part, target, observed, category="outline", **extra):
        delta = float(observed - target)
        limit = limits[category] * span / 100
        out["metrics"].append(
            dict(
                part=part,
                category=category,
                reference=float(target),
                model=float(observed),
                delta=delta,
                unit="px",
                percent_span=100 * delta / span,
                percent_target=100 * delta / target if target else None,
                limit=limit,
                flagged=bool(abs(delta) > max(limit, tolerance) + 1e-9),
                **extra,
            )
        )

    l, t, r, d = a["bounds"]
    ml, mt, mr, md = np.array(b["bounds"]) * scale + np.tile(offset, 2)
    metric("Overall length" if profile else "Horizontal extent", r - l, mr - ml)
    if profile:
        front, rear = pa[:2, 0]
        forward = front < rear
        metric(
            "Front overhang",
            front - l if forward else r - front,
            front - ml if forward else mr - front,
        )
        metric(
            "Rear overhang",
            r - rear if forward else rear - l,
            mr - rear if forward else rear - ml,
        )
        ground = a["origin"][1]
        metric("Roof peak", ground - t, ground - mt)
        projected = roof_b * scale + offset
        x, h = roof_a.T
        h2 = np.interp(x, *projected.T, left=np.nan, right=np.nan)
        valid = np.isfinite(h2)
        require(valid.sum() > 0.7 * len(x), "Too little shared profile")
        metric(
            "Mean upper edge error",
            0,
            np.abs(h - h2)[valid].mean(),
            samples=int(valid.sum()),
        )
        for part, u in [("Height over front axle", 0), ("Height over rear axle", 1)]:
            pos = front + (rear - front) * u
            metric(
                part,
                ground - np.interp(pos, x, h),
                ground - np.interp(pos, *projected.T),
            )
        # A steep trailing edge can appear low when it actually ends too early.
        # Compare longitudinal positions at matching fractions of each profile height.
        direction = 1 if forward else -1
        out["slices"] = []
        for fraction in (0.70, 0.80, 0.90):
            pair = []
            for line in (roof_a, projected):
                level = ground - fraction * (ground - line[:, 1].min())
                section = line[line[:, 1] <= level, 0]
                pair.append(
                    [float(direction * (direction * section).max()), float(level)]
                )
            out["slices"].append(pair)
            metric(
                f"Rear edge at {fraction:.0%} height",
                direction * (pair[0][0] - rear),
                direction * (pair[1][0] - rear),
                fraction=fraction,
            )
            out["metrics"][-1]["percent_target"] = None
        f = (x - front) / (rear - front)
        for u, v in [
            (-0.12, 0.16),
            (0.16, 0.45),
            (0.45, 0.78),
            (0.78, 1.08),
            (1.08, 1.19),
        ]:
            part = f"Upper edge · {u:.0%} to {v:.0%}"
            band = valid & (f >= u) & (f < v)
            if band.any():
                metric(
                    part,
                    ground - h[band].mean(),
                    ground - h2[band].mean(),
                    station=[u, v],
                    samples=int(band.sum()),
                )
    else:
        metric("Vertical extent", d - t, md - mt)
    if not partial:
        projected = edge_b * scale + offset
        da, ia = cKDTree(edge_a).query(projected)
        db, ib = cKDTree(projected).query(edge_a)
        i, j = da.argmax(), db.argmax()
        p, q = (
            (edge_a[ia[i]], projected[i])
            if da[i] >= db[j]
            else (edge_a[j], projected[ib[j]])
        )
        out["worst_pair"] = [p.tolist(), q.tolist()]
        metric(
            "Largest local boundary gap",
            0,
            max(da[i], db[j]),
            dx=float(q[0] - p[0]),
            dy=float(q[1] - p[1]),
        )
        metric(
            "Mean outline error",
            0,
            (da.mean() + db.mean()) / 2,
            p95_px=float(np.percentile(np.r_[da, db], 95)),
            samples=len(da) + len(db),
        )
    out["lines"] = [
        sample(roof_a if partial else edge_a),
        sample((roof_b if partial else edge_b) * scale + offset),
    ]
    for part, pair in view.get("landmarks", {}).items():
        require(len(pair) == 2 and part.strip(), "Name each pair of landmarks")
        p, q = (
            points([pair[0]], a["crop"], 1)[0],
            points([pair[1]], b["crop"], 1)[0] * scale + offset,
        )
        metric(
            part,
            0,
            np.linalg.norm(q - p),
            "landmark",
            dx=float(q[0] - p[0]),
            dy=float(q[1] - p[1]),
        )
        out["marks"].append([part, p.tolist(), q.tolist()])
    return out


def analyze(spec, base):
    require(spec["title"].strip(), "Missing title")
    require(
        spec["source"] in ("generated", "photograph", "mixed"),
        "Identify independent photo source",
    )
    require(
        spec["views"] and set(spec["views"]) <= set(VIEWS),
        "Use the documented view names",
    )
    limits = {"physical": 0.5, "alignment": 1.0, "outline": 1.0, "landmark": 1.0}
    for field, value in spec.get("limits", {}).items():
        require(field in limits, f"Unknown limit {field}")
        limits[field] = number(value, 0.000001, 100)
    media, views, flags, gaps, conflicts = {}, {}, [], [], []

    def flag(name, row):
        if row["flagged"]:
            flags.append(
                dict(view=name, **row, severity=abs(row["delta"]) / row["limit"])
            )

    for name, view in spec["views"].items():
        try:
            result = compare(name, view, base, media, limits)
        except (ValueError, KeyError, OSError, TypeError, IndexError) as e:
            raise ValueError(f"{name}: {e}") from e
        views[name] = result
        gaps.extend(f"{name} · {issue}" for issue in result["issues"])
        for row in result["metrics"]:
            flag(name, row)
    require(
        not (
            {v["reference"]["key"] for v in views.values()}
            & {v["model"]["key"] for v in views.values()}
        ),
        "Model reused as a reference",
    )
    for side in ("reference", "model"):
        tiles = {(v[side]["key"], tuple(v[side]["crop"])) for v in views.values()}
        require(
            len(tiles) == len(views),
            f"Duplicate {side} view. Use distinct images or crops",
        )
    missing = [n for n in VIEWS if n not in views]
    if missing:
        gaps.append("Missing views — " + ", ".join(missing))
    if PROFILES <= views.keys():
        left, right = views["left"], views["right"]

        def relative(v):
            return {
                m["part"]: m["reference"] / v["reference"]["span"]
                for m in v["metrics"]
                if m["category"] == "outline" and m["reference"]
            }

        x, y = relative(left), relative(right)
        slack = limits["outline"] / 100 + sum(
            v["uncertainty_px"] / v["reference"]["span"] for v in (left, right)
        )
        for part in sorted(x.keys() & y.keys()):
            if abs(x[part] - y[part]) > slack:
                conflicts.append(
                    f"{part} differs between reference sides by {100 * abs(x[part] - y[part]):.2f}% of hub spacing"
                )
    dimensions = []
    for part, item in spec.get("dimensions", {}).items():
        require(
            item.get("source", "").strip(),
            "Cite an independent measurement for " + part,
        )
        target = number(item["target_m"], 0.000001)
        model = number(item["model_m"], 0.000001)
        limit = target * limits["physical"] / 100
        row = {
            "part": part,
            "reference": target,
            "model": model,
            "delta": model - target,
            "percent_target": 100 * (model - target) / target,
            "unit": "m",
            "limit": limit,
            "category": "physical",
            "flagged": abs(model - target) > limit + 1e-12,
            "source": item["source"],
        }
        dimensions.append(row)
        flag("Physical", row)
    if not dimensions:
        gaps.append("No independently verified physical dimensions")
    required = {"length", "width", "height", "wheelbase"}
    missing_dims = sorted(required - {r["part"].strip().lower() for r in dimensions})
    if missing_dims and dimensions:
        gaps.append("Missing physical targets · " + ", ".join(missing_dims))
    for prefix in ("line/", "headlight/", "taillight/"):
        coverage = [
            v
            for v in views.values()
            if any(
                label.startswith(prefix) and label[len(prefix) :].strip()
                for label, _, _ in v["marks"]
            )
        ]
        if len(coverage) < 2:
            gaps.append(
                "Need corresponding " + prefix + " landmarks in at least two views"
            )
    reviews = spec.get("reviews", {})
    require(set(reviews) <= set(REVIEWS), "Unknown review category")
    blockers = []
    for category in REVIEWS:
        entry = reviews.get(category)
        if not entry:
            gaps.append("Unreviewed · " + category)
            continue
        require(
            entry["status"] in ("clear", "defect", "unknown")
            and entry["evidence"].strip(),
            "Provide a status and evidence for " + category,
        )
        if entry["status"] == "defect":
            blockers.append(category + " · " + entry["evidence"])
        elif entry["status"] == "unknown":
            gaps.append(category + " · " + entry["evidence"])
    flags.sort(key=lambda m: -m["severity"])
    if conflicts or any("Anchor mismatch" in s for s in gaps):
        status = "Resolve reference or camera conflict"
    elif blockers or flags:
        status = "Investigate discrepancies"
    elif gaps:
        status = "Incomplete evidence"
    else:
        status = "Within measured limits · visual decision required"
    return {
        "title": spec["title"],
        "status": status,
        "limits": limits,
        "views": views,
        "dimensions": dimensions,
        "conflicts": conflicts,
        "blockers": blockers,
        "missing": gaps,
        "ranked": flags,
        "inputs": spec,
    }, media


def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8"), parse_constant=lambda v: number(v)
    )


def analyze_round(manifest, out, previous=None, final=False):
    base = manifest.resolve().parent
    report, media = analyze(read_json(manifest), base)
    repair_loop.evaluate(report, base, previous, final)
    template = Path(__file__).with_name("analysis.html").read_text(encoding="utf-8")
    compact = json.dumps([report, media], allow_nan=False).replace("<", r"\u003c")
    out.mkdir(parents=True, exist_ok=False)
    (out / "analysis.json").write_text(
        json.dumps(report, indent=2, allow_nan=False), encoding="utf-8"
    )
    (out / "index.html").write_text(
        template.replace("/*PAYLOAD*/", compact), encoding="utf-8"
    )
    print(report["status"], "·", out, "·", report["action"])
    for row in report.get("changes", []):
        if row["state"] == "regressed":
            print("Regression", row["view"], row["part"])
    for f in report["ranked"][:8]:
        print(f"{f['view']} | {f['part']} {f['delta']:+.4g} {f['unit']}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 on discrepancy or incomplete evidence",
    )
    parser.add_argument(
        "--previous", type=Path, help="Prior analysis.json to compare, implies strict"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--repair",
        type=Path,
        help="Trusted vehicle-specific executable for a repair batch",
    )
    mode.add_argument(
        "--final",
        action="store_true",
        help="Require strict checks and review of this saved candidate",
    )
    args = parser.parse_args()
    if args.final and not args.previous:
        parser.error("--final requires --previous analysis.json")
    try:
        previous = read_json(args.previous) if args.previous else None
        if args.previous:
            require(isinstance(previous, dict), "Invalid previous report")
        report = analyze_round(args.manifest, args.out, previous, args.final)
        if args.repair:
            repair_loop.run_repairs(
                report, args.out.resolve(), args.repair.resolve(), analyze_round
            )
            return 1  # A batch always hands back for inspection before final review.
    except (
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        AttributeError,
        subprocess.CalledProcessError,
    ) as exc:
        parser.error(str(exc))
    strict = args.strict or args.previous or args.final
    return int(bool(strict) and report["action"] not in ("pass", "final review"))


if __name__ == "__main__":
    sys.exit(main())
