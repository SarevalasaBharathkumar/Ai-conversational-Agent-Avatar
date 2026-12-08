"""Upload every file in ../rag_docs to a Gemini File Search store and print its name.

Usage:  uv run ingest_gemini.py [docs_dir]
Then put the printed name in .env.local as GEMINI_STORE_NAME=...
"""
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai

load_dotenv(".env.local")
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
docs = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent / "rag_docs")

store = client.file_search_stores.create(config={"display_name": "rag-docs"})
for f in sorted(p for p in docs.iterdir() if p.is_file()):
    print("uploading", f.name)
    op = client.file_search_stores.upload_to_file_search_store(
        file_search_store_name=store.name, file=str(f), config={"display_name": f.name}
    )
    while not op.done:
        time.sleep(3)
        op = client.operations.get(op)
print("\nDone. Add to .env.local:\nGEMINI_STORE_NAME=" + store.name)
