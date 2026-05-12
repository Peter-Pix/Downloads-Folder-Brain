import os
import shutil
import hashlib
import json
import logging
import struct
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

BRAIN_FOLDER = Path.home() / "Downloads" / "Brain"

def compute_file_hash(file_path: Path) -> str:
    """Computes a SHA-256 hash of the file."""
    sha256_hash = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except Exception as e:
        logger.error(f"Error computing hash for {file_path}: {e}")
        return ""

def apply_macos_tags(file_path: Path, tags: List[str]):
    """Applies macOS Finder tags to a file."""
    if not tags:
        return
    try:
        from osxmetadata import OSXMetaData
        md = OSXMetaData(str(file_path))
        # Find existing tags, add new ones
        md.tags = set(md.tags).union(set(tags))
    except ImportError:
        logger.warning("osxmetadata not installed. Skipping macOS tags.")
    except Exception as e:
        logger.error(f"Failed to apply tags to {file_path}: {e}")

def get_or_create_category(conn, category_name: str) -> int:
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM categories WHERE name = ?", (category_name,))
    row = cursor.fetchone()
    if row:
        return row['id']
    else:
        cursor.execute("INSERT INTO categories (name) VALUES (?)", (category_name,))
        conn.commit()
        return cursor.lastrowid

def safely_move_file(src: Path, dest: Path) -> Path:
    """Moves a file, handling name collisions by appending a counter."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    
    final_dest = dest
    counter = 1
    while final_dest.exists():
        final_dest = dest.parent / f"{dest.stem}_{counter}{dest.suffix}"
        counter += 1
        
    shutil.move(str(src), str(final_dest))
    return final_dest

def trash_file(file_path: Path):
    """Moves a file to the macOS Trash safely."""
    try:
        from send2trash import send2trash
        send2trash(str(file_path))
    except ImportError:
        logger.warning("send2trash not installed. Using basic shutil to ~/.Trash")
        trash_dir = Path.home() / ".Trash"
        safely_move_file(file_path, trash_dir / file_path.name)
    except Exception as e:
        logger.error(f"Failed to move {file_path} to trash: {e}")
        raise

def process_and_file_document(conn, original_path: Path, metadata: Dict[str, Any], embedding: List[float] = None) -> int:
    """
    Safely moves, renames, tags, and logs a file based on AI metadata.
    """
    category_name = metadata.get("category", "Other")
    # Sanitize category name
    category_name = "".join(c for c in category_name if c.isalnum() or c in " -_/").strip()
    if not category_name:
        category_name = "Other"

    new_name = metadata.get("new_name", original_path.name)
    tags = metadata.get("tags", [])
    summary = metadata.get("summary", "")
    
    # 1. Determine destination
    category_dir = BRAIN_FOLDER / category_name
    dest_path = category_dir / new_name
    
    # 2. Hash file
    file_hash = compute_file_hash(original_path)
    
    # 3. Move file safely
    try:
        final_dest_path = safely_move_file(original_path, dest_path)
    except Exception as e:
        logger.error(f"Failed to move file {original_path}: {e}")
        raise
        
    # 4. Apply metadata (Tags)
    apply_macos_tags(final_dest_path, tags)
    
    # 5. Database Logging
    cursor = conn.cursor()
    try:
        category_id = get_or_create_category(conn, category_name)
        
        # Insert into files
        cursor.execute('''
            INSERT INTO files (original_name, new_name, original_path, current_path, category_id, summary, tags, file_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            original_path.name,
            final_dest_path.name,
            str(original_path),
            str(final_dest_path),
            category_id,
            summary,
            json.dumps(tags),
            file_hash
        ))
        file_id = cursor.lastrowid
        
        # Insert into audit_log
        action_data = {
            "from_path": str(original_path),
            "to_path": str(final_dest_path),
            "tags_added": tags
        }
        cursor.execute('''
            INSERT INTO audit_log (file_id, action_type, original_value, new_value)
            VALUES (?, ?, ?, ?)
        ''', (file_id, 'move_and_rename', str(original_path), json.dumps(action_data)))
        
        # Insert embedding if provided
        if embedding and len(embedding) > 0:
            try:
                # sqlite-vec expects raw bytes for Float32 vectors
                embedding_bytes = struct.pack(f"<{len(embedding)}f", *embedding)
                cursor.execute('''
                    INSERT INTO vec_files (file_id, embedding)
                    VALUES (?, ?)
                ''', (file_id, embedding_bytes))
            except Exception as e:
                logger.error(f"Failed to insert embedding for file {file_id}. Error: {e}")
        
        conn.commit()
        logger.info(f"Successfully processed {original_path.name} -> {final_dest_path.name}")
        return file_id
        
    except Exception as e:
        conn.rollback()
        logger.error(f"Database error during file processing: {e}")
        raise

def undo_last_action(conn, file_id: int) -> bool:
    """
    Reverses the last action for a file using the audit log.
    """
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, action_type, original_value, new_value
        FROM audit_log
        WHERE file_id = ?
        ORDER BY timestamp DESC
        LIMIT 1
    ''', (file_id,))
    
    log_entry = cursor.fetchone()
    if not log_entry:
        logger.warning(f"No audit log found for file {file_id}")
        return False
        
    action_type = log_entry['action_type']
    
    if action_type == 'move_and_rename':
        try:
            action_data = json.loads(log_entry['new_value'])
            current_path = Path(action_data['to_path'])
            original_path = Path(log_entry['original_value'])
            
            if current_path.exists():
                safely_move_file(current_path, original_path)
                
                # Update files record to reflect original state
                cursor.execute('''
                    UPDATE files 
                    SET current_path = ?, new_name = original_name
                    WHERE id = ?
                ''', (str(original_path), file_id))
                
                # Record the undo
                cursor.execute('''
                    INSERT INTO audit_log (file_id, action_type, original_value, new_value)
                    VALUES (?, ?, ?, ?)
                ''', (file_id, 'undo_move', str(current_path), str(original_path)))
                
                conn.commit()
                logger.info(f"Successfully undid move for file {file_id}")
                return True
            else:
                logger.error(f"Cannot undo: File not found at {current_path}")
                return False
                
        except Exception as e:
            conn.rollback()
            logger.error(f"Error undoing action for file {file_id}: {e}")
            return False
            
    return False
