# Titan

> A senior autonomous software and research agent that lives in your browser. Titan reads code, runs commands, searches the web, builds things and finishes the job, inside a workspace folder on your own machine.

**Titan v4** · Ps Agent family · Developed and maintained by the **DarkPs** organization · [dark.ps](https://dark.ps)

Open source. The core agent is under the [Apache License 2.0](LICENSE). The web UI (`webui/`) is under the [DarkPs NonCommercial License](webui/LICENSE). See [License](#license).

---

## What Titan is

Titan is a web application backed by a local server. You open it in a browser, pick a model, and chat. Titan works inside a real folder on your computer (the workspace): files it creates or changes are real, persistent, and shown in the app's file panel. It uses tools (search, browser automation, code execution, GitHub, Hugging Face, files, MCP servers) to get work done instead of only describing what could be done.

Actions that can change things (shell commands, deletions, network writes) go through an approval flow. You can enable auto-approve per chat if you want fewer prompts.

## Features

- **Chats**: search, archive, export. Online or local mode per chat.
- **Projects**: each project has its own workspace folder, a file panel, and snapshots you can create and restore.
- **Models and APIs**: add providers with your own keys (OpenAI-compatible and Anthropic-compatible), or run local GGUF models. Set model and chat defaults in Settings.
- **Tools and skills**: Python tools and Markdown skills are auto-discovered. Titan can also draft a new skill or tool from a plain description.
- **MCP servers**: add servers from a built-in catalog or define your own.
- **Environment variables**: view and set them from Settings (values are masked).
- **Privacy**: an admin account is created on first run, sessions last 30 days, secrets are encrypted at rest, and backups are encrypted with a passphrase you choose.
- **32 languages**, including full right-to-left support, plus appearance settings.
- **Adapts to your device**: the layout, controls and animations adjust to the screen size and input type. Phones, tablets and desktop or laptop browsers each get a suitable layout (breakpoints around 700px and 860px), touch screens get larger touch targets while mouse users get hover effects, and short landscape screens and notched phones (safe areas) are handled. Animations (Lottie, light and dark) respect the system's "reduce motion" setting and the light or dark theme. A TV browser or any large screen uses the desktop layout.

## Quick start

```bash
python main.py
```

Run it from the project root (the folder that contains `main.py` and `webui/`). Titan starts a local server and prints a `Ui Link-->>` address. Open it in your browser, create the admin account (email and a password of 8+ characters), then add a provider or a local model under **Settings → Models & APIs**.

| Variable | Effect |
|---|---|
| `DARKPS_WEBUI_PORT` | First port to try (default `8765`). |
| `DARKPS_WEBUI=0` | Do not start the web UI. |
| `DARKPS_WEBUI_OPEN=0` | Do not open the browser automatically. |
| `DarkPs_MODEL` | Default model name. |

Local-model tuning (`DarkPs_N_CTX`, `DarkPs_N_GPU_LAYERS`, `DarkPs_TEMPERATURE`) and tokens (`HF_TOKEN`, `GITHUB_TOKEN`) can be set from Settings.

## Requirements

- Python 3.10+
- `requests`
- `cryptography` (recommended, used for encryption at rest)
- Optional: `playwright` (browser automation), `ffmpeg` / `ffprobe` (media inspection), Node.js with `npx`, and `uvx` (MCP servers)
- Node.js is needed only to rebuild the front end. The compiled bundle already ships in `webui/static`.

Rebuild the front end:

```bash
cd webui/frontend
npm install
npm run build
```

## Built-in tools

Every `.py` file in `interpreter/` is a tool Titan can call.

| Tool | Purpose |
|---|---|
| `search-all-web.py` | Web search across DuckDuckGo, Wikipedia, GitHub, YouTube and Bing |
| `browser-agent.py` | Headless browser control through Playwright |
| `sandbox.py` | Run Python, JavaScript, C++ or Java in a remote sandbox |
| `github.py` | Search repositories, read files, trees and issues |
| `huggingface.py` | Search and inspect models, datasets and Spaces |
| `download-web-files.py` | Download a file from a URL into the workspace (100 MB limit) |
| `environment.py` | Report OS, installed runtimes, browsers and network state |
| `media.py` | Inspect videos and extract frames with FFmpeg |

### Add a tool

Drop a `.py` file into `interpreter/`. It is discovered automatically and loaded on first use.

```python
# interpreter/my-tool.py
# What this tool does and exactly how to call it.
# Titan reads these comment lines as the tool's documentation.

def my_function(arg):
    """Describe what this function does."""
    return result
```

- The file name becomes the tool name.
- Public functions (no leading `_`) are exposed to the model and must return a string.
- Keep the usage comment at the top accurate.

### Add a local model

Local GGUF models are listed in `model.py`. Add one with its Hugging Face repo path; the web UI then offers it under **Settings → Models & APIs → Local (GGUF)**.

## MCP

Define servers in `MCP/mcp.json` or add them from the catalog in **Settings → MCP servers**. Servers that need keys (for example `github` and `brave-search`) ship with empty `env` entries, so fill them in before use.

## Security notes

- Runtime data lives in `core/Auth/`: the database, chats, backups and `master.key`. Never commit or share this folder.
- The server listens on your network interfaces and uses plain HTTP. Do not expose it to the internet as is.
- The first-run setup link carries a one-time token. Share it with nobody.
- Treat provider keys and tokens as secrets. Use Settings or environment variables, never files in the repository.

## About DarkPs

DarkPs is an independent AI research and development organization. Titan is one project within its wider ecosystem and belongs to the **Ps Agent** family. Not every DarkPs project or model is part of that family. For the official list of projects, see [dark.ps](https://dark.ps).

## License

Titan is released under **two different licenses**, depending on the folder:

| Part | Path | License | File |
|---|---|---|---|
| Core agent (everything outside `webui/`) | `main.py`, `core/`, `interpreter/`, `api/`, `services/`, `ps/`, `MCP/`, `scripts/`, ... | **Apache License 2.0** | [`LICENSE`](LICENSE) |
| Web UI (backend and front end) | `webui/` | **DarkPs NonCommercial License 1.0** (`Ps-NC-1.0`) | [`webui/LICENSE`](webui/LICENSE) |

The core agent was first published under Apache 2.0 and stays under it. The web UI carries the organization's own non-commercial license. Each folder's license file is the only source of truth for that folder, so read the right one before you use, share or modify anything.

### Core agent: Apache 2.0

- You may use, modify and distribute it, including for commercial purposes, under the terms of Apache 2.0.
- Keep the license text and copyright notice when you redistribute it, and state your changes.
- No trademark rights are granted.

### Web UI: DarkPs NonCommercial License 1.0

The license in `webui/LICENSE` covers the web interface: the server and backend code in `webui/`, the front end source in `webui/frontend/`, and the compiled bundle and assets in `webui/static/`.

- **Allowed**: personal use, private experimentation, education, non-commercial research, and non-commercial sharing and modification, with attribution.
- **Not allowed**: any commercial use, including selling, paid hosting or paid API access, or using the web UI as a material component of a paid product or service.
- **Commercial rights** to the web UI are held only by **DarkPs** and **FanuonAI**. Commercial use requires separate written permission issued under their names. Request one through [dark.ps](https://dark.ps).
- This is an independent license created by DarkPs / FanuonAI. It is not a Creative Commons license and not an OSI-approved license.

Recommended attribution when you share the web UI or a modified version of it:

> Based on **Titan Web UI** by **DarkPs / FanuonAI**, licensed under the **DarkPs NonCommercial License 1.0**. Modified by **[NAME / ORGANIZATION]**.

### What this means in practice

- Using the core agent without the web UI (for example as a library or from your own interface) is covered by Apache 2.0 only.
- Running or shipping Titan **with** the bundled web UI means the web UI's non-commercial terms apply to that part. Commercial use of the combined product needs permission for the web UI, or a replacement UI of your own.

Bundled third-party fonts, icons and libraries keep their own licenses.

Core agent: Apache License 2.0, copyright as stated in [`LICENSE`](LICENSE).
Web UI: © 2026 DarkPs / FanuonAI
