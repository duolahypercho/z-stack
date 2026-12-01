#!/usr/bin/env python3
"""Preflight check, direct connector, and installer for `/z-stack:bird` 3D asset creators
(Tripo AI, Meshy AI, fal.ai) and optional Blender MCP + local Blender/Pillow dependencies.

Examples:
  # Inspect ready CLIs, SDKs, API keys, MCP configs, Blender & Pillow
  python3 setup_providers.py --check

  # Connect Tripo, Meshy, or fal directly via CLI + MCP (auto-detects Claude Code / z-stack / Antigravity / Cursor)
  python3 setup_providers.py --install tripo --mode both --api-key tsk_...
  python3 setup_providers.py --install meshy --mode both --api-key msy_...
  python3 setup_providers.py --install fal   --mode both

  # Connect MCP only into a specific target (claude | zstack | antigravity | cursor | all)
  python3 setup_providers.py --install meshy --mode mcp --target claude
  python3 setup_providers.py --install meshy --mode mcp --target zstack

  # Disconnect a provider MCP cleanly
  python3 setup_providers.py --uninstall meshy --target zstack

Pure Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
MCP_TEMPLATE_PATH = SKILL_DIR / "references" / "mcp_providers.json"
ZSTACK_PLUGIN_CANDIDATES = [
    SKILL_DIR.parent.parent,
    Path.home() / ".gemini" / "config" / "plugins" / "z-stack",
]

PROVIDERS = {
    "tripo": {
        "name": "Tripo AI",
        "env_var": "TRIPO_API_KEY",
        "mcp_key": "tripo-mcp",
        "python_mods": ["tripo3d"],
        "cli_bins": ["tripo-mcp"],
        "cli_install": [[sys.executable, "-m", "pip", "install", "--user", "tripo3d", "tripo-mcp"]],
        "claude_mcp_base": ["claude", "mcp", "add", "-s", "user", "tripo-mcp"],
        "claude_mcp_cmd": ["uvx", "tripo-mcp"],
    },
    "meshy": {
        "name": "Meshy AI",
        "env_var": "MESHY_API_KEY",
        "mcp_key": "meshy-ai",
        "python_mods": [],
        "cli_bins": ["meshy", "meshy-cli"],
        "cli_install": [["npm", "install", "-g", "meshy-cli"]],
        "claude_mcp_base": ["claude", "mcp", "add", "-s", "user", "meshy-ai"],
        "claude_mcp_cmd": ["npx", "-y", "@meshy-ai/meshy-mcp-server"],
    },
    "fal": {
        "name": "fal.ai (3D + Audio SFX)",
        "env_var": "FAL_KEY",
        "mcp_key": "fal-ai",
        "python_mods": ["fal_client"],
        "cli_bins": ["genmedia", "fal"],
        "cli_install": [[sys.executable, "-m", "pip", "install", "--user", "fal-client"]],
        "shell_mcp_install": "curl -fsSL https://fal.ai/mcp/install.sh | bash",
        "claude_mcp_base": ["claude", "mcp", "add", "-s", "user", "fal-ai"],
        "claude_mcp_cmd": ["npx", "-y", "mcp-remote", "https://mcp.fal.ai/mcp-relay"],
    },
    "elevenlabs": {
        "name": "ElevenLabs (Audio SFX — Hosted OAuth MCP or API key)",
        "env_var": "ELEVENLABS_API_KEY",
        "mcp_key": "elevenlabs",
        "oauth_mcp_url": "https://api.elevenlabs.io/v1/mcp",
        "python_mods": ["elevenlabs"],
        "cli_bins": ["elevenlabs-mcp"],
        "cli_install": [[sys.executable, "-m", "pip", "install", "--user", "elevenlabs"]],
        "claude_mcp_transport": "http",
        "claude_mcp_base": ["claude", "mcp", "add", "--transport", "http", "-s", "user", "elevenlabs", "https://api.elevenlabs.io/v1/mcp"],
        "claude_mcp_cmd": [],
    },
    "blender": {
        "name": "Blender MCP (optional)",
        "env_var": None,
        "mcp_key": "blender-mcp",
        "python_mods": [],
        "cli_bins": ["blender-mcp"],
        "cli_install": [[sys.executable, "-m", "pip", "install", "--user", "blender-mcp"]],
        "claude_mcp_base": ["claude", "mcp", "add", "-s", "user", "blender-mcp"],
        "claude_mcp_cmd": ["uvx", "blender-mcp"],
    },
}

CREATOR_KEYS = ("tripo", "meshy", "fal", "elevenlabs")


def find_blender() -> str | None:
    env_bin = os.environ.get("BLENDER_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin
    for cand in (
        shutil.which("blender"),
        "/Applications/Blender.app/Contents/MacOS/Blender",
        "/usr/local/bin/blender",
    ):
        if cand and Path(cand).is_file():
            return str(cand)
    return None


def find_zstack_plugin_dir() -> Path | None:
    for cand in ZSTACK_PLUGIN_CANDIDATES:
        if (cand / ".claude-plugin" / "plugin.json").is_file() or (cand / "plugin.json").is_file():
            return cand
    return None


def zstack_mcp_paths(zstack_dir: Path) -> list[Path]:
    paths = []
    # Claude Code plugin layout uses `.mcp.json`; Antigravity plugin layout uses `mcp_config.json`
    if (zstack_dir / ".claude-plugin" / "plugin.json").is_file():
        paths.append(zstack_dir / ".mcp.json")
    if (zstack_dir / "plugin.json").is_file() or not paths:
        paths.append(zstack_dir / "mcp_config.json")
    return paths


def read_mcp_keys(path: Path) -> list[str]:
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        servers = data.get("mcpServers") or {}
        if isinstance(servers, dict):
            return sorted(list(servers.keys()))
    except Exception:
        return []
    return []


def check_environment(selected: list[str]) -> dict:
    blender_bin = find_blender()
    blender_ver = None
    if blender_bin:
        try:
            out = subprocess.check_output([blender_bin, "--version"], text=True, timeout=10)
            blender_ver = out.splitlines()[0].strip() if out else None
        except Exception:
            blender_ver = "detected"

    zstack_dir = find_zstack_plugin_dir()
    mcp_files = {
        "claude_user": Path.home() / ".claude.json",
        "antigravity_global": Path.home() / ".gemini" / "config" / "mcp_config.json",
        "antigravity_legacy": Path.home() / ".gemini" / "antigravity" / "mcp_config.json",
        "cursor_global": Path.home() / ".cursor" / "mcp.json",
    }
    if zstack_dir:
        for zp in zstack_mcp_paths(zstack_dir):
            mcp_files[f"zstack:{zp.name}"] = zp

    discovered_mcp: dict[str, list[str]] = {}
    all_mcp_keys: set[str] = set()
    for label, path in mcp_files.items():
        keys = read_mcp_keys(path)
        if keys:
            discovered_mcp[label] = keys
            all_mcp_keys.update(keys)

    report = {
        "blender": {"found": bool(blender_bin), "path": blender_bin, "version": blender_ver},
        "pillow": importlib.util.find_spec("PIL") is not None,
        "uvx": shutil.which("uvx") is not None,
        "npx": shutil.which("npx") is not None,
        "npm": shutil.which("npm") is not None,
        "claude_cli": shutil.which("claude") is not None,
        "zstack_plugin_dir": str(zstack_dir) if zstack_dir else None,
        "configured_mcp_servers": discovered_mcp,
        "providers": {},
    }

    for key in selected:
        p = PROVIDERS[key]
        env_var = p["env_var"]
        env_set = bool(os.environ.get(env_var)) if env_var else False
        found_bins = [b for b in p["cli_bins"] if shutil.which(b)]
        found_mods = [m for m in p["python_mods"] if importlib.util.find_spec(m) is not None]
        mcp_configured = p["mcp_key"] in all_mcp_keys
        report["providers"][key] = {
            "name": p["name"],
            "env_var": env_var,
            "env_set": env_set,
            "oauth_mcp_url": p.get("oauth_mcp_url"),
            "cli_found": found_bins,
            "python_sdk_found": found_mods,
            "mcp_configured": mcp_configured,
            "ready_via_rest_cli": env_set if env_var else False,
            "ready_any": env_set or bool(found_bins) or mcp_configured,
        }
    return report


def run_cmd(cmd: list[str] | str, dry_run: bool, shell: bool = False) -> bool:
    pretty = cmd if isinstance(cmd, str) else " ".join(cmd)
    print(f"  $ {pretty}")
    if dry_run:
        return True
    try:
        subprocess.run(cmd, check=True, shell=shell)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"  [warn] command failed: {exc}", file=sys.stderr)
        return False


def merge_mcp_json(mcp_path: Path, provider_keys: list[str], api_key: str | None, dry_run: bool) -> None:
    template = json.loads(MCP_TEMPLATE_PATH.read_text(encoding="utf-8"))
    tmpl_servers = template.get("mcpServers", {})
    if mcp_path.is_file():
        raw = mcp_path.read_text(encoding="utf-8").strip()
        current = json.loads(raw) if raw else {"mcpServers": {}}
    else:
        current = {"mcpServers": {}}
    current.setdefault("mcpServers", {})

    for pk in provider_keys:
        p = PROVIDERS[pk]
        mk = p["mcp_key"]
        entry = json.loads(json.dumps(tmpl_servers[mk]))
        # Antigravity mcp_config.json uses `serverUrl` for Streamable HTTP; Claude .mcp.json requires `type: "http"` + `url`
        if mcp_path.name == "mcp_config.json" and "url" in entry:
            entry = {"serverUrl": entry["url"]}
        env_var = p["env_var"]
        if api_key and len(provider_keys) == 1 and env_var and "env" in entry and env_var in entry["env"]:
            entry["env"][env_var] = api_key
        current["mcpServers"][mk] = entry
        print(f"  + Configured MCP server `{mk}` in {mcp_path}")

    if dry_run:
        print(json.dumps(current, indent=2))
    else:
        mcp_path.parent.mkdir(parents=True, exist_ok=True)
        mcp_path.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")


def remove_mcp_json(mcp_path: Path, provider_keys: list[str], dry_run: bool) -> None:
    if not mcp_path.is_file():
        return
    raw = mcp_path.read_text(encoding="utf-8").strip()
    if not raw:
        return
    current = json.loads(raw)
    servers = current.get("mcpServers") or {}
    changed = False
    for pk in provider_keys:
        mk = PROVIDERS[pk]["mcp_key"]
        if mk in servers:
            del servers[mk]
            changed = True
            print(f"  - Removed MCP server `{mk}` from {mcp_path}")
    if changed and not dry_run:
        mcp_path.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")


def resolve_mcp_targets(target: str) -> list[str]:
    if target == "all":
        return ["claude", "zstack", "antigravity", "cursor"]
    if target != "auto":
        return [target]
    chosen = []
    if shutil.which("claude"):
        chosen.append("claude")
    if find_zstack_plugin_dir() is not None:
        chosen.append("zstack")
    if ((Path.home() / ".gemini" / "config").is_dir() or (Path.home() / ".gemini" / "antigravity").is_dir()) and "zstack" not in chosen:
        chosen.append("antigravity")
    if not chosen:
        chosen.append("zstack")
    return chosen


def install_providers(selected: list[str], mode: str, target: str, api_key: str | None, dry_run: bool) -> None:
    if mode in ("cli", "both"):
        for pk in selected:
            p = PROVIDERS[pk]
            if mode == "both" and p.get("oauth_mcp_url") and not api_key:
                print(f"\n[OAuth MCP] {p['name']} uses hosted OAuth ({p['oauth_mcp_url']}) — no local CLI/uvx/API key required.")
                continue
            print(f"\n[CLI/SDK] Installing {p['name']}...")
            for cmd in p["cli_install"]:
                run_cmd(cmd, dry_run=dry_run)

    if mode in ("mcp", "zstack-mcp", "both"):
        targets = ["zstack"] if mode == "zstack-mcp" else resolve_mcp_targets(target)
        for tgt in targets:
            if tgt == "claude":
                print("\n[Claude Code MCP] Registering via `claude mcp add`...")
                for pk in selected:
                    p = PROVIDERS[pk]
                    if p.get("claude_mcp_transport") == "http":
                        run_cmd(list(p["claude_mcp_base"]), dry_run=dry_run)
                    elif pk == "fal" and "shell_mcp_install" in p and not api_key:
                        run_cmd(p["shell_mcp_install"], dry_run=dry_run, shell=True)
                    else:
                        cmd = list(p["claude_mcp_base"])
                        env_var = p["env_var"]
                        key_val = api_key or (os.environ.get(env_var) if env_var else None)
                        if env_var and key_val:
                            cmd += ["-e", f"{env_var}={key_val}"]
                        cmd += ["--"] + list(p["claude_mcp_cmd"])
                        run_cmd(cmd, dry_run=dry_run)
            elif tgt == "zstack":
                zdir = find_zstack_plugin_dir() or ZSTACK_PLUGIN_CANDIDATES[0]
                print(f"\n[z-stack MCP] Updating plugin MCP config in {zdir}...")
                for mp in zstack_mcp_paths(zdir):
                    merge_mcp_json(mp, selected, api_key=api_key, dry_run=dry_run)
            elif tgt == "antigravity":
                mp = Path.home() / ".gemini" / "config" / "mcp_config.json"
                print(f"\n[Antigravity MCP] Merging into {mp}...")
                merge_mcp_json(mp, selected, api_key=api_key, dry_run=dry_run)
            elif tgt == "cursor":
                mp = Path.home() / ".cursor" / "mcp.json"
                print(f"\n[Cursor MCP] Merging into {mp}...")
                merge_mcp_json(mp, selected, api_key=api_key, dry_run=dry_run)

    print("\nNext steps:")
    for pk in selected:
        p = PROVIDERS[pk]
        if p.get("oauth_mcp_url"):
            print(f"  [{p['name']}] Browser OAuth sign-in (no API key needed):")
            print(f"    - Claude Code: run `/mcp` and sign in to `{p['mcp_key']}`")
            print(f"    - Antigravity: open Additional Options (...) > MCP Servers and sign in to `{p['mcp_key']}`")
            print(f"    - Cursor: open MCP settings and complete OAuth for `{p['oauth_mcp_url']}`")
            print(f"    - Or for zero-dependency REST CLI fallback: export {p['env_var']}=\"<your_key>\"")
        else:
            ev = p["env_var"]
            if ev and not os.environ.get(ev) and not api_key:
                print(f"  export {ev}=\"<your_{pk}_key>\"")
    print("  Re-run with `--check` to verify connection status.")


def uninstall_providers(selected: list[str], target: str, dry_run: bool) -> None:
    targets = resolve_mcp_targets(target)
    for tgt in targets:
        if tgt == "claude" and shutil.which("claude"):
            for pk in selected:
                run_cmd(["claude", "mcp", "remove", "-s", "user", PROVIDERS[pk]["mcp_key"]], dry_run=dry_run)
        elif tgt == "zstack":
            zdir = find_zstack_plugin_dir()
            if zdir:
                for mp in zstack_mcp_paths(zdir):
                    remove_mcp_json(mp, selected, dry_run=dry_run)
        elif tgt == "antigravity":
            remove_mcp_json(Path.home() / ".gemini" / "config" / "mcp_config.json", selected, dry_run=dry_run)
            remove_mcp_json(Path.home() / ".gemini" / "antigravity" / "mcp_config.json", selected, dry_run=dry_run)
        elif tgt == "cursor":
            remove_mcp_json(Path.home() / ".cursor" / "mcp.json", selected, dry_run=dry_run)


def main() -> None:
    parser = argparse.ArgumentParser(description="Check, connect, or install Tripo AI, Meshy AI, and fal.ai for /z-stack:bird.")
    parser.add_argument("--check", action="store_true", help="Print JSON diagnostics for Blender, Pillow, and 3D providers")
    parser.add_argument(
        "--install",
        choices=("tripo", "meshy", "fal", "elevenlabs", "blender", "all"),
        default=None,
        help="Install CLI/SDK and/or register MCP server for a provider (`all` installs tripo, meshy, fal, elevenlabs)",
    )
    parser.add_argument(
        "--uninstall",
        choices=("tripo", "meshy", "fal", "elevenlabs", "blender", "all"),
        default=None,
        help="Remove registered MCP server(s) from the chosen target",
    )
    parser.add_argument(
        "--mode",
        choices=("cli", "mcp", "zstack-mcp", "both"),
        default="both",
        help="Install mode: cli, mcp, zstack-mcp, or both (default: both)",
    )
    parser.add_argument(
        "--target",
        choices=("auto", "claude", "zstack", "antigravity", "cursor", "all"),
        default="auto",
        help="Where to register MCP servers (default: auto-detect installed clients)",
    )
    parser.add_argument("--provider", choices=("tripo", "meshy", "fal", "elevenlabs", "blender", "all"), default="all", help="Filter --check")
    parser.add_argument("--api-key", default=None, help="Optional API key to store when configuring a single provider MCP")
    parser.add_argument("--dry-run", action="store_true", help="Show commands and config diffs without executing")
    args = parser.parse_args()

    if args.uninstall:
        targets = list(CREATOR_KEYS) if args.uninstall == "all" else [args.uninstall]
        uninstall_providers(targets, args.target, args.dry_run)
        return

    if args.install:
        targets = list(CREATOR_KEYS) if args.install == "all" else [args.install]
        install_providers(targets, args.mode, args.target, args.api_key, args.dry_run)
        return

    targets = list(CREATOR_KEYS) if args.provider == "all" else [args.provider]
    report = check_environment(targets)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
