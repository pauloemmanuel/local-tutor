import { useCallback, useEffect, useState } from 'react';
import { api } from '../services/api';
import { Button } from './ui';

/** The switch for the recordings of the last practice. Off by default. `news` changes when a try was kept. */
export default function KeepPractice({ news, disabled, onDeleted }) {
  const [info, setInfo] = useState(null);
  const [problem, setProblem] = useState('');
  const ask = useCallback(async (job) => {
    setProblem('');
    try {
      setInfo(await job());
      return true;
    } catch (e) {
      setProblem(e.message);
      return false;
    }
  }, []);
  useEffect(() => { ask(api.practice); }, [ask, news]);
  if (!info) return problem ? <p role="alert" className="text-bad">{problem}</p> : null;
  return (
    <section aria-label="Your recordings" className="mt-8 border-t-2 border-line pt-6">
      <label className="flex min-h-11 cursor-pointer items-start gap-3 font-bold">
        <input type="checkbox" role="switch" className="mt-1 h-5 w-5 shrink-0 accent-speak" checked={info.on} disabled={disabled} aria-describedby="keep-practice"
          onChange={async (e) => { const on = e.target.checked; if (await ask(() => api.keepPractice(on)) && !on) onDeleted(); }} />
        Keep my last practice on this Mac, to check the feedback
      </label>
      <p id="keep-practice" className="max-w-prose text-soft">
        {info.on ? 'Your' : 'Off: nothing is saved. When it is on, your'} recordings are in <span className="break-all">{info.folder}</span>. Only the last practice, up to 30 tries: a new one replaces it.
        They are never sent anywhere. {info.on ? 'Turn it off to delete them.' : ''}
      </p>
      {info.on && info.tries > 0 && (
        <p className="mt-2 flex flex-wrap items-center gap-3">
          <span>{info.tries} {info.tries === 1 ? 'try' : 'tries'}, {info.mb} MB</span>
          <Button variant="quiet" disabled={disabled} onClick={async () => { if (await ask(api.clearPractice)) onDeleted(); }}>Delete now</Button>
        </p>
      )}
      {problem && <p role="alert" className="mt-2 text-bad">{problem}</p>}
    </section>
  );
}
