"""Keep comparisons consistent across Blender revisions and bind final review to evidence."""

import hashlib
import json
import subprocess


def check_setup(old, new):
    """Allow adding detail. Never lose an existing control or move its target."""

    def same(a, b, key):
        if a != b:
            raise ValueError(
                f"Changed {key}. Restore the setup or remeasure the baseline"
            )

    same(old["limits"], new["limits"], "limits")
    same(old["inputs"]["source"], new["inputs"]["source"], "reference type")
    targets = {d["part"]: d for d in new["dimensions"]}
    for d in old["dimensions"]:
        for field in ("reference", "source"):
            same(d[field], targets.get(d["part"], {}).get(field), d["part"])
    for name, a in old["views"].items():
        if name not in new["views"]:
            raise ValueError(f"Lost view {name}")
        b = new["views"][name]
        for field in ("reference", "camera", "uncertainty_px"):
            same(a[field], b[field], f"{name} {field}")
        same(
            old["inputs"]["views"][name].get("calibration"),
            new["inputs"]["views"][name].get("calibration"),
            f"{name} calibration",
        )
        for field in ("size", "crop", "mode", "cutoff", "bumper_band"):
            same(a["model"].get(field), b["model"].get(field), f"{name} model {field}")
        points = {label: p for label, p, _ in b["marks"]}
        for label, p, _ in a["marks"]:
            same(p, points.get(label), f"{name} {label}")


def measurements(report):
    for row in report["dimensions"]:
        yield ("Physical", row["category"], row["part"]), row
    for name, v in report["views"].items():
        for row in v["metrics"]:
            yield (name, row["category"], row["part"]), row


def changes(old, new):
    check_setup(old, new)
    prior = dict(measurements(old))
    current = dict(measurements(new))
    rows = []
    for (view, category, part), a in prior.items():
        b = current.get((view, category, part))
        if b is None:
            new["missing"].append(f"{view} · lost measurement {part}")
            continue
        if b["flagged"] != a["flagged"]:
            state = "regressed" if b["flagged"] else "fixed"
        elif b["flagged"]:
            state = "still failing"
        else:
            continue
        rows.append(
            {
                "view": view,
                "part": part,
                "category": category,
                "unit": a["unit"],
                "before": a["delta"],
                "after": b["delta"],
                "state": state,
            }
        )
    return rows


def digest(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def evaluate(report, base, previous=None, final=False):
    """Return a machine-readable next step. Only the explicit final check can pass."""
    spec = report["inputs"]
    blend = spec.get("blend")
    if blend:
        path = base / blend
        if path.suffix.lower() != ".blend" or not path.stat().st_size:
            raise ValueError("Expected a nonempty Blender master")
        checksum = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                checksum.update(chunk)
        report["blend_sha256"] = checksum.hexdigest()
    report["candidate"] = digest(
        [
            report.get("blend_sha256"),
            report["limits"],
            spec["source"],
            report["dimensions"],
            report["views"],
            {k: v.get("calibration") for k, v in spec["views"].items()},
        ]
    )
    if previous is not None:
        report["changes"] = changes(previous, report)
        report["previous_candidate"] = previous.get("candidate")
    if final:
        if previous is None or previous.get("candidate") != report["candidate"]:
            report["missing"].append("Recheck this exact revision before final review")
        if not blend:
            report["missing"].append("Reopen and identify the saved Blender master")
        if spec.get("reviewed_candidate") != report["candidate"]:
            report["missing"].append(
                "Final visual review missing or for different files or measurements"
            )
    if report["conflicts"] or any(v["issues"] for v in report["views"].values()):
        action = "resolve inputs"
    elif report["ranked"] or report["blockers"]:
        action = "repair"
    elif report["missing"]:
        action = "collect evidence"
    elif not final:
        action = "final review"
    else:
        action = "pass"
    report["action"] = action
    if final:
        report["status"] = (
            "PASS · all checks and review recorded"
            if action == "pass"
            else "OPEN · " + action
        )
    return action


def run_repairs(first, root, program, analyze_round):
    """Run bounded batches. Return control to the modeler on a stall or evidence gap."""
    report = first
    previous_path = root / "analysis.json"
    seen = set()
    for i in range(1, 6):
        if report["action"] != "repair" or not report["ranked"]:
            break
        signature = digest(
            sorted(
                (key, round(row["delta"], 8))
                for key, row in measurements(report)
                if row["flagged"]
            )
        )
        if signature in seen:
            print("Repeated errors. Inspect the geometry and change repair strategy.")
            break
        seen.add(signature)
        work = root / f"repair-{i:02d}"
        work.mkdir()
        subprocess.run([str(program), str(previous_path), str(work)], check=True)
        report = analyze_round(work / "candidate.json", work / "report", report)
        previous_path = work / "report" / "analysis.json"
        if any(row["state"] == "regressed" for row in report["changes"]):
            print("Regression. Inspect the affected parts before continuing.")
            break
    print("Continue from", previous_path, "·", report["action"])
    return report
