#!/bin/bash
# Script to pull local models needed for Downloads Folder Brain

if ! command -v ollama &> /dev/null
then
    echo "Ollama could not be found. Please install from https://ollama.com/download"
    exit 1
fi

echo "Pulling llama3.2:3b (Optimized for Apple Silicon / M1 8GB)..."
ollama pull llama3.2:3b

echo "Pulling nomic-embed-text for local embeddings..."
ollama pull nomic-embed-text

echo "Models downloaded successfully!"
