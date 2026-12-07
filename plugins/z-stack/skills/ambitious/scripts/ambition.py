#!/usr/bin/env python3
"""Deterministic helper for /z-stack:ambitious: compress targets, track IMPOSSIBLE.md & EXPERIMENTS.md, and compute the anti-slop scorecard. No external dependencies."""
import argparse
import json
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

UNIT_SECONDS = {
    "ms": 0.001,
    "s": 1.0, "sec": 1.0, "secs": 1.0, "second": 1.0, "seconds": 1.0,
    "m": 60.0, "min": 60.0, "mins": 60.0, "minute": 60.0, "minutes": 60.0,
    "h": 3600.0, "hr": 3600.0, "hrs": 3600.0, "hour": 3600.0, "hours": 3600.0,
    "d": 86400.0, "day": 86400.0, "days": 86400.0,
    "w": 7 * 86400.0, "wk": 7 * 86400.0, "wks": 7 * 86400.0, "week": 7 * 86400.0, "weeks": 7 * 86400.0,
    "mo": 30 * 86400.0, "month": 30 * 86400.0, "months": 30 * 86400.0,
    "q": 90 * 86400.0, "quarter": 90 * 86400.0, "quarters": 90 * 86400.0,
    "y": 365 * 86400.0, "yr": 365 * 86400.0, "yrs": 365 * 86400.0, "year": 365 * 86400.0, "years": 365 * 86400.0,
}

IMPOSSIBLE_HEADER = """# IMPOSSIBLE.md

Tasks this agent attempted with an explicit verification check and could not clear yet.
Models and checks improve every few months: re-run open entries with `/z-stack:ambitious --impossible rerun` and mark solved entries `conquered`.
"""

EXPERIMENTS_HEADER = """# EXPERIMENTS.md

Build-for-learning bets tracked with upfront success metrics, blast-radius caps, and default kill dates.
Code is cheap; promises aren't. Any active experiment past its kill date gets killed by default unless it cleared its metric.
"""


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "goal"


def parse_duration(raw):
    m = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z]+)\s*", raw)
    if not m:
        raise ValueError(f"Invalid duration {raw!r}. Examples: 90d, 3w, 6mo, 10s, 400ms")
    amount = float(m.group(1))
    unit = m.group(2).lower()
    if unit not in UNIT_SECONDS:
        raise ValueError(f"Unknown duration unit {unit!r} in {raw!r}")
    if amount <= 0:
        raise ValueError(f"Duration must be > 0, got {raw!r}")
    return amount * UNIT_SECONDS[unit]


def fmt_duration(seconds):
    if seconds < 1.0:
        return f"{seconds * 1000:.1f} ms"
    if seconds < 60.0:
        return f"{seconds:.2f} s" if seconds < 10 else f"{seconds:.1f} s"
    if seconds < 3600.0:
        return f"{seconds / 60:.1f} min"
    if seconds < 86400.0:
        hrs = seconds / 3600.0
        note = " (tomorrow)" if 8.0 <= hrs <= 24.0 else ""
        return f"{hrs:.1f} hours{note}"
    days = seconds / 86400.0
    if days < 14.0:
        return f"{days:.1f} days"
    if days < 60.0:
        return f"{days / 7:.1f} weeks"
    return f"{days / 30:.1f} months"


def parse_iso_date(raw):
    try:
        return date.fromisoformat(raw.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid ISO date {raw!r}; expected YYYY-MM-DD") from exc


def parse_entries(path, prefix):
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(rf"^## ({re.escape(prefix)}-\d+):\s*(.+?)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(text))
    entries = []
    for idx, match in enumerate(matches):
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[start:end]
        fields = {}
        for line in body.splitlines():
            fm = re.match(r"^- \*\*([^:*]+):\*\*\s*(.*)$", line.strip())
            if fm:
                key = fm.group(1).strip().lower().replace(" ", "_")
                fields[key] = fm.group(2).strip()
        entries.append({
            "id": match.group(1),
            "title": match.group(2).strip(),
            "fields": fields,
            "span": (match.start(), end),
            "raw": text[match.start():end],
        })
    return entries


def next_id(entries, prefix):
    nums = []
    for e in entries:
        m = re.search(r"(\d+)$", e["id"])
        if m:
            nums.append(int(m.group(1)))
    return f"{prefix}-{(max(nums) + 1) if nums else 1:03d}"


def cmd_compress(args):
    if args.delivery_divisor <= 0 or args.speed_divisor <= 0:
        raise ValueError("Divisors must be > 0")
    today = date.today().isoformat()
    est_sec = parse_duration(args.estimate) if args.estimate else None
    spd_sec = parse_duration(args.target_time) if args.target_time else None

    compressed_est = est_sec / args.delivery_divisor if est_sec else None
    compressed_spd = spd_sec / args.speed_divisor if spd_sec else None

    lines = [
        f"# Ambition Brief: {args.goal}",
        "",
        f"- **Date:** {today}",
        f"- **Original ask:** {args.goal}",
    ]
    if est_sec:
        lines.append(
            f"- **Timeline compression (÷{args.delivery_divisor:g}):** "
            f"`{args.estimate}` ({fmt_duration(est_sec)}) → **`{fmt_duration(compressed_est)}`**"
        )
    if spd_sec:
        lines.append(
            f"- **Speed / latency compression (÷{args.speed_divisor:g}):** "
            f"`{args.target_time}` ({fmt_duration(spd_sec)}) → **`{fmt_duration(compressed_spd)}`**"
        )

    lines.extend([
        "",
        "## Multiplier Ladder",
        "",
        "| Rung | What changes | Automated verification | New bottleneck |",
        "|---|---|---|---|",
        "| **2x** (trap) | _fill in: same plan, faster_ | _existing tests_ | Typing speed |",
        "| **5x** | _fill in: clear the whole class of tasks_ | _fill in_ | Spec clarity & review |",
        "| **10x** | _fill in: redesigned system / 10 live variants / 10x speed_ | _fill in_ | Automated verification |",
        "| **100x** (delusional) | _fill in: different question / rival product_ | _fill in_ | Judgment, deciding, killing |",
        "",
        "## Constraint Buckets (What Blocks the Compressed Target?)",
        "",
        "1. **Real constraints** *(start today or design around)*:",
        "   - _fill in_",
        "2. **Assumed constraints** *(legacy ceremony from slow building — delete)*:",
        "   - _fill in_",
        "3. **Missing verification** *(build BEFORE writing product code)*:",
        "   - _fill in_",
        "",
        "## Verification Contract & Kill Criteria",
        "",
        "- **Chosen rung:** _fill in_",
        "- **Definition of done:** _fill in_",
        "- **Check command:** `_fill in_`",
        "- **Upfront metric (if build-for-learning):** _fill in_",
        "- **Default kill date (if build-for-learning):** _YYYY-MM-DD_",
        "",
    ])
    doc = "\n".join(lines)

    if args.out:
        out = Path(args.out)
        if out.exists() and not args.force:
            sys.exit(f"Refusing to overwrite existing file {out}. Pass --force or use a new filename.")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(doc, encoding="utf-8")
        print(f"Wrote {out}")
    print(doc)


def cmd_impossible_add(args):
    path = Path(args.file)
    entries = parse_entries(path, "IMP")
    eid = next_id(entries, "IMP")
    today = date.today().isoformat()

    block = [
        "",
        f"## {eid}: {args.title}",
        "",
        f"- **Status:** open",
        f"- **Date:** {today}",
        f"- **Failure class:** `{args.failure_class}`",
        f"- **Model:** {args.model}",
        f"- **Original ask:** {args.ask}",
        f"- **Ambitious target:** {args.target}",
        f"- **Check command:** `{args.check}`",
        f"- **Observed:** {args.observed}",
    ]
    if args.context:
        block.append(f"- **Context:** {args.context}")
    if args.prompt:
        block.append(f"- **Prompt:** {args.prompt}")
    block.append("")

    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(IMPOSSIBLE_HEADER + "\n".join(block), encoding="utf-8")
    else:
        existing = path.read_text(encoding="utf-8").rstrip() + "\n"
        path.write_text(existing + "\n".join(block), encoding="utf-8")

    print(f"Logged {eid} ({args.failure_class}) to {path}")


def cmd_impossible_list(args):
    path = Path(args.file)
    entries = parse_entries(path, "IMP")
    today = date.today()
    rows = []
    for e in entries:
        f = e["fields"]
        status = f.get("status", "open").lower()
        if args.status != "all" and status != args.status:
            continue
        logged = f.get("date", "")
        age_days = None
        if logged:
            try:
                age_days = (today - parse_iso_date(logged)).days
            except ValueError:
                pass
        rows.append({
            "id": e["id"],
            "title": e["title"],
            "status": status,
            "date": logged,
            "age_days": age_days,
            "stale": bool(status == "open" and age_days is not None and age_days >= args.stale_days),
            "failure_class": f.get("failure_class", "").strip("`"),
            "model": f.get("model", ""),
            "target": f.get("ambitious_target", ""),
            "check": f.get("check_command", "").strip("`"),
        })

    if args.json:
        print(json.dumps(rows, indent=2))
        return
    if not rows:
        print(f"No matching entries in {path}.")
        return

    print("| ID | Status | Age | Class | Title | Target | Check |")
    print("|---|---|---:|---|---|---|---|")
    for r in rows:
        age = f"{r['age_days']}d{' (re-test)' if r['stale'] else ''}" if r["age_days"] is not None else "n/a"
        print(f"| {r['id']} | {r['status']} | {age} | `{r['failure_class']}` | {r['title']} | {r['target']} | `{r['check']}` |")


def cmd_impossible_conquer(args):
    path = Path(args.file)
    if not path.is_file():
        sys.exit(f"{path} does not exist")
    text = path.read_text(encoding="utf-8")
    entries = parse_entries(path, "IMP")
    target = next((e for e in entries if e["id"].upper() == args.id.upper()), None)
    if not target:
        sys.exit(f"Entry {args.id} not found in {path}")

    start, end = target["span"]
    section = target["raw"]
    today = date.today().isoformat()
    if re.search(r"^- \*\*Status:\*\*.*$", section, re.MULTILINE):
        section = re.sub(r"^- \*\*Status:\*\*.*$", "- **Status:** conquered", section, count=1, flags=re.MULTILINE)
    else:
        section = section.rstrip() + "\n- **Status:** conquered\n"

    additions = [
        f"- **Conquered on:** {today}",
        f"- **Conquered by:** {args.model}",
        f"- **Proof:** {args.proof}",
    ]
    if args.note:
        additions.append(f"- **Note:** {args.note}")
    section = section.rstrip() + "\n" + "\n".join(additions) + "\n\n"

    updated = text[:start] + section + text[end:]
    path.write_text(updated, encoding="utf-8")
    print(f"Marked {target['id']} conquered in {path}")


def cmd_impossible_rerun(args):
    path = Path(args.file)
    entries = [e for e in parse_entries(path, "IMP") if e["fields"].get("status", "open").lower() == "open"]
    if args.id:
        entries = [e for e in entries if e["id"].upper() == args.id.upper()]
    if not entries:
        print(f"No open entries to re-run in {path}.")
        return

    for e in entries:
        f = e["fields"]
        check = f.get("check_command", "").strip("`")
        print(f"==> {e['id']}: {e['title']} ({f.get('failure_class', '').strip('`')})")
        print(f"    Target: {f.get('ambitious_target', '')}")
        print(f"    Check:  {check}")
        if not args.exec:
            continue
        if not check:
            print("    Result: SKIPPED (no check command recorded)")
            continue
        proc = subprocess.run(check, shell=True, capture_output=True, text=True)
        verdict = "PASS (ready to conquer!)" if proc.returncode == 0 else f"FAIL (exit {proc.returncode})"
        print(f"    Result: {verdict}")
        snippet = (proc.stdout + "\n" + proc.stderr).strip().splitlines()[:3]
        for s in snippet:
            print(f"      {s}")


def cmd_experiment_add(args):
    path = Path(args.file)
    kill_dt = parse_iso_date(args.kill_date)
    entries = parse_entries(path, "EXP")
    eid = next_id(entries, "EXP")
    today = date.today().isoformat()

    block = [
        "",
        f"## {eid}: {args.name}",
        "",
        f"- **Status:** active",
        f"- **Launched:** {today}",
        f"- **Kill date:** {kill_dt.isoformat()}",
        f"- **Success metric:** {args.metric}",
        f"- **Blast radius:** {args.cohort}",
    ]
    if args.owner:
        block.append(f"- **Owner:** {args.owner}")
    if args.goal:
        block.append(f"- **Hypothesis:** {args.goal}")
    block.append("")

    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(EXPERIMENTS_HEADER + "\n".join(block), encoding="utf-8")
    else:
        existing = path.read_text(encoding="utf-8").rstrip() + "\n"
        path.write_text(existing + "\n".join(block), encoding="utf-8")

    print(f"Registered {eid} (default kill on {kill_dt.isoformat()}) in {path}")


def cmd_experiment_list(args):
    path = Path(args.file)
    entries = parse_entries(path, "EXP")
    today = date.today()
    rows = []
    for e in entries:
        f = e["fields"]
        status = f.get("status", "active").lower()
        kill_str = f.get("kill_date", "")
        overdue = False
        days_left = None
        if kill_str:
            try:
                kd = parse_iso_date(kill_str)
                days_left = (kd - today).days
                overdue = status == "active" and kd <= today
            except ValueError:
                pass
        if args.status == "overdue" and not overdue:
            continue
        elif args.status not in ("all", "overdue") and status != args.status:
            continue
        rows.append({
            "id": e["id"],
            "name": e["title"],
            "status": "OVERDUE-KILL" if overdue else status,
            "kill_date": kill_str,
            "days_left": days_left,
            "metric": f.get("success_metric", ""),
            "cohort": f.get("blast_radius", ""),
        })

    if args.json:
        print(json.dumps(rows, indent=2))
        return
    if not rows:
        print(f"No matching experiments in {path}.")
        return

    print("| ID | Status | Kill date | Days left | Name | Upfront metric | Blast radius |")
    print("|---|---|---|---:|---|---|---|")
    for r in rows:
        dl = str(r["days_left"]) if r["days_left"] is not None else "n/a"
        print(f"| {r['id']} | {r['status']} | {r['kill_date']} | {dl} | {r['name']} | {r['metric']} | {r['cohort']} |")


def _update_experiment(path, eid, new_status, extra_lines):
    if not path.is_file():
        sys.exit(f"{path} does not exist")
    text = path.read_text(encoding="utf-8")
    entries = parse_entries(path, "EXP")
    target = next((e for e in entries if e["id"].upper() == eid.upper()), None)
    if not target:
        sys.exit(f"Experiment {eid} not found in {path}")
    start, end = target["span"]
    section = re.sub(r"^- \*\*Status:\*\*.*$", f"- **Status:** {new_status}", target["raw"], count=1, flags=re.MULTILINE)
    section = section.rstrip() + "\n" + "\n".join(extra_lines) + "\n\n"
    path.write_text(text[:start] + section + text[end:], encoding="utf-8")
    return target


def cmd_experiment_kill(args):
    path = Path(args.file)
    entries = parse_entries(path, "EXP")
    target = next((e for e in entries if e["id"].upper() == args.id.upper()), None)
    if not target:
        sys.exit(f"Experiment {args.id} not found in {path}")
    killed_dt = parse_iso_date(args.date) if args.date else date.today()
    on_time = "unknown"
    kd_str = target["fields"].get("kill_date", "")
    if kd_str:
        try:
            on_time = "yes" if killed_dt <= parse_iso_date(kd_str) else "no"
        except ValueError:
            pass
    _update_experiment(path, args.id, "killed", [
        f"- **Killed on:** {killed_dt.isoformat()}",
        f"- **Killed on time:** {on_time}",
        f"- **Kill reason:** {args.reason}",
    ])
    print(f"Killed {target['id']} (on time: {on_time}) in {path}")


def cmd_experiment_keep(args):
    path = Path(args.file)
    kept_dt = parse_iso_date(args.date) if args.date else date.today()
    target = _update_experiment(path, args.id, "kept", [
        f"- **Kept on:** {kept_dt.isoformat()}",
        f"- **Observed metric:** {args.result}",
    ])
    print(f"Marked {target['id']} kept in {path}")


def _git_lines(repo, *git_args):
    proc = subprocess.run(["git", "-C", str(repo), *git_args], capture_output=True, text=True)
    if proc.returncode != 0:
        return None
    return [line for line in proc.stdout.splitlines() if line.strip()]


def _revert_stats(repo, since_days, until_days=None):
    cmd = ["log", f"--since={since_days}.days.ago", "--pretty=format:%s"]
    if until_days is not None:
        cmd.insert(2, f"--until={until_days}.days.ago")
    subjects = _git_lines(repo, *cmd)
    if subjects is None:
        return None
    total = len(subjects)
    reverts = sum(1 for s in subjects if re.match(r"^revert\b", s.strip(), re.IGNORECASE))
    rate = round(100.0 * reverts / total, 1) if total else 0.0
    return {"commits": total, "reverts": reverts, "rate_percent": rate}


def cmd_scorecard(args):
    repo = Path(args.repo).resolve()
    today = date.today()

    # 1. Verification: revert rate (slop meter)
    cur = _revert_stats(repo, args.days)
    prev = _revert_stats(repo, args.days * 2, args.days) if cur is not None else None
    if cur is None:
        slop_verdict = "n/a (not a git repo)"
    elif cur["commits"] == 0:
        slop_verdict = "no commits in window"
    elif cur["rate_percent"] >= 10.0 or (prev and prev["commits"] >= 5 and cur["rate_percent"] > prev["rate_percent"] + 3.0):
        slop_verdict = "RED — revert rate climbing; harden checks before adding a zero"
    elif cur["rate_percent"] >= 5.0:
        slop_verdict = "WATCH — tighten automated checks"
    else:
        slop_verdict = "HEALTHY — checks are holding"

    # 2. Deciding: local inventory (unmerged branches + stale briefs)
    unmerged = _git_lines(repo, "branch", "--no-merged", "HEAD")
    unmerged_branches = [b.lstrip("* ").strip() for b in (unmerged or [])]
    briefs_dir = repo / ".ambitious"
    stale_briefs = []
    if briefs_dir.is_dir():
        cutoff = datetime.now() - timedelta(days=3)
        for p in sorted(briefs_dir.glob("*.md")):
            if datetime.fromtimestamp(p.stat().st_mtime) < cutoff:
                stale_briefs.append(p.name)

    # 3. Killing: experiment kill discipline
    exp_path = repo / args.experiments_file if not Path(args.experiments_file).is_absolute() else Path(args.experiments_file)
    exps = parse_entries(exp_path, "EXP")
    active, overdue, killed, killed_on_time, kept = 0, 0, 0, 0, 0
    for e in exps:
        f = e["fields"]
        st = f.get("status", "active").lower()
        if st == "active":
            active += 1
            kd = f.get("kill_date", "")
            if kd:
                try:
                    if parse_iso_date(kd) <= today:
                        overdue += 1
                except ValueError:
                    pass
        elif st == "killed":
            killed += 1
            if f.get("killed_on_time", "").lower() == "yes":
                killed_on_time += 1
        elif st == "kept":
            kept += 1
    kill_denom = killed + overdue
    kill_discipline = round(100.0 * killed_on_time / kill_denom, 1) if kill_denom else None

    # 4. Frontier: IMPOSSIBLE.md
    imp_path = repo / args.impossible_file if not Path(args.impossible_file).is_absolute() else Path(args.impossible_file)
    imps = parse_entries(imp_path, "IMP")
    imp_open = sum(1 for e in imps if e["fields"].get("status", "open").lower() == "open")
    imp_conquered = sum(1 for e in imps if e["fields"].get("status", "open").lower() == "conquered")
    imp_stale = 0
    for e in imps:
        f = e["fields"]
        if f.get("status", "open").lower() == "open" and f.get("date"):
            try:
                if (today - parse_iso_date(f["date"])).days >= 60:
                    imp_stale += 1
            except ValueError:
                pass

    report = {
        "repo": str(repo),
        "window_days": args.days,
        "verification": {"current": cur, "prior": prev, "verdict": slop_verdict},
        "inventory": {"unmerged_branches": unmerged_branches, "stale_briefs": stale_briefs},
        "killing": {
            "total": len(exps), "active": active, "overdue_for_kill": overdue,
            "killed": killed, "killed_on_time": killed_on_time, "kept": kept,
            "kill_discipline_percent": kill_discipline,
        },
        "impossible": {
            "total": len(imps), "open": imp_open, "conquered": imp_conquered,
            "ready_to_retest_60d": imp_stale,
        },
    }

    if args.json:
        print(json.dumps(report, indent=2))
        return

    print(f"### Ambition Scorecard ({repo.name}, last {args.days} days)")
    print()
    print("| Bottleneck | Signal | Current | Status |")
    print("|---|---|---|---|")
    if cur is not None:
        prior_str = f" (prior: {prev['rate_percent']}%)" if prev and prev["commits"] else ""
        ver_val = f"{cur['reverts']}/{cur['commits']} commits ({cur['rate_percent']}%){prior_str}"
    else:
        ver_val = "n/a"
    print(f"| **1. Verifying** | Revert rate (slop meter) | {ver_val} | {slop_verdict} |")

    inv_val = f"{len(unmerged_branches)} unmerged branch(es), {len(stale_briefs)} stale brief(s)"
    inv_status = "CLEAR" if not unmerged_branches and not stale_briefs else "DECIDE OR PRUNE"
    print(f"| **2. Deciding** | Unshipped inventory | {inv_val} | {inv_status} |")

    if not exps:
        kill_val, kill_status = "no EXPERIMENTS.md yet", "track build-for-learning bets"
    else:
        kd_pct = f"{kill_discipline}%" if kill_discipline is not None else "n/a"
        kill_val = f"{active} active, {overdue} overdue, {killed_on_time}/{kill_denom} killed on time ({kd_pct})"
        kill_status = "KILL OVERDUE NOW" if overdue else "DISCIPLINED"
    print(f"| **3. Killing** | On-time kill discipline | {kill_val} | {kill_status} |")

    if not imps:
        imp_val, imp_status = "no IMPOSSIBLE.md yet", "push harder until you find a wall"
    else:
        imp_val = f"{imp_open} open, {imp_conquered} conquered, {imp_stale} stale (≥60d)"
        imp_status = "RE-RUN STALE WALLS" if imp_stale else "ACTIVE FRONTIER"
    print(f"| **Frontier** | `IMPOSSIBLE.md` | {imp_val} | {imp_status} |")


def build_parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("compress", help="Divide delivery estimate by 30 and task speed by 10, optionally writing a brief.")
    c.add_argument("--goal", required=True)
    c.add_argument("--estimate", help="Current timeline estimate (e.g. 90d, 3w, 6mo)")
    c.add_argument("--target-time", help="Current task or runtime latency (e.g. 10s, 500ms, 2m)")
    c.add_argument("--delivery-divisor", type=float, default=30.0)
    c.add_argument("--speed-divisor", type=float, default=10.0)
    c.add_argument("--out", help="Optional path to write the Markdown brief")
    c.add_argument("--force", action="store_true", help="Overwrite --out if it exists")
    c.set_defaults(func=cmd_compress)

    imp = sub.add_parser("impossible", help="Manage IMPOSSIBLE.md walls and re-runs.")
    imp_sub = imp.add_subparsers(dest="imp_cmd", required=True)

    ia = imp_sub.add_parser("add", help="Log a new wall to IMPOSSIBLE.md.")
    ia.add_argument("--file", default="IMPOSSIBLE.md")
    ia.add_argument("--title", required=True)
    ia.add_argument("--ask", required=True)
    ia.add_argument("--target", required=True)
    ia.add_argument("--failure-class", required=True, choices=["model-limit", "underspecified", "missing-check", "real-constraint"])
    ia.add_argument("--model", required=True)
    ia.add_argument("--check", required=True)
    ia.add_argument("--observed", required=True)
    ia.add_argument("--prompt", default="")
    ia.add_argument("--context", default="")
    ia.set_defaults(func=cmd_impossible_add)

    il = imp_sub.add_parser("list", help="List entries in IMPOSSIBLE.md.")
    il.add_argument("--file", default="IMPOSSIBLE.md")
    il.add_argument("--status", default="all", choices=["all", "open", "conquered"])
    il.add_argument("--stale-days", type=int, default=60)
    il.add_argument("--json", action="store_true")
    il.set_defaults(func=cmd_impossible_list)

    ic = imp_sub.add_parser("conquer", help="Mark an IMPOSSIBLE.md entry conquered with proof.")
    ic.add_argument("--file", default="IMPOSSIBLE.md")
    ic.add_argument("--id", required=True)
    ic.add_argument("--model", required=True)
    ic.add_argument("--proof", required=True)
    ic.add_argument("--note", default="")
    ic.set_defaults(func=cmd_impossible_conquer)

    ir = imp_sub.add_parser("rerun", help="Show or execute stored checks for open IMPOSSIBLE.md entries.")
    ir.add_argument("--file", default="IMPOSSIBLE.md")
    ir.add_argument("--id", help="Optional specific IMP-NNN id")
    ir.add_argument("--exec", action="store_true", help="Actually execute each entry's stored check command")
    ir.set_defaults(func=cmd_impossible_rerun)

    exp = sub.add_parser("experiment", help="Manage build-for-learning bets and kill dates in EXPERIMENTS.md.")
    exp_sub = exp.add_subparsers(dest="exp_cmd", required=True)

    ea = exp_sub.add_parser("add", help="Register an experiment with an upfront metric and default kill date.")
    ea.add_argument("--file", default="EXPERIMENTS.md")
    ea.add_argument("--name", required=True)
    ea.add_argument("--metric", required=True)
    ea.add_argument("--kill-date", required=True, help="YYYY-MM-DD")
    ea.add_argument("--cohort", required=True, help="Feature flag, cohort, or blast-radius cap")
    ea.add_argument("--owner", default="")
    ea.add_argument("--goal", default="")
    ea.set_defaults(func=cmd_experiment_add)

    el = exp_sub.add_parser("list", help="List experiments and flag overdue kill dates.")
    el.add_argument("--file", default="EXPERIMENTS.md")
    el.add_argument("--status", default="all", choices=["all", "active", "overdue", "killed", "kept"])
    el.add_argument("--json", action="store_true")
    el.set_defaults(func=cmd_experiment_list)

    ek = exp_sub.add_parser("kill", help="Kill an experiment and record whether it was killed on time.")
    ek.add_argument("--file", default="EXPERIMENTS.md")
    ek.add_argument("--id", required=True)
    ek.add_argument("--reason", required=True)
    ek.add_argument("--date", help="Kill date YYYY-MM-DD (default: today)")
    ek.set_defaults(func=cmd_experiment_kill)

    ep = exp_sub.add_parser("keep", help="Promote an experiment that cleared its upfront metric.")
    ep.add_argument("--file", default="EXPERIMENTS.md")
    ep.add_argument("--id", required=True)
    ep.add_argument("--result", required=True)
    ep.add_argument("--date", help="Decision date YYYY-MM-DD (default: today)")
    ep.set_defaults(func=cmd_experiment_keep)

    sc = sub.add_parser("scorecard", help="Compute revert rate, inventory, kill discipline, and IMPOSSIBLE.md signals.")
    sc.add_argument("--repo", default=".")
    sc.add_argument("--days", type=int, default=30)
    sc.add_argument("--impossible-file", default="IMPOSSIBLE.md")
    sc.add_argument("--experiments-file", default="EXPERIMENTS.md")
    sc.add_argument("--json", action="store_true")
    sc.set_defaults(func=cmd_scorecard)

    return p


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except ValueError as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
