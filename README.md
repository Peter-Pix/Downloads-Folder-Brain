# Downloads Folder Brain

A local-first, privacy-focused macOS AI File Manager.

## Architecture

* **Frontend**: SwiftUI (macOS 14+) native application
* **Daemon**: Python 3.11+ FastAPI background service
* **AI Engine**: Local Ollama (llama3.2:3b / phi3:mini)
* **Database**: SQLite3 with `sqlite-vec` for semantic search

## Setup Instructions

### 1. Install Dependencies

You'll need Python 3.11+ and Xcode installed.

```bash
# Start the daemon
cd daemon
pip install -r requirements.txt

# You may need to install ollama: https://ollama.com/download
```

### 2. Pull AI Models

```bash
cd models
./pull_models.sh
```

### 3. Run the Daemon

```bash
cd daemon
python main.py
```

*The daemon will run on `http://127.0.0.1:4444` and monitor your `~/Downloads` folder.*

### 4. Build the macOS App

Open `frontend/DownloadsBrainApp.swift` in Xcode.
Set the destination to My Mac and run the project.

## Capabilities

1. **Auto-Renaming**: Opaque names (IMG_123.png) become human-readable context names.
2. **Auto-Categorizing**: Moves to `~/Downloads/Brain/<Category>/`.
3. **AI Tagging & Summarizing**: Extracts text from PDFs/Documents and tags via macOS Native Tags.
4. **Semantic Search**: Natural language search query for your downloads.
5. **Undo**: Full SQLite-backed undo system (Action -> Undo).
