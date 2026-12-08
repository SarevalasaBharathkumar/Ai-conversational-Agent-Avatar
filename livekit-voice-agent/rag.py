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
        self.model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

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


def get_rag():
    backend = (os.environ.get("RAG_BACKEND") or "pinecone").lower()
    if backend == "gemini":
        return GeminiRAG()
    if backend == "pinecone":
        return PineconeRAG()
    raise ValueError(f"Unknown RAG_BACKEND: {backend}")
