#!/usr/bin/env python3
"""Normalize four orthographic T-pose turnaround views (left, right, front, back)
to identical square PNGs with pixel-matched vertical scale and foot baseline,
and write a horizontal guide-line check strip for visual QA.

Requires Pillow (`pip install pillow`).
"""

import argparse
from collections import deque
import json
from pathlib import Path
import sys

try:
    from PIL import Image, ImageChops, ImageDraw
except ImportError:
    sys.exit("align_turnaround.py requires Pillow: pip install pillow")


VIEWS = ("left", "right", "front", "back")


def flood_clean_exterior_white(im: Image.Image, threshold: int) -> tuple[Image.Image, Image.Image]:
    """Flood-fill border-connected near-white pixels to exact (255, 255, 255).

    Returns (cleaned_rgb_image, alpha_mask_L) where exterior background is 0 and
    interior subject pixels (including interior white markings/feathers) are 255.
    """
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    visited = bytearray(w * h)
    q = deque()

    def is_bg(x: int, y: int) -> bool:
        r, g, b = px[x, y]
        return (255 - r) <= threshold and (255 - g) <= threshold and (255 - b) <= threshold

    for x in range(w):
        for y in (0, h - 1):
            idx = y * w + x
            if not visited[idx] and is_bg(x, y):
                visited[idx] = 1
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            idx = y * w + x
            if not visited[idx] and is_bg(x, y):
                visited[idx] = 1
                q.append((x, y))

    while q:
        x, y = q.popleft()
        px[x, y] = (255, 255, 255)
        if x > 0:
            idx = y * w + (x - 1)
            if not visited[idx] and is_bg(x - 1, y):
                visited[idx] = 1
                q.append((x - 1, y))
        if x + 1 < w:
            idx = y * w + (x + 1)
            if not visited[idx] and is_bg(x + 1, y):
                visited[idx] = 1
                q.append((x + 1, y))
        if y > 0:
            idx = (y - 1) * w + x
            if not visited[idx] and is_bg(x, y - 1):
                visited[idx] = 1
                q.append((x, y - 1))
        if y + 1 < h:
            idx = (y + 1) * w + x
            if not visited[idx] and is_bg(x, y + 1):
                visited[idx] = 1
                q.append((x, y + 1))

    alpha = Image.new("L", (w, h), 255)
    apx = alpha.load()
    for y in range(h):
        row = y * w
        for x in range(w):
            if visited[row + x]:
                apx[x, y] = 0
    return rgb, alpha


def foreground_bbox(rgb: Image.Image, alpha: Image.Image, diff_threshold: int) -> tuple[int, int, int, int]:
    """Return tight (x0, y0, x1, y1) bounding box of non-background pixels."""
    bbox = alpha.getbbox()
    if bbox is None:
        bg = Image.new("RGB", rgb.size, (255, 255, 255))
        diff = ImageChops.difference(rgb, bg).convert("L").point(
            lambda p: 255 if p > diff_threshold else 0
        )
        bbox = diff.getbbox()
    if bbox is None:
        sys.exit("error: image appears completely blank/white")
    return bbox


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Align 4 orthographic T-pose turnaround views to matched vertical scale and baseline."
    )
    parser.add_argument("--front", required=True, type=Path, help="Raw front T-pose image")
    parser.add_argument("--back", required=True, type=Path, help="Raw back T-pose image")
    parser.add_argument("--left", required=True, type=Path, help="Raw left T-pose image")
    parser.add_argument("--right", required=True, type=Path, help="Raw right T-pose image")
    parser.add_argument("--out-dir", required=True, type=Path, help="Directory for aligned output PNGs")
    parser.add_argument("--prefix", default="subject_tpose", help="Filename prefix (default: subject_tpose)")
    parser.add_argument("--size", type=int, default=1024, help="Output square size in pixels (default: 1024)")
    parser.add_argument("--pad-x", type=float, default=0.03, help="Min left/right margin fraction (default: 0.03)")
    parser.add_argument("--pad-y", type=float, default=0.08, help="Min top/bottom margin fraction (default: 0.08)")
    parser.add_argument(
        "--bg-threshold",
        type=int,
        default=12,
        help="Max channel delta from 255 treated as exterior white background (default: 12)",
    )
    parser.add_argument(
        "--transparent",
        action="store_true",
        help="Export transparent RGBA PNGs instead of opaque pure white RGB PNGs",
    )
    parser.add_argument(
        "--check-strip",
        type=Path,
        default=None,
        help="Path for 4-panel alignment check strip (default: <out-dir>/<prefix>_align_check.png)",
    )
    args = parser.parse_args()

    inputs = {
        "left": args.left,
        "right": args.right,
        "front": args.front,
        "back": args.back,
    }
    for name, path in inputs.items():
        if not path.is_file():
            sys.exit(f"error: missing {name} image: {path}")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    size = args.size

    loaded = {}
    max_aspect = 0.0
    for name in VIEWS:
        raw = Image.open(inputs[name])
        rgb, alpha = flood_clean_exterior_white(raw, args.bg_threshold)
        bbox = foreground_bbox(rgb, alpha, args.bg_threshold)
        bw = bbox[2] - bbox[0]
        bh = bbox[3] - bbox[1]
        max_aspect = max(max_aspect, bw / bh)
        loaded[name] = (rgb, alpha, bbox)

    max_w = size * (1.0 - 2.0 * args.pad_x)
    max_h = size * (1.0 - 2.0 * args.pad_y)
    target_h = max(1, int(round(min(max_h, max_w / max_aspect))))
    target_top = (size - target_h) // 2
    target_bot = target_top + target_h

    outputs = {}
    report = {
        "size": size,
        "target_top": target_top,
        "target_bottom": target_bot,
        "target_height": target_h,
        "views": {},
    }

    for name in VIEWS:
        rgb, alpha, (x0, y0, x1, y1) = loaded[name]
        cur_w = x1 - x0
        cur_h = y1 - y0
        scale = target_h / cur_h
        new_w = min(size, max(1, int(round(cur_w * scale))))
        paste_x = (size - new_w) // 2

        crop_rgb = rgb.crop((x0, y0, x1, y1)).resize((new_w, target_h), Image.Resampling.LANCZOS)
        out_path = args.out_dir / f"{args.prefix}_{name}.png"

        if args.transparent:
            crop_a = alpha.crop((x0, y0, x1, y1)).resize((new_w, target_h), Image.Resampling.LANCZOS)
            rgba = crop_rgb.convert("RGBA")
            rgba.putalpha(crop_a)
            canvas = Image.new("RGBA", (size, size), (255, 255, 255, 0))
            canvas.paste(rgba, (paste_x, target_top), rgba)
            canvas.save(out_path, "PNG")
            # Composite onto white for the visual check strip
            white_bg = Image.new("RGBA", (size, size), (255, 255, 255, 255))
            white_bg.alpha_composite(canvas)
            outputs[name] = white_bg.convert("RGB")
        else:
            canvas = Image.new("RGB", (size, size), (255, 255, 255))
            canvas.paste(crop_rgb, (paste_x, target_top))
            canvas.save(out_path, "PNG")
            outputs[name] = canvas

        report["views"][name] = {
            "path": str(out_path),
            "source_bbox": [x0, y0, x1, y1],
            "final_bbox": [paste_x, target_top, paste_x + new_w, target_bot],
            "scale": round(scale, 4),
        }

    strip = Image.new("RGB", (size * 4, size), (255, 255, 255))
    for i, name in enumerate(VIEWS):
        strip.paste(outputs[name], (i * size, 0))

    draw = ImageDraw.Draw(strip)
    # Draw subtle horizontal alignment guides at crown, 10%, 30%, 65%, and feet
    guide_fracs = (0.0, 0.10, 0.30, 0.65, 1.0)
    for frac in guide_fracs:
        y = int(round(target_top + frac * target_h))
        draw.line([(0, y), (size * 4, y)], fill=(205, 210, 255), width=2)
    for i in range(1, 4):
        draw.line([(i * size, 0), (i * size, size)], fill=(235, 235, 235), width=2)

    check_path = args.check_strip or (args.out_dir / f"{args.prefix}_align_check.png")
    check_path.parent.mkdir(parents=True, exist_ok=True)
    strip.resize((1600, 400), Image.Resampling.LANCZOS).save(check_path, "PNG")
    report["check_strip"] = str(check_path)

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
