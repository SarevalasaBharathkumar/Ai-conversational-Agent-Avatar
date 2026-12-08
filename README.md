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

## Optional: n8n MCP tools
`agent.py` connects to an MCP server at `http://localhost:5678/mcp/<id>` (an n8n workflow for email/search tools). Without n8n running locally those tools are unavailable; the agent still starts. To use it, run n8n on port 5678 and update the URL in `agent.py`.

## Troubleshooting
- **`KeyError: PINECONE_API_KEY` / `ASSISTANT_NAME`** – `livekit-voice-agent/.env.local` is missing or incomplete.
- **Agent never registers** – check `LIVEKIT_URL`/key/secret belong to the same project.
- **`uv sync` fails with access denied on Windows** – stop the running agent first (it locks the venv).
- Pinecone packages are pinned (`pinecone==8.0.0`, plugin `3.0.1`) because the code uses that API.
