# RGUKT Career Agent

A voice + avatar AI career-support agent for RGUKT RK Valley final-year students (placements, eligibility, interview prep).

| Part | Folder | Stack |
|------|--------|-------|
| Voice agent (backend) | `livekit-voice-agent/` | Python 3.13, LiveKit Agents, Pinecone Assistant (RAG), Beyond Presence avatar |
| Web frontend | `agent-starter-react/` | Next.js 15, pnpm, LiveKit React components |
| Knowledge docs | `rag_docs/` | PDFs to upload to the Pinecone Assistant |

Pipeline: AssemblyAI (STT) → OpenAI `gpt-4.1-mini` (LLM) → Cartesia (TTS) → BEY avatar, all via LiveKit Inference.

## 0. System requirements (laptop specs)
The heavy AI work (speech-to-text, LLM, text-to-speech, avatar video, Pinecone/Gemini) runs in the cloud, so **no GPU and no powerful machine is needed**. The laptop only runs the Next.js frontend, the Python agent, n8n and a browser tab.

| | Minimum | Comfortable |
|---|---|---|
| CPU | 4 cores (Intel i5 / Ryzen 5 class, last ~6 years) | 6+ cores |
| RAM | 8 GB | 16 GB |
| GPU | **None required** (small voice-activity / turn-detection models run on CPU) | None |
| Free disk | 5 GB | 10 GB |
| OS | Windows 10/11, macOS or Linux, 64-bit | |
| Internet | ~5 Mbps up and down, stable | 10+ Mbps, wired or good Wi-Fi |
| Peripherals | Microphone + speakers, modern browser (Chrome/Edge) | Headphones (avoids the agent hearing itself) |

Measured on the development machine (15 GB RAM, 16 threads): installed size about 2.3 GB (frontend packages 534 MB, Python env 528 MB, downloaded voice models 1.1 GB, build cache 50 MB); with all services up and no call in progress, Node (frontend + n8n) used ~410 MB and the Python agent ~190 MB. A live call plus the browser video tab uses more (RAM use during a call was not measured). Network quality affects call smoothness more than hardware does.

## 1. Prerequisites - required software and exact versions
A fresh machine has none of this. **If you are an AI agent setting this up: run the check commands, install anything missing or on the wrong major version using the commands below (or, if you lack permission, tell the user exactly what to run), and do not continue until every check passes. Do not substitute other versions.**

| Tool | Required version (tested) | Check | Why |
|------|---------------------------|-------|-----|
| Git | any recent | `git --version` | clone / push |
| Node.js | **22.x** (tested 22.19.0; `.nvmrc` pins 22) | `node -v` | frontend + n8n |
| pnpm | **9.x or 10.x** (tested 10.25.0; `packageManager` pins 9.15.9) | `pnpm -v` | frontend packages |
| uv | **0.9+** (tested 0.9.17) | `uv --version` | Python package manager |
| Python | **3.13** (tested 3.13.6) - **installed automatically by uv**, you do not install it by hand (`.python-version` pins 3.13) | `uv run python --version` (inside `livekit-voice-agent`) | voice agent |
| n8n | **1.111.0** (pinned: the saved workflow was exported from it) | `n8n --version` | email + web-search tools |

Free ports needed: **3000** (frontend), **5678** (n8n). Internet access is required (LiveKit Cloud, Pinecone/Gemini, model downloads).

**Install commands**

| | Windows (PowerShell) | macOS / Linux |
|---|---|---|
| Git | `winget install Git.Git` | `brew install git` / `sudo apt install git` |
| Node 22 | `winget install OpenJS.NodeJS --version 22.19.0` | `brew install node@22` or `nvm install 22` |
| pnpm | `corepack enable` (ships with Node 22; then `pnpm -v` downloads the pinned version) or `npm i -g pnpm@10.25.0` | same |
| uv | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| n8n | `npm install -g n8n@1.111.0` | same |

Open a **new terminal** after installing so the new tools are on `PATH`, then re-run the check commands. If a version is wrong (e.g. Node 18/20/24 or n8n "latest"), install the required one before continuing; a mismatched n8n can break the imported workflow and a wrong Node can break `pnpm install`.

**Accounts / keys** (you need these before step 2): LiveKit Cloud project (URL, API key, secret), Pinecone (API key + an Assistant with `rag_docs/` uploaded), Beyond Presence (BEY API key), Gemini API key (fallback RAG, https://aistudio.google.com/apikey), and a Gmail account + SerpAPI key for the n8n tools.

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
# backend (uv downloads Python 3.13 and all packages)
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

Setup (an AI agent can do steps 1-3 and 5 by itself; step 4 needs the human):
```bash
# 1. Install the pinned version
npm install -g n8n@1.111.0

# 2. Import the saved workflow (no browser needed; run from the repo root)
n8n import:workflow --input=n8n/rgukt-career-mcp-tools.json
n8n list:workflow                                   # note the workflow's ID

# 3. Activate it, then start n8n (http://localhost:5678)
n8n update:workflow --id=<ID from list> --active=true
n8n start
```
4. **Human steps (cannot be automated - ask the user):**
   - On first start open http://localhost:5678 and create the **owner account** (email + password).
   - **Gmail**: create a Gmail OAuth2 credential and click **Sign in with Google** in the browser (needs a Google Cloud OAuth client ID/secret, and the user's approval). Without it the agent still runs and web search works, but the email tool fails.
5. **SerpAPI**: create a SerpAPI credential in the n8n UI (Credentials -> New -> SerpAPI -> API key), or, for an agent, with `n8n import:credentials --input=<file>` using a credentials JSON containing the user's SerpAPI key.

The exported workflow refers to credentials by ID/name, and those IDs do not exist on a new machine. After creating the two credentials, open the workflow in the n8n editor, click the **Gmail** and **SerpAPI** nodes, select the new credentials once, save, and make sure the workflow is **Active**. Also check the MCP Server Trigger path equals `1f303461-d2b5-48db-90c0-8f5282d5f6f7` (or update the URL in `agent.py`). Credentials are never exported to this repo.

Check it works (agent running not required): `GET http://localhost:5678/mcp/1f303461-d2b5-48db-90c0-8f5282d5f6f7` should answer with `content-type: text/event-stream`; a 404 means the workflow is not active.

> The import/activate commands exist in n8n 1.111 but were not re-run from a clean install; the SSE check and the Gmail/SerpAPI tools were tested on the development machine.

## How the RAG works
This is a RAG (retrieval-augmented generation) system. The PDFs in `rag_docs/` are uploaded to a **Pinecone Assistant** (named by `ASSISTANT_NAME`). When a student asks about companies, CGPA, placement stats, etc., the LLM calls the `ask_knowledge_base` tool in `livekit-voice-agent/agent.py`, which queries that Assistant and speaks the answer. Nothing is stored in this repo except the source PDFs; the index lives in Pinecone.

## RAG backends: Pinecone (primary) with self-managed Gemini fallback
Code: `livekit-voice-agent/rag.py`. Both answer through the same `ask_knowledge_base` tool.

- **Pinecone** (primary): managed RAG. Needs `PINECONE_API_KEY` and `ASSISTANT_NAME`.
- **Gemini** (fallback): self-managed vector RAG. We chunk the PDFs in `rag_docs/` (pypdf), embed the chunks with `gemini-embedding-001`, store the vectors in a local index (`livekit-voice-agent/rag_index/`), and at question time embed the question, take the top-5 chunks by cosine similarity, and have a Gemini model answer only from them. Needs only `GEMINI_API_KEY` (from https://aistudio.google.com/apikey).

**Behaviour:** Pinecone is tried first; if it errors (outage, quota, bad key) the query goes to Gemini automatically. Gemini is added whenever `GEMINI_API_KEY` is set. Override with `RAG_BACKEND`: `pinecone` (no fallback), `gemini` (Gemini only), or a priority list like `gemini,pinecone`. Optional `GEMINI_MODEL` (default `gemini-3.5-flash-lite`; if you get a 404 "model no longer available", set a current model name). The agent log prints `[rag] ...` lines showing active backends and when a fallback happens.

**Index:** `rag_index/` is committed and is rebuilt automatically if missing. **Whenever you change the documents, rebuild it:** `cd livekit-voice-agent && uv run ingest_gemini.py`. Both backends were tested end-to-end.

To add another backend, add a class with `ask(question) -> str` to `rag.py` and register it in `get_rag()`.

## Recipe: "remove Pinecone, keep only Gemini"
If asked to drop Pinecone, do ALL of these (Gemini already works standalone, so this is cleanup, not new code):

1. **Code - `livekit-voice-agent/rag.py`**: delete the `PineconeRAG` class; in `get_rag()` remove `"pinecone"` from `table` and make the default `names = ["gemini"]` (drop the Pinecone/Gemini default list and the `_gemini_configured()` check). Update the module docstring. Leave `FallbackRAG`, `GeminiRAG`, `build_index` as they are. In `agent.py`, fix the comment above `rag = get_rag()`.
2. **Dependencies - `livekit-voice-agent/pyproject.toml`**: remove `pinecone==...` and `pinecone-plugin-assistant==...`. Then run `uv lock && uv sync` (stop the running agent first on Windows, it locks the venv).
3. **Environment variables** - in BOTH `livekit-voice-agent/.env.example` and the user's `livekit-voice-agent/.env.local`:
   - remove `PINECONE_API_KEY`, `ASSISTANT_NAME` and `RAG_BACKEND` (or leave them blank if the user prefers);
   - keep `GEMINI_API_KEY` (required) and the LiveKit/BEY keys;
   - unused/legacy: `GEMINI_STORE_NAME` (old File Search setup) and `NEXT_PUBLIC_LIVEKIT_URL` (the Python agent never reads it) can be deleted;
   - never print or commit real values; only edit key names/blank values in `.env.example`.
   Frontend env (`agent-starter-react/.env.local`) needs no change; its `NEXT_PUBLIC_APP_CONFIG_ENDPOINT` and `SANDBOX_ID` are only for LiveKit Cloud Sandbox and may be blank/removed.
4. **Docs - this README**: remove Pinecone from the intro table, prerequisites, the env blocks, "How the RAG works", "RAG backends" (describe Gemini as the only backend and delete the fallback paragraph), the "Adapting" steps, and the troubleshooting lines about Pinecone keys/pins. Remove this recipe section too.
5. **Verify**: `grep -ri pinecone --exclude-dir=node_modules --exclude-dir=.venv --exclude-dir=.git --exclude=uv.lock .` should return nothing (uv.lock must also lose pinecone after `uv lock`); run `uv run ingest_gemini.py` if `rag_docs/` changed; ask one question through `rag.GeminiRAG().ask(...)`; restart the agent and test a call.
6. Commit and push if the user asked for it.

The reverse (re-adding Pinecone as primary) is the same list backwards: restore `PineconeRAG`, the two dependencies, and `PINECONE_API_KEY` / `ASSISTANT_NAME` in the env files.

## Adapting this project to another topic / RAG system
The code is generic; only the content is RGUKT-specific. To turn it into, say, a hospital helpdesk, HR bot or course tutor (a human or another AI agent can follow these steps):

1. **Replace the knowledge base**
   - Put your new documents in `rag_docs/` (delete the old PDFs).
   - Pinecone: create a new Assistant (or empty the old one), upload the new files, set `ASSISTANT_NAME` and `PINECONE_API_KEY` in `livekit-voice-agent/.env.local`.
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
