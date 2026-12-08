"""Pluggable RAG backends. Pick one with RAG_BACKEND=pinecone|gemini in .env.local.

Each backend exposes ask(question) -> str.
"""
import os
from pathlib import Path


class PineconeRAG:
    def __init__(self):
        from pinecone import Pinecone

        pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
        self.assistant = pc.assistant.Assistant(assistant_name=os.environ["ASSISTANT_NAME"])

    def ask(self, question: str) -> str:
        from pinecone_plugins.assistant.models.chat import Message

        resp = self.assistant.chat(messages=[Message(role="user", content=question)])
        return resp.message.content


class GeminiRAG:
    """Self-managed RAG: we chunk the PDFs, embed them with Gemini embeddings, keep the
    vectors in a local index (rag_index/), do cosine search ourselves, and let a Gemini
    model answer from the top chunks. The index is built automatically if missing, or with
    `uv run ingest_gemini.py`."""

    EMBED_MODEL = "gemini-embedding-001"
    TOP_K = 5

    def __init__(self):
        from google import genai

        self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        self.model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
        if not (INDEX_DIR / "vectors.npy").exists():
            print("[rag] building Gemini vector index from rag_docs ...")
            build_index(self.client)
        import json

        import numpy as np

        v = np.load(INDEX_DIR / "vectors.npy")
        self.vectors = v / np.linalg.norm(v, axis=1, keepdims=True)
        self.chunks = json.loads((INDEX_DIR / "chunks.json").read_text(encoding="utf-8"))

    def _embed(self, texts, task):
        return _embed(self.client, texts, task)

    def ask(self, question: str) -> str:
        import numpy as np
        from google.genai import types

        q = np.array(self._embed([question], "RETRIEVAL_QUERY")[0])
        q = q / np.linalg.norm(q)
        top = np.argsort(self.vectors @ q)[::-1][: self.TOP_K]
        nl = chr(10)
        context = (nl * 2).join(
            f"[{self.chunks[i]['source']} p{self.chunks[i]['page']}]" + nl + self.chunks[i]["text"] for i in top
        )
        resp = self.client.models.generate_content(
            model=self.model,
            contents="Context:" + nl + context + nl * 2 + "Question: " + question,
            config=types.GenerateContentConfig(
                system_instruction="Answer only from the provided context. If the answer is not there, say you don't know. Be concise."
            ),
        )
        return resp.text or "I couldn't find that in the knowledge base."


INDEX_DIR = Path(__file__).parent / "rag_index"
DOCS_DIR = Path(__file__).parent.parent / "rag_docs"


def _embed(client, texts, task):
    from google.genai import types

    out = []
    for i in range(0, len(texts), 50):
        r = client.models.embed_content(
            model=GeminiRAG.EMBED_MODEL,
            contents=texts[i : i + 50],
            config=types.EmbedContentConfig(task_type=task),
        )
        out += [e.values for e in r.embeddings]
    return out


def _chunk(text, size=1000, overlap=150):
    text = " ".join(text.split())
    return [text[i : i + size] for i in range(0, max(len(text), 1), size - overlap) if text[i : i + size].strip()]


def build_index(client, docs_dir=DOCS_DIR):
    """Read PDFs/txt/md in docs_dir, chunk, embed, and save to rag_index/."""
    import json

    import numpy as np
    from pypdf import PdfReader

    chunks = []
    for f in sorted(Path(docs_dir).iterdir()):
        if f.suffix.lower() == ".pdf":
            pages = [(n + 1, p.extract_text() or "") for n, p in enumerate(PdfReader(f).pages)]
        elif f.suffix.lower() in (".txt", ".md"):
            pages = [(1, f.read_text(encoding="utf-8"))]
        else:
            continue
        for page, text in pages:
            chunks += [{"source": f.name, "page": page, "text": c} for c in _chunk(text)]
    if not chunks:
        raise RuntimeError(f"No readable documents in {docs_dir}")
    vectors = np.array(_embed(client, [c["text"] for c in chunks], "RETRIEVAL_DOCUMENT"), dtype="float32")
    INDEX_DIR.mkdir(exist_ok=True)
    np.save(INDEX_DIR / "vectors.npy", vectors)
    (INDEX_DIR / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    return len(chunks)


class FallbackRAG:
    """Try each backend in order; if one errors (or can't be built), use the next."""

    def __init__(self, builders):
        self.backends = []
        for name, build in builders:
            try:
                self.backends.append((name, build()))
            except Exception as e:  # missing keys / bad config
                print(f"[rag] {name} unavailable: {e}")
        if not self.backends:
            raise RuntimeError("No RAG backend could be initialised; check .env.local")
        print("[rag] backends:", [n for n, _ in self.backends])

    def ask(self, question: str) -> str:
        last = None
        for name, b in self.backends:
            try:
                return b.ask(question)
            except Exception as e:
                print(f"[rag] {name} failed ({e!r}); trying next backend")
                last = e
        raise last


def _gemini_configured() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def get_rag():
    """RAG_BACKEND: pinecone (default) | gemini | pinecone,gemini ...  (comma list = priority order).

    With the default, Gemini is added automatically as a fallback when
    GEMINI_API_KEY is set. Set RAG_BACKEND=pinecone to disable that.
    """
    raw = (os.environ.get("RAG_BACKEND") or "").lower().replace(" ", "")
    names = [n for n in raw.split(",") if n]
    if not names:
        names = ["pinecone"] + (["gemini"] if _gemini_configured() else [])
    table = {"pinecone": PineconeRAG, "gemini": GeminiRAG}
    for n in names:
        if n not in table:
            raise ValueError(f"Unknown RAG backend: {n}")
    return FallbackRAG([(n, table[n]) for n in names])
