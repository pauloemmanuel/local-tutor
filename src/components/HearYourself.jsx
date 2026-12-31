import { useEffect, useState } from 'react';
import { ArrowRightLeft, Headphones, Square } from 'lucide-react';
import { api } from '../services/api';

const LOOK = 'inline-flex min-h-11 items-center gap-2 rounded-lg px-3 align-middle text-base font-bold text-ink transition-colors hover:bg-ink/10 disabled:opacity-50';

/** The student's own sound, and the teacher and the student one after the other. With `span`, only that part of the recording: one word. */
export function HearYourself({ blob, text, span, disabled }) {
  const [busy, setBusy] = useState('');
  const [failed, setFailed] = useState(false);
  const run = async (what, job) => {
    if (busy === what) {
      api.silence();
      return;
    }
    setBusy(what);
    setFailed(false);
    try {
      await job();
    } catch {
      setFailed(true);
    }
    setBusy((now) => (now === what ? '' : now));
  };
  const button = (what, label, Icon, job) => (
    <button type="button" className={LOOK} disabled={disabled} onClick={() => run(what, job)} aria-label={`${busy === what ? 'Stop' : label}${span ? `: ${text}` : ''}`}>
      {busy === what ? <Square aria-hidden className="h-5 w-5" /> : <Icon aria-hidden className="h-5 w-5" />}{busy === what ? 'Stop' : label}
    </button>
  );
  return (
    <span className="inline-flex flex-wrap items-center">
      {button('me', 'Hear yourself', Headphones, () => api.hear(blob, span))}
      {button('both', 'Compare', ArrowRightLeft, () => api.compare(text, blob, span))}
      {failed && <span role="alert" className="text-bad">No sound. Try again.</span>}
    </span>
  );
}

/** All the tries of this sentence, to compare the first one with the last one. `kept`: this practice is also on the disk. */
export function MyTries({ blobs, text, disabled, kept }) {
  const [picked, setPicked] = useState(null);
  useEffect(() => setPicked(null), [blobs.length]); // a new try is the one to hear
  const at = picked ?? blobs.length - 1;
  if (!blobs.length) return null;
  return (
    <div className="text-left">
      {blobs.length > 1 && (
        <div role="group" aria-label="Which try to hear" className="mb-1 flex flex-wrap gap-2">
          {blobs.map((_, i) => (
            <button key={i} type="button" disabled={disabled} aria-pressed={i === at} onClick={() => { api.silence(); setPicked(i); }}
              className={`min-h-11 rounded-lg px-4 font-bold disabled:opacity-50 ${i === at ? 'bg-speak text-onaccent' : 'bg-sunken text-ink hover:bg-line'}`}>Try {i + 1}</button>
          ))}
        </div>
      )}
      <div className="-ml-3"><HearYourself key={`${blobs.length}-${at}`} blob={blobs[at]} text={text} disabled={disabled} /></div>
      <p className="text-sm text-soft">{kept ? 'This practice is kept on this Mac until the next one. You can delete it below.' : 'Your recording stays in this page and is not saved.'}</p>
    </div>
  );
}
