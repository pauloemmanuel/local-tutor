# Local Tutor

**100% local English speaking coach for Apple Silicon (M-series Macs).**

React + Vite SPA that records your voice, transcribes with Whisper (LM Studio), coaches with a local LLM (Ollama or LM Studio), and speaks replies through macOS `speechSynthesis`. Nothing leaves your machine.

[![License: MIT](https://img.shields.io/badge/License-MIT-emerald.svg)](LICENSE)
[![Runs locally](https://img.shields.io/badge/privacy-100%25%20local-zinc.svg)](#architecture)

## Why

Cloud tutors are convenient — and they ship your voice + mistakes to someone else's GPU. Local Tutor keeps the loop on-device:

1. **Mic** → MediaRecorder (`audio/webm;codecs=opus`)
2. **Whisper** via LM Studio OpenAI-compatible API (`:1234`)
3. **LLM coach** via Ollama (`:11434`) or LM Studio
4. **Study planner** + chat history in `localStorage`
5. **TTS** with the system English voice (corrections block stripped)

## Stack

| Layer | Tech |
| --- | --- |
| UI | React 18, Vite 6, Tailwind CSS, Lucide |
| STT | Whisper served by [LM Studio](https://lmstudio.ai) |
| LLM | [Ollama](https://ollama.com) (default) or LM Studio |
| TTS | `window.speechSynthesis` (macOS voices) |
| Knowledge graph | [graphify](https://github.com/safishamsi/graphify) → `graphify-out/` |

## Prerequisites (Mac M-series)

1. **Node.js 20+**
2. **LM Studio** with a Whisper model loaded, server on `http://127.0.0.1:1234`
3. **Ollama** with a chat model, e.g. `ollama pull llama3.2` (default in the app)
4. Mic permission for the browser

> Using LM Studio for chat instead of Ollama? In `vite.config.js`, point `/api/llm` `target` to `http://127.0.0.1:1234`.

## Quick start

```bash
git clone https://github.com/pauloemmanuel/local-tutor.git
cd local-tutor
npm install
cp .env.example .env   # optional: VITE_LLM_MODEL=...
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Vite proxies:

| Browser path | Upstream |
| --- | --- |
| `/api/whisper` | `http://127.0.0.1:1234/v1/audio/transcriptions` |
| `/api/llm` | `http://127.0.0.1:11434/v1/chat/completions` |

## Architecture

```
Browser (Vite :3000)
├── useAudioRecorder  → MediaRecorder chunks → Blob
├── aiService.transcribe → POST /api/whisper → LM Studio Whisper
├── aiService.chat       → POST /api/llm     → Ollama chat
├── App.jsx              → Idle | Recording | Transcribing | Thinking
├── Study Planner        → level × goal → 4-week checklist (localStorage)
└── speechSynthesis      → reads conversation text only (skips ### Corrections)
```

Coach system prompt returns markdown:

```markdown
### 🛠️ Corrections:
- **O que você disse:** "..." -> **O correto é:** "..." (motivo em PT)

Friendly English reply + one follow-up question.
```

The UI styles the corrections block with an amber left border.

## Graphify (architecture map)

This repo is graphify-ready. After cloning:

```bash
# once
uv tool install graphifyy   # or: pip install graphifyy

# from local-tutor/
graphify .
# or ask your coding agent: /graphify .
```

Outputs land in `graphify-out/`:

- `graph.html` — interactive map
- `GRAPH_REPORT.md` — god nodes, communities, suggested questions
- `graph.json` — GraphRAG-ready data

Rebuild after big refactors: `graphify . --update`

## Project layout

```
local-tutor/
├── index.html
├── package.json
├── vite.config.js          # CORS-safe reverse proxy
├── src/
│   ├── main.jsx
│   ├── index.css
│   ├── App.jsx             # SPA: planner + chat + TTS
│   ├── services/aiService.js
│   └── hooks/useAudioRecorder.js
└── graphify-out/           # generated knowledge graph
```

## Scripts

```bash
npm run dev       # Vite on :3000 with AI proxies
npm run build     # production bundle
npm run preview   # serve dist/
```

## Contributing

PRs welcome. Keep the app **fully local** — no telemetry, no mandatory cloud keys.

1. Fork → feature branch → PR against `main`
2. Match the existing zinc / emerald UI language
3. Prefer small, focused diffs

## License

[MIT](LICENSE) © pauloemmanuel

---

Built for Portuguese speakers practicing English on Apple Silicon — private by default.
