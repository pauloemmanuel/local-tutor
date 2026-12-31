import { useRef, useState } from 'react';
import { ArrowRight } from 'lucide-react';
import { api } from '../services/api';
import { Button, Input, Listen, Notice, Working } from './ui';

const WRONG = 'text-bad underline decoration-solid decoration-[3px] underline-offset-[6px]';

/** The answer with only the wrong words marked. A gap is the place of a missing word. */
function Marked({ text, wrong, gaps }) {
  const list = text.trim().split(/\s+/);
  const gap = <><span className={WRONG} data-mark="gap"><span aria-hidden>{'\u00a0\u00a0\u00a0'}</span><span className="sr-only">(a word is missing here)</span></span>{' '}</>;
  return (
    <>
      {list.map((word, i) => (
        <span key={i}>
          {gaps.includes(i) && gap}
          {wrong.includes(i) ? <span className={WRONG} data-mark="wrong">{word}<span className="sr-only"> (wrong)</span></span> : word}{' '}
        </span>
      ))}
      {gaps.includes(list.length) && gap}
    </>
  );
}

/**
 * A written answer that the student can fix. The first wrong answer stays on the page, and then the hint, the full answer, and the fixed one.
 * onDone(points): 1 right at the first try, 0.5 fixed without seeing the answer, 0 not, null when nobody could judge it.
 */
export default function Written({ question, expected, why, label, skill, extra, onDone, onError }) {
  const [text, setText] = useState('');
  const [first, setFirst] = useState(null); // the first wrong answer: it never changes
  const [last, setLast] = useState(null);
  const [tries, setTries] = useState(0); // the wrong ones
  const [shown, setShown] = useState(false); // our answer was on the page
  const [checking, setChecking] = useState(false);
  const field = useRef(null);

  const right = Boolean(last?.right);
  const same = Boolean(last) && !last.doubt && last.text === text.trim(); // after a doubt the teacher may be free now
  const points = () => {
    if (last.doubt || (!first && shown)) return null;
    if (first) return right && !shown ? 0.5 : 0;
    return 1;
  };
  const submit = async (e) => {
    e.preventDefault();
    if (checking) return;
    if (right) {
      onDone(points());
      return;
    }
    const answer = text.trim();
    if (!answer || same) return;
    setChecking(true);
    onError('');
    try {
      const result = { ...await api.check(question, expected, answer, why), text: answer };
      setLast(result);
      if (result.doubt) setShown(true);
      else if (!result.right) {
        setFirst((f) => f || result);
        if (tries) setShown(true);
        setTries(tries + 1);
      }
    } catch (error) {
      onError(error.message);
    }
    setChecking(false);
    field.current?.focus();
  };

  return (
    <form onSubmit={submit}>
      {first && (
        <div className="mb-5">
          <p className="font-bold text-soft">Your first answer</p>
          <p className="break-words text-xl"><Marked {...first} /></p>
        </div>
      )}
      <Input ref={field} autoFocus autoComplete="off" value={text} readOnly={right || checking} maxLength={500} aria-label={label} onChange={(e) => setText(e.target.value)} />
      <div className="my-4 min-h-[88px]" aria-live="polite">
        {checking && <Working>Checking…</Working>}
        {!checking && right && (
          <Notice tone="good">{first ? <>Now it's right: <strong>{text}</strong></> : 'Correct.'} <Listen text={text} /></Notice>
        )}
        {!checking && last?.doubt && (
          <Notice tone="info">I can't check this one now. Compare it with ours: <strong>{expected}</strong> <Listen text={expected} /></Notice>
        )}
        {!checking && last && !right && !last.doubt && (
          <Notice tone="warn">
            {last.note || (last.wrong.length + last.gaps.length ? 'Look at the marked words again.' : 'Look at the order of the words.')}
            {tries > 1 && last.text !== first.text && <span className="block">Now: <Marked {...last} /></span>}
            {shown && <span className="block">The answer: <strong>{expected}</strong> <Listen text={expected} /> Write it once.</span>}
          </Notice>
        )}
      </div>
      <div className="flex flex-wrap gap-3">
        <Button type="submit" size="lg" skill={skill} disabled={checking || !text.trim() || (same && !right)}>
          {right ? <>Continue<ArrowRight className="h-5 w-5" /></> : last ? 'Check again' : 'Check'}
        </Button>
        {first && !right && !shown && <Button variant="ghost" disabled={checking} onClick={() => { setShown(true); field.current?.focus(); }}>Show the answer</Button>}
        {last && !right && <Button variant="ghost" disabled={checking} onClick={() => onDone(points())}>Continue</Button>}
        {extra}
      </div>
    </form>
  );
}
