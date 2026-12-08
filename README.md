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

Titan is not just a static chat page. Its Web UI combines project and conversation navigation, a live agent workspace, model/provider configuration, per-chat controls, MCP management, editable skills and tools, workspace file previews, long-term Memory, profile and appearance settings, response Feedback, and project-maintenance utilities.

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
| Interface | Responsive PC/mobile/TV layouts, light/dark/system themes, optional Ui Glass styling, multilingual UI, profile and Memory settings, and Lottie/TGS animations |
| Response feedback | Per-reply thumbs-up/down, reason tags and optional comments sent to the configured external Feedback service |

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

The application is organized around three connected areas:

1. **Navigation sidebar** — Titan identity, New chat, the chat list, project navigation, Archived chats, chat search and the Settings entry point. Chat lists can be organized into Starred and Recent groups.
2. **Conversation area** — the welcome view or active message thread, current chat title, model and effort controls, composer, attachment actions and response actions.
3. **Workspace panel** — a separate view of the selected project's file tree, file details and previews. It can be opened or hidden without leaving the conversation.

The sidebar can be collapsed on desktop and becomes a navigation drawer on narrow/touch layouts. The workspace and settings panels adapt to the available screen size. The front end detects PC, touch and TV-style environments and adjusts navigation and controls accordingly.

### Navigation and conversation history

- Start a conversation with **New chat** and browse active or **Archived** conversations.
- Search the chat list and browse Starred and Recent groups.
- Use a chat's menu to star/unstar it, rename it, export the conversation as Markdown, archive/unarchive it or delete it.
- Associate chats with projects and switch between project workspaces using the Projects navigation and project switcher.
- Project navigation includes project search and access to the current project's files.
- The account area opens the profile/settings experience. The profile view supports a display name, a custom avatar image or generated avatar, password changes and logout; the account email is displayed as read-only.

### Settings and appearance

The main Settings sections in the supplied front end are:

| Section | What it controls |
|---|---|
| **Profile** | Display name, avatar, read-only account email, password change and logout |
| **General** | Default model, new-chat Auto-approve and Extended thinking defaults, default effort (Low/Medium/High), system overview/checks, engine warm-up and the Ui Glass toggle |
| **Models & APIs** | Provider presets and custom connections, API keys, model synchronization/testing, default model, local GGUF downloads and API Builder |
| **MCP** | Ready-made and custom MCP servers, connection status, server identity and discovered tool counts |
| **Skills** | Search, create, edit, generate and delete reusable agent instructions |
| **Tools** | Search, create, edit, generate and delete custom Python tool modules |
| **Environment** | View, set and remove environment values; secret values are masked in the interface |
| **Memory** | Enable/disable long-term memory and add, edit or delete saved items |
| **Shortcuts / Remote** | Editable desktop shortcuts or TV remote-button mappings, according to detected device mode |

Appearance controls are integrated into the Settings navigation/profile experience rather than exposed as a separate main tab. They provide Light, Dark and System color modes, a font choice between Titan's default fonts and the device's system font, and a searchable language picker. On touch-oriented layouts, settings are presented in a mobile sheet; desktop and TV layouts expose their corresponding navigation and shortcut controls.

The Memory feature is database-backed and can hold up to 200 items. When enabled, the agent can save durable, non-sensitive details through its Memory tool; users can review, edit and delete saved entries or turn Memory off. Each memory text is limited to 500 characters and each topic to 60 characters. The memory validator rejects text that appears to contain passwords, API keys, secrets or tokens; Memory should not be used as a credential store.

## Chat and agent controls

### Message composer

The composer is the main entry point for instructions and attachments. Depending on the current device and browser, it supports:

- Multiline text entry (maximum message length: 40,000 characters) with a configurable send/newline shortcut.
- File and image selection, drag-and-drop, clipboard file pasting and camera capture where the browser grants camera access.
- Multiple attachments (up to 12 per request). The server rejects empty files and individual uploads larger than **4.5 MB**; executable formats such as `.exe`, `.dll`, `.msi`, `.scr`, `.com`, `.bat`, `.cmd`, `.vbs`, `.jar` and `.apk` are blocked by the client.
- A preview/removal flow for pending attachments. Large pasted text (over 2,500 characters or 40 lines) is represented as a local pasted-text attachment preview instead of being inserted as a very long composer value.
- Browser speech-to-text through the native Speech Recognition API when the browser supports it. This is voice input/transcription, not an audio-generation feature; browser support and a secure context (HTTPS or localhost) are required.

The model menu groups models by provider. Depending on the selected model, it can expose model-specific effort levels. **Extended thinking** is a separate on/off control. The composer menu also provides access to camera/photos/files, per-chat Skills and Auto-approve controls, a thinking toggle and an MCP status/quick view. New-chat defaults are configurable in General settings, while settings for an existing chat are stored with that chat.

When an agent run is active, the composer changes to an **Add to the task** workflow. A user can send a steering instruction to the active task, queue follow-up text, choose to send it immediately where offered, or stop the run.

### Streaming and activity display

Agent runs stream their activity into the active conversation. The UI can present:

- Thinking/progress and step/activity blocks, with collapsible details.
- Tool cards showing the tool name, arguments, output, status and duration.
- Approval requests and questions that need a user decision or answer.
- Source links/citations and a sources panel when the run returns them.
- Files created or changed by the run, with file actions such as opening, copying or downloading where supported.
- Run status, token estimates and error/connection status.

Users can stop a run. They can also send instructions while a run is in progress where the agent's run state supports steering. Editing a previous user message truncates the later portion of that conversation before resubmitting; the latest assistant response can be regenerated or retried.

### Tool approvals

Operations that require permission can pause and present an approval card. The user can deny, allow once or use the available **Always allow** option for supported actions. A per-chat **Auto-approve** setting can run commands without asking; General settings controls its default for new chats. Automatic approval should only be enabled for trusted models, tools and workspaces.

### Response rendering and actions

Assistant replies support formatted Markdown, syntax-highlighted code blocks, copy actions, citations/sources, expandable activity details and file-result cards. Normal assistant messages also show a Feedback control (see below). Chat menus provide Markdown export independently of individual message actions.

### Feedback on assistant replies

The supplied Web UI adds thumbs-up and thumbs-down controls beneath normal assistant replies. Failed/error messages are excluded. Selecting a rating opens a small feedback panel:

- Positive reasons: **Accurate**, **Helpful**, **Clear and well written**, and **Followed my instructions**.
- Negative reasons: **Inaccurate**, **Not helpful**, **Didn't follow instructions**, **Too long**, and **Bug or broken output**.
- An optional free-text comment (maximum 1,500 characters) can be submitted with the selected reasons.

A successful submission displays a confirmation and records a per-reply marker in the browser's local storage to prevent duplicate submissions from that browser. A failed submission can be retried. **Feedback is sent to an external service, not stored by a local Titan feedback API.** By default, `feedback.js` posts to `http(s)://dark.ps:9102/feedback/Titan` (HTTP or HTTPS follows the page's scheme); the page can override the target using `window.PS_FEEDBACK_URL`. The submitted payload includes the rating, selected reasons, optional comment, model name, chat ID, interface language and an excerpt of the assistant reply (up to 600 characters). Use the feedback controls only when you are comfortable sending that information to the configured service.

## Projects and workspace

### Projects

A project groups a workspace folder with its related conversations. The Projects navigation and switcher support creating, selecting, searching, renaming and deleting projects. Chats can be assigned to a project, and the workspace panel follows the selected project. Project deletion uses a confirmation flow and can remove the associated project files; review that choice before confirming.

### Workspace file panel

The workspace panel is a file-management and inspection surface for the active project. It supports:

- Browsing a nested file/folder tree, searching the visible listing and refreshing it.
- Opening supported text, Markdown and source-code files; code previews include line numbers and syntax formatting.
- Previewing images and showing basic metadata for files that cannot be rendered as text.
- Copying file information/content, downloading, sharing or deleting selected files where supported by the current file view.
- Uploading files into the workspace; project uploads are stored under the project's `uploads/` directory.

The server validates paths and confines file operations to the selected workspace. The listing excludes common generated/dependency folders such as `.git`, `node_modules`, `__pycache__`, `.venv`, `venv`, `.idea`, `.vscode` and `.darkps`. The current file tree is capped at 1,500 entries, text reads are capped at 400,000 bytes, and individual uploaded files are capped at **4.5 MB**. The HTTP request body limit is **8 MB**.

The panel is not a full desktop IDE. The agent's ability to inspect or change files also depends on the tools, runtime and approval settings available to the active chat.

## Models and API providers

Titan separates the model list from provider implementations. The project includes a model registry in `model.py`, while the Web UI provides the screens for connecting providers, refreshing models and choosing a default.

### Provider types

The Web UI's built-in provider presets include:

| Provider | API style / endpoint type |
|---|---|
| FanuonAI | FanuonAI API (`https://api.halagpt.ps/v1`) |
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
| Custom | User-supplied OpenAI-compatible or Anthropic-style API URL |

The provider interface displays connected providers and their registered models. Users can add a preset or custom provider, enter an endpoint and key where required, edit a key, refresh/synchronize available models, test a model, mark a default model or remove a provider and its associated model entries. API key values are masked in the interface. The Custom provider can use a supported OpenAI-style or Anthropic-style API format.

The current `model.py` registry includes `glm-4.7-flash` and `glm-5.2` through the bundled `Cloudflare` provider adapter. The default model variable is `м` in `model.py`; the Web UI updates that value when a new default is selected.

### Local GGUF models

The Models & APIs screen includes controls for browsing a Hugging Face model repository, listing available files, starting a GGUF download, tracking download progress and removing a downloaded model from the local registry (with the available file-removal choice). Downloaded files are stored in the local model cache and can then appear as local choices when supported by the configured runtime.

The catalogue in the supplied source includes these entries:

- `iceAI` — `bartowski/darkps_ice-AI-GGUF`
- `deepseek-v4-flash` — `ivanfioravanti/deepseek-v4-gguf`
- `qwen3.6-35b` — `mudler/Qwen3.6-35B-A3B-NVFP4-GGUF`
- `DeepSeek-r1` — `lmstudio-community/DeepSeek-R1-Distill-Qwen-32B-GGUF`
- `DeepSeek-v3` — `gghfez/DeepSeek-V3-0324-Opus3-Styletune-GGUF`

These entries identify downloadable model repositories; model weights are **not bundled** in this source archive. A model must be downloaded and supported by the available local inference runtime before it can be used. Local inference also depends on the host's hardware and installed dependencies.

### API Builder

The Models & APIs page includes an API Builder workflow. It accepts a `curl` request and optional notes, starts a guided agent workflow to inspect/test the request and can generate a provider adapter and model-registration entries. The generated provider/module and registration details are validated by the workflow, but generated code and credentials should still be reviewed before use.

### Modalities

Model capabilities can be represented as image, audio and video modalities in the model settings. The interface can expose modality controls per model. MCP content adapters may make some media available to a text-only model by saving an asset and passing a textual description/reference; this does not make every model natively multimodal.

## MCP integrations

The Web UI includes a Model Context Protocol (MCP) manager. It can add servers from the built-in catalogue or accept a custom server definition. Once connected and ready, the server's discovered tools can be offered to the agent. The interface reports live connection state and the number of tools discovered; a quick MCP view is also available from the chat controls.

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

Catalogue entries may be unavailable until the required runtime is installed. Entries that require credentials must be configured before their external service can be used.

### Custom MCP servers

The MCP settings page supports:

- **stdio** servers configured with a local command, arguments and environment variables.
- **HTTP-based** servers configured with a URL and request headers, including the supported streamable HTTP flow and legacy SSE fallback.
- Editing and deleting saved definitions.
- Live connection state, reported server identity, discovered tool counts and server errors.

The manager initializes MCP sessions, discovers tool definitions and adapts tool results for the agent. MCP servers are external processes or services. Adding a server does not guarantee that it will start; its command, runtime, dependencies, network access, URL and credentials must all be valid.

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

Skills are reusable instruction sets that help the agent approach recurring types of work. The Web UI Skills editor supports searching/listing, opening, creating, editing, generating and deleting skills. The Generate workflow can create a draft from a natural-language description using the selected/default model. Skills can be selected for an individual chat through the chat controls.

The built-in skill directory is `ps/prompts/skills/`; Web UI-managed custom skills are persisted in the application's data store.

### Tools

Tools are executable Python modules. The Web UI Tools editor supports searching/listing available tool files, opening, creating, editing, generating and deleting custom tools. The Generate workflow can draft a tool from a natural-language description. The save/editor workflow performs syntax-oriented validation and can surface warnings, but it cannot guarantee that every import, dependency, credential or runtime requirement will be available when the tool runs.

The tool loader discovers modules under `interpreter/` and exposes their documented public functions to the agent. Custom Python tool files should include clear usage documentation, validate external inputs and avoid exposing destructive behavior without a suitable approval boundary.

## Project maintenance features

The Web UI includes four project-maintenance utilities. The feature selector may surface these as cards in the application; they are not necessarily displayed on every visit.

### Time Machine

- Creates ZIP snapshots of the selected workspace.
- Lists snapshots with timestamp, size and file count.
- Restores a selected snapshot into the workspace and automatically creates a safety snapshot immediately before restoring.
- Skips symlinks and common generated/dependency folders.
- Current limits: individual files larger than 25 MB are skipped, a workspace snapshot has a 400 MB aggregate limit, and up to 20 snapshots are retained per workspace.

### Secret Sweep

Scans workspace files for likely credential patterns and sensitive filenames such as `.env`, private-key files, `.pem`, `.p12`, `credentials` and token-like strings. Results identify a file and line where applicable and mask the matched value in the preview. The current scan examines at most 6,000 files, skips text files larger than 1.5 MB, ignores very long lines and returns at most 300 findings. This is a detection aid, not a guarantee that every secret will be found; rotate exposed credentials and remove them from repository history when necessary.

### Project X-ray

Produces a quick project profile containing file count, total bytes, approximate line counts for supported text files, TODO/FIXME/HACK/XXX marker counts, file-extension statistics (up to the eight most significant entries) and the five largest files.

### Encrypted Backup

Creates a passphrase-protected `.ptbk` export. A passphrase of at least eight characters is required. The current payload includes active and archived chat records, project names and saved skills. It does **not** include a full copy of project workspace files, provider credentials, environment secrets or downloaded model weights; use Time Machine or a separate secure backup process for workspace files. The master key is not bundled into this export.

## Languages, appearance and accessibility

### UI languages

The supplied source contains **23 language files**:

`af`, `ar`, `ca`, `da`, `de`, `en`, `es-419`, `es`, `fa`, `fi`, `fil`, `fr`, `id`, `it`, `ms`, `nb`, `nl`, `pt-BR`, `pt-PT`, `sq`, `sv`, `sw`, `ur`.

Arabic (`ar`), Persian (`fa`) and Urdu (`ur`) include right-to-left direction metadata. The language picker is searchable and loads the matching localization data from `webui/frontend/src/i18/`. The feedback panel also attempts to load translated labels for the selected interface language.

### Appearance

The appearance controls include:

- Light, Dark and System color modes.
- A font choice between Titan's default bundled font set and the detected device/system font (computer, phone or TV context).
- The optional **Ui Glass** styling toggle in General settings, backed by the separately bundled Glass stylesheet and extras script.

Theme changes can use a circular reveal transition around the selected theme control. The interface also uses animated panel transitions, navigation morphs and motion effects, while respecting the operating system's `prefers-reduced-motion` setting.

### Responsive layouts and device modes

The front end detects PC, touch-oriented and TV/remote environments. Mobile/touch layouts use a navigation drawer and settings sheet; desktop layouts use sidebar and workspace panels; TV mode exposes remote-button mapping and remote-friendly focus navigation. Actual remote behavior depends on the browser and input device.

### Motion assets

The project ships ten TGS/Lottie animation assets under `webui/static/animations/`:

- `welcome/dark.tgs` and `welcome/light.tgs`
- `loading/dark.tgs` and `loading/light.tgs`
- `think/dark.tgs` and `think/light.tgs`
- `step/dark.tgs` and `step/light.tgs`
- `flow/dark.tgs` and `flow/light.tgs`

These supply animated visual states for the welcome experience, loading, thinking and activity/step presentation. Assets are selected to match the current theme. Motion-reduction preferences are respected by the interface.

## Keyboard shortcuts

The desktop shortcut page allows users to customize key combinations, resolve collisions by swapping assignments and restore defaults. `Mod` means **Ctrl** on Windows/Linux and **Command (⌘)** on macOS. The shipped desktop defaults include:

| Action | Default shortcut |
|---|---|
| Send message | `Enter` |
| Insert new line | `Shift + Enter` |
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

Users can change the send/newline behavior so `Ctrl/Command + Enter` sends and `Enter` inserts a newline. Browser/OS shortcuts may take precedence over application shortcuts. TV mode has a separate remote mapping; its shipped defaults map Red to New chat, Green to the sidebar, Yellow to the composer and Blue to Stop. Directional keys and OK/select remain reserved for screen navigation.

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

The Web UI's **Memory** entries are stored in the application database and can be viewed, edited, deleted or disabled in Settings. The memory input validator rejects content that appears to contain passwords, API keys, secrets or tokens. The separate **Feedback** widget is not stored in this database: it sends the reply rating, selected reasons, optional comment, model, chat ID, language and a short assistant-reply excerpt to the configured external Feedback endpoint. The browser stores only a local per-reply marker after a successful submission.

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

The compiled front end is already included in `webui/static/`, so Node.js/npm is not needed just to run the supplied UI. A normal source rebuild uses:

```bash
cd webui/frontend
npm install
npm run build
```

**Source snapshot caveat:** in this supplied archive, `frontend/src/App.jsx` imports `./Viewer` and `./lib/back`, but neither corresponding source module is present under `frontend/src/`. The prebuilt static assets are included; however, this exact source snapshot is incomplete for a fresh React rebuild until those modules are restored.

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

The front end is a React application under `webui/frontend/`, with the main chat application, Settings, Appearance, localization JSON, UI utility modules and layered CSS. `frontend/build.mjs` bundles the React source and CSS. The production assets are shipped under `webui/static/` as `app.js`, `app.css`, `app-glass.css`, `extras.js`, fonts, logo and animations. The independent Feedback widget is shipped as `feedback.js` plus `feedback.css` and is loaded by the server shell alongside the main bundle.

### Server and agent architecture

- `main.py` is the project launcher and starts the web interface.
- `webui/server.py` implements the HTTP application, authentication gate, JSON routes, static assets and event streaming.
- `webui/engine.py` coordinates agent runs, provider calls, tool invocation, run control and event delivery.
- `webui/chats.py` manages chats, projects, workspace trees and safe file operations.
- `webui/store.py` manages provider/model configuration, skills, tools, local models and environment entries.
- `webui/mcp.py` manages MCP transports, server sessions, tool discovery and result adaptation.
- `webui/features.py` implements Time Machine, Secret Sweep, Project X-ray and Encrypted Backup.
- `webui/memory.py` implements user-managed long-term Memory and secret-pattern validation.
- `webui/doctor.py` provides environment/installation checks.
- `webui/database.py`, `webui/vault.py` and `webui/crypto.py` provide persistence and protected secret storage.
- `webui/static/feedback.js` and `feedback.css` implement the reply-rating panel; the browser posts its data to the configured external Feedback service rather than a local `/api/feedback` route.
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
    ├── frontend/
    │   ├── src/                # React app, Settings, Appearance, libraries and CSS
    │   ├── src/i18/            # 23 localization JSON files
    │   ├── build.mjs            # Production JS/CSS build script
    │   └── package.json        # Front-end build dependencies
    ├── static/
    │   ├── app.js              # Compiled React application
    │   ├── app.css             # Main compiled stylesheet
    │   ├── app-glass.css       # Optional Glass stylesheet
    │   ├── extras.js           # Optional UI effects
    │   ├── feedback.js         # Per-reply external Feedback widget
    │   ├── feedback.css        # Feedback widget styles
    │   ├── fonts/              # Bundled font files
    │   ├── animations/         # TGS/Lottie motion assets
    │   └── titan-logo.svg      # App icon/logo
    ├── server.py               # HTTP server, auth gate, API and static assets
    ├── engine.py               # Agent run orchestration and streaming
    ├── chats.py                # Chats, projects and workspace functions
    ├── store.py                # Provider/model/tool/skill configuration
    ├── backends.py             # Provider backend implementations
    ├── builder.py              # API Builder workflow
    ├── mcp.py                  # MCP server manager
    ├── memory.py               # Long-term Memory functions
    ├── features.py             # Snapshot, scan, X-ray and backup tools
    ├── database.py              # SQLite persistence
    ├── vault.py                 # Encrypted secret vault
    ├── auth.py                  # Account and session handling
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
