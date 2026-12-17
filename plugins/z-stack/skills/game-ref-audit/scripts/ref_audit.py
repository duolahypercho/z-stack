#!/usr/bin/env python3
"""Reference-grounded visual audit diagnostics, normalizer, and 4-way HTML report builder
for /z-stack:game-ref-audit.

Regression signals only: tonal percentiles, contrast ratios, dark/midtone RGB balance,
saturation, and micro-contrast NEVER approve visual quality on their own. Always inspect
every image visually (full resolution + 160 px grayscale squint strip + material crops).
"""

from __future__ import annotations

import argparse
import html
import json
import math
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

LW = (0.2126, 0.7152, 0.0722)


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def _load_png_stdlib(path: Path) -> Tuple[int, int, bytes]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: not a PNG file (install Pillow for JPG/WebP support)")
    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    idat = bytearray()
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
    if bit_depth != 8 or color_type not in (2, 6) or interlace != 0:
        raise ValueError(
            f"{path}: stdlib PNG reader supports 8-bit non-interlaced RGB/RGBA "
            f"(got depth={bit_depth}, type={color_type}, interlace={interlace}); install Pillow."
        )
    bpp = 3 if color_type == 2 else 4
    stride = width * bpp
    raw = zlib.decompress(bytes(idat))
    prev = bytearray(stride)
    rgb = bytearray(width * height * 3)
    in_pos = out_pos = 0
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
    return width, height, bytes(rgb)


def load_rgb(path: Path) -> Tuple[int, int, bytes]:
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as img:
            im = img.convert("RGB")
            return im.width, im.height, im.tobytes()
    except ImportError:
        return _load_png_stdlib(path)


def _percentile(hist: Sequence[int], total: int, q: float) -> int:
    target = max(0.0, min(1.0, q)) * total
    acc = 0
    for idx, count in enumerate(hist):
        acc += count
        if acc >= target:
            return idx
    return 255


def analyze_image(path: Path) -> Dict[str, Any]:
    w, h, rgb = load_rgb(path)
    total = w * h
    hist = [0] * 256
    luma_grid = bytearray(total)

    shadow_25 = 0
    crush_2 = 0
    clip_98 = 0
    dark_sum = [0.0, 0.0, 0.0]
    dark_cnt = 0
    mid_sum = [0.0, 0.0, 0.0]
    mid_cnt = 0
    sat_sum = 0.0

    # Stride sampling keeps 4K images fast while exact on <=1080p.
    step = 1 if total <= 2_500_000 else 2
    sampled = 0
    for y in range(0, h, step):
        row_off = y * w * 3
        grid_off = y * w
        for x in range(0, w, step):
            o = row_off + x * 3
            r, g, b = rgb[o], rgb[o + 1], rgb[o + 2]
            lum = int(round(LW[0] * r + LW[1] * g + LW[2] * b))
            if lum < 0:
                lum = 0
            elif lum > 255:
                lum = 255
            hist[lum] += 1
            luma_grid[grid_off + x] = lum
            sampled += 1
            if lum < 64:
                shadow_25 += 1
            if lum <= 5:
                crush_2 += 1
            if max(r, g, b) >= 250:
                clip_98 += 1
            if 8 <= lum <= 64:
                dark_sum[0] += r
                dark_sum[1] += g
                dark_sum[2] += b
                dark_cnt += 1
            elif 72 <= lum <= 185:
                mid_sum[0] += r
                mid_sum[1] += g
                mid_sum[2] += b
                mid_cnt += 1
            mx = max(r, g, b)
            mn = min(r, g, b)
            if mx > 0:
                sat_sum += 255.0 * (mx - mn) / mx

    # Micro-contrast (mean local luma gradient)
    grad_sum = 0.0
    grad_cnt = 0
    for y in range(0, h - step, step):
        r0 = y * w
        r1 = (y + step) * w
        for x in range(0, w - step, step):
            c = luma_grid[r0 + x]
            grad_sum += abs(c - luma_grid[r0 + x + step]) + abs(c - luma_grid[r1 + x])
            grad_cnt += 1

    p01 = _percentile(hist, sampled, 0.01)
    p05 = _percentile(hist, sampled, 0.05)
    p50 = _percentile(hist, sampled, 0.50)
    p95 = _percentile(hist, sampled, 0.95)
    p99 = _percentile(hist, sampled, 0.99)
    cr = round(p95 / max(p05, 1), 2)

    def _norm_rgb(sums: List[float], cnt: int) -> List[float]:
        if cnt == 0:
            return [1.0, 1.0, 1.0]
        means = [s / cnt for s in sums]
        avg = max((means[0] + means[1] + means[2]) / 3.0, 1e-6)
        return [round(m / avg, 3) for m in means]

    warnings: List[str] = []
    crush_pct = round(100.0 * crush_2 / max(sampled, 1), 2)
    clip_pct = round(100.0 * clip_98 / max(sampled, 1), 2)
    if p01 >= 12:
        warnings.append(f"elevated_black_floor(p01={p01})")
    if crush_pct > 3.5:
        warnings.append(f"heavy_black_crush({crush_pct}%)")
    if clip_pct > 2.5:
        warnings.append(f"highlight_clip({clip_pct}%)")

    return {
        "path": str(path),
        "width": w,
        "height": h,
        "p01": p01,
        "p05": p05,
        "p50": p50,
        "p95": p95,
        "p99": p99,
        "contrast_ratio": cr,
        "shadow_lt25_pct": round(100.0 * shadow_25 / max(sampled, 1), 2),
        "black_crush_pct": crush_pct,
        "highlight_clip_pct": clip_pct,
        "mean_hsv_sat": round(sat_sum / max(sampled, 1), 2),
        "micro_contrast": round(grad_sum / max(grad_cnt, 1), 2),
        "dark_rgb_balance": _norm_rgb(dark_sum, dark_cnt),
        "mid_rgb_balance": _norm_rgb(mid_sum, mid_cnt),
        "warnings": warnings,
    }


def _gap_closure(base: float, after: float, target: float) -> Optional[float]:
    gap = target - base
    if abs(gap) < 1e-6:
        return None
    moved = after - base
    return round(100.0 * moved / gap, 1)


def cmd_normalize(args: argparse.Namespace) -> int:
    ref_w, ref_h, _ = load_rgb(args.reference)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image  # type: ignore

        with Image.open(args.input) as im:
            src = im.convert("RGB")
            src_ar = src.width / max(src.height, 1)
            ref_ar = ref_w / max(ref_h, 1)
            # Center-crop only if aspect ratios differ slightly, preserving framing.
            if abs(src_ar - ref_ar) > 0.01:
                if src_ar > ref_ar:
                    new_w = int(round(src.height * ref_ar))
                    left = (src.width - new_w) // 2
                    src = src.crop((left, 0, left + new_w, src.height))
                else:
                    new_h = int(round(src.width / ref_ar))
                    top = (src.height - new_h) // 2
                    src = src.crop((0, top, src.width, top + new_h))
            resample = getattr(Image, "Resampling", Image).LANCZOS
            resized = src.resize((ref_w, ref_h), resample)
            resized.save(args.out, format="PNG")
    except ImportError:
        if shutil.which("sips"):
            subprocess.run(
                ["sips", "-s", "format", "png", "-z", str(ref_h), str(ref_w), str(args.input), "--out", str(args.out)],
                check=True,
                stdout=subprocess.DEVNULL,
            )
        else:
            raise SystemExit("Install Pillow (pip install pillow) to normalize non-PNG images.")
    print(f"Normalized {args.input} -> {args.out} ({ref_w}x{ref_h})")
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    roles: List[Tuple[str, Optional[Path]]] = [
        ("baseline", args.baseline),
        ("optin", args.optin),
        ("after", args.after),
        ("target", args.target),
        ("real", args.real),
    ]
    results: Dict[str, Any] = {
        "note": "Regression signals only — never visual quality approval. Visually inspect full-res + squint strips.",
        "images": {},
        "gap_closure_pct": {},
    }
    for name, path in roles:
        if path is not None:
            results["images"][name] = analyze_image(path)

    imgs = results["images"]
    if "baseline" in imgs and "after" in imgs and "target" in imgs:
        b, a, t = imgs["baseline"], imgs["after"], imgs["target"]
        results["gap_closure_pct"] = {
            "p01": _gap_closure(b["p01"], a["p01"], t["p01"]),
            "p05": _gap_closure(b["p05"], a["p05"], t["p05"]),
            "p50": _gap_closure(b["p50"], a["p50"], t["p50"]),
            "p95": _gap_closure(b["p95"], a["p95"], t["p95"]),
            "contrast_ratio": _gap_closure(b["contrast_ratio"], a["contrast_ratio"], t["contrast_ratio"]),
            "shadow_lt25_pct": _gap_closure(b["shadow_lt25_pct"], a["shadow_lt25_pct"], t["shadow_lt25_pct"]),
            "mean_hsv_sat": _gap_closure(b["mean_hsv_sat"], a["mean_hsv_sat"], t["mean_hsv_sat"]),
        }

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    print("Role      | p01/p05/p50/p95/p99 |   CR  | <25%  | Crush | Clip  | Sat   | Micro | Dark RGB            | Warnings")
    print("----------+---------------------+-------+-------+-------+-------+-------+-------+---------------------+---------")
    for role in ("baseline", "optin", "after", "target", "real"):
        if role not in imgs:
            continue
        m = imgs[role]
        pcts = f"{m['p01']:>3}/{m['p05']:>3}/{m['p50']:>3}/{m['p95']:>3}/{m['p99']:>3}"
        drgb = "[" + ",".join(f"{v:.2f}" for v in m["dark_rgb_balance"]) + "]"
        warns = ", ".join(m["warnings"]) or "-"
        print(
            f"{role:<9} | {pcts} | {m['contrast_ratio']:>5.2f} | {m['shadow_lt25_pct']:>5.1f} | "
            f"{m['black_crush_pct']:>5.2f} | {m['highlight_clip_pct']:>5.2f} | {m['mean_hsv_sat']:>5.1f} | "
            f"{m['micro_contrast']:>5.2f} | {drgb:<19} | {warns}"
        )
    if results["gap_closure_pct"]:
        gc = ", ".join(f"{k}={v}%" for k, v in results["gap_closure_pct"].items() if v is not None)
        print(f"Gap closure (Baseline -> After toward Target): {gc}")
    return 0


def _copy_asset(src: Optional[Path], dst_dir: Path, slug: str, role: str) -> Optional[str]:
    if not src or not src.is_file():
        return None
    ext = src.suffix.lower() or ".png"
    rel = f"assets/{slug}-{role}{ext}"
    dst = dst_dir / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return rel


def cmd_report(args: argparse.Namespace) -> int:
    out_dir: Path = args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    cards_data: List[Dict[str, Any]] = []

    for idx, raw in enumerate(args.card, start=1):
        parts = raw.split("|")
        if len(parts) < 4:
            raise SystemExit(
                f"Invalid --card '{raw}'. Format: name|baseline|after|target[|real[|caption]] "
                "(use empty string between pipes to omit optional slots)."
            )
        name = parts[0].strip() or f"card-{idx}"
        slug = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in name.lower())
        p_base = Path(parts[1].strip()) if parts[1].strip() else None
        p_after = Path(parts[2].strip()) if parts[2].strip() else None
        p_target = Path(parts[3].strip()) if parts[3].strip() else None
        p_real = Path(parts[4].strip()) if len(parts) > 4 and parts[4].strip() else None
        caption = parts[5].strip() if len(parts) > 5 else ""

        metrics: Dict[str, Any] = {}
        for role, p in (("baseline", p_base), ("after", p_after), ("target", p_target), ("real", p_real)):
            if p and p.is_file():
                try:
                    metrics[role] = analyze_image(p)
                except Exception as exc:
                    metrics[role] = {"error": str(exc)}

        cards_data.append(
            {
                "name": name,
                "slug": slug,
                "caption": caption,
                "assets": {
                    "baseline": _copy_asset(p_base, out_dir, slug, "baseline"),
                    "after": _copy_asset(p_after, out_dir, slug, "after"),
                    "target": _copy_asset(p_target, out_dir, slug, "target"),
                    "real": _copy_asset(p_real, out_dir, slug, "real"),
                },
                "metrics": metrics,
            }
        )

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps({"title": args.title, "cards": cards_data}, indent=2) + "\n", encoding="utf-8"
    )

    payload_json = json.dumps({"title": args.title, "cards": cards_data})
    title_esc = html.escape(args.title)

    report_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title_esc}</title>
<style>
  :root {{
    --bg: #0c0e13; --panel: #151923; --border: #262d3d;
    --text: #e6ebf5; --muted: #93a0b8; --accent: #4fa3ff; --warn: #f5b942;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Inter", system-ui, sans-serif; background: var(--bg); color: var(--text); }}
  header {{ padding: 18px 24px; border-bottom: 1px solid var(--border); display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }}
  h1 {{ margin: 0; font-size: 18px; font-weight: 650; }}
  .disclaimer {{ font-size: 12px; color: var(--muted); }}
  .tabs {{ display: flex; gap: 8px; padding: 12px 24px; border-bottom: 1px solid var(--border); flex-wrap: wrap; background: #10131b; }}
  .tab {{ background: var(--panel); border: 1px solid var(--border); color: var(--text); padding: 7px 14px; border-radius: 7px; cursor: pointer; font-size: 13px; }}
  .tab.active {{ background: var(--accent); color: #08111f; border-color: var(--accent); font-weight: 600; }}
  main {{ max-width: 1480px; margin: 0 auto; padding: 20px 24px 48px; }}
  .controls {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-bottom: 14px; }}
  .btn {{ background: var(--panel); border: 1px solid var(--border); color: var(--text); padding: 6px 12px; border-radius: 6px; cursor: pointer; font-size: 12px; }}
  .btn.active {{ border-color: var(--accent); color: var(--accent); }}
  .caption {{ color: var(--muted); font-size: 13px; margin: 0 0 14px; }}
  .slider-wrap {{ position: relative; width: 100%; aspect-ratio: 16 / 9; background: #050608; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; user-select: none; cursor: ew-resize; }}
  .slider-wrap img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; pointer-events: none; }}
  .slider-overlay {{ position: absolute; inset: 0; overflow: hidden; }}
  .slider-line {{ position: absolute; top: 0; bottom: 0; width: 2px; background: #fff; box-shadow: 0 0 8px rgba(0,0,0,0.9); pointer-events: none; }}
  .pill {{ position: absolute; top: 12px; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; background: rgba(10,12,18,0.82); border: 1px solid rgba(255,255,255,0.2); }}
  .pill.left {{ left: 12px; }} .pill.right {{ right: 12px; }}
  .grid4 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; margin-top: 20px; }}
  .tile {{ background: var(--panel); border: 1px solid var(--border); border-radius: 9px; overflow: hidden; }}
  .tile-hd {{ padding: 8px 12px; font-size: 12px; font-weight: 600; color: var(--muted); border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; }}
  .tile img {{ width: 100%; display: block; aspect-ratio: 16 / 9; object-fit: cover; cursor: zoom-in; background: #050608; }}
  .squint-row {{ display: flex; gap: 14px; flex-wrap: wrap; margin-top: 18px; align-items: center; padding: 12px; background: var(--panel); border: 1px solid var(--border); border-radius: 9px; }}
  .squint-item {{ text-align: center; font-size: 11px; color: var(--muted); }}
  .squint-item img {{ width: 160px; height: 90px; object-fit: cover; filter: grayscale(1); display: block; border-radius: 4px; margin-bottom: 4px; border: 1px solid var(--border); }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 18px; font-size: 12.5px; background: var(--panel); border: 1px solid var(--border); border-radius: 9px; overflow: hidden; }}
  th, td {{ padding: 8px 11px; border-bottom: 1px solid var(--border); text-align: left; font-variant-numeric: tabular-nums; }}
  th {{ color: var(--muted); font-weight: 600; background: #10141e; }}
  .warn {{ color: var(--warn); }}
  .modal {{ position: fixed; inset: 0; background: rgba(4,6,10,0.92); display: none; align-items: center; justify-content: center; z-index: 50; padding: 20px; }}
  .modal.open {{ display: flex; }}
  .modal img {{ max-width: 96vw; max-height: 92vh; border-radius: 6px; border: 1px solid var(--border); }}
</style>
</head>
<body>
<header>
  <h1>{title_esc}</h1>
  <div class="disclaimer">Regression metrics &amp; 1:1 AI targets are lookdev guides only — never independent blind visual-gate approval.</div>
</header>
<div class="tabs" id="tabs"></div>
<main id="app"></main>
<div class="modal" id="modal" onclick="this.classList.remove('open')"><img id="modal-img" alt="Zoomed view" /></div>
<script>
const DATA = {payload_json};
let activeIdx = 0;
let pairMode = 'baseline:after';
let split = 0.5;
const LABELS = {{ baseline: 'Baseline', after: 'Enhanced (After)', target: '1:1 AI Target', real: 'Real-World Photo' }};

function renderTabs() {{
  const el = document.getElementById('tabs');
  el.innerHTML = DATA.cards.map((c, i) => `<button class="tab ${{i===activeIdx?'active':''}}" onclick="selectCard(${{i}})">${{c.name}}</button>`).join('');
}}

function selectCard(i) {{ activeIdx = i; renderTabs(); renderCard(); }}
function setPair(m) {{ pairMode = m; renderCard(); }}
function zoom(src) {{ document.getElementById('modal-img').src = src; document.getElementById('modal').classList.add('open'); }}

function renderCard() {{
  const c = DATA.cards[activeIdx];
  const pairs = [
    ['baseline:after', 'Baseline ↔ Enhanced'],
    ['after:target', 'Enhanced ↔ 1:1 Target'],
    ['baseline:target', 'Baseline ↔ 1:1 Target'],
    ['after:real', 'Enhanced ↔ Real Photo'],
  ].filter(([k]) => {{
    const [a, b] = k.split(':');
    return c.assets[a] && c.assets[b];
  }});
  if (pairs.length && !pairs.some(([k]) => k === pairMode)) pairMode = pairs[0][0];
  const [leftK, rightK] = pairMode.split(':');
  const leftSrc = c.assets[leftK], rightSrc = c.assets[rightK];

  const rows = ['baseline', 'after', 'target', 'real'].filter(r => c.metrics[r] && !c.metrics[r].error).map(r => {{
    const m = c.metrics[r];
    const w = (m.warnings && m.warnings.length) ? `<span class="warn">${{m.warnings.join(', ')}}</span>` : '-';
    return `<tr><td><b>${{LABELS[r]}}</b></td><td>${{m.p01}} / ${{m.p05}} / ${{m.p50}} / ${{m.p95}} / ${{m.p99}}</td><td>${{m.contrast_ratio}}</td><td>${{m.shadow_lt25_pct}}%</td><td>${{m.black_crush_pct}}%</td><td>${{m.highlight_clip_pct}}%</td><td>${{m.mean_hsv_sat}}</td><td>${{m.micro_contrast}}</td><td>[${{m.dark_rgb_balance.join(', ')}}]</td><td>${{w}}</td></tr>`;
  }}).join('');

  const tiles = ['baseline', 'after', 'target', 'real'].filter(r => c.assets[r]).map(r =>
    `<div class="tile"><div class="tile-hd"><span>${{LABELS[r]}}</span><span>${{c.metrics[r] && c.metrics[r].width ? c.metrics[r].width + '×' + c.metrics[r].height : ''}}</span></div><img src="${{c.assets[r]}}" onclick="zoom(this.src)" alt="${{LABELS[r]}}" /></div>`
  ).join('');

  const squints = ['baseline', 'after', 'target', 'real'].filter(r => c.assets[r]).map(r =>
    `<div class="squint-item"><img src="${{c.assets[r]}}" alt="${{LABELS[r]}}" /><div>${{LABELS[r]}}</div></div>`
  ).join('');

  document.getElementById('app').innerHTML = `
    ${{c.caption ? `<p class="caption">${{c.caption}}</p>` : ''}}
    <div class="controls">${{pairs.map(([k, lbl]) => `<button class="btn ${{k===pairMode?'active':''}}" onclick="setPair('${{k}}')">${{lbl}}</button>`).join('')}}</div>
    ${{leftSrc && rightSrc ? `
    <div class="slider-wrap" id="slider">
      <img src="${{rightSrc}}" alt="${{LABELS[rightK]}}" />
      <div class="slider-overlay" id="overlay" style="clip-path: inset(0 ${{(1-split)*100}}% 0 0);"><img src="${{leftSrc}}" alt="${{LABELS[leftK]}}" /></div>
      <div class="slider-line" id="line" style="left: ${{split*100}}%;"></div>
      <div class="pill left">${{LABELS[leftK]}}</div>
      <div class="pill right">${{LABELS[rightK]}}</div>
    </div>` : ''}}
    <div class="grid4">${{tiles}}</div>
    <div class="squint-row"><div style="font-size:12px;font-weight:600;color:var(--muted);min-width:130px;">160px Grayscale Squint Check (Value Hierarchy)</div>${{squints}}</div>
    ${{rows ? `<table><thead><tr><th>Role</th><th>p01 / p05 / p50 / p95 / p99</th><th>CR (p95/p05)</th><th>&lt;25% Shadow</th><th>Black Crush</th><th>Hi Clip</th><th>Mean Sat</th><th>Micro-Contrast</th><th>Dark RGB</th><th>Warnings</th></tr></thead><tbody>${{rows}}</tbody></table>` : ''}}
  `;

  const sl = document.getElementById('slider');
  if (sl) {{
    const update = (clientX) => {{
      const rect = sl.getBoundingClientRect();
      split = Math.max(0.02, Math.min(0.98, (clientX - rect.left) / rect.width));
      document.getElementById('overlay').style.clipPath = `inset(0 ${{(1-split)*100}}% 0 0)`;
      document.getElementById('line').style.left = `${{split*100}}%`;
    }};
    let dragging = false;
    sl.addEventListener('pointerdown', (e) => {{ dragging = true; sl.setPointerCapture(e.pointerId); update(e.clientX); }});
    sl.addEventListener('pointermove', (e) => {{ if (dragging) update(e.clientX); }});
    sl.addEventListener('pointerup', () => {{ dragging = false; }});
  }}
}}

renderTabs();
if (DATA.cards.length) renderCard();
</script>
</body>
</html>
"""
    report_path = out_dir / "report.html"
    report_path.write_text(report_html, encoding="utf-8")
    print(f"Wrote 4-way interactive report: {report_path} ({len(cards_data)} card(s))")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Diagnostics, normalizer, and 4-way HTML report builder for /z-stack:game-ref-audit.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_norm = sub.add_parser("normalize", help="Resize/crop an AI target image to match baseline PNG dimensions exactly.")
    p_norm.add_argument("--reference", type=Path, required=True, help="Baseline game capture PNG (target dimensions)")
    p_norm.add_argument("--input", type=Path, required=True, help="Raw AI-generated target image (JPG/PNG/WebP)")
    p_norm.add_argument("--out", type=Path, required=True, help="Output normalized PNG path")
    p_norm.set_defaults(func=cmd_normalize)

    p_cmp = sub.add_parser("compare", help="Compute tonal, contrast, saturation, and gap-closure regression signals.")
    p_cmp.add_argument("--baseline", type=Path, required=True)
    p_cmp.add_argument("--optin", type=Path)
    p_cmp.add_argument("--after", type=Path)
    p_cmp.add_argument("--target", type=Path)
    p_cmp.add_argument("--real", type=Path)
    p_cmp.add_argument("--json-out", type=Path)
    p_cmp.set_defaults(func=cmd_compare)

    p_rep = sub.add_parser("report", help="Build a standalone 4-way interactive HTML comparison report.")
    p_rep.add_argument("--out", type=Path, required=True, help="Output directory (writes report.html + assets/)")
    p_rep.add_argument("--title", type=str, default="Game Reference Lookdev Audit")
    p_rep.add_argument(
        "--card",
        action="append",
        required=True,
        help="Card spec: name|baseline|after|target[|real[|caption]] (repeat per card)",
    )
    p_rep.set_defaults(func=cmd_report)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
