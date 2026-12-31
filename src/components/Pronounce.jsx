import { useState } from 'react';
import { ArrowRight } from 'lucide-react';
import { api } from '../services/api';
import { isCold, markUsed } from '../hooks/modelWarmth';
import { clock, useAudioRecorder } from '../hooks/useAudioRecorder';
import { Button, Listen, MicButton, Notice, Working } from './ui';

export const SOUNDS = {
  th: 'think, three', dh: 'this, they', 'short-i': 'ship, big', 'long-ee': 'sheep, week', 'bad-bed': 'bad, cat',
  'bed-bad': 'bed, ten', 'r-start': 'red, run', 'h-start': 'head, home', 'extra-i': 'no extra "ee": Facebook',
  'ed-ending': 'worked, played',
};

const count = (history, sound) => history.filter((h) => h.sound === sound && h.result === 'still hard').length;

/** The sound with the most "still hard" lines, then the most lines. "th" when there is no history. */
const hardest = (sounds, history) => {
  const score = (s) => count(history, s) * 1000 + history.filter((h) => h.sound === s).length;
  const best = sounds.reduce((a, b) => (score(b) > score(a) ? b : a), sounds[0]);
  return best && score(best) ? best : sounds.includes('th') ? 'th' : sounds[0];
};

const times = (n) => (n === 1 ? 'once' : `${n} times`);

export default function Pronounce({ sentences, history, onError }) {
  const sounds = Object.keys(sentences);
  const [sound, setSound] = useState(() => hardest(sounds, history));
  const [index, setIndex] = useState(0);
  const [tries, setTries] = useState([]);
  const [work, setWork] = useState('');
  const [problem, setProblem] = useState(null); // { message, retry }
  const list = sentences[sound] || [];
  const sentence = list[index % list.length] || '';
  const last = tries[tries.length - 1];
  const judged = Boolean(last) && !last.reasons.length;
  const clean = judged && !last.findings.length;
  const wrong = new Map(judged ? last.findings.map((f) => [f.position, f]) : []);
  const hard = count(history, sound);

  const finish = () => {
    setProblem(null);
    const good = tries.filter((t) => !t.reasons.length);
    if (good.length && good[0].findings.length) {
      const still = new Set(good[good.length - 1].findings.map((f) => `${f.position}${f.sound}`));
      const items = good[0].findings.map((f) => ({
        sound: f.sound, word: f.word, expected: f.expected, heard: f.heard,
        result: still.has(`${f.position}${f.sound}`) ? 'still hard' : 'fixed after retry',
      }));
      api.logPronunciation(items).catch((e) => setProblem({ message: `The last practice was not saved. ${e.message}` }));
    }
    setTries([]);
  };
  const pick = (next) => { finish(); setSound(next); setIndex(0); };

  const judge = async (blob) => {
    onError('');
    setProblem(null);
    setWork(isCold('ear') ? 'Getting ready to hear your sounds. The first time takes some seconds.' : 'Checking your sounds…');
    try {
      const result = await api.pronounce(blob, sentence);
      markUsed('ear');
      setTries((all) => [...all, result]);
    } catch (e) {
      // 422: the recording itself is bad, so sending it again cannot help.
      setProblem({ message: e.message, retry: e.status === 422 ? null : () => judge(blob) });
    }
    setWork('');
  };
  const mic = useAudioRecorder(judge, (message) => setProblem({ message }));
  const locked = Boolean(work) || mic.isRecording;

  if (!sentence) {
    return (
      <div className="mx-auto w-full max-w-2xl flex-1 p-6">
        <Notice tone="warn">There are no practice sentences. Restart the tutor with ./start.sh and open this page again.</Notice>
      </div>
    );
  }
  return (
    <div className="w-full flex-1">
      <div className="mx-auto grid max-w-6xl items-start gap-8 p-4 sm:p-6 lg:grid-cols-[minmax(0,1fr)_18rem] lg:p-8">
        <section aria-labelledby="sentence" className="panel min-w-0 md:p-10">
          <p className="text-lg font-bold text-speak">Sound: {SOUNDS[sound] || sound}</p>
          <p className="text-soft">
            {hard ? `This sound was still hard for you ${times(hard)}.` : 'Read the sentence aloud. The words with a wrong sound are marked in place.'}
          </p>

          <h2 id="sentence" className="mt-6 text-3xl font-extrabold leading-tight text-ink sm:text-5xl">
            {sentence.split(' ').map((word, i) => {
              const miss = wrong.get(i);
              return (
                <span key={i}>
                  <span className="inline-block align-top">
                    <span className={miss ? 'text-bad underline decoration-[5px] underline-offset-[7px]' : judged ? 'text-good' : ''}>{word}</span>
                    {/* The space is always there, so the sentence does not move when the result comes. */}
                    <span className="block h-7 pt-2 text-sm font-semibold leading-none text-bad sm:text-base">
                      {miss && <>/{miss.heard}/, not /{miss.expected}/</>}
                    </span>
                  </span>{' '}
                </span>
              );
            })}
          </h2>
          <div className="-ml-3 mt-2 flex flex-wrap gap-2">
            <Listen text={sentence} /><Listen text={sentence} slow label="Slowly" />
          </div>

          <div aria-live="polite" className="mt-4 space-y-3">
            {last && !work && !judged && !problem && (
              <Notice tone="warn">I could not judge that one: {last.reasons.join('; ')}. Read the whole sentence again.</Notice>
            )}
            {clean && !work && <Notice tone="good">No mistake in the sounds I check. Go to the next sentence.</Notice>}
            {judged && !work && last.findings.length > 0 && (
              <ul className="divide-y divide-line rounded-xl bg-bad-soft px-4">
                {last.findings.map((f) => (
                  <li key={f.position + f.sound} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-3">
                    <p className="min-w-0 flex-1 basis-56 text-ink"><strong className="text-lg">{f.word}</strong><span className="block">{f.hint}</span></p>
                    <Listen text={f.word} slow label="Hear the word" />
                  </li>
                ))}
              </ul>
            )}
            {problem && (
              <Notice tone="warn" onClose={() => setProblem(null)}>
                <p>{problem.message}</p>
                {problem.retry && <Button variant="quiet" className="mt-2" disabled={locked} onClick={problem.retry}>Try again</Button>}
              </Notice>
            )}
          </div>

          <div className="mt-6 flex flex-wrap items-center justify-between gap-5">
            <div className="flex min-w-0 flex-1 basis-64 items-center gap-4">
              <MicButton size="lg" recording={mic.isRecording} disabled={Boolean(work)}
                onClick={() => { api.silence(); setProblem(null); mic.toggle(); }} />
              <div className="flex min-h-[3.5rem] min-w-0 items-center">
                {work ? <Working>{work}</Working> : mic.isRecording ? (
                  <p className="text-ink">
                    <strong className="block tabular-nums">{clock(mic.seconds)} of {clock(mic.limit)}</strong>
                    <span className="text-soft">Read the sentence, then press again</span>
                  </p>
                ) : (
                  <p className="text-ink">
                    <strong className="block">{last ? 'Try again' : 'Press and read aloud'}</strong>
                    <span className="text-soft">{last ? `Tries on this sentence: ${tries.length}` : 'Not sure how it sounds? Listen first'}</span>
                  </p>
                )}
              </div>
            </div>
            <Button variant={clean ? 'primary' : 'quiet'} skill={clean ? 'speak' : undefined}
              disabled={locked} onClick={() => { finish(); setIndex(index + 1); }}>
              Next sentence<ArrowRight aria-hidden="true" className="h-5 w-5" />
            </Button>
          </div>
          <p className="mt-8 max-w-prose text-soft">
            Sentence {(index % list.length) + 1} of {list.length}. One mark is only a hint. The same mark many times is a real problem.
          </p>
        </section>

        <section aria-labelledby="sounds">
          <h2 id="sounds" className="mb-3 px-4 text-xl font-extrabold text-ink">Choose a sound</h2>
          <ul className="grid gap-1 sm:grid-cols-2 lg:grid-cols-1">
            {sounds.map((s) => {
              const n = count(history, s);
              const on = s === sound;
              return (
                <li key={s}>
                  <button type="button" disabled={locked} aria-pressed={on} onClick={() => !on && pick(s)}
                    className={`flex min-h-12 w-full items-center gap-3 rounded-lg px-4 py-2 text-left transition-colors disabled:cursor-not-allowed ${
                      on ? 'bg-speak font-bold text-onaccent' : 'text-ink enabled:hover:bg-ink/10'}`}>
                    <span className="flex-1">{SOUNDS[s] || s}</span>
                    {n > 0 && <span className={`text-sm font-normal ${on ? '' : 'text-soft'}`}>hard {times(n)}</span>}
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      </div>
    </div>
  );
}
