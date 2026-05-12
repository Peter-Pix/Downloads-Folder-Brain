-- schema.sql
-- Database schema for Downloads Folder Brain

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT 1
);

CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_name TEXT NOT NULL,
    new_name TEXT NOT NULL,
    original_path TEXT NOT NULL,
    current_path TEXT NOT NULL,
    category_id INTEGER,
    summary TEXT,
    tags TEXT, -- Stored as JSON array
    file_hash TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    processed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(category_id) REFERENCES categories(id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id INTEGER,
    action_type TEXT NOT NULL, -- 'rename', 'move', 'tag', 'delete'
    original_value TEXT,
    new_value TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(file_id) REFERENCES files(id)
);

-- Note: We will use sqlite-vec for vector search.
-- We keep a separate conceptual table for embeddings mapped to the file_id.
-- Assuming 384 dimensions for standard small embedding models like all-MiniLM-L6-v2 or via Ollama.
CREATE VIRTUAL TABLE IF NOT EXISTS vec_files USING vec0(
    file_id INTEGER PRIMARY KEY,
    embedding float[384] 
);
