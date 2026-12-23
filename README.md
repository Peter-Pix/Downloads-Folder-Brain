# Downloads Folder Brain

A local-first AI file manager for macOS. Your `~/Downloads` folder organizes itself — files get renamed into something human, sorted into `~/Downloads/Brain/<Category>/`, tagged with native Finder tags, and embedded for natural-language search. Nothing ever leaves the machine: no cloud, no accounts, no telemetry.

> **Status:** working MVP. The Python daemon is complete and runs end to end; the SwiftUI frontend is a thin shell over its REST API. Expect rough edges in the UI, not in the daemon.

## What it does

| Capability | What actually happens | Where |
|---|---|---|
| **Auto-renaming** | `IMG_1234.png` → a descriptive name derived from the file's content | `daemon/file_ops.py`, `ai_engine.py` |
| **Auto-categorizing** | File is moved to `~/Downloads/Brain/<Category>/`, category comes from the model | `process_and_file_document`, `categories` table |
| **Native Finder tags** | Tags written to macOS extended attributes (`osxmetadata`) | `apply_macos_tags` |
| **Semantic search** | `sqlite-vec` embeddings, natural-language query over every processed file | `/search`, `generate_embedding` |
| **Undo** | Every move and rename is logged in SQLite; any action is reversible | `audit_log`, `POST /undo/{file_id}` |

Text extraction handles PDFs and documents through Quartz/PDFKit, so the model sees content, not just a filename.

## How it works

Two processes, deliberately separated so the UI never blocks on inference:

- **Python daemon** (`daemon/`, FastAPI on `127.0.0.1:4444`) — a `watchdog` observer on `~/Downloads`, text extraction, Ollama calls, SQLite + `sqlite-vec`, and all destructive file operations. Every one of them is logged.
- **SwiftUI app** (`frontend/`, macOS 14+) — native UI, zero heavy lifting, talks to the daemon over REST.

The design rationale — why local-only, why two tiers, how errors and undo are handled — is in [`docs/architecture.md`](docs/architecture.md).

## Requirements

- macOS 14 or newer, Xcode (to build the app)
- Python 3.11+
- [Ollama](https://ollama.com/download) running locally
- 8 GB RAM is enough — the default model is a 3B, chosen to fit an M-series Air

## Setup

### 1. Install the daemon

```bash
cd daemon
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Pull the models

```bash
cd models
./pull_models.sh
```

That pulls two models: `llama3.2:3b` for analysis and `nomic-embed-text` for embeddings. Both run on Apple Silicon; the script warns if Ollama isn't installed.

### 3. Run the daemon

```bash
cd daemon
python main.py
```

It listens on `http://127.0.0.1:4444` and starts watching `~/Downloads`. `GET /health` tells you whether Ollama is reachable.

### 4. Build the app

Open `frontend/DownloadsBrainApp.swift` in Xcode, set the destination to *My Mac*, and run. Or just use the daemon's REST API directly — `/files`, `/files/{id}`, `/search`, `/undo/{file_id}`.

## Configuration

| What | Where | Default |
|---|---|---|
| Ollama endpoint | `daemon/ai_engine.py` → `OLLAMA_URL` | `http://localhost:11434` |
| Model | `daemon/ai_engine.py` → `MODEL_NAME` | `llama3.2:3b` |
| Watched folder | `daemon/watcher.py` → `start_watcher(path=…)` | `~/Downloads` |
| Destination | `daemon/watcher.py` → `brain_folder` | `~/Downloads/Brain` |

## Repo layout

```
daemon/      FastAPI service — watcher, AI engine, SQLite, file operations
frontend/    SwiftUI app — thin native client over the REST API
models/      pull_models.sh
docs/        architecture decisions
```

> **Where the old browser prototype went:** it used to sit in `src/` with its own
> `package.json` and `vite.config.ts` — a React + Gemini sketch from before the daemon
> existed, i.e. the exact opposite of the premise here. It now lives in
> [Peter-Pix/downloads-folder-brain-prototype](https://github.com/Peter-Pix/downloads-folder-brain-prototype),
> archived and unmaintained. This repo contains only the product: `daemon/` + `frontend/`.

## Limitations

- **macOS only.** Finder tags and Quartz text extraction are platform features.
- **The model is small on purpose.** A 3B model renames and categorizes well and summarizes adequately; it is not a research assistant.
- **The SwiftUI app is minimal.** Sidebar, file list and detail view. The daemon has more surface than the UI exposes.
- **Deletes go to Trash**, never to oblivion — and every action is undoable through the audit log.

## License

MIT © 2026 Petr Piskáček — see [LICENSE](LICENSE).
