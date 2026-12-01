# 3D Asset Creator & Blender Setup for `/z-stack:bird`

`/z-stack:bird` defaults to `--creator off` (generates both 4-view turnaround image sets and waits for your `.glb`/`.fbx` meshes). When you want end-to-end automatic 3D mesh generation, pick **Tripo AI**, **Meshy AI**, or **fal.ai** via `--creator <tripo|meshy|fal>`.

Run the built-in preflight checker any time:

```bash
python3 scripts/setup_providers.py --check
```

---

## Quick One-Command Connect (`setup_providers.py`)

```bash
# Install CLI/SDK tools only (no MCP config edits)
python3 scripts/setup_providers.py --install tripo --mode cli
python3 scripts/setup_providers.py --install meshy --mode cli
python3 scripts/setup_providers.py --install fal   --mode cli

# Connect MCP directly into Claude Code, z-stack, Antigravity, Cursor, or auto-detect
python3 scripts/setup_providers.py --install tripo --mode mcp --target claude --api-key tsk_YOUR_KEY
python3 scripts/setup_providers.py --install meshy --mode mcp --target zstack --api-key msy_YOUR_KEY
python3 scripts/setup_providers.py --install fal   --mode mcp --target auto

# Install CLI/SDK AND connect MCP in one shot
python3 scripts/setup_providers.py --install all --mode both --target auto

# Disconnect a provider MCP cleanly
python3 scripts/setup_providers.py --uninstall meshy --target zstack
```

> **API Keys:** You can pass `--api-key <key>` during `--install`, or export `TRIPO_API_KEY`, `MESHY_API_KEY`, or `FAL_KEY` in your shell profile (`~/.zshrc` / `~/.bashrc`). Even without installing any external CLI or MCP, `scripts/generate_3d.py` talks directly to each provider's official multiview-to-3D REST API using Python's standard library as soon as the corresponding env var is set!

---

## Provider Details

### 1. Tripo AI (`--creator tripo`)
- **Best for:** High-detail multiview-to-3D meshes with strict `[front, left, back, right]` view conditioning (`v3.1-20260211` / H-series).
- **Environment variable:** `TRIPO_API_KEY` (`tsk_...` from [platform.tripo3d.ai](https://platform.tripo3d.ai))
- **Official Python SDK & MCP:**
  ```bash
  pip install tripo3d tripo-mcp
  ```
- **MCP config (`Tripo-Developer/tripo-mcp`):**
  ```json
  {
    "tripo-mcp": {
      "command": "uvx",
      "args": ["tripo-mcp"],
      "env": { "TRIPO_API_KEY": "tsk_YOUR_KEY" }
    }
  }
  ```
- **Zero-dependency CLI fallback:** `scripts/generate_3d.py --provider tripo` uploads all 4 PNGs to `api.tripo3d.ai/v2/openapi/upload/sts`, submits `multiview_to_model` in `[front, left, back, right]` order, polls until `success`, and downloads the `.glb`.

### 2. Meshy AI (`--creator meshy`)
- **Best for:** Clean PBR multi-image-to-3D topology with optional quad remeshing (`multi-image-to-3d`).
- **Environment variable:** `MESHY_API_KEY` (`msy_...` from [meshy.ai](https://www.meshy.ai))
- **Official CLI (`meshy-dev/meshy-cli`, requires Node 22.12+):**
  ```bash
  npm install -g meshy-cli
  meshy auth login
  meshy doctor --check-api
  ```
- **Official MCP (`meshy-dev/meshy-mcp-server`):**
  ```bash
  npx add-mcp @meshy-ai/meshy-mcp-server -g --env MESHY_API_KEY=msy_YOUR_KEY
  ```
  Or manually in `mcp_config.json`:
  ```json
  {
    "meshy-ai": {
      "command": "npx",
      "args": ["-y", "@meshy-ai/meshy-mcp-server"],
      "env": { "MESHY_API_KEY": "msy_YOUR_KEY" }
    }
  }
  ```
- **Zero-dependency CLI fallback:** `scripts/generate_3d.py --provider meshy` encodes all 4 PNGs as data URIs, submits `POST https://api.meshy.ai/openapi/v1/multi-image-to-3d` with `enable_pbr: true`, polls until `SUCCEEDED`, and downloads the `.glb`.

### 3. fal.ai (`--creator fal`)
- **Best for:** Switching freely between **Tripo3D H3.1**, **Hunyuan3D v2**, and **Meshy v7** multiview-to-3D endpoints through one account & billing key.
- **Environment variable:** `FAL_KEY` (from [fal.ai/dashboard/keys](https://fal.ai/dashboard/keys))
- **Official MCP Installer (OAuth relay — no key juggling in supported clients):**
  ```bash
  curl -fsSL https://fal.ai/mcp/install.sh | bash
  ```
- **Official CLIs / SDKs:**
  ```bash
  curl -fsSL https://genmedia.sh/install | bash   # genmedia CLI
  pip install fal-client                         # Python client (handles local file upload cleanly)
  ```
- **Supported multiview endpoints (`--fal-model`):**
  - `tripo3d/h3.1/multiview-to-3d` *(default)*
  - `fal-ai/hunyuan3d/v2/multi-view`
  - `meshy/v7/multi-image-to-3d`

### 4. ElevenLabs (`--audio-creator elevenlabs`) — Sound Effects SFX
- **Best for:** Synthesizing species-specific bird calls (e.g., crow caw, pigeon coo, hawk screech) and crisp takeoff wing-flaps directly from text prompts.
- **Recommended — Official Hosted OAuth MCP (Zero API Key, Zero `uvx`/`node` Needed!):**
  - **Hosted Streamable HTTP URL:** `https://api.elevenlabs.io/v1/mcp` *(or creative-only: `https://api.elevenlabs.io/v1/mcp-creative`)*
  - **Claude Code:**
    ```bash
    claude mcp add --transport http -s user elevenlabs https://api.elevenlabs.io/v1/mcp
    # Then run `/mcp` in Claude Code to complete one-click browser OAuth login!
    ```
  - **Antigravity (`~/.gemini/config/mcp_config.json`) / Cursor (`~/.cursor/mcp.json`):**
    ```json
    {
      "mcpServers": {
        "elevenlabs": {
          "url": "https://api.elevenlabs.io/v1/mcp"
        }
      }
    }
    ```
    Then sign in via browser OAuth (**Additional Options `...` > MCP Servers** in Antigravity, or MCP settings in Cursor).
  - **One-command setup via `setup_providers.py`:**
    ```bash
    python3 scripts/setup_providers.py --install elevenlabs --mode mcp --target auto
    ```
- **Alternative — Zero-Dependency REST CLI (API Key):**
  - Export `ELEVENLABS_API_KEY` (from [elevenlabs.io](https://elevenlabs.io)) and run `scripts/generate_audio.py --provider elevenlabs`, which calls `POST https://api.elevenlabs.io/v1/sound-generation` directly using Python's standard library.
- **fal.ai Audio Alternative (`--audio-creator fal`):** `scripts/generate_audio.py --provider fal` calls `elevenlabs/sound-effects/v3` (or `--fal-audio-model fal-ai/stable-audio-25/text-to-audio`) using `FAL_KEY`!

---

## Blender Requirements
- **Blender 4.2+ / 5.x** (tested on **Blender 5.3.0** macOS Apple Silicon / Metal GPU).
- macOS default path: `/Applications/Blender.app/Contents/MacOS/Blender` (or `blender` on `PATH`, or `BLENDER_BIN` env var).
- Pillow (`pip install pillow`) for `scripts/align_turnaround.py`.
- Optional audio decoding: macOS `afconvert` (built-in) or `ffmpeg` (Linux/Windows) for `.mp3` inputs; `.wav` works everywhere with zero external tools.
