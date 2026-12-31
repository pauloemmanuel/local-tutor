import { useCallback, useEffect, useRef, useState } from 'react';
import { BookOpen, LineChart, MessageCircle, Mic } from 'lucide-react';
import { api } from './services/api';
import Course from './components/Course';
import Talk from './components/Talk';
import Pronounce from './components/Pronounce';
import Progress from './components/Progress';
import MonitorBar from './components/MonitorBar';
import { Button, Notice, Working } from './components/ui';

const TABS = [
  ['course', 'Lessons', BookOpen],
  ['talk', 'Talk', MessageCircle],
  ['pronounce', 'Pronunciation', Mic],
  ['progress', 'Progress', LineChart],
];

function Tabs({ tab, onPick, className, phone }) {
  return (
    <nav aria-label="Main" className={className}>
      <ul className={`flex ${phone ? '' : 'gap-1'}`}>
        {TABS.map(([id, label, Icon]) => {
          const here = tab === id;
          return (
            <li key={id} className={phone ? 'min-w-0 flex-1' : ''}>
              <button type="button" onClick={() => onPick(id)} aria-current={here ? 'page' : undefined}
                className={`flex w-full items-center justify-center font-bold transition-colors ${
                  phone ? 'h-16 flex-col gap-1 text-xs' : 'h-11 gap-2 rounded-lg px-4 text-base'} ${
                  here ? (phone ? 'text-ink' : 'bg-ink/15 text-ink') : 'text-soft hover:text-ink'}`}>
                <Icon aria-hidden className={`h-5 w-5 ${phone ? '' : 'hidden lg:block'}`} strokeWidth={here ? 2.75 : 2} />
                {label}
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

/**
 * The schwa (ə), the most common sound of English and one Portuguese does not write. It is also a speech bubble,
 * and the coral bar is the tongue, resting in the middle of the mouth, as it does for this sound.
 * The same paths are in public/favicon.svg. Heights are even numbers, so the edges stay sharp at 16 and 32 px.
 */
function Logo() {
  return (
    <svg aria-hidden viewBox="4 3.5 24 26" className="h-[39px] w-9 shrink-0">
      <path d="M4.17 14H23.6V18H4.17A12 12 0 0 1 4.17 14Z" fill="#ff8a6b" />
      <path d="M7.08 7.97A12 12 0 0 1 28 16A12 12 0 0 1 17.34 27.92L5.66 29.24L4.16 18H9.29A7 7 0 0 0 23 16A7 7 0 0 0 10.8 11.32Z" fill="var(--c-ink)" />
    </svg>
  );
}

/** The level the tutor measured, and how far the next one is. */
function LevelSign({ level, onClick }) {
  const progress = Math.round(Math.min(100, Math.max(0, level.progress || 0)));
  const text = level.next ? `Level ${level.level}, ${progress}% of the way to ${level.next}` : `Level ${level.level}`;
  return (
    <button type="button" onClick={onClick} aria-label={`${text}. Open progress`} title={text}
      className="flex min-h-11 shrink-0 items-center gap-2.5 rounded-lg px-1.5 transition-colors hover:bg-ink/10">
      <span className="rounded-md bg-ink px-2 pb-0.5 pt-1 text-lg font-extrabold leading-tight text-onaccent">{level.level}</span>
      {level.next && (
        <>
          <span className="block h-2 w-12 md:hidden lg:block overflow-hidden rounded-full bg-line">
            <span className="block h-full bg-ink" style={{ width: `${progress}%` }} />
          </span>
          <span className="font-bold text-soft md:hidden lg:inline">{level.next}</span>
        </>
      )}
    </button>
  );
}

const view = (shown) => (shown ? 'relative flex min-h-0 flex-1 flex-col overflow-y-auto' : 'hidden');

export default function App() {
  const [tab, setTab] = useState('course');
  const [state, setState] = useState(null);
  const [lesson, setLesson] = useState('');
  const [error, setError] = useState('');
  const [retake, setRetake] = useState(0);
  const known = useRef(null);

  // Lessons can be written outside this page (for example by Claude Code): show new ones at once.
  const refresh = useCallback(async () => {
    try {
      const next = await api.state();
      const names = next.lessons.map((l) => l.name);
      const fresh = known.current && names.find((n) => !known.current.includes(n));
      known.current = names;
      setState(next);
      if (fresh) {
        setLesson(fresh);
        setTab('course');
      }
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => {
    refresh();
    const events = api.events();
    events.onmessage = refresh;
    // An old tab: another one may have saved a level or a lesson.
    const look = () => { if (!document.hidden) refresh(); };
    window.addEventListener('focus', look);
    document.addEventListener('visibilitychange', look);
    return () => {
      events.close();
      window.removeEventListener('focus', look);
      document.removeEventListener('visibilitychange', look);
    };
  }, [refresh]);

  const pick = (id) => { setError(''); setTab(id); };
  const retry = () => { setError(''); refresh(); };

  return (
    <div className="flex h-dvh flex-col">
      <header className="sign flex shrink-0 items-center gap-x-6 px-4 md:h-16 md:px-6 lg:px-8">
        <h1 className="mr-auto flex items-center gap-3 whitespace-nowrap py-2.5 text-xl font-extrabold leading-[0.95] tracking-[-0.03em]">
          <Logo />
          <span>Local<br /> Tutor</span>
        </h1>
        <Tabs tab={tab} onPick={pick} className="hidden md:block" />
        {state?.level && <LevelSign level={state.level} onClick={() => pick('progress')} />}
      </header>
      {error && (
        <div className="shrink-0 px-4 pt-3 md:px-8"><Notice tone="bad" onClose={() => setError('')}>{error}</Notice></div>
      )}
      <main className="flex min-h-0 flex-1 flex-col">
        {!state && tab !== 'talk' && (
          <div className="flex flex-1 items-center justify-center p-6">
            {error ? <Button onClick={retry}>Try again</Button> : <Working>Opening your course…</Working>}
          </div>
        )}
        {/* Course and Talk stay mounted so a lesson or an answer is not lost when the tab changes. */}
        {state && (
          <div className={view(tab === 'course')}>
            <Course state={state} openLesson={lesson} retake={retake} onError={setError} active={tab === 'course'} />
          </div>
        )}
        <div className={view(tab === 'talk')}><Talk active={tab === 'talk'} /></div>
        {state && tab === 'pronounce' && (
          <div className={view(true)}><Pronounce sentences={state.sentences} history={state.pronunciation} onError={setError} /></div>
        )}
        {state && tab === 'progress' && (
          <div className={view(true)}>
            <Progress onRetake={() => { setRetake((n) => n + 1); pick('course'); }} level={state.level} mistakes={state.mistakes} pronunciation={state.pronunciation} notes={state.notes}
              completed={state.completed || []} />
          </div>
        )}
      </main>
      <MonitorBar onError={setError} />
      <Tabs phone tab={tab} onPick={pick} className="sign shrink-0 pb-[env(safe-area-inset-bottom)] md:hidden" />
    </div>
  );
}
