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

## Troubleshooting
- **`KeyError: PINECONE_API_KEY` / `ASSISTANT_NAME`** – `livekit-voice-agent/.env.local` is missing or incomplete.
- **Agent never registers** – check `LIVEKIT_URL`/key/secret belong to the same project.
- **`uv sync` fails with access denied on Windows** – stop the running agent first (it locks the venv).
- Pinecone packages are pinned (`pinecone==8.0.0`, plugin `3.0.1`) because the code uses that API.
