import { useState } from 'react';
import { SOUNDS } from './Pronounce';
import { Teacher } from './art';
import { Button, Meter, Panel, SKILLS } from './ui';

// Complete class names: Tailwind only keeps the ones it can read here.
const TEXT = { listen: 'text-listen', words: 'text-words', grammar: 'text-grammar', speak: 'text-speak', talk: 'text-talk' };
const KEYS = Object.keys(TEXT);

const daysAgo = (date) => (Date.now() - new Date(`${date}T00:00:00`)) / 86400000;
const day = (date) => new Date(`${date}T00:00:00`).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
const plain = (type) => type.charAt(0).toUpperCase() + type.slice(1).replace(/-/g, ' ');
// Files keep the newest row at the end.
const newest = (rows) => [...rows].reverse().sort((a, b) => b.date.localeCompare(a.date));
const number = (score) => (score == null || score === '' || Number.isNaN(Number(score)) ? null : Number(score));
const Title = ({ children }) => <h2 className="text-2xl font-extrabold leading-tight text-ink">{children}</h2>;

function Level({ level, onRetake }) {
  if (!level) {
    return (
      <Panel className="grid items-center gap-6 rounded-2xl p-5 sm:grid-cols-[auto_1fr] sm:p-8">
        <Teacher mood="idle" className="h-28 w-28" />
        <div>
          <h2 className="text-3xl font-extrabold leading-tight text-ink sm:text-4xl">Your level is not known yet</h2>
          <p className="mt-2 max-w-prose text-lg text-soft">
            Open Lessons and take the level test. After it, the tutor keeps measuring your work.
          </p>
        </div>
      </Panel>
    );
  }
  const history = newest(level.history || []);
  return (
    <Panel className="space-y-8 rounded-2xl p-5 sm:p-8">
      <div className="grid items-center gap-x-10 gap-y-4 sm:grid-cols-[auto_1fr]">
        <h2 className="text-ink">
          <span className="block text-lg font-semibold">Your level</span>
          <span className="block text-7xl font-extrabold leading-none sm:text-8xl">{level.level}</span>
        </h2>
        <div>
          {level.next ? (
            <>
              <p className="mb-2 flex justify-between gap-4 text-lg font-semibold text-ink">
                <span>On the way to {level.next}</span><span className="tabular-nums">{Math.round(level.progress)}%</span>
              </p>
              <Meter value={level.progress} tone="accent" label={`Progress to ${level.next}`} />
            </>
          ) : <p className="text-lg font-semibold text-ink">This is the last level of the course.</p>}
          {level.needs && <p className="mt-3 max-w-prose text-ink">{level.needs}</p>}
          <p className="mt-1 text-sm text-soft">The tutor measures every answer, but the level itself only moves after weeks of evidence.</p>
          <Button variant="quiet" className="mt-4" onClick={onRetake}>Take the level test again</Button>
        </div>
      </div>
      <ul className="space-y-4">
        {KEYS.filter((k) => level.skills?.[k]).map((k) => {
          const { Icon, label } = SKILLS[k];
          const { level: at, value } = level.skills[k];
          return (
            <li key={k} className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 sm:grid-cols-[10rem_1fr_3rem]">
              <span className="flex items-center gap-2 font-semibold text-ink"><Icon aria-hidden="true" className={`h-5 w-5 shrink-0 ${TEXT[k]}`} />{label}</span>
              <span className="order-3 col-span-2 sm:order-none sm:col-span-1"><Meter value={value} max={5} tone={k} label={`${label}: ${at}`} /></span>
              <strong className="text-right text-lg text-ink">{at}</strong>
            </li>
          );
        })}
      </ul>
      {history.length > 0 && (
        <div>
          <h3 className="mb-2 text-lg font-bold text-ink">Why your level changed</h3>
          <ul className="space-y-2">
            {history.slice(0, 6).map((h, i) => (
              <li key={i} className="grid grid-cols-[4rem_2.5rem_1fr] gap-2 text-ink">
                <span className="text-soft">{day(h.date)}</span><strong>{h.level}</strong><span>{h.why}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Panel>
  );
}

/** The score of each step of a lesson. */
function Scores({ row }) {
  return (
    <dl className="grid grid-cols-5 gap-3 lg:w-[30rem]">
      {KEYS.map((k) => {
        const score = number(row[k]);
        const { Icon, label } = SKILLS[k];
        return (
          <div key={k} className="flex min-w-0 flex-col gap-1.5">
            <dt className="text-sm text-soft">
              <Icon aria-hidden="true" className={`h-5 w-5 sm:hidden ${TEXT[k]}`} /><span className="sr-only sm:not-sr-only">{label}</span>
            </dt>
            <dd className={score === null ? 'text-sm leading-7 text-soft' : 'text-lg font-bold tabular-nums text-ink'}>{score === null ? 'Skipped' : score}</dd>
            <dd aria-hidden="true" className="order-last h-2 overflow-hidden rounded-full bg-line/60"><span className={`block h-full rounded-full bg-${k}`} style={{ width: `${score || 0}%` }} /></dd>
          </div>
        );
      })}
    </dl>
  );
}

function Lessons({ rows }) {
  const [all, setAll] = useState(false);
  const list = newest(rows);
  return (
    <section className="space-y-4">
      <Title>Completed lessons</Title>
      <Panel className="rounded-2xl p-5 sm:p-8">
        {!list.length && (
          <>
            <p className="text-xl font-bold text-ink">No lesson finished yet</p>
            <p className="mt-1 max-w-prose text-soft">Each lesson has five steps. Finish one in Lessons and your scores appear here.</p>
          </>
        )}
        <ul className="divide-y divide-line">
          {(all ? list : list.slice(0, 5)).map((r, i) => (
            <li key={`${r.date}${r.id}${i}`} className="grid items-center gap-4 py-5 first:pt-0 last:pb-0 lg:grid-cols-[1fr_auto]">
              <div className="flex items-baseline justify-between gap-4 lg:block">
                <div><h3 className="text-lg font-bold leading-snug text-ink">{r.title}</h3><p className="text-soft">{day(r.date)}</p></div>
                {number(r.total) !== null && (
                  <p className="shrink-0 text-ink"><strong className="text-2xl tabular-nums">{number(r.total)}</strong> <span className="text-soft">of 100</span></p>
                )}
              </div>
              <Scores row={r} />
            </li>
          ))}
        </ul>
        {list.length > 5 && !all && <Button variant="quiet" className="mt-5" onClick={() => setAll(true)}>Show all {list.length} lessons</Button>}
      </Panel>
    </section>
  );
}

/** [[name, [last 7 days, the 7 days before]]] */
const compare = (rows, name) => {
  const counts = {};
  rows.forEach((r) => {
    const age = daysAgo(r.date);
    if (!(age < 14)) return;
    const key = name(r);
    counts[key] ??= [0, 0];
    counts[key][age < 7 ? 0 : 1] += 1;
  });
  return Object.entries(counts).sort(([, a], [, b]) => b[0] - a[0] || b[1] - a[1]).slice(0, 5);
};

function Week({ title, list, empty }) {
  const most = Math.max(1, ...list.flatMap(([, pair]) => pair));
  return (
    <div>
      <h3 className="mb-3 text-lg font-bold text-ink">{title}</h3>
      {!list.length && <p className="text-soft">{empty}</p>}
      <ul className="space-y-4">
        {list.map(([key, pair]) => (
          <li key={key}>
            <p className="font-semibold text-ink">{key}</p>
            {pair.map((n, i) => (
              <div key={i} className="mt-1 grid grid-cols-[5.5rem_1fr_1.5rem] items-center gap-2 text-sm">
                <span className="text-soft">{i ? 'Last week' : 'This week'}</span>
                <span className="flex h-2.5"><span className={`rounded-r ${i ? 'bg-soft opacity-50' : 'bg-accent'}`} style={{ width: `${(n / most) * 100}%` }} /></span>
                <strong className="text-right tabular-nums text-ink">{n}</strong>
              </div>
            ))}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function Progress({ onRetake, level = null, completed = [], mistakes = [], pronunciation = [], notes = [] }) {
  const [more, setMore] = useState(false);
  const [now, before] = compare(completed, () => 'Lessons')[0]?.[1] ?? [0, 0];
  const latest = newest(mistakes).slice(0, 30);
  return (
    <div className="w-full flex-1">
      <div className="mx-auto max-w-5xl space-y-12 p-4 sm:p-6 lg:p-8">
        <Level level={level} onRetake={onRetake} />
        <Lessons rows={completed} />

        <section className="space-y-4">
          <div>
            <Title>This week and last week</Title>
            <p className="mt-1 text-soft">
              Lessons finished: {now} this week, {before} last week. This week means the last seven days. More practice also finds more mistakes.
            </p>
          </div>
          <div className="grid gap-10 md:grid-cols-2">
            <Week title="Mistakes in grammar and words" list={compare(mistakes, (r) => plain(r.type))}
              empty="No mistakes saved in the last two weeks. Talk to the teacher and they appear here." />
            <Week title="Difficult sounds" list={compare(pronunciation, (r) => SOUNDS[r.sound] || r.sound)}
              empty="No sounds saved in the last two weeks. Practice in the Pronunciation tab to start." />
          </div>
        </section>

        <section className="space-y-4">
          <Title>Your latest mistakes</Title>
          {!latest.length && <p className="text-soft">Nothing here yet. After you talk or type, each mistake is saved with its correction and the reason.</p>}
          <ul className="divide-y divide-line">
            {latest.slice(0, more ? 30 : 6).map((m, i) => (
              <li key={i} className="grid gap-x-8 gap-y-1 py-3 text-ink md:grid-cols-2">
                <p>
                  <span className="sr-only">You wrote: </span><span className="text-bad line-through">{m.wrote}</span>
                  <span className="sr-only">. Correct: </span><strong className="block text-lg text-good">{m.correct}</strong>
                </p>
                <p className="text-soft">{m.why}</p>
              </li>
            ))}
          </ul>
          {latest.length > 6 && !more && <Button variant="quiet" onClick={() => setMore(true)}>Show {latest.length - 6} more</Button>}
        </section>

        <section className="grid items-start gap-5 pb-6 sm:grid-cols-[auto_1fr]">
          <Teacher mood={notes.length ? 'happy' : 'idle'} className="h-24 w-24" />
          <div>
            <Title>What the teacher remembers about you</Title>
            <p className="mt-1 text-soft">Saved only on this Mac, in ~/english/notes.md. Delete a note there and the teacher forgets it.</p>
            {notes.length ? (
              <ul className="mt-4 list-disc space-y-1.5 pl-5 text-ink">
                {[...notes].reverse().slice(0, 20).map((n, i) => <li key={i}>{n.note}</li>)}
              </ul>
            ) : <p className="mt-4 text-ink">Nothing yet. Talk about your work, and the teacher takes notes every three answers.</p>}
          </div>
        </section>
      </div>
    </div>
  );
}
