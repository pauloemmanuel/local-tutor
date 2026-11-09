import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  BookOpen,
  Loader2,
  Mic,
  MicOff,
  Send,
  Sparkles,
  Volume2,
} from 'lucide-react';
import { useAudioRecorder } from './hooks/useAudioRecorder';
import { aiService } from './services/aiService';

const LEVELS = ['Beginner', 'Intermediate', 'Advanced'];
const GOALS = ['Business', 'Travel', 'Daily Conversation'];
const PIPELINE = {
  Idle: 'Idle',
  Recording: 'Recording',
  Transcribing: 'Transcribing',
  Thinking: 'Thinking',
};

const PROFILE_KEY = 'local-tutor:profile';
const CHECKLIST_KEY = 'local-tutor:checklist';
const HISTORY_KEY = 'local-tutor:history';

const STUDY_PLAN = {
  Beginner: {
    Business: [
      'Week 1: Introduce yourself and your role in simple present',
      'Week 2: Practice polite email openers and closings',
      'Week 3: Describe your daily work routine out loud',
      'Week 4: Role-play a short standup update (2 minutes)',
    ],
    Travel: [
      'Week 1: Airport check-in phrases and questions',
      'Week 2: Hotel booking and room requests',
      'Week 3: Ordering food and asking for directions',
      'Week 4: Handle a delayed flight conversation',
    ],
    'Daily Conversation': [
      'Week 1: Greetings, small talk, and saying goodbye',
      'Week 2: Talk about hobbies using like / love / enjoy',
      'Week 3: Describe your hometown and family',
      'Week 4: Practice weekend plans with going to / will',
    ],
  },
  Intermediate: {
    Business: [
      'Week 1: Present a project update with clear structure',
      'Week 2: Soften disagreements in meetings',
      'Week 3: Negotiate deadlines without sounding rude',
      'Week 4: Record a 3-minute product pitch and review it',
    ],
    Travel: [
      'Week 1: Explain itinerary changes and preferences',
      'Week 2: Ask for recommendations like a local',
      'Week 3: Resolve a booking mistake calmly',
      'Week 4: Share a travel story with past continuous',
    ],
    'Daily Conversation': [
      'Week 1: Compare options using comparatives / superlatives',
      'Week 2: Give advice with should / could / would',
      'Week 3: Tell a story with clear beginning–middle–end',
      'Week 4: Debate a light topic and support your opinion',
    ],
  },
  Advanced: {
    Business: [
      'Week 1: Lead a meeting opening and agenda framing',
      'Week 2: Deliver constructive feedback with nuance',
      'Week 3: Handle pushback and clarify next steps',
      'Week 4: Impromptu Q&A after a stakeholder brief',
    ],
    Travel: [
      'Week 1: Negotiate upgrades and policy exceptions',
      'Week 2: Discuss culture and etiquette with locals',
      'Week 3: Narrate unexpected travel problems precisely',
      'Week 4: Give a rich destination recommendation',
    ],
    'Daily Conversation': [
      'Week 1: Use idioms naturally in casual chat',
      'Week 2: Argue both sides of a social topic',
      'Week 3: Paraphrase complex ideas in plain English',
      'Week 4: Free talk for 10 minutes with self-correction',
    ],
  },
};

function loadJson(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return fallback;
    return JSON.parse(raw);
  } catch {
    return fallback;
  }
}

function stripCorrectionsForSpeech(markdown) {
  const withoutHeading = markdown.replace(/^###\s*🛠️\s*Corrections:.*$/gim, '');
  const lines = withoutHeading.split('\n');
  const kept = [];
  let inList = false;

  for (const line of lines) {
    const trimmed = line.trim();
    if (/^[-*]\s+/.test(trimmed) || /^\*\*O que você disse/.test(trimmed)) {
      inList = true;
      continue;
    }
    if (inList && trimmed === '') {
      inList = false;
      continue;
    }
    if (inList) continue;
    kept.push(line);
  }

  return kept
    .join('\n')
    .replace(/[#>*_`]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function speakEnglish(text) {
  if (!text || !window.speechSynthesis) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  const voices = window.speechSynthesis.getVoices();
  const preferred =
    voices.find((v) => v.lang === 'en-US') ||
    voices.find((v) => v.lang === 'en-GB') ||
    voices.find((v) => v.lang?.startsWith('en'));
  if (preferred) utterance.voice = preferred;
  utterance.lang = preferred?.lang || 'en-US';
  utterance.rate = 0.95;
  window.speechSynthesis.speak(utterance);
}

function StatusBadge({ status }) {
  const map = {
    Idle: { label: 'Ready', className: 'bg-zinc-800 text-zinc-200' },
    Recording: { label: 'Recording', className: 'bg-rose-950 text-rose-200' },
    Transcribing: {
      label: 'Transcribing',
      className: 'bg-sky-950 text-sky-200',
    },
    Thinking: {
      label: 'Thinking',
      className: 'bg-emerald-950 text-emerald-200',
    },
  };
  const meta = map[status] || map.Idle;
  const busy = status !== PIPELINE.Idle && status !== PIPELINE.Recording;

  return (
    <span
      className={`inline-flex items-center gap-2 rounded-md px-3 py-1.5 text-xs font-semibold tracking-wide ${meta.className}`}
    >
      {busy ? (
        <Loader2 className="h-3.5 w-3.5 animate-spin" />
      ) : status === PIPELINE.Recording ? (
        <span className="h-2 w-2 animate-pulseDot rounded-full bg-rose-400" />
      ) : (
        <Sparkles className="h-3.5 w-3.5 text-emerald-400" />
      )}
      {meta.label}
    </span>
  );
}

function MarkdownMessage({ content }) {
  const parts = content.split(/(?=###\s*🛠️\s*Corrections:)/i);
  return (
    <div className="prose-chat space-y-2 text-sm">
      {parts.map((part, idx) => {
        const isCorrection = /^###\s*🛠️\s*Corrections:/i.test(part.trim());
        return (
          <div
            key={idx}
            className={isCorrection ? 'correction-block' : undefined}
          >
            <ReactMarkdown>{part.trim()}</ReactMarkdown>
          </div>
        );
      })}
    </div>
  );
}

export default function App() {
  const [level, setLevel] = useState(
    () => loadJson(PROFILE_KEY, {}).level || 'Intermediate'
  );
  const [goal, setGoal] = useState(
    () => loadJson(PROFILE_KEY, {}).goal || 'Daily Conversation'
  );
  const [checked, setChecked] = useState(() => loadJson(CHECKLIST_KEY, {}));
  const [messages, setMessages] = useState(() => loadJson(HISTORY_KEY, []));
  const [input, setInput] = useState('');
  const [status, setStatus] = useState(PIPELINE.Idle);
  const [error, setError] = useState('');
  const [modelName] = useState(
    () => import.meta.env.VITE_LLM_MODEL || 'llama3.2'
  );

  const {
    isRecording,
    audioBlob,
    startRecording,
    stopRecording,
    setAudioBlob,
  } = useAudioRecorder();

  const chatEndRef = useRef(null);
  const processingRef = useRef(false);
  const lastSpokenId = useRef(null);

  const tasks = useMemo(
    () => STUDY_PLAN[level]?.[goal] || STUDY_PLAN.Intermediate['Daily Conversation'],
    [level, goal]
  );

  const checklistId = `${level}::${goal}`;

  useEffect(() => {
    localStorage.setItem(PROFILE_KEY, JSON.stringify({ level, goal }));
  }, [level, goal]);

  useEffect(() => {
    localStorage.setItem(CHECKLIST_KEY, JSON.stringify(checked));
  }, [checked]);

  useEffect(() => {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(messages));
  }, [messages]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, status]);

  useEffect(() => {
    const warm = () => window.speechSynthesis.getVoices();
    warm();
    window.speechSynthesis?.addEventListener?.('voiceschanged', warm);
    return () => {
      window.speechSynthesis?.removeEventListener?.('voiceschanged', warm);
      window.speechSynthesis?.cancel();
    };
  }, []);

  useEffect(() => {
    const last = [...messages].reverse().find((m) => m.role === 'assistant');
    if (!last || last.id === lastSpokenId.current) return;
    lastSpokenId.current = last.id;
    speakEnglish(stripCorrectionsForSpeech(last.content));
  }, [messages]);

  const toggleTask = (index) => {
    setChecked((prev) => {
      const bucket = { ...(prev[checklistId] || {}) };
      bucket[index] = !bucket[index];
      return { ...prev, [checklistId]: bucket };
    });
  };

  const sendText = useCallback(
    async (userText) => {
      const trimmed = userText.trim();
      if (!trimmed || processingRef.current) return;

      processingRef.current = true;
      setError('');
      setInput('');

      const userMsg = {
        id: crypto.randomUUID(),
        role: 'user',
        content: trimmed,
      };
      const nextHistory = [...messages, userMsg];
      setMessages(nextHistory);
      setStatus(PIPELINE.Thinking);

      try {
        const apiHistory = nextHistory.map(({ role, content }) => ({
          role,
          content,
        }));
        const reply = await aiService.chat(
          apiHistory.slice(0, -1),
          trimmed,
          modelName
        );
        setMessages((prev) => [
          ...prev,
          {
            id: crypto.randomUUID(),
            role: 'assistant',
            content: reply,
          },
        ]);
      } catch (err) {
        console.error(err);
        setError(
          err.message ||
            'LLM request failed. Is Ollama running on port 11434?'
        );
      } finally {
        setStatus(PIPELINE.Idle);
        processingRef.current = false;
      }
    },
    [messages, modelName]
  );

  useEffect(() => {
    if (!audioBlob || processingRef.current) return;

    const run = async () => {
      processingRef.current = true;
      setError('');
      setStatus(PIPELINE.Transcribing);
      try {
        const text = await aiService.transcribe(audioBlob);
        setAudioBlob(null);
        if (!text?.trim()) {
          setError('No speech detected. Try recording again.');
          setStatus(PIPELINE.Idle);
          processingRef.current = false;
          return;
        }
        processingRef.current = false;
        await sendText(text.trim());
      } catch (err) {
        console.error(err);
        setAudioBlob(null);
        setError(
          err.message ||
            'Whisper failed. Is LM Studio serving /v1/audio/transcriptions on 1234?'
        );
        setStatus(PIPELINE.Idle);
        processingRef.current = false;
      }
    };

    run();
  }, [audioBlob, sendText, setAudioBlob]);

  useEffect(() => {
    setStatus(isRecording ? PIPELINE.Recording : (s) =>
      s === PIPELINE.Recording ? PIPELINE.Idle : s
    );
  }, [isRecording]);

  const onSubmit = (e) => {
    e.preventDefault();
    sendText(input);
  };

  const onMicClick = async () => {
    setError('');
    if (isRecording) {
      stopRecording();
      return;
    }
    await startRecording();
  };

  const busy =
    status === PIPELINE.Transcribing || status === PIPELINE.Thinking;

  return (
    <div className="flex h-full min-h-screen bg-zinc-950 text-zinc-50">
      <aside className="flex w-80 shrink-0 flex-col border-r border-zinc-800 bg-zinc-950">
        <div className="border-b border-zinc-800 px-5 py-5">
          <div className="mb-1 flex items-center gap-2 text-emerald-400">
            <BookOpen className="h-5 w-5" />
            <span className="font-display text-sm font-semibold tracking-wide">
              Study Planner
            </span>
          </div>
          <p className="text-xs leading-relaxed text-zinc-300">
            Client-side plan for 4 weeks. Progress stays on this Mac via
            localStorage.
          </p>
        </div>

        <div className="space-y-4 border-b border-zinc-800 px-5 py-4">
          <label className="block">
            <span className="mb-1.5 block text-xs font-semibold text-zinc-100">
              English Level
            </span>
            <select
              value={level}
              onChange={(e) => setLevel(e.target.value)}
              className="w-full rounded-md border border-zinc-700 bg-zinc-900 px-3 py-2 text-sm text-zinc-50 outline-none ring-emerald-500 focus:ring-2"
            >
              {LEVELS.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>

          <label className="block">
            <span className="mb-1.5 block text-xs font-semibold text-zinc-100">
              Goal
            </span>
            <select
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
              className="w-full rounded-md border border-zinc-700 bg-zinc-900 px-3 py-2 text-sm text-zinc-50 outline-none ring-emerald-500 focus:ring-2"
            >
              {GOALS.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4">
          <h2 className="mb-3 font-display text-sm font-semibold text-zinc-50">
            4-Week Checklist
          </h2>
          <ul className="space-y-3">
            {tasks.map((task, index) => {
              const done = Boolean(checked[checklistId]?.[index]);
              return (
                <li key={task}>
                  <label className="flex cursor-pointer items-start gap-3 rounded-md border border-zinc-800 bg-zinc-900/80 p-3 hover:border-zinc-700">
                    <input
                      type="checkbox"
                      checked={done}
                      onChange={() => toggleTask(index)}
                      className="mt-0.5 h-4 w-4 accent-emerald-500"
                    />
                    <span
                      className={`text-sm leading-snug ${
                        done
                          ? 'text-zinc-400 line-through'
                          : 'text-zinc-100'
                      }`}
                    >
                      {task}
                    </span>
                  </label>
                </li>
              );
            })}
          </ul>
        </div>
      </aside>

      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-zinc-800 px-6 py-4">
          <div>
            <h1 className="font-display text-xl font-semibold text-zinc-50">
              Local Tutor
            </h1>
            <p className="mt-0.5 text-xs text-zinc-300">
              Whisper (LM Studio) → LLM (Ollama) → macOS Speech Synthesis
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden items-center gap-1.5 text-xs text-zinc-300 sm:inline-flex">
              <Volume2 className="h-3.5 w-3.5" />
              TTS on reply
            </span>
            <StatusBadge status={status} />
          </div>
        </header>

        <section className="flex-1 overflow-y-auto px-6 py-6">
          {messages.length === 0 && (
            <div className="mx-auto mt-16 max-w-xl rounded-lg border border-dashed border-zinc-700 bg-zinc-900/40 p-8 text-center">
              <p className="font-display text-lg font-semibold text-zinc-50">
                Practice out loud. Stay private.
              </p>
              <p className="mt-2 text-sm leading-relaxed text-zinc-300">
                Hit the mic or type a message. Corrections appear first, then a
                natural English follow-up — spoken with your system voice.
              </p>
            </div>
          )}

          <div className="mx-auto flex max-w-3xl flex-col gap-4">
            {messages.map((msg) => (
              <article
                key={msg.id}
                className={`max-w-[92%] rounded-lg px-4 py-3 ${
                  msg.role === 'user'
                    ? 'ml-auto bg-emerald-600 text-zinc-50'
                    : 'mr-auto border border-zinc-800 bg-zinc-900'
                }`}
              >
                {msg.role === 'assistant' ? (
                  <MarkdownMessage content={msg.content} />
                ) : (
                  <p className="text-sm leading-relaxed">{msg.content}</p>
                )}
              </article>
            ))}

            {busy && (
              <div className="mr-auto flex items-center gap-2 rounded-lg border border-zinc-800 bg-zinc-900 px-4 py-3 text-sm text-zinc-200">
                <Loader2 className="h-4 w-4 animate-spin text-emerald-400" />
                {status === PIPELINE.Transcribing
                  ? 'Transcribing with Whisper…'
                  : 'Coach is thinking…'}
              </div>
            )}
            <div ref={chatEndRef} />
          </div>
        </section>

        {error && (
          <div className="border-t border-rose-900/60 bg-rose-950/40 px-6 py-2 text-sm text-rose-200">
            {error}
          </div>
        )}

        <footer className="border-t border-zinc-800 bg-zinc-950 px-6 py-4">
          <form
            onSubmit={onSubmit}
            className="mx-auto flex max-w-3xl items-end gap-3"
          >
            <button
              type="button"
              onClick={onMicClick}
              disabled={busy}
              aria-label={isRecording ? 'Stop recording' : 'Start recording'}
              className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-md transition ${
                isRecording
                  ? 'bg-rose-600 text-white hover:bg-rose-500'
                  : 'bg-zinc-800 text-zinc-50 hover:bg-zinc-700'
              } disabled:cursor-not-allowed disabled:opacity-50`}
            >
              {isRecording ? (
                <MicOff className="h-5 w-5" />
              ) : (
                <Mic className="h-5 w-5" />
              )}
            </button>

            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={busy || isRecording}
              placeholder={
                isRecording
                  ? 'Listening… click the mic to stop'
                  : 'Type in English, or use the mic…'
              }
              className="min-w-0 flex-1 rounded-md border border-zinc-700 bg-zinc-900 px-4 py-3 text-sm text-zinc-50 outline-none ring-emerald-500 placeholder:text-zinc-500 focus:ring-2 disabled:opacity-60"
            />

            <button
              type="submit"
              disabled={busy || isRecording || !input.trim()}
              className="flex h-12 items-center gap-2 rounded-md bg-emerald-600 px-4 text-sm font-semibold text-zinc-50 hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              Send
            </button>
          </form>
        </footer>
      </main>
    </div>
  );
}
