#!/usr/bin/env python3
"""YouTube walking/driving/transit/night vlog harvester for /z-stack:street-cad.

Helps build 1:1 street CAD blueprints by finding real-world 4K walking tours,
dashcam drives, bus/transit POVs, and night/rain street vlogs of the exact target
corridor, locating exact cross-street timestamps via chapters/subtitles, clipping
ONLY the relevant seconds, and extracting crisp reference frames + a contact sheet.

Always save outputs strictly OUTSIDE any git repository (e.g., scratch/ or /tmp/).
Never commits third-party video frames to tracked repository folders.
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


MODE_QUERIES = {
    "walk": "{query} walking tour 4k street",
    "drive": "{query} driving tour dashcam 4k",
    "transit": "{query} bus route POV transit front view",
    "night": "{query} night walk rain street 4k",
    "bike": "{query} bike ride POV street lane",
}


def find_bin(name: str) -> Optional[str]:
    found = shutil.which(name)
    if found:
        return found
    for extra in (
        os.path.expanduser(f"~/.local/bin/{name}"),
        f"/opt/homebrew/bin/{name}",
        f"/usr/local/bin/{name}",
    ):
        if os.path.isfile(extra) and os.access(extra, os.X_OK):
            return extra
    return None


def run_cmd(cmd: List[str], timeout: int = 180) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def fmt_ts(seconds: float) -> str:
    s = max(0, int(round(seconds)))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{sec:02d}" if h else f"{m:02d}:{sec:02d}"


def parse_ts(ts: str) -> float:
    parts = [float(p) for p in ts.strip().split(":")]
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return parts[0] * 60.0 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600.0 + parts[1] * 60.0 + parts[2]
    raise ValueError(f"Invalid timestamp: {ts}")


def cmd_search(args: argparse.Namespace) -> int:
    yt_dlp = find_bin("yt-dlp")
    if not yt_dlp:
        print(
            "ERROR: yt-dlp not found on PATH (~/.local/bin/yt-dlp or homebrew). "
            "Install yt-dlp or supply local video files via `extract --video <path>`.",
            file=sys.stderr,
        )
        return 2

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    modes = [m.strip().lower() for m in args.modes.split(",") if m.strip()]
    results: List[Dict[str, Any]] = []
    seen_ids = set()

    for mode in modes:
        tmpl = MODE_QUERIES.get(mode, "{query} " + mode)
        q = tmpl.format(query=args.query)
        cmd = [
            yt_dlp,
            "--flat-playlist",
            "--dump-json",
            "--no-warnings",
            f"ytsearch{args.per_mode}:{q}",
        ]
        proc = run_cmd(cmd, timeout=90)
        if proc.returncode != 0:
            print(f"[warn] search mode={mode} failed: {proc.stderr.strip()[:240]}", file=sys.stderr)
            continue
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            vid = item.get("id")
            if not vid or vid in seen_ids:
                continue
            seen_ids.add(vid)
            dur = item.get("duration") or 0
            results.append(
                {
                    "id": vid,
                    "mode": mode,
                    "title": item.get("title", ""),
                    "channel": item.get("channel") or item.get("uploader") or "",
                    "duration_s": dur,
                    "duration": fmt_ts(dur) if dur else "?",
                    "view_count": item.get("view_count"),
                    "url": item.get("url") or f"https://www.youtube.com/watch?v={vid}",
                }
            )

    manifest = out_dir / "vlog_candidates.json"
    manifest.write_text(json.dumps(results, indent=2))
    print(f"Found {len(results)} unique vlog candidates -> {manifest}")
    for i, r in enumerate(results, 1):
        print(f"  [{i:02d}] ({r['mode']:7s} | {r['duration']:>8s}) {r['title']} — {r['url']}")
    return 0


def parse_vtt_cues(vtt_path: Path) -> List[Tuple[float, float, str]]:
    cues: List[Tuple[float, float, str]] = []
    text = vtt_path.read_text(errors="ignore")
    blocks = re.split(r"\n\s*\n", text)
    ts_re = re.compile(r"(\d{1,2}:\d{2}:\d{2}\.\d+|\d{1,2}:\d{2}\.\d+)\s*-->\s*(\d{1,2}:\d{2}:\d{2}\.\d+|\d{1,2}:\d{2}\.\d+)")
    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        for idx, ln in enumerate(lines):
            m = ts_re.search(ln)
            if m:
                start = parse_ts(m.group(1))
                end = parse_ts(m.group(2))
                body = " ".join(lines[idx + 1 :])
                body = re.sub(r"<[^>]+>", "", body)
                body = re.sub(r"\s+", " ", body).strip()
                if body:
                    cues.append((start, end, body))
                break
    return cues


def cmd_find_moments(args: argparse.Namespace) -> int:
    yt_dlp = find_bin("yt-dlp")
    if not yt_dlp:
        print("ERROR: yt-dlp not found.", file=sys.stderr)
        return 2

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    keywords = [k.strip().lower() for k in args.keywords.split(",") if k.strip()]

    # Fetch metadata (chapters + description) and auto-subtitles without downloading video
    meta_proc = run_cmd([yt_dlp, "--dump-single-json", "--no-warnings", args.url], timeout=90)
    if meta_proc.returncode != 0:
        print(f"ERROR: metadata fetch failed: {meta_proc.stderr.strip()[:300]}", file=sys.stderr)
        return 1
    meta = json.loads(meta_proc.stdout)
    vid = meta.get("id", "video")
    title = meta.get("title", "")

    hits: List[Dict[str, Any]] = []

    # 1. Check chapters
    for ch in meta.get("chapters") or []:
        ct = (ch.get("title") or "").lower()
        matched = [kw for kw in keywords if kw in ct]
        if matched or not keywords:
            hits.append(
                {
                    "source": "chapter",
                    "start_s": ch.get("start_time", 0),
                    "end_s": ch.get("end_time", ch.get("start_time", 0) + 60),
                    "start": fmt_ts(ch.get("start_time", 0)),
                    "end": fmt_ts(ch.get("end_time", ch.get("start_time", 0) + 60)),
                    "matched": matched,
                    "text": ch.get("title", ""),
                }
            )

    # 2. Check description timestamps (e.g. "04:12 Fillmore Street")
    desc = meta.get("description") or ""
    for line in desc.splitlines():
        m = re.search(r"\b(\d{1,2}:\d{2}(?::\d{2})?)\b", line)
        if not m:
            continue
        low = line.lower()
        matched = [kw for kw in keywords if kw in low]
        if matched:
            st = parse_ts(m.group(1))
            hits.append(
                {
                    "source": "description",
                    "start_s": st,
                    "end_s": st + 75.0,
                    "start": fmt_ts(st),
                    "end": fmt_ts(st + 75.0),
                    "matched": matched,
                    "text": line.strip()[:140],
                }
            )

    # 3. Download auto-subtitles (tiny text file) and scan for street/landmark mentions
    sub_prefix = out_dir / f"subs_{vid}"
    run_cmd(
        [
            yt_dlp,
            "--skip-download",
            "--write-subs",
            "--write-auto-subs",
            "--sub-langs",
            "en.*,en",
            "--sub-format",
            "vtt",
            "--no-warnings",
            "-o",
            str(sub_prefix),
            args.url,
        ],
        timeout=90,
    )
    for vtt in sorted(glob.glob(f"{sub_prefix}*.vtt")):
        for st, en, body in parse_vtt_cues(Path(vtt)):
            low = body.lower()
            matched = [kw for kw in keywords if kw in low]
            if matched:
                hits.append(
                    {
                        "source": "subtitle",
                        "start_s": max(0.0, st - 5.0),
                        "end_s": en + 25.0,
                        "start": fmt_ts(max(0.0, st - 5.0)),
                        "end": fmt_ts(en + 25.0),
                        "matched": matched,
                        "text": body[:140],
                    }
                )

    hits.sort(key=lambda h: h["start_s"])
    # Merge nearby hits within 20s
    merged: List[Dict[str, Any]] = []
    for h in hits:
        if merged and h["source"] == merged[-1]["source"] and h["start_s"] <= merged[-1]["end_s"] + 15.0:
            merged[-1]["end_s"] = max(merged[-1]["end_s"], h["end_s"])
            merged[-1]["end"] = fmt_ts(merged[-1]["end_s"])
            merged[-1]["matched"] = sorted(set(merged[-1]["matched"]) | set(h["matched"]))
        else:
            merged.append(h)

    report = {
        "id": vid,
        "title": title,
        "url": args.url,
        "duration": fmt_ts(meta.get("duration") or 0),
        "keywords": keywords,
        "moments": merged,
    }
    out_json = out_dir / f"moments_{vid}.json"
    out_json.write_text(json.dumps(report, indent=2))
    print(f"Video: {title} ({report['duration']}) -> {len(merged)} matching moments saved to {out_json}")
    for m in merged[:25]:
        print(f"  [{m['source']:11s}] {m['start']} -> {m['end']} ({','.join(m['matched'])}) : {m['text']}")
    return 0


def build_contact_sheet(frames: List[Path], out_path: Path, title: str, cols: int = 4) -> Optional[Path]:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    if not frames:
        return None
    tw, th = 460, 260
    pad = 16
    hdr = 56
    rows = math.ceil(len(frames) / cols)
    W = cols * tw + (cols + 1) * pad
    H = hdr + rows * (th + 28) + pad
    sheet = Image.new("RGB", (W, H), (16, 20, 28))
    draw = ImageDraw.Draw(sheet)
    try:
        font_hdr = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 22)
        font_lbl = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 13)
    except Exception:
        font_hdr = font_lbl = ImageFont.load_default()
    draw.rectangle((0, 0, W, hdr), fill=(24, 34, 48))
    draw.text((pad, 15), title[:110], fill=(240, 246, 255), font=font_hdr)
    for idx, fp in enumerate(frames):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = hdr + pad + r * (th + 28)
        im = Image.open(fp).convert("RGB")
        im.thumbnail((tw, th), Image.Resampling.LANCZOS)
        ox = x0 + (tw - im.width) // 2
        oy = y0 + (th - im.height) // 2
        sheet.paste(im, (ox, oy))
        draw.rectangle((x0, y0, x0 + tw, y0 + th), outline=(72, 118, 168), width=2)
        draw.text((x0 + 4, y0 + th + 4), fp.name, fill=(205, 218, 236), font=font_lbl)
    sheet.save(out_path)
    return out_path


def cmd_extract(args: argparse.Namespace) -> int:
    ffmpeg = find_bin("ffmpeg")
    if not ffmpeg:
        print("ERROR: ffmpeg not found on PATH (~/.local/bin/ffmpeg or homebrew).", file=sys.stderr)
        return 2

    out_dir = Path(args.out)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    video_path: Optional[Path] = None
    source_meta: Dict[str, Any] = {}

    if args.video:
        video_path = Path(args.video)
        if not video_path.exists():
            print(f"ERROR: local video not found: {video_path}", file=sys.stderr)
            return 1
        source_meta = {"type": "local", "path": str(video_path)}
    else:
        yt_dlp = find_bin("yt-dlp")
        if not yt_dlp:
            print("ERROR: yt-dlp not found for URL extraction.", file=sys.stderr)
            return 2
        clip_path = out_dir / "clip.mp4"
        dl_cmd = [
            yt_dlp,
            "--no-warnings",
            "-f",
            "bestvideo[height<=1080][ext=mp4]/best[height<=1080][ext=mp4]/best[height<=1080]",
            "--force-keyframes-at-cuts",
            "-o",
            str(clip_path),
        ]
        if args.start and args.end:
            dl_cmd += ["--download-sections", f"*{args.start}-{args.end}"]
        elif args.start:
            st = parse_ts(args.start)
            dl_cmd += ["--download-sections", f"*{args.start}-{fmt_ts(st + 60)}"]
        dl_cmd.append(args.url)
        print("Downloading targeted vlog segment:", " ".join(dl_cmd))
        proc = run_cmd(dl_cmd, timeout=300)
        if proc.returncode != 0:
            print(f"ERROR: yt-dlp clip download failed: {proc.stderr.strip()[:400]}", file=sys.stderr)
            return 1
        video_path = clip_path
        source_meta = {
            "type": "youtube",
            "url": args.url,
            "start": args.start or "00:00",
            "end": args.end or "end",
        }

    # Extract crisp reference frames via interval FPS and/or scene change detection
    vf_parts = []
    if args.scene_thresh > 0 and args.fps > 0:
        # Select either strong visual change OR regular cadence so turns & close-ups are both caught
        interval = max(0.5, 1.0 / args.fps)
        vf_parts.append(
            f"select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,{interval:.2f})+gt(scene\\,{args.scene_thresh:.2f})'"
        )
    elif args.scene_thresh > 0:
        vf_parts.append(f"select='gt(scene\\,{args.scene_thresh:.2f})'")
    else:
        vf_parts.append(f"fps={args.fps:.3f}")

    if args.max_width > 0:
        vf_parts.append(f"scale='min({args.max_width},iw)':-2")

    ff_cmd = [ffmpeg, "-y"]
    if args.video and args.start:
        ff_cmd += ["-ss", args.start]
    ff_cmd += ["-i", str(video_path)]
    if args.video and args.start and args.end:
        dur = max(1.0, parse_ts(args.end) - parse_ts(args.start))
        ff_cmd += ["-t", f"{dur:.2f}"]
    ff_cmd += [
        "-vf",
        ",".join(vf_parts),
        "-vsync",
        "vfr",
        "-frames:v",
        str(args.max_frames),
        str(frames_dir / "frame_%03d.png"),
    ]
    proc = run_cmd(ff_cmd, timeout=240)
    if proc.returncode != 0:
        print(f"ERROR: ffmpeg frame extraction failed: {proc.stderr.strip()[:400]}", file=sys.stderr)
        return 1

    frames = sorted(frames_dir.glob("frame_*.png"))
    contact = build_contact_sheet(
        frames,
        out_dir / "contact_sheet.png",
        f"VLOG FRAMES — {source_meta.get('url') or source_meta.get('path')} ({args.start or '0:00'}-{args.end or 'end'})",
    )

    manifest = {
        "source": source_meta,
        "fps": args.fps,
        "scene_thresh": args.scene_thresh,
        "frame_count": len(frames),
        "frames": [str(f) for f in frames],
        "contact_sheet": str(contact) if contact else None,
        "note": "Reference-only vlog frames stored strictly out-of-repo; never commit to git.",
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"Extracted {len(frames)} crisp vlog frames -> {frames_dir}")
    if contact:
        print(f"Built contact sheet -> {contact}")
    if not args.keep_clip and not args.video and video_path and video_path.exists():
        video_path.unlink()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Harvest YouTube walking/driving/transit vlog reference frames for /z-stack:street-cad")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_s = sub.add_parser("search", help="Search YouTube for walking, driving, transit, and night street vlogs")
    p_s.add_argument("--query", required=True, help='Location query, e.g. "Fillmore Geary San Francisco"')
    p_s.add_argument("--modes", default="walk,drive,transit,night", help="Comma-separated modes: walk,drive,transit,night,bike")
    p_s.add_argument("--per-mode", type=int, default=4, help="Max results per mode (default 4)")
    p_s.add_argument("--out", required=True, help="Out-of-repo scratch directory")

    p_m = sub.add_parser("find-moments", help="Scan chapters, description timestamps, and auto-captions for street mentions")
    p_m.add_argument("--url", required=True, help="YouTube video URL")
    p_m.add_argument("--keywords", required=True, help="Comma-separated cross-street/landmark keywords")
    p_m.add_argument("--out", required=True, help="Out-of-repo scratch directory")

    p_e = sub.add_parser("extract", help="Clip target timestamp range and extract sharp PNG frames + contact sheet")
    src = p_e.add_mutually_exclusive_group(required=True)
    src.add_argument("--url", help="YouTube URL to clip via yt-dlp --download-sections")
    src.add_argument("--video", help="Local video file path")
    p_e.add_argument("--start", default="", help="Start timestamp (MM:SS or HH:MM:SS)")
    p_e.add_argument("--end", default="", help="End timestamp (MM:SS or HH:MM:SS)")
    p_e.add_argument("--fps", type=float, default=0.5, help="Baseline frame interval rate (default 0.5 fps = 1 frame / 2s)")
    p_e.add_argument("--scene-thresh", type=float, default=0.16, help="Scene-change threshold (0 disables, default 0.16)")
    p_e.add_argument("--max-frames", type=int, default=32, help="Max frames to extract (default 32)")
    p_e.add_argument("--max-width", type=int, default=1920, help="Max PNG width (default 1920)")
    p_e.add_argument("--keep-clip", action="store_true", help="Keep downloaded temporary clip.mp4")
    p_e.add_argument("--out", required=True, help="Out-of-repo output directory")

    args = ap.parse_args()
    if args.cmd == "search":
        return cmd_search(args)
    if args.cmd == "find-moments":
        return cmd_find_moments(args)
    if args.cmd == "extract":
        return cmd_extract(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
