import { useEffect, useMemo, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Check, Play, Square } from 'lucide-react';
import { api } from '../services/api';
import { useAudioRecorder } from '../hooks/useAudioRecorder';
import { useConversation } from '../hooks/useConversation';
import { Teacher } from './art';
import { Feedback, JudgedSentence } from './Judged';
import LessonPicture from './picture';
import { CallBar, Messages, Stage } from './Conversation';
import { Button, Input, Listen, Meter, MicButton, Notice, Panel, SKILLS, Steps, Working } from './ui';

const STEPS = ['listen', 'words', 'grammar', 'speak', 'talk'];
const TURNS = 4;
const turnsOf = (lesson) => (lesson.focus === 'talk' ? 6 : TURNS); // the study plan asks for a longer conversation
const percent = (right, total) => Math.round((100 * right) / Math.max(1, total));
const words = (text) => text.toLowerCase().replace(/[^a-z' ]/g, ' ').split(/\s+/).filter(Boolean);
const bare = (text) => text.toLowerCase().replace(/[’']/g, "'").replace(/[^a-z0-9' ]/g, '').replace(/\s+/g, ' ').trim();

const voiceOf = (line) => [line.text, { who: line.who === 'you' ? 'teacher' : 'other' }];

const Title = ({ children, sub }) => (
  <header className="mb-6">
    <h2 className="text-2xl font-extrabold md:text-3xl">{children}</h2>
    {sub && <p className="mt-2 text-lg text-soft">{sub}</p>}
  </header>
);

function Choices({ options, answer, onAnswer }) {
  const [picked, setPicked] = useState(null);
  const tone = (i) => {
    if (picked === null) return 'bg-sunken hover:bg-line';
    if (i === answer) return 'bg-good-soft text-good font-bold';
    return i === picked ? 'bg-bad-soft text-bad' : 'bg-sunken opacity-60';
  };
  return (
    <div className="grid gap-3">
      {options.map((option, i) => (
        <button key={option} type="button" disabled={picked !== null} onClick={() => { setPicked(i); onAnswer(i === answer); }}
          className={`flex min-h-[52px] items-center justify-between rounded-lg px-5 py-3 text-left text-lg ${tone(i)}`}>
          {option}
          {picked !== null && i === answer && <Check className="h-5 w-5 shrink-0" aria-label="right answer" />}
        </button>
      ))}
    </div>
  );
}

function Review({ items, onDone }) {
  const [at, setAt] = useState(0);
  const [text, setText] = useState('');
  const [result, setResult] = useState(null);
  const item = items[at];
  const next = () => {
    if (at + 1 === items.length) return onDone();
    setAt(at + 1);
    setText('');
    return setResult(null);
  };
  return (
    <form onSubmit={(e) => { e.preventDefault(); if (result === null) setResult(bare(text) === bare(item.correct)); else next(); }}>
      <Title sub="Warm up with a mistake you made before. Write it the right way.">You said this</Title>
      <p className="mb-6 text-2xl text-bad">{item.wrote}</p>
      <Input key={at} autoFocus value={text} readOnly={result !== null} aria-label="The right way" onChange={(e) => setText(e.target.value)} />
      {result !== null && (
        <div className="mt-4"><Notice tone={result ? 'good' : 'warn'}><strong>{item.correct}</strong> <span className="block">{item.why}</span></Notice></div>
      )}
      <div className="mt-6 flex gap-3">
        <Button type="submit" size="lg" disabled={!text.trim()}>{result === null ? 'Check' : 'Continue'}</Button>
        <Button variant="ghost" onClick={onDone}>Skip the warm-up</Button>
      </div>
    </form>
  );
}

function ListenStep({ lesson, onScore, onError }) {
  const [line, setLine] = useState(-1);
  const [sounding, setSounding] = useState(false);
  const [heard, setHeard] = useState(false);
  const [show, setShow] = useState(false);
  const [results, setResults] = useState([]);
  const run = useRef(0);
  useEffect(() => () => { run.current += 1; api.silence(); }, []);

  const play = async () => {
    run.current += 1;
    const mine = run.current;
    setSounding(false);
    try {
      for (let i = 0; i < lesson.dialogue.length; i += 1) {
        if (run.current !== mine) return;
        setLine(i);
        const [text, options] = voiceOf(lesson.dialogue[i]);
        await api.say(text, { ...options, onPlay: () => {
          setSounding(true);
          api.prepare(lesson.dialogue.slice(i + 1, i + 2).map(voiceOf)); // no pause before the next line
        } });
      }
    } catch (e) {
      onError(e.message);
    }
    if (run.current === mine) {
      setLine(-1);
      setHeard(true);
    }
  };
  const stop = () => { run.current += 1; api.silence(); setLine(-1); setHeard(true); };
  const at = results.length;
  const finished = at === lesson.questions.length;
  const visible = show || finished;

  return (
    <div>
      <div className="sm:flex sm:items-start sm:gap-6">
        <LessonPicture lesson={lesson} className="mb-5 aspect-video w-full rounded-xl sm:w-56 sm:shrink-0" />
        <Title sub="Listen first without reading. Then answer.">{lesson.situation}</Title>
      </div>
      <Button size="lg" skill="listen" onClick={line >= 0 ? stop : play}>
        {line >= 0 ? <Square className="h-5 w-5" /> : <Play className="h-5 w-5" />}
        {line >= 0 ? (sounding ? 'Stop' : 'Preparing the audio…') : heard ? 'Play it again' : 'Play the conversation'}
      </Button>
      <ol className="my-8 space-y-2" aria-label="Conversation">
        {lesson.dialogue.map((d, i) => (
          <li key={d.text} className={`flex ${d.who === 'you' ? 'justify-end' : ''}`}>
            {visible ? (
              <span className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-lg ${d.who === 'you' ? 'bg-listen text-onaccent' : 'bg-sunken'} ${line === i ? 'ring-4 ring-listen/40' : ''}`}>{d.text}</span>
            ) : (
              <span aria-hidden="true" className={`h-4 rounded-full ${line === i ? 'bg-listen' : 'bg-listen-soft'}`} style={{ width: `${Math.min(75, 12 + d.text.length)}%` }} />
            )}
          </li>
        ))}
      </ol>
      {heard && !finished && (
        <div key={at}>
          <h3 className="mb-4 text-xl font-bold">{lesson.questions[at].question}</h3>
          <Choices options={lesson.questions[at].options} answer={lesson.questions[at].answer}
            onAnswer={(right) => setTimeout(() => setResults((r) => [...r, right]), 1100)} />
        </div>
      )}
      {heard && !finished && !show && <div className="mt-4"><Button variant="ghost" onClick={() => setShow(true)}>Show the text</Button></div>}
      {finished && (
        <Button size="lg" skill="listen" onClick={() => onScore(Math.max(0, percent(results.filter(Boolean).length, at) - (show ? 20 : 0)))}>
          Continue<ArrowRight className="h-5 w-5" />
        </Button>
      )}
    </div>
  );
}

function WordsStep({ lesson, onScore }) {
  const [at, setAt] = useState(-1);
  const [right, setRight] = useState(0);
  const quiz = useMemo(() => lesson.phrases.map((phrase, i) => {
    const others = lesson.phrases.filter((p) => p !== phrase);
    const options = [others[i % others.length].en, others[(i + 1) % others.length].en];
    const answer = (i * 2 + lesson.id.length) % 3;
    options.splice(answer, 0, phrase.en);
    return { ...phrase, options, answer };
  }), [lesson]);
  const [answered, setAnswered] = useState(false);

  if (at < 0) {
    return (
      <div>
        <Title sub="Listen and repeat each one aloud. You will need them in the last step.">Useful phrases</Title>
        <ul className="divide-y divide-line">
          {lesson.phrases.map((p) => (
            <li key={p.en} className="flex flex-wrap items-center justify-between gap-2 py-4">
              <div><p className="text-xl font-bold text-words">{p.en}</p><p className="text-soft" lang="pt-BR">{p.pt}</p></div>
              <div><Listen text={p.en} /><Listen text={p.en} slow label="Slowly" /></div>
            </li>
          ))}
        </ul>
        <div className="mt-6"><Button size="lg" skill="words" onClick={() => setAt(0)}>I am ready<ArrowRight className="h-5 w-5" /></Button></div>
      </div>
    );
  }
  const q = quiz[at];
  const next = () => {
    if (at + 1 === quiz.length) return onScore(percent(right, quiz.length));
    setAnswered(false);
    return setAt(at + 1);
  };
  return (
    <div key={at}>
      <p className="mb-2 text-soft">Phrase {at + 1} of {quiz.length}. How do you say this in English?</p>
      <h2 className="mb-6 text-2xl font-bold" lang="pt-BR">{q.pt}</h2>
      <Choices options={q.options} answer={q.answer} onAnswer={(ok) => { setAnswered(true); if (ok) setRight(right + 1); api.say(q.en).catch(() => {}); }} />
      <div className="mt-6 min-h-[52px]">{answered && <Button autoFocus size="lg" skill="words" onClick={next}>Continue<ArrowRight className="h-5 w-5" /></Button>}</div>
    </div>
  );
}

function GrammarStep({ lesson, onScore, onError }) {
  const { grammar } = lesson;
  const [at, setAt] = useState(-1);
  const [text, setText] = useState('');
  const [result, setResult] = useState(null);
  const [checking, setChecking] = useState(false);
  const [right, setRight] = useState(0);
  const exercise = grammar.exercises[at];

  if (at < 0) {
    return (
      <div>
        <Title>{grammar.title}</Title>
        <p className="mb-6 max-w-prose text-lg leading-relaxed">{grammar.idea}</p>
        {grammar.examples.length > 0 && (
          <ul className="space-y-4 rounded-xl bg-grammar-soft p-5 md:p-6">
            {grammar.examples.map((e) => (
              <li key={e.en}><span className="block text-soft" lang="pt-BR">{e.pt}</span><span className="align-middle text-xl font-bold">{e.en}</span> <Listen text={e.en} /></li>
            ))}
          </ul>
        )}
        {/* Without good exercises there is only the rule, and no score. */}
        <div className="mt-6"><Button size="lg" skill="grammar" onClick={() => (grammar.exercises.length ? setAt(0) : onScore(null))}>{grammar.exercises.length ? 'Practice' : 'Continue'}<ArrowRight className="h-5 w-5" /></Button></div>
      </div>
    );
  }
  const [kind, ...rest] = exercise.question.split(': ');
  const submit = async (e) => {
    e.preventDefault();
    if (result) {
      if (at + 1 === grammar.exercises.length) return onScore(percent(right, grammar.exercises.length));
      setAt(at + 1);
      setText('');
      return setResult(null);
    }
    setChecking(true);
    onError('');
    try {
      const checked = await api.check(exercise.question, exercise.answer, text);
      setResult(checked);
      if (checked.right) setRight(right + 1);
    } catch (error) {
      onError(error.message);
    }
    return setChecking(false);
  };
  return (
    <form onSubmit={submit}>
      <p className="mb-2 text-soft">{at + 1} of {grammar.exercises.length}. {kind === 'Fix' ? 'Correct this sentence.' : 'Say this in English.'}</p>
      <h2 className="mb-6 text-2xl font-bold" lang={kind === 'Fix' ? 'en' : 'pt-BR'}>{rest.join(': ')}</h2>
      <Input key={at} autoFocus autoComplete="off" value={text} readOnly={Boolean(result) || checking} aria-label="Your answer" onChange={(e) => setText(e.target.value)} />
      <div className="my-4 min-h-[88px]" aria-live="polite">
        {checking && <Working>Checking…</Working>}
        {result && (
          <Notice tone={result.right ? 'good' : 'warn'}>
            {result.right ? <>Correct. <Listen text={text} /></> : <>One good answer: <strong>{exercise.answer}</strong> <Listen text={exercise.answer} /><span className="block">{result.note}</span></>}
          </Notice>
        )}
      </div>
      <Button type="submit" size="lg" skill="grammar" disabled={!text.trim() || checking}>{result ? 'Continue' : 'Check'}</Button>
    </form>
  );
}

function SpeakStep({ lesson, onScore, onError }) {
  const lines = useMemo(() => {
    const mine = lesson.dialogue.filter((d) => d.who === 'you').map((d) => d.text);
    if (lesson.focus !== 'speak') return mine.slice(0, 4);
    // The study plan asks for more speaking: every line, and the phrases that are not in them.
    return [...mine, ...lesson.phrases.map((p) => p.en).filter((en) => !mine.some((m) => bare(m).includes(bare(en))))].slice(0, 8);
  }, [lesson]);
  const [at, setAt] = useState(0);
  const [best, setBest] = useState({});
  const [last, setLast] = useState(null);
  const [before, setBefore] = useState(null);
  const [work, setWork] = useState(false);
  const mic = useAudioRecorder(async (blob) => {
    setWork(true);
    onError('');
    try {
      const result = await api.pronounce(blob, lines[at], lesson.id);
      if (last && !last.reasons.length) setBefore(last);
      setLast(result);
      if (!result.reasons.length) {
        const score = Math.max(0, 100 - 35 * result.findings.length);
        setBest((b) => ({ ...b, [at]: Math.max(b[at] ?? 0, score) }));
      }
    } catch (e) {
      onError(e.message);
    }
    setWork(false);
  }, onError);
  const done = Object.values(best);
  const next = () => {
    if (at + 1 === lines.length) return onScore(percent(done.reduce((a, b) => a + b, 0), done.length * 100));
    setLast(null);
    setBefore(null);
    return setAt(at + 1);
  };
  return (
    <div className="text-center">
      <p className="mb-6 text-soft">Your sentences, {at + 1} of {lines.length}. Listen, then say it.</p>
      <p className="text-2xl font-bold leading-relaxed md:text-3xl">
        <JudgedSentence text={lines[at]} result={work ? null : last} locked={work || mic.isRecording} />
      </p>
      <div className="mt-3"><Listen text={lines[at]} /><Listen text={lines[at]} slow label="Slowly" /></div>
      <div className="my-8 flex flex-col items-center gap-3">
        <MicButton size="lg" recording={mic.isRecording} disabled={work} onClick={() => { api.silence(); mic.toggle(); }} />
        {work ? <Working>Listening to your sounds…</Working> : <p className="text-soft">{mic.isRecording ? 'Press again when you finish' : last ? 'Try again, or continue' : 'Press and speak'}</p>}
      </div>
      <div className="space-y-3 text-left" aria-live="polite">
        {last?.reasons.length > 0 && <Notice tone="warn">I could not judge that one: {last.reasons.join('; ')}. Try again.</Notice>}
        {last && !last.reasons.length && !last.findings.length && !last.unsure.length && <Notice tone="good">I found no mistake in the sounds I check.</Notice>}
        {last && !work && <Feedback text={lines[at]} result={last} before={before} />}
      </div>
      {best[at] !== undefined && !work && !mic.isRecording && (
        <div className="mt-6"><Button size="lg" skill="speak" onClick={next}>Continue<ArrowRight className="h-5 w-5" /></Button></div>
      )}
    </div>
  );
}

function TalkStep({ lesson, active, onScore, onError }) {
  const turns = turnsOf(lesson);
  const [messages, setMessages] = useState([]);
  const [problem, setProblem] = useState(null);
  const end = useRef(null);
  const talk = useConversation({ messages, setMessages, context: { topic: lesson.situation, lesson: lesson.id }, onProblem: setProblem });
  // Another tab opened: the lesson stays, but no voice from here, and no open microphone.
  const { close } = talk;
  useEffect(() => { if (!active) close(); }, [active, close]);
  const live = messages.length > 0 || talk.phase !== 'idle';
  const mine = messages.filter((m) => m.role === 'user');
  const checked = mine.filter((m) => m.corrections);
  const said = mine.map((m) => bare(m.content)).join(' ');
  const used = (phrase) => {
    const parts = bare(phrase).split(' ').filter((w) => w.length > 3);
    return parts.length > 0 && parts.filter((w) => said.includes(w)).length / parts.length >= 0.75;
  };
  const start = () => {
    onError('');
    talk.begin('Start the scene now with your first line, in character.', {});
    talk.open();
  };
  useEffect(() => { end.current?.scrollIntoView({ block: 'nearest' }); }, [messages, talk.phase]);
  const score = () => {
    const total = checked.reduce((n, m) => n + words(m.content).length, 0);
    const mistakes = checked.reduce((n, m) => n + m.corrections.length, 0);
    // Very short answers show little English: 10 words per turn is the full score.
    const effort = Math.min(1, total / (turns * 10));
    return Math.round(100 * Math.max(0, 1 - (4 * mistakes) / Math.max(1, total)) * (0.5 + 0.5 * effort));
  };
  return (
    <div>
      {!live && <div className="mb-6 flex items-center gap-4 sm:gap-6">
        <Teacher mood="idle" className="h-24 w-24 shrink-0 sm:h-36 sm:w-36" />
        <div><h2 className="text-2xl font-extrabold leading-tight md:text-3xl">Now you live it</h2><p className="mt-1 text-soft">{lesson.situation} Try to use the phrases below.</p></div>
      </div>}
      {/* The teacher and the phrases stay on the screen while the conversation grows. */}
      <div className={live ? 'sticky top-0 z-10 -mx-5 mb-5 space-y-3 bg-panel px-5 py-3 md:-mx-10 md:-mt-6 md:px-10' : 'mb-6'}>
        {live && <Stage talk={talk} />}
        <ul className={`flex gap-2 ${live ? 'overflow-x-auto sm:flex-wrap' : 'flex-wrap'}`}>
          {lesson.phrases.map((p) => (
            <li key={p.en} className={`flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1.5 text-sm ${used(p.en) ? 'bg-good-soft font-bold text-good' : 'bg-sunken'}`}>
              {used(p.en) && <Check className="h-4 w-4" aria-label="used" />}{p.en}
            </li>
          ))}
        </ul>
      </div>
      <div className="space-y-5" aria-live="polite"><Messages messages={messages} tone="bg-sunken" /><div ref={end} className="scroll-mb-24" /></div>
      {problem && (
        <div className="mt-6">
          <Notice tone="warn" onClose={() => setProblem(null)}>
            <p>{problem.message}</p>
            {problem.retry && <Button variant="quiet" className="mt-2" onClick={problem.retry}>Try again</Button>}
          </Notice>
        </div>
      )}
      <div className={live ? 'sticky bottom-0 mt-3 bg-panel py-3' : 'mt-6'}>
        {live ? <CallBar talk={talk} /> : <Button size="lg" skill="talk" onClick={start}>Start the call</Button>}
      </div>
      {live && <div className="mt-3 flex flex-wrap items-center gap-4 border-t-2 border-line pt-6">
        <Button size="lg" variant={checked.length < turns ? 'quiet' : 'primary'} skill="talk" disabled={talk.phase === 'thinking' || checked.length < turns} onClick={() => { talk.close(); onScore(score()); }}>Finish the lesson</Button>
        {mine.length < turns && <span className="text-soft">{turns - mine.length} more {turns - mine.length === 1 ? 'answer' : 'answers'} to finish</span>}
      </div>}
    </div>
  );
}

function Result({ lesson, scores, onClose, onError }) {
  const [result, setResult] = useState(null);
  const [failed, setFailed] = useState(false);
  const sent = useRef(false);
  const save = () => {
    setFailed(false);
    onError('');
    api.completeLesson(lesson.id, scores).then((r) => {
      localStorage.removeItem(`local-tutor:lesson:${lesson.id}`);
      setResult(r);
    }).catch((e) => { onError(e.message); setFailed(true); });
  };
  useEffect(() => {
    if (sent.current) return;
    sent.current = true;
    save();
    // Saved once, when the screen opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  if (failed) return <div className="space-y-4"><Notice tone="bad">Your result is not saved yet.</Notice><Button onClick={save}>Try again</Button> <Button variant="ghost" onClick={onClose}>Back to the course</Button></div>;
  if (!result) return <Working>Saving your result…</Working>;
  const up = result.before && result.after !== result.before;
  return (
    <div>
      <div className="mb-8 flex items-center gap-4 sm:gap-6">
        <Teacher mood="happy" className="h-24 w-24 shrink-0 sm:h-32 sm:w-32" />
        <div>
          <p className="text-6xl font-extrabold">{result.total}<span className="text-2xl text-soft"> / 100</span></p>
          <h2 className="mt-1 text-xl font-bold leading-snug">Lesson complete</h2>
        </div>
      </div>
      {up && <div className="mb-6"><Notice tone={result.after > result.before ? 'good' : 'info'}>Your level changed from {result.before} to <strong>{result.after}</strong>. {result.level.history[0].why}.</Notice></div>}
      <div className="space-y-4">
        {STEPS.map((s) => (scores[s] == null
          ? <p key={s} className="text-soft">{SKILLS[s].label}: skipped</p>
          : (
            <div key={s}>
              <p className="mb-1 flex justify-between"><span>{SKILLS[s].label}</span><strong>{scores[s]}</strong></p>
              <Meter value={scores[s]} tone={s} label={SKILLS[s].label} />
            </div>
          )))}
      </div>
      {result.level && !up && <p className="mt-6 text-soft">{result.level.needs}</p>}
      <div className="mt-8"><Button size="lg" onClick={onClose}>Back to the course</Button></div>
    </div>
  );
}

export default function LessonPlayer({ id, active, onClose, onError }) {
  const key = `local-tutor:lesson:${id}`;
  const [lesson, setLesson] = useState(null);
  const [step, setStep] = useState(0);
  const [scores, setScores] = useState({});
  const [warm, setWarm] = useState(false);
  const top = useRef(null);

  useEffect(() => {
    let current = true;
    api.courseLesson(id).then((l) => {
      if (!current) return;
      let saved = {};
      try { saved = JSON.parse(localStorage.getItem(key)) || {}; } catch { /* start again */ }
      setStep(Math.min(saved.step || 0, STEPS.length));
      setScores(saved.scores || {});
      setWarm(!saved.step && l.review.length > 0);
      setLesson(l);
    }).catch((e) => { onError(e.message); onClose(); });
    return () => { current = false; api.silence(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);
  useEffect(() => { top.current?.scrollIntoView({ block: 'start' }); }, [step, warm]);

  const inStep = Boolean(active && lesson && step < STEPS.length);
  useEffect(() => (inStep ? api.doing('lesson') : undefined), [inStep]);
  // The first sound, also during the warm-up.
  useEffect(() => {
    if (!inStep) return undefined;
    if (step === 0) api.prepare([voiceOf(lesson.dialogue[0])]);
    else api.ready('voice');
    return () => { api.prepare([]); };
  }, [inStep]); // eslint-disable-line react-hooks/exhaustive-deps

  const finish = (score) => {
    api.silence();
    onError('');
    const next = { ...scores, [STEPS[step]]: score };
    setScores(next);
    setStep(step + 1);
    localStorage.setItem(key, JSON.stringify({ step: step + 1, scores: next }));
  };
  const skipped = STEPS.every((s) => scores[s] == null);
  const name = STEPS[step];
  const Step = { listen: ListenStep, words: WordsStep, grammar: GrammarStep, speak: SpeakStep, talk: TalkStep }[name];

  if (!lesson) return <div className="p-8"><Working>Opening the lesson…</Working></div>;
  return (
    <div ref={top} className="mx-auto w-full max-w-3xl p-4 pb-16 md:p-8">
      <div className="mb-5 flex items-center gap-2">
        <Button variant="ghost" className="-ml-3 px-3" onClick={onClose} aria-label="Leave the lesson. Your place is saved." title="Leave the lesson. Your place is saved."><ArrowLeft aria-hidden className="h-6 w-6" /></Button>
        <h1 className="text-xl font-extrabold leading-tight md:text-2xl">{lesson.title}</h1>
      </div>
      <div className="mb-6">
        <Steps label="Lesson steps" at={step} items={STEPS.map((s, i) => ({ id: s, label: SKILLS[s].label, tone: s, skipped: i < step && scores[s] == null }))} />
      </div>
      <Panel className="p-5 md:p-10">
        {warm && <Review items={lesson.review} onDone={() => setWarm(false)} />}
        {!warm && Step && <Step key={name} lesson={lesson} active={active} onScore={finish} onError={onError} />}
        {!warm && !Step && (skipped
          ? <div className="space-y-4"><Notice tone="info">You skipped every step, so there is nothing to save.</Notice><Button onClick={() => { localStorage.removeItem(key); setStep(0); }}>Start again</Button></div>
          : <Result lesson={lesson} scores={scores} onClose={onClose} onError={onError} />)}
      </Panel>
      {!warm && Step && <div className="mt-4 text-center"><Button variant="ghost" onClick={() => finish(null)}>Skip this step</Button></div>}
    </div>
  );
}
