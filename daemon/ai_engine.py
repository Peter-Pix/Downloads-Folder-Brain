import json
import logging
import requests
from pathlib import Path
from typing import Dict, List, Any

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

OLLAMA_URL = "http://localhost:11434"
MODEL_NAME = "llama3.2:3b"

def check_ollama() -> bool:
    """Checks if the local Ollama instance is running."""
    try:
        response = requests.get(OLLAMA_URL, timeout=2)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False

def extract_text(file_path: Path) -> str:
    """
    Extract text content from documents/PDFs. 
    Uses macOS native APIs (PDFKit via pyobjc) if available.
    """
    if not file_path.exists():
        logger.error(f"File not found for text extraction: {file_path}")
        return ""

    ext = file_path.suffix.lower()
    
    if ext == ".txt":
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()[:5000] # Limit to ~1000 tokens roughly
        except Exception as e:
            logger.error(f"Error reading tx file {file_path}: {str(e)}")
            return ""
            
    elif ext == ".pdf":
        try:
            from Quartz.PDFKit import PDFDocument
            from Foundation import NSURL
            
            url = NSURL.fileURLWithPath_(str(file_path))
            pdf = PDFDocument.alloc().initWithURL_(url)
            
            if pdf:
                text = pdf.string()
                if text:
                    return text[:5000] # Limit length
            return ""
        except ImportError:
            logger.warning("pyobjc-framework-Quartz not installed. Install for native macOS PDF parsing. Falling back to basic string read attempt.")
            # Basic fallback if pyobjc is missing (won't extract real text from raw PDF stream, just a stub)
            return ""
        except Exception as e:
            logger.error(f"Error extracting PDF text from {file_path}: {str(e)}")
            return ""
            
    return ""

def analyze_file(file_name: str, content: str = "") -> Dict[str, Any]:
    """
    Sends the file name and content to Ollama to generate metadata.
    Returns a dictionary containing 'new_name', 'category', 'tags', and 'summary'.
    """
    if not check_ollama():
        logger.error("Ollama is not running. Cannot analyze file.")
        raise ConnectionError("Ollama service unavailable on localhost:11434")

    prompt = f"""
    You are a smart file organization assistant for macOS.
    Analyze the following file name and its extracted text content (if any).
    
    File Name: {file_name}
    Content: {content[:2000]}

    Return a valid JSON object with the following keys EXACTLY:
    - "new_name": A clean, human-readable file name preserving the extension (e.g., "invoice-amazon-april-2026.pdf")
    - "category": One of [Invoices, Contracts, Beats/Sounds, Screenshots, Receipts, PDFs, Coding Scripts, Images, Videos, Archives, Other]
    - "tags": Array of 3-5 lowercase string tags
    - "summary": A single sentence summarizing the file.
    
    Do not output any markdown code blocks, just raw JSON.
    """

    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "format": "json",
                "stream": False
            },
            timeout=45
        )
        response.raise_for_status()
        
        result_text = response.json().get("response", "{}")
        metadata = json.loads(result_text)
        
        # Ensure default keys
        return {
            "new_name": metadata.get("new_name", file_name),
            "category": metadata.get("category", "Other"),
            "tags": metadata.get("tags", []),
            "summary": metadata.get("summary", "")
        }
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Error communicating with Ollama during analysis: {str(e)}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing Ollama JSON response: {str(e)}\nResponse was: {result_text}")
        raise ValueError(f"Invalid JSON returned from AI model: {str(e)}")

def generate_embedding(text: str) -> List[float]:
    """Generates a text embedding using Ollama."""
    if not text.strip():
        return []
    
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/embeddings",
            json={
                "model": MODEL_NAME,
                "prompt": text
            },
            timeout=20
        )
        response.raise_for_status()
        return response.json().get("embedding", [])
    except Exception as e:
        logger.error(f"Error generating embedding for text: {str(e)}")
        raise
