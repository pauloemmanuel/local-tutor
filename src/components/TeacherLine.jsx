import { useEffect, useRef, useState } from 'react';
import { api } from '../services/api';
import { Button } from './ui';

/** [what a screen reader hears when it changes, the details with numbers, which move all the time] */
function describe({ teacher, best, is_best: isBest, call, up, loading, missing, app }, test) {
  if (loading) return ['The teacher is loading…', ''];
  if (up) return [`Lighter teacher now (${teacher}). There is memory for the ${up}.`, 'It changes by itself in a quiet moment.'];
  if (isBest && (call || test)) return [`${best} teacher.`, ''];
  const first = !teacher ? 'No teacher fits in the memory now.'
    : !call && !test ? `Only typing now, with the ${teacher} teacher: there is no memory for the voice.` : `Lighter teacher now (${teacher}).`;
  const goal = !teacher && test ? 'to make room' : isBest ? 'to talk' : `to get the ${best}`;
  const close = !app ? `Close some apps ${goal}.`
    : `${app.name} uses ${app.gb.toFixed(0)} GB. Close ${app.browser ? 'some of its tabs' : 'it'}${app.gb < missing ? ' and other apps' : ''} ${goal}.`;
  return [first, `${close} Missing: ${missing.toFixed(1)} GB.`];
}

/**
 * Which teacher will answer. It looks again every 5 seconds, only while it is on the screen.
 * `test`: "start" or "end" of the level test, which uses one model at a time. `onLook` gets what it found.
 * `unless`: show nothing while this teacher is the one, only a change.
 */
export default function TeacherLine({ active = true, test = '', unless = '', onLook, className = '' }) {
  const [now, setNow] = useState(null);
  const [work, setWork] = useState(false);
  const [problem, setProblem] = useState('');
  const line = useRef(null);
  const changing = useRef(false);

  useEffect(() => {
    if (!active) return undefined;
    let alive = true;
    let timer;
    const look = async () => {
      if (!document.hidden && !changing.current) {
        const next = await api.teacher().catch(() => null);
        if (alive && !changing.current) {
          setNow(next);
          onLook?.(next);
        }
      }
      if (alive) timer = setTimeout(look, 5000);
    };
    look();
    return () => { alive = false; clearTimeout(timer); };
  }, [active]); // eslint-disable-line react-hooks/exhaustive-deps

  const change = async () => {
    changing.current = true;
    setWork(true);
    setProblem('');
    line.current?.focus(); // the button goes away
    try {
      setNow(await api.bestTeacher());
    } catch (e) {
      setProblem(e.message);
    }
    changing.current = false;
    setWork(false);
  };

  if (!now) return null;
  if (unless && (now.teacher === unless || now.loading)) return <div className="sr-only"><p><span role="status" /></p></div>;
  const [first, details] = work ? ['Changing to the best teacher…', ''] : describe(now, test);
  const none = test && !work && !now.loading && !now.teacher;
  const generous = test === 'start' && !work && now.teacher === '2B' && !now.is_best;
  return (
    <div ref={line} tabIndex={-1} className={`outline-none ${none ? 'rounded-lg bg-warn-soft p-4 text-ink' : 'text-sm text-soft'} ${className}`}>
      <p><span role="status">{first}</span>{details && ` ${details}`}</p>
      {none && test === 'start' && (
        <p className="mt-2">
          {now.spoken ? 'You can answer everything' : 'The listening and speaking parts do not work now. You can answer the rest'}, but your level has to wait until a teacher fits. Your answers stay saved.
        </p>
      )}
      {test === 'start' && now.teacher && now.spoken === false && (
        <p className="mt-2 rounded-lg bg-warn-soft p-4 text-base text-ink">There is no memory now to judge your pronunciation. You can skip those three sentences.</p>
      )}
      {generous && (
        <p className="mt-2 rounded-lg bg-warn-soft p-4 text-base text-ink">
          {now.up ? 'Change the teacher before you start.' : 'Make room for a better teacher before you start.'} This small one is generous and can give you a level that is too high. You can also start now and take the test again later.
        </p>
      )}
      {now.up && !work && <Button variant="quiet" className="mt-2" onClick={change}>Use the best teacher now</Button>}
      {problem && <p role="alert" className="mt-2 text-ink">{problem}</p>}
    </div>
  );
}
