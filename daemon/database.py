import sqlite3
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# We will store the database in the Brain directory in the user's Downloads folder
# For development/MVP we can use a local path if needed, but let's default to a local app folder path.
DB_PATH = Path.home() / "Downloads" / "Brain" / "brain.db"

def get_db_connection():
    """
    Creates and returns a connection to the SQLite database.
    Ensures the Brain directory exists.
    """
    try:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        logger.error(f"Failed to connect to database at {DB_PATH}: {str(e)}")
        raise

def init_db():
    """
    Initializes the database with the schema if it doesn't exist.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        schema_path = Path(__file__).parent / "schema.sql"
        
        with open(schema_path, "r") as f:
            schema_script = f.read()
            
        # sqlite-vec needs to be loaded if using it, 
        # but for basic init we just run the standard schema.
        # Note: sqlite-vec loading requires compiling the extension.
        try:
            import sqlite_vec
            conn.enable_load_extension(True)
            sqlite_vec.load(conn)
            conn.enable_load_extension(False)
            logger.info("Successfully loaded sqlite_vec extension.")
        except ImportError:
            logger.warning("Warning: sqlite_vec not installed or could not be loaded. Vector tables might fail if unsupported by standard sqlite engine.")
        except Exception as vec_e:
            logger.error(f"Error loading sqlite_vec extension: {str(vec_e)}")

        cursor.executescript(schema_script)
        conn.commit()
    except Exception as e:
        logger.error(f"Database initialization failed: {str(e)}")
        raise
    finally:
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    try:
        init_db()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to run database initialization script: {str(e)}")
