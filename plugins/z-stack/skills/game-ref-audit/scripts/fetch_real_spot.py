#!/usr/bin/env python3
"""Open-license real-world street-level & location photo fetcher for /z-stack:game-ref-audit.

Queries openly licensed photographic sources ONLY:
  - Wikimedia Commons Geosearch API (by exact GPS lat/lon + radius)
  - Wikimedia Commons File Search API (by street / landmark / biome query)
  - KartaView / OpenStreetCam v2 API (optional CC-BY-SA street-level imagery)

Never queries Google Maps, Google Earth, or Google Street View.
Always save downloaded calibration photos strictly OUTSIDE your git repository.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

USER_AGENT = "z-stack-game-ref-audit/1.0 (https://github.com/duolahypercho/z-stack; open-license visual lookdev calibration)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
KARTAVIEW_API = "https://api.openstreetcam.org/2.0/photo/"

FORBIDDEN_HOSTS = (
    "maps.google.",
    "earth.google.",
    "streetviewpixels",
    "maps.googleapis.com",
    "google.com/maps",
)

BAD_TITLE_TOKENS = (
    "map",
    "plan",
    "diagram",
    "plaque",
    "logo",
    "coat of arms",
    "flag of",
    "aerial",
    "satellite",
    "icon",
    "svg",
    "pdf",
    "djvu",
    "blueprint",
    "seal of",
)


def _strip_html(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _check_url_allowed(url: str) -> None:
    low = url.lower()
    for bad in FORBIDDEN_HOSTS:
        if bad in low:
            raise ValueError(f"Refused forbidden imagery host ({bad}) in URL: {url}")


def _http_json(url: str, timeout: int = 20) -> Dict[str, Any]:
    _check_url_allowed(url)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download_file(url: str, dest: Path, timeout: int = 30) -> int:
    _check_url_allowed(url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    dest.write_bytes(data)
    return len(data)


def _is_candidate_photo_title(title: str) -> bool:
    low = title.lower()
    if not any(low.endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp")):
        return False
    return not any(tok in low for tok in BAD_TITLE_TOKENS)


def _commons_fetch_details(
    titles: List[str],
    min_width: int,
    max_download_width: int,
    dist_by_title: Optional[Dict[str, float]] = None,
) -> List[Dict[str, Any]]:
    if not titles:
        return []
    out: List[Dict[str, Any]] = []
    # MediaWiki allows up to 50 titles per query.
    for i in range(0, len(titles), 25):
        batch = titles[i : i + 25]
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "format": "json",
                "titles": "|".join(batch),
                "prop": "imageinfo|coordinates",
                "iiprop": "url|size|mime|extmetadata",
                "iiurlwidth": str(max_download_width),
            }
        )
        data = _http_json(f"{COMMONS_API}?{params}")
        pages = data.get("query", {}).get("pages", {})
        for page in pages.values():
            title = page.get("title", "")
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            info = infos[0]
            mime = (info.get("mime") or "").lower()
            if mime not in ("image/jpeg", "image/png", "image/webp"):
                continue
            width = int(info.get("width") or 0)
            height = int(info.get("height") or 0)
            if width < min_width or height < int(min_width * 0.45):
                continue
            aspect = width / max(height, 1)
            if aspect < 0.75 or aspect > 2.6:
                continue
            meta = info.get("extmetadata") or {}
            license_name = _strip_html((meta.get("LicenseShortName") or {}).get("value", "Unknown"))
            artist = _strip_html((meta.get("Artist") or {}).get("value", "Unknown"))
            desc = _strip_html((meta.get("ImageDescription") or {}).get("value", ""))[:220]
            coords = (page.get("coordinates") or [{}])[0]
            thumb_url = info.get("thumburl") or info.get("url")
            out.append(
                {
                    "source": "wikimedia-commons",
                    "title": title,
                    "page_url": info.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
                    "download_url": thumb_url,
                    "original_url": info.get("url"),
                    "width": width,
                    "height": height,
                    "thumb_width": int(info.get("thumbwidth") or width),
                    "thumb_height": int(info.get("thumbheight") or height),
                    "license": license_name,
                    "author": artist,
                    "description": desc,
                    "lat": coords.get("lat"),
                    "lon": coords.get("lon"),
                    "distance_m": (dist_by_title or {}).get(title),
                }
            )
    return out


def search_commons_geo(lat: float, lon: float, radius: int, limit: int, min_width: int, max_width: int) -> List[Dict[str, Any]]:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "format": "json",
            "list": "geosearch",
            "gscoord": f"{lat:.6f}|{lon:.6f}",
            "gsradius": str(min(max(radius, 10), 10000)),
            "gsnamespace": "6",
            "gslimit": str(min(max(limit * 3, 20), 50)),
        }
    )
    data = _http_json(f"{COMMONS_API}?{params}")
    hits = data.get("query", {}).get("geosearch", [])
    dist_map: Dict[str, float] = {}
    titles: List[str] = []
    for h in hits:
        t = h.get("title", "")
        if _is_candidate_photo_title(t):
            titles.append(t)
            if "dist" in h:
                dist_map[t] = float(h["dist"])
    details = _commons_fetch_details(titles, min_width=min_width, max_download_width=max_width, dist_by_title=dist_map)
    details.sort(key=lambda x: (x.get("distance_m") if x.get("distance_m") is not None else 1e9, -x["width"]))
    return details[:limit]


def search_commons_text(query: str, limit: int, min_width: int, max_width: int) -> List[Dict[str, Any]]:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "format": "json",
            "list": "search",
            "srnamespace": "6",
            "srsearch": query,
            "srlimit": str(min(max(limit * 3, 20), 50)),
        }
    )
    data = _http_json(f"{COMMONS_API}?{params}")
    hits = data.get("query", {}).get("search", [])
    titles = [h.get("title", "") for h in hits if _is_candidate_photo_title(h.get("title", ""))]
    details = _commons_fetch_details(titles, min_width=min_width, max_download_width=max_width)
    return details[:limit]


def search_kartaview(lat: float, lon: float, radius: int, limit: int) -> List[Dict[str, Any]]:
    params = urllib.parse.urlencode(
        {
            "lat": f"{lat:.6f}",
            "lng": f"{lon:.6f}",
            "radius": str(min(max(radius, 25), 1000)),
            "ipp": str(min(max(limit, 5), 30)),
            "page": "1",
        }
    )
    try:
        data = _http_json(f"{KARTAVIEW_API}?{params}", timeout=15)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"note: KartaView query skipped ({exc})", file=sys.stderr)
        return []
    items = (data.get("result") or {}).get("data") or []
    out: List[Dict[str, Any]] = []
    for item in items:
        url = item.get("fileurlLTh") or item.get("fileurlProc") or item.get("fileurl")
        if not url:
            continue
        if not url.startswith("http"):
            url = f"https://kartaview.org/{url.lstrip('/')}"
        out.append(
            {
                "source": "kartaview-cc-by-sa",
                "title": f"KartaView #{item.get('id', 'photo')}",
                "page_url": f"https://kartaview.org/details/{item.get('sequence_id', '')}/{item.get('sequence_index', '')}",
                "download_url": url,
                "original_url": url,
                "width": int(item.get("width") or 0),
                "height": int(item.get("height") or 0),
                "license": "CC-BY-SA 4.0",
                "author": str(item.get("username") or "KartaView contributor"),
                "description": f"Street-level capture heading {item.get('heading', '?')} deg",
                "lat": float(item["lat"]) if item.get("lat") is not None else None,
                "lon": float(item["lng"]) if item.get("lng") is not None else None,
                "heading": float(item["heading"]) if item.get("heading") is not None else None,
                "distance_m": float(item["distance"]) if item.get("distance") is not None else None,
            }
        )
        if len(out) >= limit:
            break
    return out


def _safe_slug(name: str, idx: int) -> str:
    stem = re.sub(r"^File:", "", name)
    stem = re.sub(r"\.[^.]+$", "", stem)
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_")[:48]
    return f"{idx:02d}_{stem or 'photo'}.jpg"


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Fetch openly licensed eye-level real-world reference photos (Wikimedia Commons & KartaView)."
    )
    ap.add_argument("--lat", type=float, help="Target latitude (decimal degrees)")
    ap.add_argument("--lon", type=float, help="Target longitude (decimal degrees)")
    ap.add_argument("--radius", type=int, default=250, help="Geosearch radius in meters (default: 250)")
    ap.add_argument("--query", type=str, help="Wikimedia Commons text search query (street, landmark, or biome)")
    ap.add_argument("--kartaview", action="store_true", help="Also query KartaView CC-BY-SA street-level imagery when --lat/--lon are given")
    ap.add_argument("--out", type=Path, required=True, help="Out-of-repo output directory for candidates + manifest.json")
    ap.add_argument("--limit", type=int, default=8, help="Max candidates to keep (default: 8)")
    ap.add_argument("--min-width", type=int, default=1000, help="Minimum original photo width in px (default: 1000)")
    ap.add_argument("--max-width", type=int, default=1920, help="Download thumbnail max width in px (default: 1920)")
    ap.add_argument("--dry-run", action="store_true", help="Query metadata only without downloading image bytes")
    args = ap.parse_args()

    if args.lat is None and not args.query:
        ap.error("Provide --lat/--lon, --query, or both.")
    if (args.lat is None) != (args.lon is None):
        ap.error("--lat and --lon must be passed together.")

    candidates: List[Dict[str, Any]] = []
    seen_urls: set[str] = set()

    def _extend(rows: List[Dict[str, Any]]) -> None:
        for r in rows:
            key = r.get("original_url") or r.get("download_url") or r.get("title")
            if key and key not in seen_urls:
                seen_urls.add(key)
                candidates.append(r)

    if args.lat is not None and args.lon is not None:
        _extend(search_commons_geo(args.lat, args.lon, args.radius, args.limit, args.min_width, args.max_width))
        if args.kartaview:
            _extend(search_kartaview(args.lat, args.lon, args.radius, max(3, args.limit // 2)))

    if args.query:
        _extend(search_commons_text(args.query, args.limit, args.min_width, args.max_width))

    candidates = candidates[: args.limit]
    args.out.mkdir(parents=True, exist_ok=True)

    for idx, item in enumerate(candidates, start=1):
        if args.dry_run:
            item["local_path"] = None
            continue
        dest = args.out / _safe_slug(item["title"], idx)
        try:
            nbytes = _download_file(item["download_url"], dest)
            item["local_path"] = str(dest.resolve())
            item["bytes"] = nbytes
        except Exception as exc:
            item["local_path"] = None
            item["download_error"] = str(exc)

    manifest = {
        "query": {
            "lat": args.lat,
            "lon": args.lon,
            "radius_m": args.radius,
            "text": args.query,
            "kartaview": args.kartaview,
        },
        "compliance": "Open-license photography only (Wikimedia Commons / KartaView CC-BY-SA). Keep strictly out-of-repo.",
        "count": len(candidates),
        "candidates": candidates,
    }
    manifest_path = args.out / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"Found {len(candidates)} open-license candidate photo(s); manifest: {manifest_path}")
    for idx, item in enumerate(candidates, start=1):
        dist = f"{item['distance_m']:.0f}m" if item.get("distance_m") is not None else "-"
        print(
            f"  [{idx:02d}] {item['source']} | {item['width']}x{item['height']} | dist={dist} | "
            f"{item['license']} | {item['title']} -> {item.get('local_path') or '(not downloaded)'}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
