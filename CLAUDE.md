# Local Tutor — agent notes

## Product

100% local English teacher (React + FastAPI + MLX) for a Brazilian senior software engineer. American English. Start: `./start.sh` (:3000). No cloud APIs.

## Graphify

Knowledge graph lives in `graphify-out/`. Prefer querying it before blind grepping:

```bash
graphify query "<question>"
graphify . --update          # after meaningful code changes
```

If `graphify-out/graph.json` is missing, run `graphify .` once.

## Hot paths

- `ear/server.py` — API, model loading and idle unloading, memory guard, localhost-only check
- `ear/teacher.py` — prompts: talk, correct, notes, lessons
- `ear/voice.py` — voices: Chatterbox for English, Kokoro for Portuguese, slow speech and second speakers
- `ear/level.py` + `ear/course.py` — the level (steady, by evidence), the handwritten lessons and the level test bank
- `ear/memory.py` — graph memory: what fits in the teacher's short context
- `ear/ear.py` — pronunciation: expected sound against the typical Brazilian mistake
- `ear/last_practice.py` + `ear/check_practice.py` — the last practice kept on this Mac, off by default, and its report
- `ear/store.py` — the Markdown files in `~/english`
- `ear/monitor.py` + `src/components/MonitorBar.jsx` — performance bar
- `src/hooks/useOpenMic.js` + `useConversation.js` — the live call: when the student starts, pauses, finishes, interrupts
- `src/components/` — Course, LessonPlayer, LevelTest, Talk, Pronounce, Progress; shared: `ui.jsx`, `art.jsx`, `picture.jsx` (pictures of personal lessons, chosen by `ear/picture.py`), `Conversation.jsx`

## Rules of the road

- Stay local. Do not add SaaS STT/LLM without an explicit opt-in. Never call OpenPronounce's text-to-speech: it uses Google.
- The teacher stops the student only for a mistake that came back in the same conversation, or a turn over one minute (`teacher.interruption`). Other corrections stay on the screen.
- The level is never chosen by the user and never jumps: only the full test sets it, or weeks of evidence. Do not make this faster.
- Navigation is a plain menu and lessons are cards. The user rejected the road/transit look.
- Dark mode: text on a skill color is `text-onaccent`, never white.
- Protect the SSD: no recordings on disk, except the last practice, and only when the student turns it on (`ear/last_practice.py`); load models on demand, never load one that does not fit in free memory. Bigger voices were tried: Qwen3-TTS 1.7B pushed 5 GB to swap.
- To show the user a lesson, write `~/english/lessons/YYYY-MM-DD-topic.md` with `## Exercises` and `## Answers` as numbered lists: the open page shows it at once.
