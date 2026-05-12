# Architecture Decisions

## Zero-Cloud / Local-First
We chose to execute all AI models locally using Ollama to ensure complete data privacy. The primary targets are M-series Macs which have specialized Neural Engines and unified memory, allowing 3B parameter models to run extremely efficiently.

## Two-Tier Application
To prevent the main macOS UI thread from blocking during computationally expensive AI processes, we divided the application into:
1. **Python Daemon**: Responsible for `watchdog` hooks on the file system, document text extraction (via `Quartz`/`PDFKit`), SQLite Database interactions, and AI Model wrapping.
2. **SwiftUI Frontend**: A lightweight, native interface executing zero heavy-lifting. It communicates with the Python daemon via REST.

## Error Handling & Resilience
- **SQLite Audit Log**: Every destructive or transformative action (moves, renames) is stored in `audit_log`. The SwiftUI app accesses the `/undo/{file_id}` endpoint to reverse operations safely.
- **Trash Over Deletion**: The system uses `send2trash` so files are never permanently "rm"-ed.

## Vector Search
`sqlite-vec` provides an excellent, dependency-free method of storing local embeddings (Ollama natively computes them) alongside the metadata.
