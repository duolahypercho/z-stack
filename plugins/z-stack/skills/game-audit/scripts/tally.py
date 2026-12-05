#!/usr/bin/env python3
"""Count audit statuses in a GAME-AUDIT.md and optionally write the totals table.

Reads every markdown table row of the form `| term | status | evidence | opportunity |`
and counts the status column. With --write, replaces (or appends) the `## Totals`
section at the end of the file.

Usage: python3 tally.py GAME-AUDIT.md [--write] [--json]
"""
import json
import re
import sys

BUCKETS = ["HAVE", "PARTIAL", "MISSING", "N/A"]


def classify(status: str):
    s = status.strip().strip("*").upper()
    for b in BUCKETS:
        if s.startswith(b):
            return b
    return None


def tally(text: str):
    counts = {b: 0 for b in BUCKETS}
    bugs = 0
    off = 0
    sections = {}
    section = None
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
            if section.lower() == "totals":
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) < 4 or set(cells[0]) <= set("-: "):
            continue
        if cells[0].lower() == "term":
            continue
        b = classify(cells[1])
        if b is None:
            continue
        counts[b] += 1
        sections.setdefault(section or "(none)", {k: 0 for k in BUCKETS})[b] += 1
        if "BUG" in cells[1].upper():
            bugs += 1
        if b == "HAVE" and re.search(r"\((OFF|FLAGGED)\)", cells[1].upper()):
            off += 1
    return counts, bugs, off, sections


def totals_md(counts, bugs, off, sections):
    total = sum(counts.values())
    out = ["## Totals", "", "| status | terms |", "|---|---|"]
    out.append(f"| HAVE (of which {off} behind a switch that is off) | {counts['HAVE']} |")
    out.append(f"| PARTIAL | {counts['PARTIAL']} |")
    out.append(f"| MISSING | {counts['MISSING']} |")
    out.append(f"| N/A for this game | {counts['N/A']} |")
    out.append(f"| **total** | **{total}** |")
    out += ["", f"Bugs found while auditing: {bugs}.", "", "| section | HAVE | PARTIAL | MISSING | N/A |", "|---|---|---|---|---|"]
    for name, c in sections.items():
        out.append(f"| {name} | {c['HAVE']} | {c['PARTIAL']} | {c['MISSING']} | {c['N/A']} |")
    return "\n".join(out) + "\n"


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = argv[1]
    text = open(path, encoding="utf-8").read()
    counts, bugs, off, sections = tally(text)
    if "--json" in argv:
        print(json.dumps({"counts": counts, "bugs": bugs, "have_off": off, "sections": sections}, indent=2))
    else:
        print(totals_md(counts, bugs, off, sections))
    if "--write" in argv:
        i = text.find("\n## Totals")
        body = text if i < 0 else text[: i + 1]
        open(path, "w", encoding="utf-8").write(body.rstrip("\n") + "\n\n" + totals_md(counts, bugs, off, sections))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
