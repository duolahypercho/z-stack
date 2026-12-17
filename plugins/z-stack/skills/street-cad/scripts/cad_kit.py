#!/usr/bin/env python3
"""Reusable 2x-supersampled CAD drafting toolkit for /z-stack:street-cad.

Provides clean, consistent publication-grade dark-table engineering CAD primitives:
  - 2x supersampled canvas + LANCZOS downsampling (`CadSheet`)
  - Local meter-to-pixel projector (`CorridorMap`) with metric grid
  - Centered multiline pills with scale-aware padding + bounding-box overlap checker
  - Leader-line callouts, directional flow arrows, hatched medians, continental crosswalks,
    curved corner aprons, color/PBR swatch schedules, bottom legend strips, and 2x3 photo boards.

Run `python3 cad_kit.py --self-test /tmp/cad_kit_smoke.png` to verify Pillow + primitives.
"""

from __future__ import annotations

import math
import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

# Standard z-stack:street-cad drafting palette
BG_CANVAS = (14, 20, 30)
BG_HEADER = (20, 30, 46)
BG_MAP = (17, 24, 36)
GRID_LINE = (25, 36, 52)
ACCENT_CIVIL = (60, 130, 200)
ACCENT_SYSTEMS = (50, 148, 184)
ACCENT_LANDSCAPE = (58, 152, 104)
ACCENT_ROOFS = (198, 134, 62)
GREEN_REF = (46, 160, 95)
RED_GAME = (215, 72, 68)


def load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    candidates: List[str] = []
    if mono:
        candidates += [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/SFNSMono.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        ]
    elif bold:
        candidates += [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        candidates += [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def fit_crop(im: Image.Image, tw: int, th: int) -> Image.Image:
    sw, sh = im.size
    sr, tr = sw / max(1, sh), tw / max(1, th)
    if sr > tr:
        nw = int(sh * tr)
        x0 = (sw - nw) // 2
        im = im.crop((x0, 0, x0 + nw, sh))
    else:
        nh = int(sw / tr)
        y0 = (sh - nh) // 2
        im = im.crop((0, y0, sw, y0 + nh))
    return im.resize((tw, th), Image.Resampling.LANCZOS)


class CadSheet:
    """2x-supersampled dark-table engineering CAD sheet with overlap tracking."""

    def __init__(
        self,
        width: int = 2600,
        height: int = 1800,
        scale: int = 2,
        title: str = "",
        subtitle: str = "",
        accent: Tuple[int, int, int] = ACCENT_CIVIL,
    ) -> None:
        self.out_w = width
        self.out_h = height
        self.S = scale
        self.W = width * scale
        self.H = height * scale
        self.accent = accent
        self.canvas = Image.new("RGB", (self.W, self.H), BG_CANVAS)
        self.draw = ImageDraw.Draw(self.canvas)
        self.placed_pills: List[Tuple[str, Tuple[float, float, float, float]]] = []

        self.f_title = load_font(33 * scale, bold=True)
        self.f_sub = load_font(18 * scale)
        self.f_hdr = load_font(19 * scale, bold=True)
        self.f_lbl = load_font(14 * scale, bold=True)
        self.f_sm = load_font(12 * scale)
        self.f_mono = load_font(12 * scale, mono=True)

        if title:
            self.draw_header(title, subtitle)

    def draw_header(self, title: str, subtitle: str = "") -> None:
        S = self.S
        self.draw.rectangle((0, 0, self.W, 94 * S), fill=BG_HEADER)
        self.draw.line((0, 94 * S, self.W, 94 * S), fill=self.accent, width=3 * S)
        self.draw.text((34 * S, 14 * S), title, fill=(242, 247, 255), font=self.f_title)
        if subtitle:
            self.draw.text((34 * S, 55 * S), subtitle, fill=(195, 210, 228), font=self.f_sub)

    def panel_frame(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        banner_title: str,
        banner_bg: Optional[Tuple[int, int, int]] = None,
    ) -> Tuple[int, int, int, int]:
        S = self.S
        px, py, pw, ph = x * S, y * S, w * S, h * S
        bg = banner_bg or tuple(max(0, int(c * 0.65)) for c in self.accent)
        self.draw.rectangle((px, py - 28 * S, px + pw, py), fill=bg)
        self.draw.text((px + 12 * S, py - 24 * S), banner_title, fill=(252, 252, 255), font=self.f_hdr)
        self.draw.rectangle((px, py, px + pw, py + ph), fill=BG_MAP, outline=self.accent, width=2 * S)
        return px, py, pw, ph

    def draw_label_pill(
        self,
        draw: ImageDraw.ImageDraw,
        cx: float,
        cy: float,
        text: str,
        font: Optional[ImageFont.FreeTypeFont] = None,
        fg: Tuple[int, int, int] = (255, 255, 255),
        bg: Optional[Tuple[int, int, int]] = (18, 28, 44),
        outline: Optional[Tuple[int, int, int]] = None,
        pad_x: Optional[int] = None,
        pad_y: Optional[int] = None,
        track_id: Optional[str] = None,
    ) -> Tuple[float, float, float, float]:
        font = font or self.f_mono
        px = (7 * self.S) if pad_x is None else pad_x
        py = (3 * self.S) if pad_y is None else pad_y
        bb = draw.multiline_textbbox((0, 0), text, font=font, align="center")
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x0, y0 = cx - tw / 2 - px, cy - th / 2 - py
        x1, y1 = cx + tw / 2 + px, cy + th / 2 + py
        if bg is not None:
            draw.rounded_rectangle(
                (x0, y0, x1, y1),
                radius=4 * self.S,
                fill=bg,
                outline=outline,
                width=(2 * self.S if outline else 0),
            )
        draw.multiline_text((cx - tw / 2, cy - th / 2 - 1), text, fill=fg, font=font, align="center")
        box = (x0, y0, x1, y1)
        if track_id is not None:
            self.placed_pills.append((track_id, box))
        return box

    def draw_arrow(
        self,
        draw: ImageDraw.ImageDraw,
        p0: Tuple[float, float],
        p1: Tuple[float, float],
        color: Tuple[int, int, int],
        width: int = 3,
        head: int = 12,
    ) -> None:
        S = self.S
        draw.line((p0, p1), fill=color, width=max(1, width * S))
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy)
        if L < 1e-3:
            return
        ux, uy = dx / L, dy / L
        px, py = -uy, ux
        hs = head * S
        h1 = (p1[0] - ux * hs + px * hs * 0.55, p1[1] - uy * hs + py * hs * 0.55)
        h2 = (p1[0] - ux * hs - px * hs * 0.55, p1[1] - uy * hs - py * hs * 0.55)
        draw.polygon([p1, h1, h2], fill=color)

    def draw_callout(
        self,
        draw: ImageDraw.ImageDraw,
        ax: float,
        ay: float,
        tx: float,
        ty: float,
        label: str,
        bg: Tuple[int, int, int],
        fg: Tuple[int, int, int] = (255, 255, 255),
    ) -> None:
        S = self.S
        draw.line((ax, ay, tx, ty), fill=bg, width=3 * S)
        r = 5 * S
        draw.ellipse((ax - r, ay - r, ax + r, ay + r), fill=bg, outline=(255, 255, 255), width=2 * S)
        self.draw_label_pill(draw, tx, ty, label, font=self.f_lbl, fg=fg, bg=bg, outline=(255, 255, 255))

    def draw_legend_strip(
        self,
        draw: ImageDraw.ImageDraw,
        panel_w: int,
        panel_h: int,
        entries: Sequence[Tuple[Tuple[int, int, int], str]],
    ) -> Tuple[float, float, float, float]:
        S = self.S
        ly = panel_h - 28 * S
        box = (10 * S, ly - 14 * S, panel_w - 10 * S, panel_h - 6 * S)
        draw.rectangle(box, fill=BG_CANVAS, outline=(84, 96, 114), width=S)
        cx = 18 * S
        for col, name in entries:
            draw.rectangle((cx, ly - 5 * S, cx + 16 * S, ly + 8 * S), fill=col, outline=(255, 255, 255), width=S)
            draw.text((cx + 22 * S, ly - 6 * S), name, fill=(232, 238, 248), font=self.f_sm)
            cx += int(draw.textlength(name, font=self.f_sm)) + 40 * S
        self.placed_pills.append(("__legend_strip__", box))
        return box

    def check_overlaps(self) -> List[Tuple[str, str]]:
        """Return pairs of tracked label/legend boxes that overlap (QA self-check)."""
        hits: List[Tuple[str, str]] = []
        for i in range(len(self.placed_pills)):
            n1, (a0, b0, a1, b1) = self.placed_pills[i]
            for j in range(i + 1, len(self.placed_pills)):
                n2, (c0, d0, c1, d1) = self.placed_pills[j]
                if a0 < c1 and a1 > c0 and b0 < d1 and b1 > d0:
                    hits.append((n1, n2))
        return hits

    def save(self, path: str) -> List[Tuple[str, str]]:
        overlaps = self.check_overlaps()
        final = self.canvas.resize((self.out_w, self.out_h), Image.Resampling.LANCZOS)
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        final.save(path)
        return overlaps


class CorridorMap:
    """Metric projector for a 1:1 local-coordinate map viewport."""

    def __init__(
        self,
        sheet: CadSheet,
        w_px: int,
        h_px: int,
        x_range: Tuple[float, float],
        z_range: Tuple[float, float],
    ) -> None:
        self.sheet = sheet
        self.S = sheet.S
        self.img = Image.new("RGB", (w_px, h_px), BG_MAP)
        self.d = ImageDraw.Draw(self.img)
        self.w = w_px
        self.h = h_px
        self.x0, self.x1 = x_range
        self.z0, self.z1 = z_range

    def pt(self, lx: float, lz: float) -> Tuple[float, float]:
        px = (lx - self.x0) / (self.x1 - self.x0) * self.w
        py = (lz - self.z0) / (self.z1 - self.z0) * self.h
        return px, py

    def grid(self, step_x: float = 20.0, step_z: float = 10.0) -> None:
        gx = math.ceil(self.x0 / step_x) * step_x
        while gx <= self.x1:
            self.line(gx, self.z0, gx, self.z1, GRID_LINE, 1)
            gx += step_x
        gz = math.ceil(self.z0 / step_z) * step_z
        while gz <= self.z1:
            self.line(self.x0, gz, self.x1, gz, GRID_LINE, 1)
            gz += step_z

    def rect(
        self,
        x0: float,
        z0: float,
        x1: float,
        z1: float,
        fill: Optional[Tuple[int, int, int]] = None,
        outline: Optional[Tuple[int, int, int]] = None,
        width: int = 1,
    ) -> None:
        a, b = self.pt(x0, z0), self.pt(x1, z1)
        self.d.rectangle(
            (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])),
            fill=fill,
            outline=outline,
            width=width * self.S if outline else 0,
        )

    def line(
        self,
        x0: float,
        z0: float,
        x1: float,
        z1: float,
        fill: Tuple[int, int, int],
        width: int = 2,
    ) -> None:
        self.d.line((self.pt(x0, z0), self.pt(x1, z1)), fill=fill, width=max(1, int(width * self.S)))

    def crosswalk(
        self,
        x0: float,
        z0: float,
        x1: float,
        z1: float,
        bars: int = 6,
        horizontal_bars: bool = True,
        color: Tuple[int, int, int] = (238, 240, 236),
    ) -> None:
        for i in range(bars):
            t0 = (i + 0.15) / bars
            t1 = (i + 0.65) / bars
            if horizontal_bars:
                bz0 = z0 + (z1 - z0) * t0
                bz1 = z0 + (z1 - z0) * t1
                self.rect(x0, bz0, x1, bz1, fill=color)
            else:
                bx0 = x0 + (x1 - x0) * t0
                bx1 = x0 + (x1 - x0) * t1
                self.rect(bx0, z0, bx1, z1, fill=color)

    def hatched_median(
        self,
        x0: float,
        z0: float,
        x1: float,
        z1: float,
        color: Tuple[int, int, int] = (242, 200, 44),
        step: float = 2.0,
    ) -> None:
        self.line(x0, z0, x0, z1, color, 2)
        self.line(x1, z0, x1, z1, color, 2)
        z = z0
        while z + step <= z1:
            self.line(x0, z, x1, z + step * 0.8, color, 2)
            z += step


def self_test(out_path: str) -> int:
    sheet = CadSheet(
        width=1200,
        height=720,
        scale=2,
        title="Z-STACK STREET-CAD SELF-TEST",
        subtitle="2x Supersampled Drafting Toolkit Verification",
        accent=ACCENT_CIVIL,
    )
    px, py, pw, ph = sheet.panel_frame(20, 128, 1160, 560, "CORRIDOR PLAN — BLENDING & OVERLAP CHECK")
    cm = CorridorMap(sheet, pw, ph, (-80, 80), (-30, 30))
    cm.grid()
    cm.rect(-80, -14, 80, 14, fill=(52, 56, 62))
    cm.rect(-8, -14, 8, 14, fill=(146, 145, 138), outline=(210, 212, 214), width=1)
    cm.hatched_median(-1.0, -13.0, 1.0, 13.0)
    cm.crosswalk(-12.5, -13.5, -9.0, 13.5, bars=7, horizontal_bars=True)
    sheet.draw_label_pill(cm.d, *cm.pt(-40, -21), "NW BUILDING\nBUFF BRICK", track_id="nw")
    sheet.draw_label_pill(cm.d, *cm.pt(40, -21), "NE BUILDING\nTPO + HVAC", track_id="ne")
    sheet.draw_legend_strip(cm.d, pw, ph, [((146, 145, 138), "Concrete Deck"), ((52, 56, 62), "Weathered Asphalt")])
    sheet.canvas.paste(cm.img, (px, py))
    overlaps = sheet.save(out_path)
    print(f"cad_kit self-test saved {out_path} | overlaps={overlaps}")
    return 0 if not overlaps else 1


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--self-test":
        raise SystemExit(self_test(sys.argv[2]))
    print("Usage: python3 cad_kit.py --self-test /tmp/cad_kit_smoke.png")
