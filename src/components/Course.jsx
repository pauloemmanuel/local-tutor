import { useCallback, useEffect, useState } from 'react';
import { ArrowRight, Check, FileText } from 'lucide-react';
import { api } from '../services/api';
import { Button, Input, SKILLS, Working } from './ui';
import ExtraLesson from './Lessons';
import LessonPlayer from './LessonPlayer';
import LevelTest, { unfinished } from './LevelTest';
import LessonPicture from './picture';

const LEVELS = { A1: 'First steps', A2: 'Basic', B1: 'Independent', B2: 'Confident', C1: 'Advanced' };

const focusOf = (key) => SKILLS[key].label.toLowerCase();

const WAITING = {
  now: 'The teacher is writing your plan. It takes about a minute.',
  soon: 'The teacher writes your new plan in the next quiet moment.',
  later: 'The teacher could not write a new plan now. It tries again after your next lesson.',
};

function Plan({ plan, writing, onOpen }) {
  const note = { done: (s) => `Done, ${s.score} of 100`, current: () => 'Next', ready: () => 'Ready', planned: () => 'Not written yet' };
  return (
    <section className="panel grid gap-6 md:grid-cols-2 md:gap-10" aria-labelledby="plan">
      <div>
        <h2 id="plan" className="text-3xl font-extrabold leading-tight">Your plan</h2>
        <p className="mt-3 text-lg font-bold">{plan.focus ? `Focus: ${focusOf(plan.focus)}` : 'Balanced: all five skills'}{plan.second && `, then ${focusOf(plan.second)}`}</p>
        {plan.changed && <p className="mt-2">{plan.changed}</p>}
        <p className="mt-2 text-lg">{plan.why}</p>
        <div className="mt-4 text-soft" role="status">
          {plan.writing === 'now' ? <Working>{WAITING.now}</Working> : plan.writing ? <p>{WAITING[plan.writing]}</p>
            : writing && <Working>The teacher is writing a lesson for you. It takes about a minute.</Working>}
        </div>
      </div>
      {plan.steps.length > 0 && (
        <div>
          <h3 className="text-xl font-extrabold">Next lessons</h3>
          <ul className="-mx-3 mt-2">
            {plan.steps.map((s) => {
              const text = (
                <span className="block">
                  <span className={`block ${s.id ? 'font-bold' : ''}`}>{s.title}</span>
                  <span className="block text-soft">{SKILLS[s.skill].label}. {note[s.status](s)}</span>
                </span>
              );
              return (
                <li key={s.situation}>
                  {s.id ? <button type="button" onClick={() => onOpen(s.id)} className="flex min-h-[44px] w-full items-center rounded-lg px-3 py-2 text-left hover:bg-ink/10">{text}</button>
                    : <div className="px-3 py-2">{text}</div>}
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </section>
  );
}

export default function Course({ state, openLesson, retake, onError, active }) {
  const [open, setOpen] = useState(null);
  const [topic, setTopic] = useState('');
  const [asked, setAsked] = useState(false);
  const [testing, setTesting] = useState(() => !state?.level || unfinished());

  useEffect(() => { if (openLesson) setOpen({ extra: openLesson }); }, [openLesson]);
  useEffect(() => { if (!active) api.silence(); }, [active]);
  useEffect(() => { if (retake) { setOpen(null); setTesting(true); } }, [retake]);
  const close = useCallback(() => setOpen(null), []);

  if (!state) return <div className="p-8"><Working>Opening your course…</Working></div>;
  if (open?.extra) {
    const changed = state.lessons.find((l) => l.name === open.extra)?.changed;
    return <ExtraLesson name={open.extra} changed={changed} onClose={close} onError={onError} />;
  }
  if (testing || !state.level) return <LevelTest again={Boolean(state.level)} tests={state.tests} onClose={() => setTesting(false)} active={active} onError={onError} />;
  if (open?.id) return <LessonPlayer key={open.id} id={open.id} active={active} onClose={close} onError={onError} />;

  const current = state.stops.find((s) => s.status === 'current');
  const done = state.stops.filter((s) => s.status === 'done').length;
  const create = async (e) => {
    e.preventDefault();
    onError('');
    setAsked(true);
    try {
      await api.createLesson(topic);
      setTopic('');
    } catch (error) {
      onError(error.message);
    }
    setAsked(false);
  };

  return (
    <div className="mx-auto w-full max-w-6xl p-4 pb-16 md:p-8">
      {state.plan && <Plan plan={state.plan} writing={state.writing} onOpen={(id) => setOpen({ id })} />}
      {current && (
        <section className="mt-6 grid overflow-hidden rounded-2xl bg-panel md:grid-cols-2">
          <LessonPicture whole lesson={current} className="h-52 w-full object-cover md:h-full lg:min-h-[320px]" />
          <div className="flex flex-col justify-center gap-3 p-6 lg:gap-4 lg:p-10">
            <p className="font-bold text-soft">{current.personal ? 'Your next lesson' : 'Starter lesson'}, level {current.level}</p>
            <h2 className="text-3xl font-extrabold leading-tight lg:text-4xl">{current.title}</h2>
            <p className="text-lg text-soft">{current.situation}</p>
            {!current.personal && <p className="text-soft">Your own lesson is not ready yet. {current.score == null ? 'You can start with this one.' : 'Do this one again for a better score.'}</p>}
            <div><Button size="lg" onClick={() => setOpen({ id: current.id })}>Start the lesson<ArrowRight className="h-5 w-5" /></Button></div>
          </div>
        </section>
      )}
      <section className="mt-12">
        <h2 className="text-2xl font-extrabold">Your lessons</h2>
        <p className="mb-6 mt-1 text-soft">{done} completed. The teacher writes new ones for you as you advance.</p>
        {Object.entries(LEVELS).map(([level, label]) => {
          const list = state.stops.filter((s) => s.level === level);
          return list.length > 0 && (
            <div key={level} className="mb-10">
              <h3 className="mb-3 flex items-baseline gap-2 text-xl font-extrabold">{level}<span className="text-base font-medium text-soft">{label}{level === state.level.level && ', your level now'}</span></h3>
              <ul className="grid gap-3 sm:grid-cols-2 sm:gap-4 lg:grid-cols-4">
                {list.map((s) => (
                  <li key={s.id}>
                    <button type="button" onClick={() => setOpen({ id: s.id })} className={`group flex h-full w-full overflow-hidden rounded-xl bg-panel text-left sm:flex-col ${s.status === 'current' ? 'ring-[3px] ring-accent' : ''}`}>
                      <LessonPicture whole lesson={s} className="min-h-24 w-36 shrink-0 self-stretch sm:aspect-video sm:min-h-0 sm:w-full" />
                      <span className="flex min-w-0 flex-1 flex-col gap-1 p-4">
                        <span className="text-lg font-bold leading-snug decoration-2 underline-offset-4 group-hover:underline">{s.title}</span>
                        <span className="mt-auto flex items-center gap-1.5 text-soft">
                          {s.status === 'done' ? <><Check aria-hidden className="h-4 w-4 text-good" strokeWidth={3} />Done, {s.score} of 100{!s.personal && ', starter lesson'}</> : <>{s.status === 'current' && <strong className="text-ink">Next:</strong>}{s.minutes} min{s.personal ? ', written for you' : ', starter lesson'}</>}
                        </span>
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
        {state.writing && !state.plan && <div className="mt-6"><Working>The teacher is writing a new lesson for you. It takes about 30 seconds.</Working></div>}
      </section>
      <section className="mt-12 grid items-start gap-6 md:grid-cols-2">
        <form onSubmit={create} className="panel">
          <h2 className="text-xl font-extrabold">Create a lesson</h2>
          <p className="mb-4 mt-1 text-soft">Tell me a situation, and I will write a full lesson about it.</p>
          <div className="flex gap-3">
            <Input aria-label="Situation" value={topic} maxLength={120} placeholder="A call with a client who is angry" onChange={(e) => setTopic(e.target.value)} />
            <Button type="submit" disabled={asked || state.writing || topic.trim().length < 3}>Create</Button>
          </div>
        </form>
        {state.lessons.length > 0 && (
          <div className="panel">
            <h2 className="mb-3 text-xl font-extrabold">Short lessons from your mistakes</h2>
            <ul className="-mx-3">
              {state.lessons.map((l) => (
                <li key={l.name}>
                  <button type="button" onClick={() => setOpen({ extra: l.name })} className="flex min-h-[44px] w-full items-center gap-3 rounded-lg px-3 text-left font-bold hover:bg-ink/10">
                    <FileText aria-hidden className="h-5 w-5 shrink-0 text-soft" /><span className="block first-letter:uppercase">{l.title.replace(/^Lesson:\s*/, '')}</span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>
    </div>
  );
}
