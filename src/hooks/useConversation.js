import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../services/api';
import { useOpenMic } from './useOpenMic';

const LISTEN_FIRST = "One second, please. Listen first, and then it's your turn.";
const NUDGES = ['Take your time. Do you want me to ask it in another way?', 'No rush. You can start with a short answer, and we build from there.'];
const UNFINISHED = /\b(and|but|or|so|because|that|the|a|an|to|of|for|with|if|when|is|are|was|my|our|i|we|um|uh|like)[,.…]*$/i;
const NOISE = 3; // this many sounds without words in one turn: it is the room, not the student
const isOpen = (text) => UNFINISHED.test(text) || /(,|\.{2,}|…)$/.test(text);
/** Add what came after a pause. The transcriber ends every piece like a sentence, also in the middle of one. */
const join = (parts, next) => {
  const last = parts.at(-1);
  if (!last || !isOpen(last)) return [...parts, next];
  const keep = /^(I\b|\S+\p{Lu})/u.test(next); // I'm, API, GitHub
  return [...parts.slice(0, -1), last.replace(/[.…\s]+$/, ''), keep ? next : next[0].toLowerCase() + next.slice(1)];
};
const lines = (text) => text.split(/(?<=[.!?…]["”]?)\s+/).reduce((all, part) => {
  // Very short sentences sound better together with the next one.
  if (all.length && all.at(-1).length < 25) all[all.length - 1] += ` ${part}`;
  else all.push(part);
  return all;
}, []);

/**
 * A live conversation: the microphone stays open, the teacher answers when the student finishes, can be interrupted,
 * and can also stop the student. Phases: idle, listening, hearing, thinking, speaking.
 * `context` = { topic, goal, lesson }. Typed answers go through `send` and need no microphone.
 */
export function useConversation({ messages, setMessages, context, onProblem }) {
  const [phase, setPhaseState] = useState('idle');
  const now = useRef('idle');
  const log = useRef(messages);
  const about = useRef(context);
  about.current = context;
  const turn = useRef(null);
  const voice = useRef(0);
  const holding = useRef(false); // the teacher keeps the floor until the end of this message, and asks for it once
  const again = useRef(false);
  const sinceStop = useRef(9);
  const stopping = useRef(false); // this message stops the student: the drawing of the teacher shows it
  const nudged = useRef(false);
  const quiet = useRef(0); // since when nobody says a word. A noise does not count
  const queue = useRef(Promise.resolve());
  const events = useRef({});
  const mic = useOpenMic(events);
  const micOpen = useRef(false);
  micOpen.current = mic.isOpen;

  const calling = mic.isOpen || phase !== 'idle';
  useEffect(() => (calling ? api.doing('call') : undefined), [calling]);

  const setPhase = (next) => {
    if (now.current === 'speaking') quiet.current = Date.now();
    now.current = next;
    setPhaseState(next);
  };
  const rest = () => {
    holding.current = false;
    setPhase(micOpen.current ? 'listening' : 'idle');
  };
  const alive = () => { nudged.current = false; quiet.current = Date.now(); };
  const change = (edit) => { log.current = edit(log.current); setMessages(log.current); };
  const patch = (id, fields) => change((all) => all.map((m) => (m.id === id ? { ...m, ...fields } : m)));

  const hush = useCallback(() => {
    voice.current += 1;
    holding.current = false;
    api.silence();
  }, []);

  const speak = async (text, hold = false) => {
    hush();
    const mine = voice.current;
    holding.current = hold;
    again.current = false;
    if (hold) { // from now on, not only when the audio is ready
      mic.drop();
      setPhase('thinking');
    }
    let insisted = false;
    const parts = lines(text);
    const audio = parts.map((part) => api.voice(part));
    audio.forEach((a) => a.catch(() => {}));
    try {
      for (let i = 0; i < parts.length; i += 1) {
        const blob = await audio[i];
        if (voice.current !== mine) return;
        setPhase('speaking');
        await api.play(blob);
        if (voice.current !== mine) return;
        if (again.current && !insisted) {
          insisted = true;
          await api.play(await api.voice(LISTEN_FIRST, { inside: true }));
          if (voice.current !== mine) return;
          holding.current = false;
          i -= 1; // say the interrupted line again
        }
      }
    } catch (e) {
      onProblem({ message: `The voice did not play, but you can read the answer. ${e.message}` });
    }
    if (voice.current === mine) rest();
  };

  const answer = (content, hold, stops = false) => {
    turn.current = null;
    stopping.current = stops;
    quiet.current = Date.now();
    change((all) => [...all, { id: crypto.randomUUID(), role: 'assistant', content }]);
    speak(content, hold);
  };

  const check = async (t) => {
    const from = t.checked;
    t.checked = t.parts.length;
    try {
      const { mistakes, stop } = await api.correct(t.parts.slice(from).join(' '), {
        lesson: about.current.lesson || '',
        seen: [...new Set(log.current.flatMap((m) => (m.corrections || []).map((c) => c.type)))],
        seconds: Math.round((Date.now() - t.start) / 1000),
        may_stop: sinceStop.current >= 2,
      });
      t.mistakes.push(...mistakes);
      patch(t.id, { corrections: [...t.mistakes] });
      return stop;
    } catch (e) {
      t.checked = from;
      throw e;
    }
  };
  const show = (t) => {
    const content = t.parts.join(' ');
    if (log.current.some((m) => m.id === t.id)) patch(t.id, { content });
    else change((all) => [...all, { id: t.id, role: 'user', content }]);
  };
  const stopStudent = (words) => {
    sinceStop.current = 0;
    answer(words, true, true);
  };

  /** Transcribe what waits, in order. What fails stays there, so the next try or the next pause takes it. */
  const hear = async (t) => {
    while (turn.current === t && t.audio.length) {
      let text = '';
      try {
        ({ text } = await api.transcribe(t.audio[0], true));
      } catch (e) {
        if (e.status !== 422) throw e; // 422: only noise
      }
      if (turn.current !== t) return;
      t.audio.shift();
      if (/[a-zà-ÿ]/i.test(text)) {
        alive();
        t.noise = 0;
        t.parts = join(t.parts, text.trim());
        show(t);
        mic.patience(isOpen(text.trim()) ? 3200 : 0);
      } else t.noise += 1;
    }
  };

  /** `at`: the start of the sound that this end belongs to. */
  const finish = async (t, at) => {
    // The student went on: this answer is old, the next end brings the rest.
    const old = () => turn.current !== t || t.sounds !== at;
    if (!old()) {
      setPhase('thinking');
      onProblem(null);
    }
    await hear(t);
    if (old()) return;
    if (t.noise >= NOISE) { // it cannot delay the answer any more
      holding.current = true;
      mic.drop();
    }
    if (!t.parts.length) {
      turn.current = null;
      if (now.current !== 'speaking') rest();
      return;
    }
    const { topic = '', goal, lesson = '' } = about.current;
    const stop = t.checked < t.parts.length ? await check(t) : '';
    if (old()) return;
    if (stop) {
      stopStudent(stop);
      return;
    }
    const past = log.current.filter((m) => m.id !== t.id).slice(-6).map(({ role, content }) => ({ role, content }));
    const { reply } = await api.talk({ text: t.parts.join(' ').slice(0, 2000), topic, goal, lesson, history: past });
    if (old()) return;
    sinceStop.current += 1;
    answer(reply, false);
    const mine = log.current.filter((m) => m.role === 'user').map((m) => m.content);
    // The teacher only sees the last messages: every 3 answers, keep the facts as notes. This also measures the level.
    if (mine.length % 3 === 0) api.remember(mine.slice(-3), topic).catch((e) => console.warn('Notes not saved:', e.message));
  };

  const run = (t, job) => {
    queue.current = queue.current.then(job).catch((e) => {
      if (turn.current !== t) return;
      onProblem({ message: e.message, retry: () => { onProblem(null); run(t, job); } });
      if (now.current === 'thinking') rest(); // the student may be speaking again
    });
  };
  const newTurn = () => ({ id: crypto.randomUUID(), audio: [], parts: [], checked: 0, mistakes: [], start: Date.now(), sounds: 0, noise: 0 });

  events.current = {
    teacherSpeaking: () => now.current === 'speaking',
    onStart: () => {
      if (holding.current) {
        mic.drop();
        if (now.current === 'speaking' && !again.current) {
          again.current = true;
          api.silence();
        }
        return;
      }
      if (now.current === 'speaking' || !turn.current) hush();
      turn.current ??= newTurn();
      turn.current.sounds += 1;
      setPhase('hearing');
    },
    onPause: (blob) => {
      const t = turn.current;
      if (!t) return;
      t.audio.push(blob);
      run(t, async () => {
        await hear(t);
        if (turn.current !== t) return;
        if (t.noise >= NOISE) {
          await finish(t, t.sounds);
          return;
        }
        const waiting = t.parts.slice(t.checked).join(' ');
        if (waiting.split(' ').length < 5 || !/[.?!]$/.test(waiting) || isOpen(waiting)) return;
        const stop = await check(t);
        if (stop && turn.current === t) stopStudent(stop);
      });
    },
    onEnd: (blob) => {
      const t = turn.current;
      if (!t) return;
      if (blob) t.audio.push(blob);
      else t.noise += 1;
      const at = t.sounds;
      setPhase('thinking');
      run(t, () => finish(t, at));
    },
  };

  const send = (text) => {
    hush();
    mic.drop();
    alive();
    const t = { ...newTurn(), parts: [text.trim()] };
    turn.current = t;
    show(t);
    setPhase('thinking');
    run(t, () => finish(t, 0));
  };

  /** The teacher starts. `text` is an instruction the student does not see. */
  const begin = (text, fresh) => {
    hush();
    mic.drop();
    alive();
    onProblem(null);
    about.current = { ...about.current, ...fresh };
    if (fresh) change(() => []);
    const t = newTurn();
    turn.current = t;
    setPhase('thinking');
    const start = async () => {
      const { topic = '', goal, lesson = '' } = about.current;
      const { reply } = await api.talk({ text, topic, goal, lesson, history: [] });
      if (turn.current === t) answer(reply, true);
    };
    queue.current = queue.current.then(start).catch((e) => {
      if (turn.current !== t) return;
      turn.current = null;
      onProblem({ message: e.message, retry: () => begin(text) });
      rest();
    });
  };

  const open = async () => {
    try {
      if (!await mic.open()) return; // closed before it was ready
      micOpen.current = true;
      alive();
      if (now.current === 'idle') setPhase('listening');
      // Everything the call needs, ready before the first answer.
      await api.wake(['transcriber', 'teacher', 'voice']);
      api.voice(LISTEN_FIRST, { inside: true, ahead: true }).catch(() => {});
    } catch (e) {
      onProblem({ message: `${e.message} You can also type.` });
    }
  };
  /** The microphone button: only stop listening. The answer to what was said still comes. */
  const closeMic = () => {
    mic.end();
    micOpen.current = false;
    mic.close();
    if (now.current === 'listening' || now.current === 'hearing') setPhase('idle');
  };
  /** Leave the conversation: nothing goes on, no answer and no voice. */
  const close = useCallback(() => {
    turn.current = null;
    micOpen.current = false;
    mic.close();
    hush();
    now.current = 'idle';
    setPhaseState('idle');
  }, [hush, mic.close]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => close, [close]);

  // Silence: first a kind word, then the microphone closes. It never stays open in an empty room, even a noisy one.
  useEffect(() => {
    if (phase !== 'listening') return undefined;
    let timer;
    const wait = () => {
      timer = setTimeout(() => {
        const unanswered = turn.current; // an error with "Try again" is on the screen: keep it there
        if (nudged.current) {
          closeMic();
          if (!unanswered) onProblem({ message: 'It was quiet for a while, so I closed the microphone. Open it when you want to continue.' });
          return;
        }
        nudged.current = true;
        quiet.current = Date.now();
        if (log.current.length && !unanswered) answer(NUDGES[Math.floor(Math.random() * NUDGES.length)]); // on the screen too: "yes, please" needs its question
        wait();
      }, Math.max(0, quiet.current + (nudged.current ? 90000 : 15000) - Date.now()));
    };
    wait();
    return () => clearTimeout(timer);
  }, [phase]); // eslint-disable-line react-hooks/exhaustive-deps

  const reset = () => { turn.current = null; hush(); mic.drop(); change(() => []); rest(); };
  return { phase, stopping: stopping.current, isOpen: mic.isOpen, meter: mic.meter, open, close, closeMic, send, begin, hush: () => { hush(); if (now.current === 'speaking') rest(); }, reset };
}
