# Local Tutor — agent notes

## Product

100% local English speaking coach (React/Vite). Whisper via LM Studio `:1234`, LLM via Ollama `:11434`, TTS via macOS `speechSynthesis`. No cloud APIs.

## Graphify

Knowledge graph lives in `graphify-out/`. Prefer querying it before blind grepping:

```bash
graphify query "<question>"
graphify . --update          # after meaningful code changes
```

If `graphify-out/graph.json` is missing, run `graphify .` once.

## Hot paths

- `src/App.jsx` — UI, planner, pipeline states, TTS strip of corrections
- `src/services/aiService.js` — Whisper form-data + OpenAI-compatible chat
- `src/hooks/useAudioRecorder.js` — MediaRecorder → Blob
- `vite.config.js` — `/api/whisper` + `/api/llm` proxies (CORS bypass)

## Rules of the road

- Stay local. Do not add SaaS STT/LLM without an explicit opt-in.
- Corrections markdown block must stay at the top of coach replies.
- Persist study checklist + profile in `localStorage` keys under `local-tutor:`.
