#!/usr/bin/env python3
"""Objective regression diagnostics and reference curve checks for /z-stack:game-cinematic.

Regression signals only: numbers here catch grey-floor lifts, dead black crushes,
per-channel "Notorious Six" highlight clipping, missing micro-contrast, or broken
tone-curve continuity. They NEVER approve visual quality on their own.
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import zlib
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

RGB = Tuple[int, int, int]

# Rec.709 / sRGB luminance weights
LW = (0.2126, 0.7152, 0.0722)

# Blender AgX Rec.709 inset & outset matrices (row-major)
AGX_INSET = (
    (0.842479062253094, 0.0784335999999992, 0.0792237451477643),
    (0.0423282422610123, 0.878468636469772, 0.0791661274605434),
    (0.0423756549057051, 0.0784336, 0.879142973793104),
)
AGX_OUTSET = (
    (1.19687900512017, -0.0980208811401368, -0.0990297440797205),
    (-0.0528968517574562, 1.15190312990417, -0.0989611768448433),
    (-0.0529716355144438, -0.0980434501171241, 1.15107367264116),
)


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def _load_png_stdlib(path: Path) -> Tuple[int, int, bytearray]:
    """Minimal pure-stdlib reader for 8-bit non-interlaced RGB/RGBA PNGs."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: not a PNG file")
    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    idat = bytearray()
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(
                ">IIBBBBB", chunk
            )
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
    if bit_depth != 8 or color_type not in (2, 6) or interlace != 0:
        raise ValueError(
            f"{path}: stdlib PNG fallback supports 8-bit non-interlaced RGB/RGBA "
            f"(got depth={bit_depth}, type={color_type}, interlace={interlace}); install Pillow for other formats."
        )
    bpp = 3 if color_type == 2 else 4
    stride = width * bpp
    raw = zlib.decompress(bytes(idat))
    prev = bytearray(stride)
    rgb = bytearray(width * height * 3)
    in_pos = 0
    out_pos = 0
    for _ in range(height):
        filt = raw[in_pos]
        in_pos += 1
        row = bytearray(raw[in_pos : in_pos + stride])
        in_pos += stride
        if filt == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up = prev[i]
                ul = prev[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(left, up, ul)) & 0xFF
        elif filt != 0:
            raise ValueError(f"{path}: unknown PNG filter {filt}")
        if bpp == 3:
            rgb[out_pos : out_pos + stride] = row
            out_pos += stride
        else:
            for x in range(width):
                base = x * 4
                rgb[out_pos] = row[base]
                rgb[out_pos + 1] = row[base + 1]
                rgb[out_pos + 2] = row[base + 2]
                out_pos += 3
        prev = row
    return width, height, rgb


def load_rgb(path: Path) -> Tuple[int, int, bytes]:
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as img:
            im = img.convert("RGB")
            return im.width, im.height, im.tobytes()
    except ImportError:
        w, h, buf = _load_png_stdlib(path)
        return w, h, bytes(buf)


def percentile_from_hist(hist: Sequence[int], total: int, q: float) -> float:
    target = q * max(total - 1, 1)
    acc = 0
    for idx, count in enumerate(hist):
        acc += count
        if acc >= target:
            return float(idx)
    return 255.0


def analyze_image(w: int, h: int, rgb: bytes) -> Dict[str, object]:
    n = w * h
    if n == 0:
        raise ValueError("empty image")
    hist = [0] * 256
    luma_plane = bytearray(n)
    black_crush = 0
    deep_shadow = 0
    white_clip = 0
    primary_plateau = 0
    dark_r = dark_g = dark_b = dark_n = 0

    for i in range(n):
        b = i * 3
        r, g, bl = rgb[b], rgb[b + 1], rgb[b + 2]
        y = int(round(LW[0] * r + LW[1] * g + LW[2] * bl))
        y = 0 if y < 0 else (255 if y > 255 else y)
        luma_plane[i] = y
        hist[y] += 1
        if y <= 2:
            black_crush += 1
        if y < 25:
            deep_shadow += 1
        mx = r if r >= g and r >= bl else (g if g >= bl else bl)
        mn = r if r <= g and r <= bl else (g if g <= bl else bl)
        if mn >= 253:
            white_clip += 1
        elif mx >= 253 and mn < 180:
            # High-saturation single/dual-channel highlight clip ("Notorious Six" risk)
            primary_plateau += 1
        if 10 <= y <= 55:
            dark_r += r
            dark_g += g
            dark_b += bl
            dark_n += 1

    # High-frequency micro-contrast / grain energy by luma zone (stride-sampled for speed on 4K)
    step = 2 if n > 1_000_000 else 1
    hf_sums = {"shadow": 0.0, "midtone": 0.0, "highlight": 0.0}
    hf_cnts = {"shadow": 0, "midtone": 0, "highlight": 0}
    for row in range(1, h - 1, step):
        row_off = row * w
        for col in range(1, w - 1, step):
            idx = row_off + col
            c = luma_plane[idx]
            nb = (
                luma_plane[idx - 1]
                + luma_plane[idx + 1]
                + luma_plane[idx - w]
                + luma_plane[idx + w]
            ) * 0.25
            dev = abs(c - nb)
            if 12 <= c < 90:
                hf_sums["shadow"] += dev
                hf_cnts["shadow"] += 1
            elif 90 <= c < 170:
                hf_sums["midtone"] += dev
                hf_cnts["midtone"] += 1
            elif c >= 180:
                hf_sums["highlight"] += dev
                hf_cnts["highlight"] += 1

    p01 = percentile_from_hist(hist, n, 0.01)
    p05 = percentile_from_hist(hist, n, 0.05)
    p50 = percentile_from_hist(hist, n, 0.50)
    p95 = percentile_from_hist(hist, n, 0.95)
    p99 = percentile_from_hist(hist, n, 0.99)

    dark_balance = None
    if dark_n > 0:
        avg = (dark_r + dark_g + dark_b) / (3.0 * dark_n)
        if avg > 1e-6:
            dark_balance = [
                round((dark_r / dark_n) / avg, 3),
                round((dark_g / dark_n) / avg, 3),
                round((dark_b / dark_n) / avg, 3),
            ]

    return {
        "size": [w, h],
        "luma_percentiles_255": {
            "p01": p01,
            "p05": p05,
            "p50": p50,
            "p95": p95,
            "p99": p99,
        },
        "contrast_p95_over_p05": round(p95 / max(p05, 1.0), 2),
        "black_crush_pct": round(100.0 * black_crush / n, 3),
        "deep_shadow_pct": round(100.0 * deep_shadow / n, 3),
        "white_clip_pct": round(100.0 * white_clip / n, 3),
        "primary_hue_clip_pct": round(100.0 * primary_plateau / n, 3),
        "dark_rgb_balance": dark_balance,
        "hf_microcontrast_255": {
            k: round(hf_sums[k] / hf_cnts[k], 3) if hf_cnts[k] > 0 else 0.0
            for k in ("shadow", "midtone", "highlight")
        },
    }


def pixel_diff_pct(rgb_a: bytes, rgb_b: bytes, threshold: int = 2) -> float:
    n = len(rgb_a) // 3
    changed = 0
    for i in range(n):
        b = i * 3
        if (
            abs(rgb_a[b] - rgb_b[b]) > threshold
            or abs(rgb_a[b + 1] - rgb_b[b + 1]) > threshold
            or abs(rgb_a[b + 2] - rgb_b[b + 2]) > threshold
        ):
            changed += 1
    return round(100.0 * changed / max(n, 1), 3)


def cmd_compare(args: argparse.Namespace) -> int:
    wb, hb, rb = load_rgb(Path(args.before))
    wa, ha, ra = load_rgb(Path(args.after))
    if (wb, hb) != (wa, ha):
        print(
            f"ERROR: mismatched dimensions: before={wb}x{hb}, after={wa}x{ha}",
            file=sys.stderr,
        )
        return 2

    before = analyze_image(wb, hb, rb)
    after = analyze_image(wa, ha, ra)
    diff_pct = pixel_diff_pct(rb, ra, args.threshold)

    warnings: List[str] = []
    if diff_pct == 0.0:
        warnings.append("0.00% pixels changed: switch/edit may be a no-op.")
    if after["luma_percentiles_255"]["p01"] > 14.0:
        warnings.append(
            f"Elevated black floor in after (p01={after['luma_percentiles_255']['p01']}/255): check ambient/veiling-glare lift."
        )
    if after["black_crush_pct"] > 18.0:
        warnings.append(
            f"High near-black crush in after ({after['black_crush_pct']}% <= 2/255): verify bounce GI replaces removed fill."
        )
    if after["primary_hue_clip_pct"] > before["primary_hue_clip_pct"] + 0.5:
        warnings.append(
            f"Primary-channel highlight plateau increased ({before['primary_hue_clip_pct']}% -> {after['primary_hue_clip_pct']}%): check AgX/path-to-white."
        )
    if after["hf_microcontrast_255"]["highlight"] > before["hf_microcontrast_255"]["highlight"] + 1.5:
        warnings.append(
            "High-frequency noise increased in highlights (>180/255): check grain luminance rolloff in skies."
        )

    result = {
        "note": "Regression signals only; visual inspection of matched frames is required.",
        "before_path": str(args.before),
        "after_path": str(args.after),
        "changed_pixels_pct": diff_pct,
        "before": before,
        "after": after,
        "warnings": warnings,
    }

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n")

    print(f"Game-Cinematic Compare ({wb}x{hb}) — changed pixels: {diff_pct:.2f}%")
    print("Metric                      | Before      | After")
    print("----------------------------|-------------|------------")
    bp, ap = before["luma_percentiles_255"], after["luma_percentiles_255"]
    print(f"Luma p01 / p05 / p50 / p95  | {bp['p01']:3.0f}/{bp['p05']:3.0f}/{bp['p50']:3.0f}/{bp['p95']:3.0f} | {ap['p01']:3.0f}/{ap['p05']:3.0f}/{ap['p50']:3.0f}/{ap['p95']:3.0f}")
    print(f"Contrast ratio (p95 / p05)  | {before['contrast_p95_over_p05']:>11.2f} | {after['contrast_p95_over_p05']:>10.2f}")
    print(f"Near-black crush (<=2/255)  | {before['black_crush_pct']:>10.3f}% | {after['black_crush_pct']:>9.3f}%")
    print(f"Deep shadow (<25/255)       | {before['deep_shadow_pct']:>10.3f}% | {after['deep_shadow_pct']:>9.3f}%")
    print(f"White clip (>=253 all ch)   | {before['white_clip_pct']:>10.3f}% | {after['white_clip_pct']:>9.3f}%")
    print(f"Primary hue clip (Notor. 6) | {before['primary_hue_clip_pct']:>10.3f}% | {after['primary_hue_clip_pct']:>9.3f}%")
    bhf, ahf = before["hf_microcontrast_255"], after["hf_microcontrast_255"]
    print(f"HF energy (shd / mid / hi)  | {bhf['shadow']:4.2f}/{bhf['midtone']:4.2f}/{bhf['highlight']:4.2f} | {ahf['shadow']:4.2f}/{ahf['midtone']:4.2f}/{ahf['highlight']:4.2f}")
    print(f"Dark RGB balance            | {str(before['dark_rgb_balance']):>11} | {str(after['dark_rgb_balance']):>10}")
    if warnings:
        print("\nRegression warnings:")
        for w in warnings:
            print(f"  - {w}")
    else:
        print("\nRegression warnings: none")
    return 0


def solve_hd_curve(
    grey: float, grey_display: float, contrast: float, toe_power: float, white_x: float
) -> Dict[str, float]:
    slope = grey_display * contrast / grey
    x0 = (grey - grey_display / slope) / (1.0 - 1.0 / toe_power)
    y0 = slope * x0 / toe_power
    residual_target = 1.0 / 1024.0

    def line(x: float) -> float:
        return y0 + slope * (x - x0)

    def residual(x1: float) -> float:
        y1 = line(x1)
        return (1.0 - y1) * math.exp(-slope * (white_x - x1) / (1.0 - y1))

    lo = grey
    hi = min(x0 + (1.0 - y0) / slope, white_x) - 1e-9
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if residual(mid) > residual_target:
            lo = mid
        else:
            hi = mid
    x1 = 0.5 * (lo + hi)
    y1 = line(x1)
    return {
        "x0": x0,
        "y0": y0,
        "slope": slope,
        "toe_power": toe_power,
        "x1": x1,
        "y1": y1,
        "rate": slope / (1.0 - y1),
    }


def eval_hd(c: Dict[str, float], x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x < c["x0"]:
        return c["y0"] * ((x / c["x0"]) ** c["toe_power"])
    if x < c["x1"]:
        return c["y0"] + c["slope"] * (x - c["x0"])
    return 1.0 - (1.0 - c["y1"]) * math.exp(-c["rate"] * (x - c["x1"]))


def lin_to_srgb(v: float) -> float:
    v = max(0.0, min(1.0, v))
    return 12.92 * v if v <= 0.0031308 else 1.055 * (v ** (1.0 / 2.4)) - 0.055


def mat3_mul(m: Tuple[Tuple[float, float, float], ...], v: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (
        m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
        m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
        m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
    )


def eval_agx(rgb: Tuple[float, float, float]) -> Tuple[float, float, float]:
    v = mat3_mul(AGX_INSET, tuple(max(c, 0.0) for c in rgb))
    lo, hi = -12.47393, 4.026069
    out = []
    for ch in v:
        lv = max(lo, min(hi, math.log2(max(ch, 1e-10))))
        t = (lv - lo) / (hi - lo)
        t2 = t * t
        t4 = t2 * t2
        s = (
            15.5 * t4 * t2
            - 40.14 * t4 * t
            + 31.96 * t4
            - 6.868 * t2 * t
            + 0.4298 * t2
            + 0.1191 * t
            - 0.00232
        )
        s = max(0.0, min(1.0, s))
        out.append(s ** 2.2)
    fin = mat3_mul(AGX_OUTSET, (out[0], out[1], out[2]))
    return tuple(max(0.0, min(1.0, c)) for c in fin)


def cmd_curve_check(args: argparse.Namespace) -> int:
    grey = 0.18
    c = solve_hd_curve(grey, args.grey_display, args.contrast, args.toe_power, args.white_x)

    # Verify invariants: f(0)=0, C1 continuity, strict monotonicity, middle-grey anchor
    assert eval_hd(c, 0.0) == 0.0, "zero must map to zero"
    eps = 1e-6
    d_toe = (eval_hd(c, c["x0"]) - eval_hd(c, c["x0"] - eps)) / eps
    d_lin_lo = (eval_hd(c, c["x0"] + eps) - eval_hd(c, c["x0"])) / eps
    d_lin_hi = (eval_hd(c, c["x1"]) - eval_hd(c, c["x1"] - eps)) / eps
    d_sh = (eval_hd(c, c["x1"] + eps) - eval_hd(c, c["x1"])) / eps
    assert abs(d_toe - d_lin_lo) < 1e-3, f"toe C1 break: {d_toe} vs {d_lin_lo}"
    assert abs(d_lin_hi - d_sh) < 1e-3, f"shoulder C1 break: {d_lin_hi} vs {d_sh}"
    assert abs(eval_hd(c, grey) - args.grey_display) < 1e-6, "middle grey anchor drift"

    prev = -1.0
    print(
        f"H&D Curve Check: toe_power={args.toe_power}, contrast={args.contrast}, "
        f"grey_display={args.grey_display}, white_x={args.white_x} (C1 OK)"
    )
    print("EV vs Grey | Scene Linear | H&D Display | sRGB 8-bit | AgX Display")
    print("-----------|--------------|-------------|------------|------------")
    for ev in range(-6, 6):
        x = grey * (2.0 ** ev)
        y = eval_hd(c, x)
        assert y > prev, f"non-monotonic at EV={ev}"
        prev = y
        agx_y = eval_agx((x, x, x))[0]
        print(
            f"{ev:+10d} | {x:12.5f} | {y:11.5f} | {int(round(lin_to_srgb(y)*255)):10d} | {agx_y:11.5f}"
        )

    print("\nAgX Path-to-White Stress Test (intense saturated lights):")
    for label, stimulus in [
        ("Sodium lamp (12, 3, 0.2)", (12.0, 3.0, 0.2)),
        ("Red neon    (15, 0.4, 0.2)", (15.0, 0.4, 0.2)),
        ("Cyan sign   (0.2, 8, 12)", (0.2, 8.0, 12.0)),
    ]:
        out = eval_agx(stimulus)
        srgb = tuple(int(round(lin_to_srgb(v) * 255)) for v in out)
        # Verify bright stimulus attenuates toward white (min channel lifts cleanly > 0.35 sRGB)
        assert min(srgb) > 100, f"AgX failed path-to-white for {label}: {srgb}"
        print(f"  {label} -> sRGB {srgb} (smooth highlight desaturation OK)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="z-stack:game-cinematic regression & curve checker")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_cmp = sub.add_parser("compare", help="Compare matched before/after PNG captures")
    p_cmp.add_argument("--before", required=True, help="Baseline PNG capture")
    p_cmp.add_argument("--after", required=True, help="Post-change PNG capture")
    p_cmp.add_argument("--threshold", type=int, default=2, help="Per-channel diff threshold (0..255)")
    p_cmp.add_argument("--json-out", help="Optional path to write JSON diagnostics")
    p_cmp.set_defaults(func=cmd_compare)

    p_crv = sub.add_parser("curve-check", help="Validate H&D toe/shoulder & AgX path-to-white invariants")
    p_crv.add_argument("--toe-power", type=float, default=1.6)
    p_crv.add_argument("--grey-display", type=float, default=0.20)
    p_crv.add_argument("--contrast", type=float, default=1.35)
    p_crv.add_argument("--white-x", type=float, default=2.16)
    p_crv.set_defaults(func=cmd_curve_check)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
