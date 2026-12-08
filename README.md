# RGUKT Career Agent

A voice + avatar AI career-support agent for RGUKT RK Valley final-year students (placements, eligibility, interview prep).

| Part | Folder | Stack |
|------|--------|-------|
| Voice agent (backend) | `livekit-voice-agent/` | Python 3.13, LiveKit Agents, Pinecone Assistant (RAG), Beyond Presence avatar |
| Web frontend | `agent-starter-react/` | Next.js 15, pnpm, LiveKit React components |
| Knowledge docs | `rag_docs/` | PDFs to upload to the Pinecone Assistant |

Pipeline: AssemblyAI (STT) → OpenAI `gpt-4.1-mini` (LLM) → Cartesia (TTS) → BEY avatar, all via LiveKit Inference.

## 1. Prerequisites
- [uv](https://docs.astral.sh/uv/) (installs Python 3.13 automatically)
- Node.js 20+ and [pnpm](https://pnpm.io/) (`npm i -g pnpm`)
- Accounts/keys: LiveKit Cloud, Pinecone (with an Assistant that has `rag_docs/` uploaded), Beyond Presence (BEY)

## 2. Environment variables
Copy each template and fill in the values:

```bash
cp livekit-voice-agent/.env.example livekit-voice-agent/.env.local
cp agent-starter-react/.env.example agent-starter-react/.env.local
```

**`livekit-voice-agent/.env.local`**
```
LIVEKIT_URL=wss://<project>.livekit.cloud
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=
NEXT_PUBLIC_LIVEKIT_URL=wss://<project>.livekit.cloud
PINECONE_API_KEY=
ASSISTANT_NAME=        # name of the Pinecone Assistant
BEY_API_KEY=
# Optional - only to use Gemini instead of Pinecone (see "RAG backends")
RAG_BACKEND=           # pinecone (default) or gemini
GEMINI_API_KEY=
GEMINI_STORE_NAME=     # printed by `uv run ingest_gemini.py`
```

**`agent-starter-react/.env.local`**
```
LIVEKIT_URL=wss://<project>.livekit.cloud
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=
```
(Use the same LiveKit project in both. `.env.local` files are git-ignored; never commit them.)

## 3. Install dependencies
```bash
# backend
cd livekit-voice-agent
uv sync
uv run agent.py download-files     # one-time: VAD / turn-detector / avatar model files

# frontend
cd ../agent-starter-react
pnpm install
```

## 4. Run (two terminals)
```bash
# Terminal 1 – agent
cd livekit-voice-agent && uv run agent.py dev

# Terminal 2 – frontend
cd agent-starter-react && pnpm dev
```
Open http://localhost:3000 and start a session. The agent log should show `registered worker`.

## n8n MCP tools (email + web search)
`agent.py` connects to an n8n MCP server at `http://localhost:5678/mcp/1f303461-d2b5-48db-90c0-8f5282d5f6f7`. The workflow is saved in `n8n/rgukt-career-mcp-tools.json` (MCP Server Trigger with **Gmail send** and **SerpAPI search** tools). Without it the agent still starts, but the email/search tools are unavailable.

Setup:
```bash
npm i -g n8n && n8n start                                  # http://localhost:5678
# in the n8n UI: Workflows -> Import from File -> n8n/rgukt-career-mcp-tools.json
```
Then create two credentials in n8n and attach them to the nodes: **Gmail OAuth2** and **SerpAPI** (API key). Open the workflow, check the MCP Server Trigger path equals `1f303461-d2b5-48db-90c0-8f5282d5f6f7` (or update the URL in `agent.py`), and **activate** the workflow. Credentials are not exported, so they must be re-entered on a new machine.

## How the RAG works
This is a RAG (retrieval-augmented generation) system. The PDFs in `rag_docs/` are uploaded to a **Pinecone Assistant** (named by `ASSISTANT_NAME`). When a student asks about companies, CGPA, placement stats, etc., the LLM calls the `ask_knowledge_base` tool in `livekit-voice-agent/agent.py`, which queries that Assistant and speaks the answer. Nothing is stored in this repo except the source PDFs; the index lives in Pinecone.

## RAG backends: Pinecone (primary) with Gemini fallback
Code: `livekit-voice-agent/rag.py`. Both answer through the same `ask_knowledge_base` tool.

- **Pinecone** (primary): needs `PINECONE_API_KEY` and `ASSISTANT_NAME`.
- **Gemini File Search** (fallback): Google-managed vector store. Set it up once:
  1. Get a key at https://aistudio.google.com/apikey and set `GEMINI_API_KEY`.
  2. Index the documents: `cd livekit-voice-agent && uv run ingest_gemini.py` (uploads everything in `rag_docs/`).
  3. Copy the printed `GEMINI_STORE_NAME=fileSearchStores/...` into `.env.local` and restart the agent.

**Behaviour:** by default Pinecone is tried first; if it errors (outage, quota, bad key) the query goes to Gemini automatically. Gemini is only added when `GEMINI_API_KEY` and `GEMINI_STORE_NAME` are set. Override with `RAG_BACKEND`: `pinecone` (no fallback), `gemini` (Gemini only), or a priority list like `gemini,pinecone`. Optional `GEMINI_MODEL` (default `gemini-2.5-flash`). The agent log prints `[rag] ...` lines showing which backends are active and when a fallback happens.

> The Gemini path was written against the `google-genai` File Search API but has not been run end-to-end (no Gemini key was available); the Pinecone path is tested.

To add another backend, add a class with `ask(question) -> str` to `rag.py` and register it in `get_rag()`.

## Adapting this project to another topic / RAG system
The code is generic; only the content is RGUKT-specific. To turn it into, say, a hospital helpdesk, HR bot or course tutor (a human or another AI agent can follow these steps):

1. **Replace the knowledge base**
   - Put your new documents in `rag_docs/` (delete the old PDFs).
   - Pinecone: create a new Assistant (or empty the old one), upload the new files, set `ASSISTANT_NAME` and `PINECONE_API_KEY` in `livekit-voice-agent/.env.local`.
   - Gemini: run `uv run ingest_gemini.py` and set `GEMINI_STORE_NAME` (see above).
2. **Rewrite the prompt** - in `agent.py`, edit the `RGUKT_CAREER_AGENT_PROMPT` string (rename it too). Change: Identity & Role, Core Responsibilities, Communication Style, the tool-usage rules, example conversations, error handling and prohibited actions. Keep the tool names (`ask_knowledge_base`, `send_gmail`, `web_search`) consistent with what the prompt tells the model to use.
3. **Update the tool description** - the docstring of `ask_knowledge_base` in `agent.py` ("student information and placement statistics") is what the LLM reads to decide when to call it; describe your new topic.
4. **Adjust the optional tools** - the email/search tools come from n8n (`n8n/`). Change the email subject/signature in the prompt, or remove `mcp_servers=[...]` in `agent.py` if you don't need them.
5. **Rebrand the frontend** - `agent-starter-react/app-config.ts` (`companyName`, `pageTitle`, `pageDescription`, `logo`, accent colours, `startButtonText`), the logo in `agent-starter-react/public/`, and the text in `components/app/welcome-view.tsx` and `app/(app)/layout.tsx`.
6. **Optional** - change the avatar (`bey.AvatarSession(avatar_id=...)`), voice (`tts=` in `AgentSession`), model (`llm=`) and language (`stt=`) in `agent.py`.
7. **Restart** the agent (`uv run agent.py dev`) and test with a question your documents can answer.

For any other retriever, add a backend class in `rag.py` (see above); the rest of the project stays the same.

## Troubleshooting
- **`KeyError: PINECONE_API_KEY` / `ASSISTANT_NAME`** – `livekit-voice-agent/.env.local` is missing or incomplete.
- **Agent never registers** – check `LIVEKIT_URL`/key/secret belong to the same project.
- **`uv sync` fails with access denied on Windows** – stop the running agent first (it locks the venv).
- Pinecone packages are pinned (`pinecone==8.0.0`, plugin `3.0.1`) because the code uses that API.
