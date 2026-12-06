![DarkPs](Logos/DarkPs.png)

# Titan

**A browser-based autonomous AI agent and project workspace**

Titan is the web-based evolution of **Ps Agent**, a terminal-based autonomous agent that developed through Ps Agent v1–v4. Titan marks the project's move from the terminal to its first browser interface. It keeps the agent, tools, provider integrations and real project workspace behind a unified chat-driven interface.

> **Project identity:** Titan is the current product name. The supplied project identity does not establish an official numbered Titan release, so this README deliberately does not label it “Titan v5”. Ps Agent v1–v4 are the historical terminal generations.

Developed and maintained by the **DarkPs** organization · [dark.ps](https://dark.ps)

---

## Demo videos

The recordings below show the bundled Titan web interface at two screen sizes. Keep both MP4 files beside this README when publishing the repository so the links work.

| Platform | Recording |
|---|---|
| Desktop / PC | [▶ Watch the desktop walkthrough](Titan-Desktop-Demo.mp4) — 1600 × 900, with an on-screen mouse pointer and click indicators |
| Mobile | [▶ Watch the mobile walkthrough](Titan-Mobile-Demo.mp4) — portrait layout, 720 × 1560 |

**About these recordings:** the videos use Titan's actual compiled front-end bundle and bundled Lottie/TGS animations, but the API responses, project contents, tool results and chat response are demonstration data. They are UI simulations, not a live connection to an AI provider, and they do not prove that a model or external integration is configured on a particular machine.

---

## Contents

- [Overview](#overview)
- [What Titan can do](#what-titan-can-do)
- [Web interface](#web-interface)
- [Chat and agent controls](#chat-and-agent-controls)
- [Projects and workspace](#projects-and-workspace)
- [Models and API providers](#models-and-api-providers)
- [MCP integrations](#mcp-integrations)
- [Built-in tools](#built-in-tools)
- [Skills and custom tools](#skills-and-custom-tools)
- [Project maintenance features](#project-maintenance-features)
- [Languages, appearance and accessibility](#languages-appearance-and-accessibility)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Security and data storage](#security-and-data-storage)
- [Installation and first launch](#installation-and-first-launch)
- [Configuration](#configuration)
- [Developer notes](#developer-notes)
- [Repository layout](#repository-layout)
- [Known implementation notes](#known-implementation-notes)
- [Licensing](#licensing)

---

## Overview

Titan is a Python application with a local web server and a browser-based user interface. You open it in a desktop or mobile browser, configure a model provider or local model, and interact with the agent through chats. The agent can inspect and work with files in a selected project workspace, invoke its available tools, report progress, and return the result in the same conversation.

Titan is not just a static chat page. Its interface includes project navigation, chat history, model and effort selection, tool and skill controls, MCP server management, a workspace file panel, provider configuration, appearance options, account settings, and project-maintenance utilities.

The compiled front end is included in `webui/static/`; Node.js is therefore not required simply to run the packaged interface. Node.js is only needed when rebuilding the front end or when an MCP server specifically relies on `npx`.

### Main capabilities at a glance

| Area | Capabilities |
|---|---|
| Agent chat | Streaming responses, selectable models, thinking/effort controls, tool activity, citations, follow-up steering, stop and regenerate actions |
| Conversation management | New chats, search, pin/star, rename, archive, restore, delete and Markdown export |
| Projects | Multiple projects, project-specific workspace folders, linked chats, rename and delete |
| Workspace | File tree, file search, text/code/Markdown/image previews, file download and deletion, uploads |
| Model connections | Built-in model entries, OpenAI-compatible providers, Anthropic Messages API providers, Ollama, LM Studio and custom endpoints |
| Local models | GGUF model catalogue, download management and runtime tuning through environment configuration |
| Agent extensions | Built-in Python tools, editable custom tools, reusable skills and MCP servers |
| Project safety | Per-chat approval controls, Time Machine snapshots, Secret Sweep, Project X-ray and encrypted exports |
| Interface | Responsive desktop/mobile layouts, light/dark/system themes, Lottie/TGS animations and multilingual UI |

---

## What Titan can do

Titan is designed for tasks that benefit from an agent that can inspect a workspace and use tools, rather than only provide a text answer. Depending on the selected model, configured providers, installed dependencies and enabled tools, it can:

- Explore a project tree and read relevant files before proposing changes.
- Analyze source code and project structure, search for functions or symbols, and inspect TODO/FIXME markers.
- Create, edit, replace, organize, rename and remove workspace files through the available file tools and approval flow.
- Search the web and inspect pages, GitHub repositories, Hugging Face repositories, videos and documentation through the relevant integrations.
- Open and interact with websites through Playwright when the browser dependency and browser binaries are available.
- Run supported code through the configured remote Runlet sandbox. This is a remote execution integration, **not** a local shell runner.
- Inspect media and extract video frames when FFmpeg/FFprobe are installed.
- Use model-provider APIs, local model runtimes and MCP tools that have been configured by the administrator.
- Maintain project-oriented conversations, inspect files in the workspace panel and use snapshots to roll a workspace back.

The actual actions available in a chat depend on the active model, its tool-calling support, the user's configuration, installed runtimes and approval settings. A provider preset or catalogue entry is not proof that an API key, external service or local runtime is ready.

---

## Web interface

### Main application layout

The primary application view is organized around three areas:

1. **Navigation sidebar** — Titan identity, new-chat control, chat navigation, Projects, Archived chats, chat search and the Settings entry point.
2. **Conversation area** — welcome state or message thread, current chat title, model selector, composer, attachment controls and message actions.
3. **Workspace panel** — a contextual panel for the active project's files and previews. It can be opened independently of the conversation.

The sidebar can be expanded or collapsed. On smaller screens it becomes a mobile navigation drawer with a compact top bar. The workspace panel and settings use responsive layouts appropriate to the available viewport.

### Navigation and conversation history

- Start a new conversation from **New chat**.
- Browse current chats from **Chats** and older conversations from **Archived**.
- Filter the chat list using **Search chats**.
- Use a chat's context menu to star/unstar it, rename it, export it as Markdown, archive/unarchive it or delete it.
- Chats can be associated with a project, so conversations and the corresponding workspace can be organized together.

### Settings sections

The Settings interface contains the following main sections:

| Section | What it controls |
|---|---|
| **Profile** | Display name, account email, avatar/profile image and password change |
| **General** | Default model, automatic approval for new chats, extended thinking, default effort and system/engine status |
| **Models & APIs** | Provider connections, API keys, model discovery/synchronization, default model, local GGUF models and API Builder |
| **MCP** | Ready-made MCP catalogue, custom MCP servers, connection status and server configuration |
| **Skills** | Browse, search, create, edit and remove skills; generate a skill from a natural-language description |
| **Tools** | Browse, search, create, edit and remove custom Python tool files |
| **Environment** | Manage environment variables and tokens, with secret values masked in the UI |
| **Shortcuts / Remote** | Custom keyboard shortcuts and input mappings for supported remote/TV navigation |

The available shortcut section depends on the detected input mode. Touch-first layouts prioritize the mobile settings sheet and do not show every desktop-only shortcut option.

---

## Chat and agent controls

### Message composer

The composer is the main entry point for user instructions. The visible controls include:

- A multiline message field.
- An attachment/add menu for bringing files or other supported inputs into a conversation.
- A model selector showing the active model.
- A microphone control for voice input when supported by the browser/device.
- A send control that changes to a stop control while the agent is running.
- Model mode, effort, extended-thinking, skill and MCP selections where available in the current UI state.

The composer supports multiline entry and a configurable send-key behavior. Depending on the shortcut preference, Enter or Ctrl+Enter sends the message while the other key combination inserts a new line.

### Streaming and activity display

Titan's web server exposes a streaming event endpoint for agent runs. The interface can display activity as the run proceeds, including:

- Thinking/progress blocks.
- Tool cards with the tool name, purpose and supplied arguments.
- Tool output and success/failure status.
- Expandable activity details.
- Source links and citations returned by the agent.
- Follow-up prompts or approval requests when the run needs user input.

The user can stop an active run. When the run supports it, an additional message can be sent to steer the current task without starting a separate conversation. Previous user messages can be edited and the assistant response can be regenerated.

### Tool approvals

Operations that require permission can pause and present an approval decision. The user can approve or deny the requested operation, and supported prompts can request additional input. A per-chat **Auto-approve** setting is available; the General settings page can set the default for new chats. Enable automatic approval only when the actions and workspace are trusted.

### Response rendering

The chat interface supports formatted Markdown, code blocks with language-aware syntax highlighting, copy controls, code download, tool activity summaries and source lists. Conversation export is available as Markdown from the chat list's context menu.

---

## Projects and workspace

### Projects

A project groups a workspace folder and its related chats. From the Projects navigation area, users can:

- Create a project.
- Switch the active project.
- Rename a project.
- Delete a project, with the available file-removal choice.
- Keep multiple project contexts separate while using the same Titan interface.

Chats can be assigned to a project. The workspace panel follows the selected project and shows the files in that project folder.

### Workspace file panel

The workspace panel provides a view of the active project's files. Its functions include:

- Browse a nested file/folder tree.
- Search the visible workspace listing.
- Open files to inspect their contents.
- Preview Markdown and text files, syntax-highlight source code and display supported images.
- Show file metadata for files that cannot be previewed as ordinary text.
- Refresh the file listing.
- Download a selected file.
- Delete a selected file after the relevant confirmation flow.
- Import files into the workspace through the upload endpoint.

The server validates workspace paths and keeps file operations within the selected workspace. The tree excludes common generated or dependency folders such as `.git`, `node_modules`, virtual environments, `__pycache__`, `.idea` and `.vscode`. The current server-side upload endpoint rejects empty files and files larger than **4.5 MB**.

The file panel is an inspection and management surface, not a replacement for a full desktop IDE. The agent's ability to make changes depends on its available tools and the permissions granted during the run.

---

## Models and API providers

Titan separates the model list from the provider implementation. The project includes a model registry in `model.py`, while provider adapters live in `api/` and managed configuration is stored by the Web UI.

### Provider types

The provider screen includes presets for:

| Provider | API style / endpoint type |
|---|---|
| OpenAI | OpenAI-compatible API |
| OpenRouter | OpenAI-compatible API |
| Groq | OpenAI-compatible API |
| DeepSeek | OpenAI-compatible API |
| Google Gemini | OpenAI-compatible API endpoint |
| Mistral | OpenAI-compatible API |
| Together AI | OpenAI-compatible API |
| xAI | OpenAI-compatible API |
| Anthropic | Anthropic Messages API |
| Ollama (local) | Local OpenAI-compatible endpoint |
| LM Studio (local) | Local OpenAI-compatible endpoint |
| Custom | User-supplied OpenAI- or Anthropic-style API URL |

For an API-backed provider, users can enter the API key and endpoint, connect it, test a model where supported and synchronize the provider's available model list. A provider can be edited or removed. A model can be selected as the default model.

The current `model.py` registry includes `glm-4.7-flash` and `glm-5.2` through the bundled `Cloudflare` provider adapter. The default model variable is `м` in `model.py`; the Web UI updates that value when a new default is selected.

### Local GGUF models

Titan has a local-model catalogue and download controls for GGUF models. The catalogue in the supplied source includes these entries:

- `iceAI` — `bartowski/darkps_ice-AI-GGUF`
- `deepseek-v4-flash` — `ivanfioravanti/deepseek-v4-gguf`
- `qwen3.6-35b` — `mudler/Qwen3.6-35B-A3B-NVFP4-GGUF`
- `DeepSeek-r1` — `lmstudio-community/DeepSeek-R1-Distill-Qwen-32B-GGUF`
- `DeepSeek-v3` — `gghfez/DeepSeek-V3-0324-Opus3-Styletune-GGUF`

These entries identify downloadable model repositories; the model weights are **not bundled** in this source archive. A model must be downloaded and supported by the available local inference runtime before it can be used. Local inference availability also depends on the host's hardware and installed dependencies.

### API Builder

The Models & APIs page includes an API Builder workflow. It accepts a `curl` request and optional notes, uses the selected agent/model to analyze the request, and can generate/register a provider adapter and model entries. Review generated provider code and credentials before using it.

### Modalities

Model capabilities are represented as modalities. The application can associate supported modalities with a model/provider. MCP content adapters can make certain image, audio or video material available to text-only models by saving media as assets and providing a textual description or reference. This does not mean every configured model natively understands every media format.

---

## MCP integrations

Titan includes a Model Context Protocol (MCP) manager. It can add servers from the built-in catalogue or accept a custom server definition. Once a server is connected and ready, its tools are made available to the agent.

### Included catalogue

The supplied MCP catalogue contains these ready-made entries:

| MCP server | Purpose | Runtime / credentials |
|---|---|---|
| YouTube Transcript | Read captions/transcripts from YouTube videos | Node.js / `npx` |
| YouTube Data | Search videos, channels, playlists, comments and statistics | Node.js / `npx`; requires `YOUTUBE_API_KEY` |
| Fetch | Retrieve a web page and convert it to readable text | `uvx` / `uv` |
| Filesystem | Read and write files within the configured project folder | Node.js / `npx` |
| GitHub | Repositories, issues, pull requests and code search | Node.js / `npx`; requires a GitHub token |
| Brave Search | Web and local search through Brave | Node.js / `npx`; requires `BRAVE_API_KEY` |
| Playwright Browser | Open and interact with browser pages | Node.js / `npx` |
| Knowledge Graph Memory | Store and recall a small graph-style memory | Node.js / `npx` |
| Sequential Thinking | Structured step-by-step thinking support | Node.js / `npx` |
| Context7 Docs | Retrieve current library/framework documentation | Node.js / `npx` |

Catalogue entries may be unavailable on a host until the required runtime is installed. Entries requiring credentials must be configured before their external service can be used.

### Custom MCP servers

The MCP settings page supports:

- **stdio** servers using a local command, arguments and environment variables.
- **HTTP / SSE** servers using a URL and request headers.
- Editing and deleting saved definitions.
- Live connection status, reported server identity and discovered tool counts.

MCP servers are external processes or services. Installing or adding a server does not guarantee that it will start successfully; its command, runtime, network access, URL and secrets must all be valid.

---

## Built-in tools

Python modules in `interpreter/` are dynamically discovered and exposed to the agent through the tool loader. The supplied repository includes the following modules:

| Module | Functionality |
|---|---|
| `browser-agent.py` | Playwright browser sessions: open pages, inspect page content and controls, click, type, press keys, wait, scroll, change viewport, capture screenshots and record sessions |
| `search-all-web.py` | Multi-source search across DuckDuckGo, Wikipedia, GitHub, YouTube and Bing |
| `github.py` | Search GitHub repositories and inspect repository files, trees and issues; private resources require a token |
| `huggingface.py` | Search and inspect Hugging Face models, datasets and Spaces; private or gated resources may require authentication |
| `sandbox.py` | Submit Python, JavaScript, C++ or Java source to the remote Runlet execution service |
| `media.py` | Check FFmpeg/FFprobe availability, inspect media and extract video frames |
| `download-web-files.py` | Request a web-file download through the configured Smart Loader service |
| `upload-files.py` | Upload a local file to Catbox and return the resulting public URL |
| `environment.py` | Inspect the execution environment, OS, runtimes, browsers, commands and network availability |
| `llm.py` | File-oriented LLM helper: read file context, assemble a prompt and invoke its configured model client |

**Important tool behavior:**

- `sandbox.py` is a remote Runlet client. It sends code to `https://runlet.codealong.live/execute`; it does not execute code in the Titan machine's local shell.
- `upload-files.py` sends a selected file to the external Catbox service and returns a public URL. Do not use it for private or sensitive files.
- Browser automation requires Python Playwright and a supported browser installation.
- Media inspection and frame extraction require FFmpeg/FFprobe.
- GitHub and Hugging Face functions may need `GITHUB_TOKEN` or `HF_TOKEN` for authenticated access.

### Supporting services

The `services/` package provides helper logic used by the agent, including code analysis, conversation/session context and summaries, language detection, skill registration, token-presence checks, file inspection and structured file edits. The agent layer in `ps/` contains the prompt/skill management, conversation database and enhanced file/safety context used by the runtime.

---

## Skills and custom tools

### Skills

Skills are reusable instruction sets that help the agent approach recurring types of work. Titan can:

- List and search available skills.
- Open a skill to inspect its contents.
- Create, edit, save and delete custom skills.
- Generate a skill from a natural-language description through the agent/model workflow.
- Select skills for a chat when the interface offers the skill selector.

The built-in skill directory is `ps/prompts/skills/`; Web UI-managed skills are persisted in the application's protected data store.

### Tools

Tools are executable Python modules. The Tools settings page lists available tool files and supports viewing, creating, editing, saving and deleting custom tools managed through the Web UI. The tool loader discovers modules under `interpreter/` and exposes their documented public functions to the agent.

Custom Python tool files should include clear usage documentation and callable public functions. Syntax errors are surfaced by the editor/save workflow. A tool can only be used successfully when its imports, dependencies, credentials and execution environment are available.

---

## Project maintenance features

Titan includes four project-maintenance utilities. They may appear as feature cards in the application when the rotating feature selector presents them.

### Time Machine

- Creates a ZIP snapshot of the selected workspace.
- Lists previous snapshots with time, size and file count.
- Restores a selected snapshot into the workspace.
- Automatically creates a safety snapshot before restoring, so the pre-restore state can be recovered.
- Skips symlinks and common generated/dependency folders.
- Current implementation limits: files larger than 25 MB are skipped, a snapshot has a 400 MB aggregate workspace limit, and up to 20 snapshots are retained per workspace.

### Secret Sweep

Scans project files for likely credentials and sensitive-file patterns, such as environment files, private-key filenames and token-like strings. Results identify the file and line where applicable and mask matched text in previews. This is a detection aid, not a guarantee that every secret will be found; rotate exposed credentials and remove them from repository history when necessary.

### Project X-ray

Produces a quick project profile containing:

- File count and total bytes.
- Approximate line counts for supported text files.
- File-extension/language distribution.
- TODO, FIXME, HACK and XXX marker counts.
- Largest files in the workspace.

### Encrypted Backup

Creates a passphrase-protected backup export. The current backup payload includes chat records, project names and saved skills. A passphrase of at least eight characters is required. The backup is encrypted; it is not the same thing as a Time Machine project snapshot or the automatic database backup.

---

## Languages, appearance and accessibility

### UI languages

The supplied source contains **23 language files**:

`af`, `ar`, `ca`, `da`, `de`, `en`, `es`, `es-419`, `fa`, `fi`, `fil`, `fr`, `id`, `it`, `ms`, `nb`, `nl`, `pt-BR`, `pt-PT`, `sq`, `sv`, `sw`, `ur`.

Arabic (`ar`), Persian (`fa`) and Urdu (`ur`) include right-to-left direction metadata. Language selection is discovered from JSON files in `webui/frontend/src/i18/` at build time and served by the web UI.

### Appearance

The appearance controls include:

- Light theme.
- Dark theme.
- System theme preference.
- Font style selection.
- Layout/font options tuned for phone, computer and TV-sized displays where exposed by the interface.

Theme changes can use a circular reveal transition around the selected theme control. The interface also uses animated panel transitions, navigation morphs and motion effects, while respecting the operating system's `prefers-reduced-motion` setting.

### Responsive layouts

The CSS and front-end logic adapt the interface for mobile, tablet and desktop widths, with key responsive thresholds around 700 px and 860 px. Touch-oriented controls, a mobile navigation drawer, reduced-width settings sheets and desktop sidebars/workspace panels are part of the same web application.

The interface also includes a TV/remote input mode with a dedicated remote shortcut set; directional navigation and an OK/select action are used for remote-style navigation. Actual behavior depends on the browser and the input device exposed to it.

### Motion assets

The project ships ten TGS/Lottie animation assets under `webui/static/animations/`:

- `welcome/dark.tgs` and `welcome/light.tgs`
- `loading/dark.tgs` and `loading/light.tgs`
- `think/dark.tgs` and `think/light.tgs`
- `step/dark.tgs` and `step/light.tgs`
- `flow/dark.tgs` and `flow/light.tgs`

These supply animated visual states for the welcome experience, loading, thinking and activity/step presentation. Assets are selected to match the current theme. Motion-reduction preferences are respected by the interface.

---

## Keyboard shortcuts

The desktop shortcut page allows users to customize key combinations, resolve collisions by swapping assignments and restore defaults. The shipped defaults include:

| Action | Default shortcut |
|---|---|
| New chat | `Ctrl + Shift + O` |
| Toggle sidebar | `Ctrl + B` |
| Focus message composer | `Ctrl + /` |
| Stop current run | `Ctrl + .` |
| Search chats | `Ctrl + K` |
| Previous chat | `Alt + ↑` |
| Next chat | `Alt + ↓` |
| Copy last reply | `Ctrl + Shift + C` |
| Copy last code block | `Ctrl + Shift + ;` |
| Attach files | `Ctrl + U` |
| Toggle extended thinking | `Ctrl + Shift + E` |
| Toggle workspace | `Ctrl + Shift + F` |
| Toggle theme | `Ctrl + Shift + L` |
| Open Settings | `Ctrl + ,` |
| Open shortcuts | `Ctrl + Shift + /` |

The send/newline key behavior can also be configured. Browser/OS shortcuts may take precedence over application shortcuts.

---

## Security and data storage

Titan includes several security and privacy measures, but it should still be run with appropriate network isolation and operational care.

### Account and sessions

- The first run requires creation of an administrator account.
- The setup flow asks for an email address and a password of at least eight characters.
- Passwords are hashed with `scrypt`.
- Login failures are rate-limited after repeated attempts.
- The session cookie is HTTP-only and uses `SameSite=Strict`.
- Profile settings allow updating the display name, avatar and password.

### Secret storage and database

Runtime data is stored under `core/Auth/` by default:

| Path | Purpose |
|---|---|
| `core/Auth/titan.db` | SQLite application database |
| `core/Auth/master.key` | Master key used by the application vault |
| `core/Auth/chats/` | Chat storage/data |
| `core/Auth/backups/` | Automatic database backups and migration backups |

Provider credentials and environment values managed through the UI are stored through the encrypted vault rather than written as ordinary plaintext configuration values. The vault uses authenticated encryption (AES-GCM through `cryptography` or the available OpenSSL library). On POSIX systems, private database/key paths are created with restrictive permissions where supported.

Automatic database backups are created on a daily cadence and the database backup folder rotates older copies. The master key is not included in encrypted chat/project exports; protect `master.key` separately and never publish or commit the `core/Auth/` directory.

### Network exposure

The built-in server binds to `0.0.0.0`, not only loopback, so the interface can be reachable from other devices on the same network. The server uses plain HTTP. **Do not expose it directly to the public internet or an untrusted network.** Use a properly secured reverse proxy, TLS, firewall rules and a suitable authentication/network boundary before any remote deployment.

The setup URL contains a one-time setup token while no administrator account exists. Treat that URL as a secret and do not share it.

### Tool and integration safety

- Keep automatic approval disabled unless the workspace, tools and model behavior are trusted.
- Review approval prompts before allowing destructive or external operations.
- External MCP servers and third-party services run outside Titan's own code boundary.
- The remote code sandbox and public file-hosting tool send data outside the local machine.
- Avoid passing API keys, personal files or private source code to services that are not trusted.

---

## Installation and first launch

### Requirements

- Python **3.10 or newer**.
- `requests` for HTTP/provider and helper integrations.
- `cryptography` is recommended for the application's encryption features; OpenSSL/libcrypto may be used as an alternative AES-GCM implementation when available.
- Optional: Python Playwright and a supported browser for browser automation.
- Optional: FFmpeg and FFprobe for media inspection and frame extraction.
- Optional: Node.js/npm for rebuilding the front end or running `npx`-based MCP servers.
- Optional: `uv`/`uvx` for MCP servers distributed through Python tooling.
- A compatible local inference runtime and suitable model files for local GGUF inference.

There is no separate front-end install step required to run the already-built static interface included in this repository. Optional integrations need their own runtime and credentials.

### Start Titan

From the project root — the directory containing `main.py`, `model.py` and `webui/` — run:

```bash
python main.py
```

The launcher starts the Web UI server, performs the engine warm-up call and prints an access URL. On the first run, open the setup URL and create the administrator account. Once the account exists, sign in and go to **Settings → Models & APIs** to connect a provider or set up a supported local model.

To stop the application, interrupt the running Python process (for example, `Ctrl+C` in the terminal).

### Rebuild the front end (optional)

The compiled front end is already included. Only use this workflow when changing the React source:

```bash
cd webui/frontend
npm install
npm run build
```

---

## Configuration

### Environment variables

| Variable | Purpose |
|---|---|
| `DARKPS_WEBUI_PORT` | First port to try for the web server. Default: `8765`. If occupied, Titan tries subsequent ports. |
| `DARKPS_WEBUI=0` | Disable Web UI startup. |
| `DARKPS_WEBUI_OPEN=0` | Do not automatically open the browser. |
| `DarkPs_MODEL` | Override the default model name read by the model registry. |
| `DarkPs_N_CTX` | Local inference context-window setting used by the model runtime. |
| `DarkPs_N_GPU_LAYERS` | Local inference GPU-layer configuration. |
| `DarkPs_TEMPERATURE` | Local inference temperature setting. |
| `HF_TOKEN` | Hugging Face authentication token for gated/private resources. |
| `GITHUB_TOKEN` | GitHub token for authenticated repository operations. |
| `YOUTUBE_API_KEY` | YouTube Data MCP server credential. |
| `BRAVE_API_KEY` | Brave Search MCP server credential. |
| `TITAN_MASTER_KEY_FILE` | Optional override for the master-key file location. |

The Settings → Environment page can manage supported environment values from the UI. Secret values are masked in the interface. Credentials are not included in this README and should never be committed to source control.

### Default model and local runtime

The default model is declared by `м` in `model.py`. The Web UI's model selection writes the chosen default back to that setting. Local model tuning variables are consumed by the runtime; their effectiveness depends on the selected inference backend and hardware.

---

## Developer notes

### Front-end stack

The front end is a React application under `webui/frontend/`. Its source includes the application view, settings, appearance components, localization files and build tooling. A compiled production bundle and static assets are shipped under `webui/static/`.

### Server and agent architecture

- `main.py` is the project launcher and starts the web interface.
- `webui/server.py` implements the HTTP application, authentication gate, JSON routes, static assets and event streaming.
- `webui/engine.py` coordinates agent runs, provider calls, tool invocation, run control and event delivery.
- `webui/chats.py` manages chats, projects, workspace trees and safe file operations.
- `webui/store.py` manages provider/model configuration, skills, tools, local models and environment entries.
- `webui/mcp.py` manages MCP transports, server sessions, tool discovery and result adaptation.
- `webui/features.py` implements the project-maintenance utilities.
- `webui/database.py`, `webui/vault.py` and `webui/crypto.py` provide persistence and protected secret storage.
- `interpreter/` contains dynamically discovered agent tools.
- `ps/` contains the original Ps Agent core modules, prompts, skills and conversation support.
- `services/` contains the supporting analysis, file, context and language utilities.
- `api/` contains provider adapter modules.

### Adding an interpreter tool

A new Python module placed in `interpreter/` can be discovered by the dynamic tool loader. Keep its public API documented and avoid exposing dangerous behavior without an approval boundary.

A simple illustrative pattern is:

```python
"""Usage: call my_function with a short description of the task."""

def my_function(argument: str) -> str:
    """Describe what this function does and what it returns."""
    return f"Received: {argument}"
```

Tool functions should return values the agent can interpret, handle failures clearly and validate every path, URL and external input they receive. Follow the existing modules' conventions when extending the tool interface.

### Adding a provider

Provider configurations can be added from **Settings → Models & APIs** using a supported API style and endpoint. Managed providers are stored by the Web UI and provider adapter modules are written under `api/`. Review custom endpoints and API keys before connecting them.

### Adding a local model

Local model catalogue entries are declared in `model.py` and can also be managed through the Web UI's Local GGUF controls. A repository entry is a model source reference, not an included copy of its weights.

---

## Repository layout

```text
Titan/
├── main.py                     # Launcher
├── model.py                    # Default model and model registries
├── identity.md                 # Project identity and lineage
├── api/                        # Provider adapters
├── core/                       # Core runtime helpers and cache
├── interpreter/                # Dynamically discovered Python tools
├── Logos/                      # DarkPs/Titan identity assets
├── MCP/                        # MCP-related configuration/data
├── Projects/                   # Project workspaces
├── ps/                         # Original Ps Agent core, prompts and skills
├── scripts/                    # Runtime scripts
├── services/                   # Agent helper services
└── webui/
    ├── frontend/               # React source and localization files
    ├── static/                 # Compiled UI, CSS, fonts and animations
    ├── server.py               # HTTP server and API routes
    ├── engine.py               # Agent run orchestration
    ├── chats.py                # Chats, projects and workspace functions
    ├── store.py                # Provider/model/tool/skill configuration
    ├── mcp.py                  # MCP server manager
    ├── features.py              # Snapshot, scan, X-ray and backup tools
    ├── database.py              # SQLite persistence
    ├── vault.py                 # Encrypted secret vault
    └── LICENSE                  # Web UI license
```

Runtime data under `core/Auth/` is created when the app initializes and should be treated as private application data, not source code.

---

## Known implementation notes

These details are included to avoid carrying forward inaccurate claims from an older README:

1. **No official numbered Titan version is established in the supplied project identity.** Ps Agent v1–v4 are the previous terminal generations; Titan is the web-based evolution.
2. **The source contains 23 localization JSON files**, not 32.
3. **The sign-in screen says 30 days**, while the backend session expiry constant is currently set to 400 days and is refreshed while a valid session is active. Treat the source implementation as the technical behavior until the mismatch is reconciled in code/UI.
4. **The demo videos are simulated UI tours.** Their chat stream, content and tool outputs are sample data; they are not a live inference or integration test.
5. **Local model catalogue entries are not model weights.** The models still need to be downloaded and run through a compatible local inference backend.
6. **External features require external setup.** Provider APIs, MCP servers, Playwright browsers, FFmpeg, GitHub/Hugging Face authentication, remote sandbox execution and file-hosting integrations are not guaranteed to be available just because the corresponding menu or tool exists.
7. **The Web UI and core agent have different licenses.** Read both license files before redistribution or commercial use.

---

## Licensing

The supplied project uses **two different licenses**. The correct license depends on which part of the repository is being used.

| Component | Location | License |
|---|---|---|
| Core agent and project files outside `webui/` | `main.py`, `core/`, `interpreter/`, `api/`, `services/`, `ps/`, `MCP/`, etc. | Apache License 2.0 (`LICENSE`) |
| Web application | `webui/`, including its backend, React source, compiled bundle and assets | DarkPs NonCommercial License 1.0 (`webui/LICENSE`) |

The core Apache 2.0 license permits use, modification and redistribution subject to its terms. The Web UI license is a separate non-commercial license with attribution requirements; it does not grant commercial-use rights. The supplied license states that commercial use of the Web UI requires separate written permission from **DarkPs / FanuonAI**.

Bundled third-party libraries, fonts, icons and other assets may have their own licenses. Retain the relevant notices and review `LICENSE` and `webui/LICENSE` before copying, modifying, publishing or deploying any part of the project.

---

**Titan — the web-based evolution of Ps Agent.**  
Developed and maintained by **DarkPs** · [dark.ps](https://dark.ps)
