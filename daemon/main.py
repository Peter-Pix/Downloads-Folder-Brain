import logging
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
import uvicorn
from contextlib import asynccontextmanager
from typing import List, Optional

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize DB and Start Watcher
    logger.info("Initializing Database...")
    try:
        from database import init_db
        init_db()
    except Exception as e:
        logger.error(f"Error initializing DB during startup: {str(e)}")
        # We might not want to crash the whole app just yet if DB fails, or maybe we do.
        # For MVP, we'll log it.
        
    logger.info("Starting file watcher on ~/Downloads...")
    try:
        from watcher import start_watcher
        start_watcher()
    except Exception as e:
        logger.error(f"Error starting file watcher: {str(e)}")
        
    yield
    # Shutdown: Stop Watcher
    logger.info("Stopping file watcher...")
    try:
        from watcher import stop_watcher
        stop_watcher()
    except Exception as e:
        logger.error(f"Error stopping file watcher: {str(e)}")


app = FastAPI(title="Downloads Folder Brain Daemon", lifespan=lifespan)

# --- Models ---
class SearchRequest(BaseModel):
    query: str
    limit: Optional[int] = 10

class FileResponse(BaseModel):
    id: int
    original_name: str
    new_name: str
    current_path: str
    category_id: Optional[int]
    summary: Optional[str]
    tags: Optional[List[str]]

# --- Routes ---
@app.get("/health")
async def health_check():
    """Health check endpoint for the frontend to verify daemon is running."""
    try:
        # Check if Ollama is running
        from ai_engine import check_ollama
        ollama_status = check_ollama()
        
        return {
            "status": "ok", 
            "service": "downloads-folder-brain",
            "ai_engine_running": ollama_status
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during health check.")

@app.get("/files", response_model=List[FileResponse])
async def list_files(limit: int = 50, offset: int = 0):
    """List recently processed files."""
    try:
        from database import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            '''
            SELECT id, original_name, new_name, current_path, category_id, summary, tags
            FROM files
            ORDER BY processed_at DESC
            LIMIT ? OFFSET ?
            ''',
            (limit, offset)
        )
        rows = cursor.fetchall()
        
        results = []
        for row in rows:
            import json
            tags = []
            try:
                tags = json.loads(row['tags']) if row['tags'] else []
            except:
                pass
            
            results.append({
                "id": row['id'],
                "original_name": row['original_name'],
                "new_name": row['new_name'],
                "current_path": row['current_path'],
                "category_id": row['category_id'],
                "summary": row['summary'],
                "tags": tags
            })
        return results
    except Exception as e:
        logger.error(f"Error fetching files list: {str(e)}")
        raise HTTPException(status_code=500, detail="Database error while fetching files")
    finally:
        if 'conn' in locals() and conn:
            conn.close()

@app.get("/files/{file_id}", response_model=FileResponse)
async def get_file(file_id: int):
    """Get details for a specific file."""
    try:
        from database import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            '''
            SELECT id, original_name, new_name, current_path, category_id, summary, tags
            FROM files
            WHERE id = ?
            ''',
            (file_id,)
        )
        row = cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="File not found")
            
        import json
        tags = []
        try:
            tags = json.loads(row['tags']) if row['tags'] else []
        except:
            pass
            
        return {
            "id": row['id'],
            "original_name": row['original_name'],
            "new_name": row['new_name'],
            "current_path": row['current_path'],
            "category_id": row['category_id'],
            "summary": row['summary'],
            "tags": tags
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching file {file_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Database error while fetching file details")
    finally:
        if 'conn' in locals() and conn:
            conn.close()

@app.post("/search")
async def semantic_search(request: SearchRequest):
    """
    Perform semantic search over file summaries and names.
    Expects natural language queries.
    """
    try:
        from ai_engine import generate_embedding
        
        # 1. Embed `request.query` using Ollama
        query_embedding = generate_embedding(request.query)
        if not query_embedding:
            raise ValueError("Failed to generate embedding for query")

        # 2. Query `vec_files` using sqlite-vec
        from database import get_db_connection
        import struct
        import json
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Pack the float list into bytes
        query_embedding_bytes = struct.pack(f"<{len(query_embedding)}f", *query_embedding)
        
        # Make sure the extension is enabled for this connection if it wasn't already by init
        try:
            import sqlite_vec
            conn.enable_load_extension(True)
            sqlite_vec.load(conn)
            conn.enable_load_extension(False)
        except Exception as e:
            logger.warning(f"Could not load sqlite_vec for search connection: {e}")
        
        # We join the virtual vec table with our files table
        # We retrieve the top `request.limit` files by cosine distance
        cursor.execute(
            '''
            SELECT 
                f.id, f.original_name, f.new_name, f.current_path, 
                f.category_id, f.summary, f.tags,
                vec_distance_cosine(v.embedding, ?) AS distance
            FROM vec_files v
            JOIN files f ON v.file_id = f.id
            ORDER BY distance ASC
            LIMIT ?
            ''',
            (query_embedding_bytes, request.limit)
        )
        
        rows = cursor.fetchall()
        
        results = []
        for row in rows:
            tags = []
            try:
                tags = json.loads(row['tags']) if row['tags'] else []
            except:
                pass
            
            results.append({
                "id": row['id'],
                "original_name": row['original_name'],
                "new_name": row['new_name'],
                "current_path": row['current_path'],
                "category_id": row['category_id'],
                "summary": row['summary'],
                "tags": tags,
                "distance": row['distance']
            })
            
        return {"results": results, "query": request.query}
    except ValueError as ve:
        logger.warning(f"Semantic search embedding failure: {str(ve)}")
        raise HTTPException(status_code=503, detail="AI engine is temporarily unavailable.")
    except Exception as e:
        logger.error(f"Error performing semantic search: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error during semantic search")
    finally:
        if 'conn' in locals() and conn:
            conn.close()

@app.post("/undo/{file_id}")
async def undo_action(file_id: int):
    """
    Reverses the last action (rename/move) for a given file
    by looking up the audit_log.
    """
    try:
        from database import get_db_connection
        from file_ops import undo_last_action
        conn = get_db_connection()
        
        success = undo_last_action(conn, file_id)
        if success:
            return {"status": "success", "message": f"Action reversed for file {file_id}"}
        else:
            raise HTTPException(status_code=400, detail=f"Could not undo action for file {file_id}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during undo for file {file_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to undo action.")
    finally:
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    # The application runs locally on port 4444
    uvicorn.run("main:app", host="127.0.0.1", port=4444, reload=True)
