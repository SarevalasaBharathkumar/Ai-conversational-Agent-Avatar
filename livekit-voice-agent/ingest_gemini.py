"""(Re)build the local Gemini vector index (rag_index/) from ../rag_docs.

Usage:  uv run ingest_gemini.py [docs_dir]
Run again whenever the documents change. (Also happens automatically if rag_index/ is missing.)
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from rag import DOCS_DIR, build_index

load_dotenv(".env.local")
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
n = build_index(client, Path(sys.argv[1]) if len(sys.argv) > 1 else DOCS_DIR)
print(f"Indexed {n} chunks into rag_index/")
