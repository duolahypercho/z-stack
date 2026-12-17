#!/usr/bin/env python3
"""Open-license & public-domain site data harvester for /z-stack:street-cad.

Fetches strictly non-proprietary, openly licensed / public-domain urban survey data
projected into ONE unified local meter frame (origin + corridor bearing):
  - `naip`:   US Federal Public-Domain USGS NAIP aerial orthophotos (tight + corridor)
  - `osm`:    OpenStreetMap Overpass roads, buildings, crosswalks, signals, bikeways, parks
  - `gis`:    Municipal Socrata/GeoJSON GIS inventories (built-in SF DataSF preset for
              trees, parking meters & cap colors, bike racks, bikeways + custom endpoints)
  - `gbfs`:   Open GBFS bike-share dock rows (Bay Wheels, Citi Bike, Divvy, or custom URL)
  - `photos`: Filtered Wikimedia Commons Geosearch + exterior Search + KartaView CC-BY-SA

STRICT PROVENANCE GUARDRAIL:
  - Refuses Google Maps, Google Earth, and Google Street View URLs.
  - Always save outputs strictly OUTSIDE your git repository (scratch/ or /tmp/).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

UA = "z-stack-street-cad/1.0 (open-data architectural CAD blueprint harvester)"
FORBIDDEN_HOSTS = (
    "maps.google.",
    "earth.google.",
    "streetviewpixels",
    "maps.googleapis.com",
    "google.com/maps",
)

BAD_PHOTO_RE = re.compile(
    r"(live|concert|performing|band|guitar|singer|stage|poster|ticket|logo|map|plan|"
    r"diagram|plaque|coat_of_arms|interior|inside|album|portrait|selfie|headshot|svg)",
    re.I,
)

GBFS_PRESETS = {
    "baywheels": "https://gbfs.lyft.com/gbfs/2.3/bay/en/station_information.json",
    "citibike": "https://gbfs.lyft.com/gbfs/2.3/bkn/en/station_information.json",
    "divvy": "https://gbfs.lyft.com/gbfs/2.3/chi/en/station_information.json",
}


def check_url_safe(url: str) -> None:
    low = url.lower()
    for bad in FORBIDDEN_HOSTS:
        if bad in low:
            raise ValueError(f"Refusing forbidden proprietary host in URL: {url}")


def http_get(url: str, timeout: int = 25) -> bytes:
    check_url_safe(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def http_json(url: str, timeout: int = 25) -> Any:
    return json.loads(http_get(url, timeout=timeout).decode("utf-8", errors="replace"))


def ll_to_3857(lat: float, lon: float) -> Tuple[float, float]:
    x = lon * 20037508.34 / 180.0
    y = math.log(math.tan((90.0 + lat) * math.pi / 360.0)) / (math.pi / 180.0)
    y = y * 20037508.34 / 180.0
    return x, y


def ll_to_local(
    lat: float, lon: float, lat0: float, lon0: float, bearing_deg: float = 0.0
) -> Tuple[float, float]:
    """Project (lat, lon) into local meters: +X = East (rotated by bearing), +Z = South."""
    m_per_lat = 111132.92 - 559.82 * math.cos(2 * math.radians(lat0))
    m_per_lon = 111412.84 * math.cos(math.radians(lat0))
    east = (lon - lon0) * m_per_lon
    south = -(lat - lat0) * m_per_lat
    if abs(bearing_deg) < 1e-6:
        return round(east, 2), round(south, 2)
    rad = math.radians(bearing_deg)
    c, s = math.cos(rad), math.sin(rad)
    lx = east * c + south * s
    lz = -east * s + south * c
    return round(lx, 2), round(lz, 2)


def cmd_naip(args: argparse.Namespace) -> int:
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    base = "https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/exportImage"
    lat0, lon0 = args.lat, args.lon
    m_per_lat = 111132.92
    m_per_lon = 111412.84 * math.cos(math.radians(lat0))

    specs = [
        ("usgs_naip_tight.png", args.tight_m, args.tight_m * 0.72, 2000, 1440),
        ("usgs_naip_corridor.png", args.corridor_m, args.corridor_m * 0.45, 2200, 990),
    ]
    manifest = []
    for fname, wm, hm, px_w, px_h in specs:
        dlat = (hm / 2.0) / m_per_lat
        dlon = (wm / 2.0) / m_per_lon
        x0, y0 = ll_to_3857(lat0 - dlat, lon0 - dlon)
        x1, y1 = ll_to_3857(lat0 + dlat, lon0 + dlon)
        url = base + "?" + urllib.parse.urlencode(
            {
                "bbox": f"{x0},{y0},{x1},{y1}",
                "bboxSR": "3857",
                "imageSR": "3857",
                "size": f"{px_w},{px_h}",
                "format": "png",
                "f": "image",
            }
        )
        data = http_get(url, timeout=30)
        dst = out_dir / fname
        dst.write_bytes(data)
        manifest.append(
            {
                "file": str(dst),
                "width_m": wm,
                "height_m": round(hm, 1),
                "px": [px_w, px_h],
                "license": "Public Domain (US Federal USGS NAIP)",
                "url": url,
            }
        )
        print(f"Saved {dst} ({len(data)} bytes, {wm:.0f}m x {hm:.0f}m)")

    (out_dir / "naip_manifest.json").write_text(json.dumps(manifest, indent=2))
    return 0


def cmd_osm(args: argparse.Namespace) -> int:
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    lat0, lon0 = args.lat, args.lon
    r = args.radius_m
    query = f"""
[out:json][timeout:30];
(
  way["highway"](around:{r},{lat0},{lon0});
  way["building"](around:{r},{lat0},{lon0});
  way["landuse"~"grass|meadow|village_green|recreation_ground"](around:{r},{lat0},{lon0});
  way["leisure"~"park|garden|pitch"](around:{r},{lat0},{lon0});
  node["highway"~"traffic_signals|crossing|bus_stop"](around:{r},{lat0},{lon0});
  node["amenity"~"bicycle_parking|bicycle_rental"](around:{r},{lat0},{lon0});
);
out body;
>;
out skel qt;
"""
    url = "https://overpass-api.de/api/interpreter?data=" + urllib.parse.quote(query.strip())
    data = http_json(url, timeout=40)
    nodes: Dict[int, Tuple[float, float]] = {}
    for el in data.get("elements", []):
        if el.get("type") == "node":
            nodes[el["id"]] = (el["lat"], el["lon"])

    out: Dict[str, Any] = {
        "frame": {"lat0": lat0, "lon0": lon0, "bearing_deg": args.bearing},
        "roads": [],
        "buildings": [],
        "greenery": [],
        "nodes": [],
    }
    for el in data.get("elements", []):
        tags = el.get("tags") or {}
        if el.get("type") == "node" and tags:
            lx, lz = ll_to_local(el["lat"], el["lon"], lat0, lon0, args.bearing)
            out["nodes"].append({"id": el["id"], "lx": lx, "lz": lz, "tags": tags})
        elif el.get("type") == "way" and tags:
            pts = [
                ll_to_local(nodes[nid][0], nodes[nid][1], lat0, lon0, args.bearing)
                for nid in el.get("nodes", [])
                if nid in nodes
            ]
            if not pts:
                continue
            rec = {"id": el["id"], "local_pts": pts, "tags": tags}
            if "building" in tags:
                out["buildings"].append(rec)
            elif "highway" in tags:
                out["roads"].append(rec)
            else:
                out["greenery"].append(rec)

    dst = out_dir / "osm_site_local.json"
    dst.write_text(json.dumps(out, indent=2))
    print(
        f"Saved OSM local geometry -> {dst} "
        f"(roads={len(out['roads'])}, buildings={len(out['buildings'])}, "
        f"greenery={len(out['greenery'])}, nodes={len(out['nodes'])})"
    )
    return 0


def cmd_gis(args: argparse.Namespace) -> int:
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    lat0, lon0 = args.lat, args.lon
    m_per_lat = 111132.92
    m_per_lon = 111412.84 * math.cos(math.radians(lat0))
    dlat = args.radius_m / m_per_lat
    dlon = args.radius_m / m_per_lon

    if args.preset == "datasf":
        # 1. StreetTreeSF (tkzw-k3nq)
        trees_url = "https://data.sfgov.org/resource/tkzw-k3nq.json?" + urllib.parse.urlencode(
            {
                "$where": (
                    f"latitude >= {lat0 - dlat:.6f} AND latitude <= {lat0 + dlat:.6f} "
                    f"AND longitude >= {lon0 - dlon:.6f} AND longitude <= {lon0 + dlon:.6f}"
                ),
                "$limit": "500",
            }
        )
        trees_raw = http_json(trees_url)
        trees = []
        for t in trees_raw:
            try:
                la, lo = float(t["latitude"]), float(t["longitude"])
            except Exception:
                continue
            lx, lz = ll_to_local(la, lo, lat0, lon0, args.bearing)
            trees.append(
                {
                    "lx": lx,
                    "lz": lz,
                    "lat": la,
                    "lon": lo,
                    "species": t.get("qspecies", ""),
                    "address": t.get("qaddress", ""),
                    "site": t.get("qsiteinfo", ""),
                    "plot_size": t.get("plotsize", ""),
                    "dbh": t.get("dbh", ""),
                }
            )
        (out_dir / "gis_trees.json").write_text(json.dumps(trees, indent=2))
        print(f"DataSF trees: {len(trees)} -> {out_dir / 'gis_trees.json'}")

        # 2. SFMTA Parking Meters (8vzz-qzz9)
        meters_url = "https://data.sfgov.org/resource/8vzz-qzz9.json?" + urllib.parse.urlencode(
            {
                "$where": (
                    f"latitude >= {lat0 - dlat:.6f} AND latitude <= {lat0 + dlat:.6f} "
                    f"AND longitude >= {lon0 - dlon:.6f} AND longitude <= {lon0 + dlon:.6f}"
                ),
                "$limit": "500",
            }
        )
        meters_raw = http_json(meters_url)
        meters = []
        for m in meters_raw:
            try:
                la, lo = float(m["latitude"]), float(m["longitude"])
            except Exception:
                continue
            lx, lz = ll_to_local(la, lo, lat0, lon0, args.bearing)
            meters.append(
                {
                    "lx": lx,
                    "lz": lz,
                    "street": m.get("street_name", ""),
                    "num": m.get("street_num", ""),
                    "cap": m.get("cap_color", "Grey"),
                    "post_id": m.get("post_id", ""),
                    "active": m.get("active_meter_flag", ""),
                }
            )
        (out_dir / "gis_meters.json").write_text(json.dumps(meters, indent=2))
        print(f"DataSF meters: {len(meters)} -> {out_dir / 'gis_meters.json'}")

        # 3. Sidewalk Bike Racks (hn4j-6fx5) — uses $q street keywords + local bbox dedup
        street_tokens = [s.strip() for s in args.streets.split(",") if s.strip()]
        if not street_tokens:
            street_tokens = sorted({m["street"].split()[0] for m in meters if m.get("street")})[:6]
        racks_seen = set()
        racks = []
        for qword in street_tokens:
            rurl = "https://data.sfgov.org/resource/hn4j-6fx5.json?" + urllib.parse.urlencode(
                {"$q": qword, "$limit": "300"}
            )
            try:
                rows = http_json(rurl)
            except Exception:
                continue
            for r in rows:
                sh = r.get("shape") or {}
                coords = sh.get("coordinates") if isinstance(sh, dict) else None
                if not coords or len(coords) < 2:
                    continue
                lo, la = float(coords[0]), float(coords[1])
                if not (lat0 - dlat <= la <= lat0 + dlat and lon0 - dlon <= lo <= lon0 + dlon):
                    continue
                lx, lz = ll_to_local(la, lo, lat0, lon0, args.bearing)
                if (lx, lz) in racks_seen:
                    continue
                racks_seen.add((lx, lz))
                racks.append(
                    {
                        "lx": lx,
                        "lz": lz,
                        "racks": r.get("racks", "1"),
                        "spaces": r.get("spaces", "2"),
                        "addr": r.get("address") or r.get("street") or "",
                        "place": r.get("placement", ""),
                    }
                )
        (out_dir / "gis_bike_racks.json").write_text(json.dumps(racks, indent=2))
        print(f"DataSF bike rack clusters: {len(racks)} -> {out_dir / 'gis_bike_racks.json'}")
        return 0

    if args.geojson_url:
        raw = http_json(args.geojson_url)
        dst = out_dir / "gis_custom.json"
        dst.write_text(json.dumps(raw, indent=2))
        print(f"Saved custom GIS JSON -> {dst}")
        return 0

    print("Specify --preset datasf or --geojson-url <url>", file=sys.stderr)
    return 1


def cmd_gbfs(args: argparse.Namespace) -> int:
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    url = args.gbfs_url or GBFS_PRESETS.get(args.preset.lower(), "")
    if not url:
        print(f"Unknown GBFS preset '{args.preset}'. Use one of {list(GBFS_PRESETS)} or --gbfs-url.", file=sys.stderr)
        return 1
    data = http_json(url)
    stations = (data.get("data") or {}).get("stations") or []
    near = []
    for st in stations:
        la, lo = st.get("lat"), st.get("lon")
        if la is None or lo is None:
            continue
        lx, lz = ll_to_local(float(la), float(lo), args.lat, args.lon, args.bearing)
        dist = math.hypot(lx, lz)
        if dist <= args.radius_m:
            near.append(
                {
                    "name": st.get("name", ""),
                    "capacity": st.get("capacity", 0),
                    "lx": lx,
                    "lz": lz,
                    "dist_m": round(dist, 1),
                    "lat": la,
                    "lon": lo,
                }
            )
    near.sort(key=lambda x: x["dist_m"])
    dst = out_dir / "gbfs_bikeshare.json"
    dst.write_text(json.dumps(near, indent=2))
    print(f"Found {len(near)} GBFS bike-share stations within {args.radius_m}m -> {dst}")
    for s in near[:10]:
        print(f"  ({s['lx']:6.1f}, {s['lz']:6.1f}) [{s['dist_m']:5.1f}m] cap={s['capacity']} — {s['name']}")
    return 0


def cmd_photos(args: argparse.Namespace) -> int:
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    titles: List[str] = []
    seen = set()

    # 1. Wikimedia Commons Geosearch
    geo_url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
        {
            "action": "query",
            "list": "geosearch",
            "gscoord": f"{args.lat}|{args.lon}",
            "gsradius": str(min(10000, int(args.radius_m))),
            "gsnamespace": "6",
            "gslimit": "40",
            "format": "json",
        }
    )
    try:
        geo = http_json(geo_url)
        for item in (geo.get("query") or {}).get("geosearch", []):
            t = item["title"]
            if t not in seen and re.search(r"\.(jpe?g|png)$", t, re.I) and not BAD_PHOTO_RE.search(t):
                seen.add(t)
                titles.append(t)
    except Exception as e:
        print(f"[warn] geosearch failed: {e}", file=sys.stderr)

    # 2. Wikimedia Commons keyword searches (storefronts, intersections, landmarks)
    for q in [q.strip() for q in args.queries.split(",") if q.strip()]:
        s_url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
            {
                "action": "query",
                "list": "search",
                "srnamespace": "6",
                "srlimit": "20",
                "srsearch": q,
                "format": "json",
            }
        )
        try:
            res = http_json(s_url)
            for item in (res.get("query") or {}).get("search", []):
                t = item["title"]
                if t not in seen and re.search(r"\.(jpe?g|png)$", t, re.I) and not BAD_PHOTO_RE.search(t):
                    seen.add(t)
                    titles.append(t)
        except Exception as e:
            print(f"[warn] search '{q}' failed: {e}", file=sys.stderr)

    # Fetch imageinfo & filter
    candidates = []
    for i in range(0, len(titles), 25):
        batch = titles[i : i + 25]
        info_url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
            {
                "action": "query",
                "prop": "imageinfo",
                "iiprop": "url|size|extmetadata",
                "iiurlwidth": "1280",
                "format": "json",
                "titles": "|".join(batch),
            }
        )
        try:
            info = http_json(info_url)
        except Exception:
            continue
        for pg in (info.get("query") or {}).get("pages", {}).values():
            t = pg.get("title", "")
            ii = (pg.get("imageinfo") or [None])[0]
            if not ii or ii.get("width", 0) < 640 or ii.get("height", 0) < 420:
                continue
            meta = ii.get("extmetadata") or {}
            desc = re.sub(r"<[^>]+>", " ", (meta.get("ImageDescription") or {}).get("value") or "")[:180].strip()
            if BAD_PHOTO_RE.search(desc):
                continue
            lic = (meta.get("LicenseShortName") or {}).get("value", "")
            slug = re.sub(r"[^A-Za-z0-9._-]+", "_", t.replace("File:", ""))[:72]
            candidates.append(
                {
                    "source": "wikimedia",
                    "title": t,
                    "license": lic,
                    "desc": desc,
                    "url": ii.get("thumburl") or ii.get("url"),
                    "page_url": ii.get("descriptionurl") or ii.get("url"),
                    "slug": slug,
                }
            )

    candidates = candidates[: args.limit]

    def download_one(idx_rec: Tuple[int, Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        idx, rec = idx_rec
        dst = out_dir / f"wm_{idx:02d}_{rec['slug']}.jpg"
        try:
            dst.write_bytes(http_get(rec["url"], timeout=20))
            rec["file"] = str(dst)
            return rec
        except Exception:
            return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        saved = [r for r in ex.map(download_one, enumerate(candidates, 1)) if r]

    # 3. Optional KartaView CC-BY-SA street-level imagery
    if args.kartaview:
        kv_url = "https://api.kartaview.org/2.0/photo/?" + urllib.parse.urlencode(
            {"lat": str(args.lat), "lng": str(args.lon), "radius": str(int(args.radius_m)), "ipp": "12"}
        )
        try:
            kv = http_json(kv_url, timeout=20)
            items = ((kv.get("result") or {}).get("data")) or []
            for kidx, it in enumerate(items[:8], 1):
                purl = it.get("fileurlLTh") or it.get("fileurlProc") or it.get("fileurl")
                if not purl:
                    continue
                if purl.startswith("//"):
                    purl = "https:" + purl
                elif not purl.startswith("http"):
                    purl = "https://storage13.openstreetcam.org/" + purl.lstrip("/")
                dst = out_dir / f"kv_{kidx:02d}_{it.get('id', kidx)}.jpg"
                try:
                    dst.write_bytes(http_get(purl, timeout=20))
                    saved.append(
                        {
                            "source": "kartaview",
                            "license": "CC-BY-SA-4.0",
                            "lat": it.get("lat"),
                            "lon": it.get("lng"),
                            "heading": it.get("heading"),
                            "url": purl,
                            "file": str(dst),
                        }
                    )
                except Exception:
                    pass
        except Exception as e:
            print(f"[warn] KartaView query failed: {e}", file=sys.stderr)

    (out_dir / "photos_manifest.json").write_text(json.dumps(saved, indent=2))
    print(f"Downloaded {len(saved)} openly licensed exterior photos -> {out_dir}")
    for r in saved:
        print(f"  {Path(r['file']).name} ({r.get('license', '?')}) | {r.get('desc', r.get('heading', ''))[:70]}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Open-license & public-domain CAD data fetcher for /z-stack:street-cad")
    sub = ap.add_subparsers(dest="cmd", required=True)

    for name, fn in [("naip", cmd_naip), ("osm", cmd_osm), ("gis", cmd_gis), ("gbfs", cmd_gbfs), ("photos", cmd_photos)]:
        p = sub.add_parser(name)
        p.add_argument("--lat", type=float, required=True)
        p.add_argument("--lon", type=float, required=True)
        p.add_argument("--bearing", type=float, default=0.0, help="Corridor rotation bearing degrees (default 0 = East-West)")
        p.add_argument("--out", required=True, help="Out-of-repo scratch directory")
        if name == "naip":
            p.add_argument("--tight-m", type=float, default=120.0)
            p.add_argument("--corridor-m", type=float, default=340.0)
        elif name in ("osm", "gis", "gbfs", "photos"):
            p.add_argument("--radius-m", type=float, default=220.0)
        if name == "gis":
            p.add_argument("--preset", default="datasf", help="Municipal GIS preset (datasf) or empty with --geojson-url")
            p.add_argument("--streets", default="", help="Comma-separated street keywords for bike-rack $q search")
            p.add_argument("--geojson-url", default="", help="Custom open GeoJSON/Socrata URL")
        if name == "gbfs":
            p.add_argument("--preset", default="baywheels", help="baywheels|citibike|divvy")
            p.add_argument("--gbfs-url", default="", help="Custom GBFS station_information.json URL")
        if name == "photos":
            p.add_argument("--queries", default="", help="Comma-separated Wikimedia Commons exterior search queries")
            p.add_argument("--limit", type=int, default=18)
            p.add_argument("--kartaview", action="store_true")
        p.set_defaults(func=fn)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
