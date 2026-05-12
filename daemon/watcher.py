import time
import os
import queue
import threading
import logging
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

logger = logging.getLogger(__name__)

# A queue for background processing of files
file_queue = queue.Queue()

def process_file_worker():
    """Background worker that pulls files from the queue and processes them."""
    while True:
        file_path = file_queue.get()
        if file_path is None:
            break # Poison pill to stop the thread
            
        try:
            logger.info(f"Processing file: {file_path}")
            from ai_engine import analyze_file, extract_text, generate_embedding
            from file_ops import process_and_file_document
            from database import get_db_connection
            
            path_obj = Path(file_path)
            if not path_obj.exists():
                logger.warning(f"File vanished before processing: {file_path}")
                continue
                
            # 1. Extract text if possible
            content = extract_text(path_obj)
            
            # 2. Analyze with AI
            metadata = analyze_file(path_obj.name, content)
            
            # 3. Generate embeddings
            embedding = generate_embedding(metadata.get('summary', ''))
            
            # 4. File operations and logging
            conn = get_db_connection()
            try:
                process_and_file_document(conn, path_obj, metadata, embedding)
            finally:
                conn.close()
                
        except Exception as e:
            logger.error(f"Failed to process file {file_path}: {e}")
        finally:
            file_queue.task_done()


class DownloadsHandler(FileSystemEventHandler):
    def __init__(self):
        super().__init__()
        self.brain_folder = Path.home() / "Downloads" / "Brain"

    def is_temp_file(self, path: str) -> bool:
        """
        Check if the file is a temporary file from browsers.
        Browsers often use .crdownload, .part, or .tmp while downloading.
        """
        temp_extensions = {".crdownload", ".part", ".tmp", ".download"}
        return any(path.endswith(ext) for ext in temp_extensions)

    def is_in_brain_folder(self, path: str) -> bool:
        """
        Skip files that are already inside the Brain folder to avoid infinite loops.
        """
        try:
            return self.brain_folder in Path(path).parents
        except ValueError:
            return False

    def on_created(self, event):
        if event.is_directory:
            return
            
        file_path = event.src_path
        
        if self.is_temp_file(file_path):
            logger.info(f"Ignoring temp file: {file_path}")
            return
            
        if self.is_in_brain_folder(file_path):
            return

        logger.info(f"New file queued for processing: {file_path}")
        file_queue.put(file_path)

    def on_moved(self, event):
        # Handle cases where a browser renames .crdownload to the final file
        if event.is_directory:
            return
            
        if self.is_temp_file(event.src_path) and not self.is_temp_file(event.dest_path):
            logger.info(f"Temp file finished downloading/renamed: {event.dest_path}")
            if not self.is_in_brain_folder(event.dest_path):
                file_queue.put(event.dest_path)


# Store thread reference
worker_thread = None

def start_watcher(path: str = str(Path.home() / "Downloads")):
    global worker_thread
    
    # Start the background processor thread
    if worker_thread is None or not worker_thread.is_alive():
        worker_thread = threading.Thread(target=process_file_worker, daemon=True)
        worker_thread.start()
        
    logger.info(f"Starting watcher on {path}")
    event_handler = DownloadsHandler()
    observer = Observer()
    observer.schedule(event_handler, path, recursive=False)
    observer.start()
    return observer

def stop_watcher(observer: Observer):
    observer.stop()
    observer.join()
    # Signal the worker thread to stop
    file_queue.put(None)
    
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    observer = start_watcher()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_watcher(observer)
