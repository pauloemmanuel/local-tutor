import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, List, Trash2 } from 'lucide-react';
import { useConversation } from '../hooks/useConversation';
import { TOPICS, sceneOf, splitTopic } from '../topics';
import { Scene, Teacher } from './art';
import { CallBar, Messages, Stage } from './Conversation';
import TeacherLine from './TeacherLine';
import { Button, Notice, Select } from './ui';

const load = (key, fallback) => {
  try {
    return JSON.parse(localStorage.getItem(`local-tutor:${key}`)) ?? fallback;
  } catch {
    return fallback;
  }
};
const save = (key, value) => localStorage.setItem(`local-tutor:${key}`, JSON.stringify(value));
const calm = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function Situations({ active, goal, onGoal, suggested, onBegin, onBack }) {
  const { title, detail } = splitTopic(suggested);
  return (
    <div className="mx-auto w-full max-w-5xl space-y-5 p-4 sm:space-y-8 sm:p-6 lg:p-8">
      {onBack && <Button variant="ghost" onClick={onBack}><ArrowLeft aria-hidden className="h-5 w-5" />Back to the conversation</Button>}
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-5">
        <div className="flex items-center gap-4">
          <Teacher mood="idle" className="h-20 w-20 shrink-0 sm:h-28 sm:w-28" />
          <div>
            <h2 className="text-2xl font-extrabold leading-tight text-ink sm:text-4xl">What do you want to talk about?</h2>
            <p className="mt-1 max-w-xl text-soft">It works like a call: the microphone stays open and you just talk. The teacher speaks Portuguese when you need it.</p>
          </div>
        </div>
        <div className="w-full sm:w-56"><Select label="Focus" options={Object.keys(TOPICS)} value={goal} onChange={onGoal} /></div>
      </div>
      <section className="grid items-center gap-x-5 gap-y-3 rounded-2xl bg-talk-soft p-5 sm:grid-cols-[1fr_15rem] sm:p-8 lg:grid-cols-[1fr_20rem]">
        <div>
          <p className="font-semibold text-talk">Suggested now</p>
          <h3 className="mt-1 text-2xl font-extrabold leading-tight text-ink sm:text-3xl">{title}</h3>
          {detail && <p className="mt-2 text-lg text-ink">{detail}</p>}
          <Button skill="talk" size="lg" className="mt-5" onClick={() => onBegin(suggested)}>Start the call<ArrowRight aria-hidden className="h-5 w-5" /></Button>
        </div>
        <Scene id={sceneOf(goal, suggested)} className="hidden h-auto w-full sm:block" />
      </section>
      <TeacherLine active={active} />
      <section>
        <h3 className="mb-4 text-xl font-bold text-ink">Other situations</h3>
        <ul className="grid gap-3 md:grid-cols-2">
          {TOPICS[goal].filter((t) => t !== suggested).map((topic) => {
            const part = splitTopic(topic);
            return (
              <li key={topic}>
                <button type="button" onClick={() => onBegin(topic)} className="flex h-full min-h-[72px] w-full items-center gap-4 rounded-xl bg-panel p-2 pr-4 text-left transition-colors hover:bg-talk-soft">
                  <Scene id={sceneOf(goal, topic)} className="h-16 w-24 shrink-0 rounded-lg" />
                  <span className="text-ink">
                    <span className="block font-semibold leading-snug">{part.title}</span>
                    {part.detail && <span className="block text-sm text-soft">{part.detail}</span>}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      </section>
    </div>
  );
}

export default function Talk({ active = true }) {
  const [goal, setGoal] = useState(() => (TOPICS[load('profile', {}).goal] ? load('profile', {}).goal : 'Senior engineer'));
  const [messages, setMessages] = useState(() => load('history', []));
  const [topic, setTopic] = useState(() => (messages.length ? load('topic', '') : ''));
  const [last, setLast] = useState(() => load('last-situation', ''));
  const [choosing, setChoosing] = useState(!messages.length);
  const [problem, setProblem] = useState(null); // { message, retry }
  const end = useRef(null);
  const heading = useRef(null);
  const talk = useConversation({ messages, setMessages, context: { topic, goal }, onProblem: setProblem });

  useEffect(() => save('profile', { goal }), [goal]);
  useEffect(() => save('topic', topic), [topic]);
  useEffect(() => save('last-situation', last), [last]);
  useEffect(() => save('history', messages.slice(-60)), [messages]);
  useEffect(() => {
    if (active && !choosing) end.current?.scrollIntoView({ behavior: calm() ? 'auto' : 'smooth', block: 'end' });
  }, [messages, problem, choosing, active]);
  // Another screen opened: no voice from here, and no open microphone.
  const { close } = talk;
  useEffect(() => { if (!active) close(); }, [active, close]);
  // The button that opened the conversation is gone: keep the keyboard focus on this screen.
  useEffect(() => { if (!choosing && active) heading.current?.focus({ preventScroll: true }); }, [choosing]); // eslint-disable-line react-hooks/exhaustive-deps

  const begin = async (next) => {
    setTopic(next);
    setLast(next);
    setChoosing(false);
    talk.begin(`Let's practice this situation: ${next}. Greet me, tell me in one sentence who you are in the scene, and start.`, { topic: next, goal });
    talk.open();
  };
  const clear = () => {
    talk.close();
    talk.reset();
    setTopic('');
    setProblem(null);
    setChoosing(true);
  };
  const list = TOPICS[goal];
  const suggested = list[(list.indexOf(last) + 1) % list.length]; // each visit starts somewhere new

  if (choosing) {
    return (
      <div className="flex-1">
        <Situations active={active} goal={goal} onGoal={setGoal} suggested={suggested} onBegin={begin} onBack={messages.length ? () => setChoosing(false) : null} />
      </div>
    );
  }
  return (
    <div className="flex min-h-0 flex-1 flex-col bg-page lg:flex-row">
      <Stage side talk={talk} />
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        <div className="shrink-0 border-b-2 border-line/50">
          <div className="mx-auto flex max-w-4xl items-center px-4 py-1 sm:px-6 sm:py-2">
            <h2 ref={heading} tabIndex={-1} title={topic || undefined} className="min-w-0 flex-1 truncate text-lg font-bold text-ink outline-none sm:text-xl">{splitTopic(topic || 'Free conversation').title}</h2>
            <Button variant="ghost" aria-label="Change situation" onClick={() => { talk.close(); setChoosing(true); }}>
              <List aria-hidden className="h-5 w-5" /><span className="hidden sm:inline">Situations</span>
            </Button>
            {messages.length > 0 && <Button variant="ghost" aria-label="Clear this conversation" title="Clear this conversation" onClick={clear}><Trash2 aria-hidden className="h-5 w-5" /></Button>}
          </div>
        </div>
        <div className="relative min-h-0 flex-1 overflow-y-auto">
          <div className="mx-auto flex min-h-full max-w-4xl flex-col gap-5 px-4 py-6 sm:px-6" aria-live="polite">
            {!messages.length && (
              <div className="m-auto flex max-w-md flex-col items-center text-center">
                <Scene id={sceneOf(goal, topic)} className="h-auto w-56 rounded-xl sm:w-72" />
                <p className="mt-4 text-soft">{problem ? 'The conversation did not start yet. The message below says why.' : 'Listen first: the teacher sets the scene. Then it is your turn.'}</p>
              </div>
            )}
            <Messages messages={messages} />
            <div ref={end} />
          </div>
        </div>
        <div className="shrink-0 bg-panel">
          <div className="mx-auto max-w-4xl px-4 py-3 sm:px-6">
            {problem && (
              <div className="mb-3">
                <Notice tone="warn" onClose={() => setProblem(null)}>
                  <p>{problem.message}</p>
                  {problem.retry && <Button variant="quiet" className="mt-2" onClick={problem.retry}>Try again</Button>}
                </Notice>
              </div>
            )}
            {talk.phase === 'idle' && !talk.isOpen && <TeacherLine active={active} className="mb-3" />}
            <CallBar talk={talk} />
          </div>
        </div>
      </div>
    </div>
  );
}
