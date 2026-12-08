"""Pluggable RAG backends. Pick one with RAG_BACKEND=pinecone|gemini in .env.local.

Each backend exposes ask(question) -> str.
"""
import os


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
    """Gemini File Search (managed RAG). Run `uv run ingest_gemini.py` once to build the store."""

    def __init__(self):
        from google import genai

        self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        self.store = os.environ["GEMINI_STORE_NAME"]  # printed by ingest_gemini.py
        self.model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

    def ask(self, question: str) -> str:
        from google.genai import types

        resp = self.client.models.generate_content(
            model=self.model,
            contents=question,
            config=types.GenerateContentConfig(
                system_instruction="Answer only from the provided documents. If the answer is not there, say you don't know.",
                tools=[types.Tool(file_search=types.FileSearch(file_search_store_names=[self.store]))],
            ),
        )
        return resp.text or "I couldn't find that in the knowledge base."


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
    return bool(os.environ.get("GEMINI_API_KEY") and os.environ.get("GEMINI_STORE_NAME"))


def get_rag():
    """RAG_BACKEND: pinecone (default) | gemini | pinecone,gemini ...  (comma list = priority order).

    With the default, Gemini is added automatically as a fallback when
    GEMINI_API_KEY and GEMINI_STORE_NAME are set. Set RAG_BACKEND=pinecone to disable that.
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
