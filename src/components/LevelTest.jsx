import { useEffect, useRef, useState } from 'react';
import { ArrowRight, Volume2 } from 'lucide-react';
import { api } from '../services/api';
import { clock, useAudioRecorder } from '../hooks/useAudioRecorder';
import { Teacher } from './art';
import { HearYourself } from './HearYourself';
import TeacherLine from './TeacherLine';
import { Button, Meter, MicButton, Panel, SKILLS, Steps, Working } from './ui';

const KEY = 'local-tutor:level-test';
const DAY = 24 * 60 * 60 * 1000;
const PARTS = [['quiz', 'Questions'], ['writing', 'Writing'], ['read', 'Pronunciation'], ['speak', 'Interview']];
const INTRO = [
  ['Questions', 'Grammar, vocabulary and listening, from easy to very hard'],
  ['Writing', 'One real message from work'],
  ['Pronunciation', 'Read three sentences aloud'],
  ['Interview', 'Answer three questions by voice'],
];
const EMPTY = { part: 'intro', at: 0, answers: {}, misses: 0, writing: '', speaking: [], seconds: 0, sounds: [] };
const count = (text) => text.trim().split(/\s+/).filter(Boolean).length;
const saved = () => {
  try {
    const old = JSON.parse(localStorage.getItem(KEY));
    return old.done || Date.now() - old.started < DAY ? { ...old, left: false } : EMPTY; // finished, it only waits for the teacher
  } catch {
    return EMPTY;
  }
};

/** A test that was open when the page closed. */
export const unfinished = () => {
  try {
    return saved().part !== 'intro' && !JSON.parse(localStorage.getItem(KEY)).left;
  } catch {
    return false;
  }
};

/** The full level test: questions, writing, pronunciation and a spoken interview. It can be taken again with other questions. */
export default function LevelTest({ again, tests = 0, active = true, onClose, onError }) {
  const [t, setT] = useState(saved);
  const [work, setWork] = useState('');
  const [heard, setHeard] = useState({}); // text: how many times it really played
  const [playing, setPlaying] = useState('');
  const [sounding, setSounding] = useState(false); // false: the sound is still being made
  const [note, setNote] = useState('');
  const [result, setResult] = useState(null);
  const [waiting, setWaiting] = useState(null); // no memory for the teacher at the end: { message }
  const [teacher, setTeacher] = useState(null);
  const { test } = t;
  const heading = useRef(null);
  const reads = useRef([]); // the sentences read aloud, to hear after the result. Only in memory
  const moved = useRef(false);
  const go = (fields) => { moved.current = true; setNote(''); setT((old) => ({ ...old, ...fields })); };
  useEffect(() => { localStorage.setItem(KEY, JSON.stringify(t)); }, [t]);
  // The answer that was pressed is gone: the keyboard and the screen reader go to the new question.
  useEffect(() => {
    if (moved.current) heading.current?.focus();
    moved.current = false;
  }, [t.part, t.at]);
  useEffect(() => () => api.silence(), []);
  const testing = active && t.part !== 'intro' && !result;
  useEffect(() => (testing ? api.doing('test') : undefined), [testing]);

  // Another tab saved a level after this test was opened: it is old. A test that started after that level goes on.
  const [opened] = useState(tests);
  const old = !work && !result && tests > (t.test ? t.test.tests ?? opened : opened);
  useEffect(() => {
    if (!old) return;
    api.silence();
    try {
      const kept = JSON.parse(localStorage.getItem(KEY));
      if (!kept?.test || (kept.test.tests ?? opened) < tests) localStorage.removeItem(KEY); // the other tab may have a new test there
    } catch { /* nothing is saved */ }
    onClose();
  }, [old]); // eslint-disable-line react-hooks/exhaustive-deps

  const attempt = async (label, job) => {
    setWork(label);
    onError('');
    try {
      await job();
    } catch (e) {
      onError(e.message);
    }
    setWork('');
  };
  const play = async (text) => {
    onError('');
    setPlaying(text);
    setSounding(false);
    try {
      if (await api.say(text, { onPlay: () => setSounding(true) })) setHeard((all) => ({ ...all, [text]: (all[text] || 0) + 1 }));
    } catch (e) {
      onError(e.message);
    }
    setPlaying((now) => (now === text ? '' : now));
  };
  const question = t.part === 'quiz' && test.questions[t.at];
  const times = (question && heard[question.say]) || 0;
  const sentence = t.part === 'read' && test.read[t.at];
  const topic = t.part === 'speak' && test.speak[t.at];

  // The questions have a fixed order, so the next listening one is known. Only "I don't know" can end the part before it.
  const soon = !active ? [] : question ? test.questions.slice(t.at).filter((q) => q.say).slice(0, question.say ? 2 : 1).map((q) => [q.say]) : topic ? [[topic]] : [];
  useEffect(() => { api.prepare(soon); }, [active, t.part, t.at, test]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => { api.prepare([]); }, []);
  const enough = count(t.writing) >= 40;
  const next = !active ? '' : t.part === 'writing' && enough ? 'ear' : topic && t.at === 0 ? 'transcriber' : '';
  useEffect(() => { if (next) api.ready(next); }, [next]);

  const answer = (option) => {
    api.silence();
    const answers = option === null ? t.answers : { ...t.answers, [question.id]: option };
    const misses = t.misses + (option === null ? 1 : 0);
    const last = t.at === test.questions.length - 1;
    const levelEnds = last || test.questions[t.at + 1].level !== question.level;
    // Four "I don't know" in one level: the next levels would only be frustrating.
    if (last || (levelEnds && misses >= 4)) go({ answers, part: 'writing', at: 0, misses: 0 });
    else go({ answers, at: t.at + 1, misses: levelEnds ? 0 : misses });
  };
  const judge = (all, fits) => attempt('Studying your answers. This takes about 20 seconds…', async () => {
    const { answers, writing, speaking, seconds, sounds } = all;
    try {
      const found = await api.finishTest({ answers, writing, speaking, seconds, sounds });
      localStorage.removeItem(KEY);
      setResult(found);
    } catch (e) {
      if (e.status !== 409) {
        setWaiting(null);
        throw e;
      }
      setWaiting({ message: fits ? e.message : '' }); // the line about the teacher does not know this reason
    }
  });
  const finish = (all) => {
    go({ ...all, done: true });
    return judge(all);
  };
  useEffect(() => { if (t.done) judge(t); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  // Also while the student is in another window, closing apps.
  useEffect(() => {
    if (!waiting) return undefined;
    let alive = true;
    let timer;
    const look = async () => {
      const now = await api.teacher().catch(() => null);
      if (!alive) return;
      if (now?.teacher && !now.loading) judge(t, true);
      else timer = setTimeout(look, 5000);
    };
    timer = setTimeout(look, 5000);
    return () => { alive = false; clearTimeout(timer); };
  }, [waiting]); // eslint-disable-line react-hooks/exhaustive-deps
  const leave = () => {
    localStorage.setItem(KEY, JSON.stringify({ ...t, left: true }));
    onClose();
  };
  const mic = useAudioRecorder((blob) => attempt(sentence ? 'Listening to your sounds…' : 'Writing down what you said…', async () => {
    if (sentence) {
      const { reasons, findings } = await api.pronounce(blob, sentence, 'level-test');
      if (reasons.length) {
        setNote(`I could not judge that one: ${reasons.join('; ')}. Read it once more.`);
        return;
      }
      reads.current.push({ text: sentence, blob });
      const sounds = [...t.sounds, findings.length];
      go(t.at + 1 < test.read.length ? { sounds, at: t.at + 1 } : { sounds, part: 'speak', at: 0 });
    } else {
      const { text, seconds } = await api.transcribe(blob);
      if (count(text) < 12) {
        setNote(`I heard: "${text}". That is very short. Answer again with two or three sentences.`);
        return;
      }
      const next = { ...t, speaking: [...t.speaking, text], seconds: t.seconds + seconds, at: t.at + 1 };
      go(next);
      if (next.at === test.speak.length) await finish(next);
    }
  }), onError);

  if (result) {
    return (
      <Frame>
        <div className="flex items-center gap-4 sm:gap-6">
          <Teacher mood="happy" className="h-24 w-24 shrink-0 sm:h-32 sm:w-32" />
          <div>
            <h2 className="text-lg font-bold">Your level is <span className="block text-7xl font-extrabold leading-none">{result.level}</span></h2>
            {result.before && result.before !== result.level && <p className="mt-2 text-soft">It was {result.before} before this test.</p>}
          </div>
        </div>
        <dl className="space-y-3">
          {Object.entries(result.skills).map(([skill, { level, value }]) => (
            <div key={skill}>
              <div className="mb-1 flex justify-between"><dt>{SKILLS[skill].label}</dt><dd className="font-bold">{level}</dd></div>
              <Meter value={value} max={5} tone={skill} label={SKILLS[skill].label} />
            </div>
          ))}
        </dl>
        {result.writing && <p><strong>Writing:</strong> {result.writing}</p>}
        {result.speaking && <p><strong>Speaking:</strong> {result.speaking}{result.pace ? ` You spoke about ${result.pace} words per minute.` : ''}</p>}
        {reads.current.length > 0 && (
          <section aria-labelledby="reads">
            <h3 id="reads" className="text-xl font-extrabold">Your pronunciation</h3>
            <ul className="divide-y divide-line">
              {reads.current.map(({ text, blob }) => <li key={text} className="py-3"><span className="block text-lg">{text}</span><span className="-ml-3 block"><HearYourself blob={blob} text={text} /></span></li>)}
            </ul>
            <p className="text-sm text-soft">Your recording stays in this page and is not saved.</p>
          </section>
        )}
        <Button size="lg" onClick={onClose}>Go to my lessons<ArrowRight className="h-5 w-5" /></Button>
      </Frame>
    );
  }
  if (t.part === 'intro') {
    return (
      <Frame>
        <div className="flex flex-wrap items-center gap-5 sm:flex-nowrap">
          <Teacher mood="happy" className="h-28 w-28 shrink-0" />
          <h2 className="text-3xl font-extrabold leading-tight md:text-4xl">{again ? 'Take the level test again' : 'First, let me find your real level'}</h2>
        </div>
        <p className="text-lg text-soft">About 15 minutes, in four parts. {again ? 'The questions change each time, and this result replaces your current level.' : 'After this, your level only changes with weeks of good work, or when you take the test again.'}</p>
        <ol className="divide-y divide-line">
          {INTRO.map(([name, detail], i) => (
            <li key={name} className="grid grid-cols-[1.5rem_1fr] gap-x-3 py-3 sm:grid-cols-[1.5rem_8rem_1fr]">
              <span aria-hidden className="font-bold tabular-nums text-soft">{i + 1}</span><strong>{name}</strong><span className="col-start-2 sm:col-start-auto">{detail}</span>
            </li>
          ))}
        </ol>
        <p className="text-soft">Do it alone, without a translator. When you don't know, say so: a guess gives you the wrong lessons.</p>
        <TeacherLine active={active} test="start" onLook={setTeacher} />
        {work ? <Working>{work}</Working> : (
          <div className="flex flex-wrap gap-3">
            <Button size="lg" onClick={() => { api.ready('voice'); attempt('Preparing the test…', async () => { const drawn = await api.drawTest(); setT({ ...EMPTY, test: drawn, part: 'quiz', started: Date.now(), teacher: teacher?.teacher }); }); }}>{teacher && !teacher.teacher && !teacher.loading ? 'Start anyway' : 'Start the test'}</Button>
            {again && <Button size="lg" variant="ghost" onClick={onClose}>Not now</Button>}
          </div>
        )}
      </Frame>
    );
  }
  const exit = again && !work && !mic.isRecording && <Button variant="ghost" className="-ml-5" onClick={leave}>Leave the test. Your place is saved</Button>;
  if (t.done) {
    return (
      <Frame>
        <h2 className="text-2xl font-extrabold leading-snug">{waiting ? 'Your answers are safe' : 'The test is finished'}</h2>
        {waiting && (
          <>
            <p>Your level comes by itself as soon as a teacher fits in the memory. You can also close this page and come back later.</p>
            {waiting.message && <p className="rounded-lg bg-warn-soft p-4">{waiting.message}</p>}
            <TeacherLine active={active} test="end" />
          </>
        )}
        {work ? <Working>{work}</Working> : !waiting && <Button size="lg" onClick={() => judge(t)}>See my level</Button>}
        {exit}
      </Frame>
    );
  }
  const step = PARTS.findIndex(([id]) => id === t.part);
  const total = t.part === 'quiz' ? test.questions.length : 3;
  const speaker = (
    <div className="flex flex-wrap items-center gap-4">
      <MicButton size="lg" recording={mic.isRecording} disabled={Boolean(work)} onClick={() => { api.silence(); mic.toggle(); }} />
      {work ? <Working>{work}</Working> : <p>{mic.isRecording ? <strong className="tabular-nums">{clock(mic.seconds)} of {clock(mic.limit)}. Press to finish</strong> : 'Press and speak'}</p>}
    </div>
  );
  return (
    <Frame>
      <Steps label="Parts of the test" at={step} share={t.part === 'writing' ? 0.5 : Math.min(1, (t.at + 0.5) / total)} items={PARTS.map(([id, label]) => ({ id, label }))} />
      {question && (
        <>
          <p className="flex justify-between gap-4"><strong className={`text-${question.skill}`}>{SKILLS[question.skill].label}</strong><span className="tabular-nums text-soft">Question {t.at + 1} of {total}</span></p>
          {question.say && <Button variant="quiet" size="lg" disabled={times >= 2 || playing === question.say} onClick={() => play(question.say)}><Volume2 className="h-5 w-5" />{playing === question.say && !sounding ? 'Preparing the audio…' : times ? `Listen again (${2 - times} left)` : 'Listen'}</Button>}
          <h2 ref={heading} tabIndex={-1} className="text-2xl font-extrabold leading-snug outline-none">{question.question}</h2>
          <div className="grid gap-3">
            {question.options.map((option, i) => (
              <button key={`${question.id}-${option}`} type="button" disabled={question.say && !times} onClick={() => answer(i)}
                className="min-h-[52px] rounded-lg bg-sunken px-5 py-3 text-left text-lg font-medium hover:bg-line disabled:opacity-50">{option}</button>
            ))}
          </div>
          <Button variant="ghost" className="-ml-5" onClick={() => answer(null)}>I don't know</Button>
        </>
      )}
      {t.part === 'writing' && (
        <>
          <h2 ref={heading} tabIndex={-1} className="text-2xl font-extrabold leading-snug outline-none">{test.writing}</h2>
          <p className="text-soft">Write 60 to 120 words. Don't correct yourself too much: I want to see your real English.</p>
          <textarea aria-label="Your text" rows={8} maxLength={3000} spellCheck={false} value={t.writing} onChange={(e) => setT({ ...t, writing: e.target.value })}
            className="field p-4 text-lg leading-relaxed" />
          <div className="flex flex-wrap items-center gap-4">
            <Button size="lg" disabled={!enough} onClick={() => go({ part: 'read', at: 0 })}>Continue</Button>
            <span className="text-soft">{count(t.writing)} words{enough ? '' : ', at least 40'}</span>
          </div>
        </>
      )}
      {sentence && (
        <>
          <p className="text-soft">Sentence {t.at + 1} of {total}. Read it aloud, at your normal speed.</p>
          <h2 ref={heading} tabIndex={-1} className="text-3xl font-extrabold leading-snug outline-none md:text-4xl">{sentence}</h2>
          {speaker}
          <Button variant="ghost" className="-ml-5" disabled={Boolean(work) || mic.isRecording} onClick={() => go(t.at + 1 < 3 ? { at: t.at + 1 } : { part: 'speak', at: 0 })}>Skip this sentence</Button>
        </>
      )}
      {topic && (
        <>
          <p className="text-soft">Question {t.at + 1} of {total}. Answer like in a real interview, for 30 to 60 seconds.</p>
          <h2 ref={heading} tabIndex={-1} className="text-2xl font-extrabold leading-snug outline-none md:text-3xl">{topic}</h2>
          <Button variant="quiet" disabled={playing === topic && !sounding} onClick={() => play(topic)}><Volume2 aria-hidden className="h-5 w-5" />{playing === topic && !sounding ? 'Preparing the audio…' : 'Listen to the question'}</Button>
          {speaker}
        </>
      )}
      {t.teacher && <TeacherLine active={active} test="during" unless={t.teacher} />}
      <span role="status" className="sr-only">{playing && !sounding ? 'Preparing the audio…' : ''}</span>
      {note && <p role="alert" className="rounded-lg bg-warn-soft p-4">{note}</p>}
      {t.part === 'speak' && (work && !topic ? <Working>{work}</Working> : (
        <Button variant={topic ? 'ghost' : undefined} className={topic ? '-ml-5 text-left' : ''} disabled={Boolean(work) || mic.isRecording} onClick={() => finish(t)}>
          {topic ? "I can't speak now. Finish without the interview" : 'See my level'}
        </Button>
      ))}
      {exit}
    </Frame>
  );
}

const Frame = ({ children }) => (
  <div className="mx-auto w-full max-w-2xl p-4 py-8 md:p-8"><Panel className="space-y-6 md:p-10">{children}</Panel></div>
);
