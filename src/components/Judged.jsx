import { useState } from 'react';
import { CircleCheck, CircleHelp, CircleX } from 'lucide-react';
import { api } from '../services/api';
import { HearYourself } from './HearYourself';
import { Listen } from './ui';

// Not only a color: the line is also different, and the list under the sentence has an icon and a text.
const MARK = {
  red: 'text-bad underline decoration-solid decoration-[4px] underline-offset-[7px]',
  yellow: 'text-warn underline decoration-dotted decoration-[4px] underline-offset-[7px]',
};
const at = (word, all) => all.filter((f) => f.position === word);
const good = (result) => Boolean(result) && !result.reasons.length;
/** What the ear said about a try: [finding, color], the mistakes first. */
const marksOf = (result) => (good(result) ? [...result.findings.map((f) => [f, 'red']), ...result.unsure.map((f) => [f, 'yellow'])] : []);

/** A word with only the letters of the wrong sound marked. Without certain letters, the whole word is underlined. */
function Word({ text, marks }) {
  const from = marks.length ? text.toLowerCase().indexOf(marks[0][0].word.toLowerCase()) : -1;
  const colors = Array(text.length).fill('');
  [...marks].reverse().forEach(([f, color]) => {
    const [start, end] = f.letters && from >= 0 ? f.letters.map((n) => n + from) : [0, text.length];
    colors.fill(color, start, end);
  });
  const parts = [];
  colors.forEach((color, i) => {
    if (i && colors[i - 1] === color) parts[parts.length - 1].text += text[i];
    else parts.push({ color, text: text[i], i });
  });
  return parts.map((p) => <span key={p.i} data-mark={p.color || undefined} className={MARK[p.color] || ''}>{p.text}</span>);
}

/** The sentence with the last try on it: marked letters, and in green the words without any problem. A press on a word says it. */
export function JudgedSentence({ text, result, locked }) {
  const marks = marksOf(result);
  const say = (word) => api.say(word.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '')).catch(() => {}); // "Listen" says why there is no sound
  return text.split(' ').map((word, i) => {
    const mine = marks.filter(([f]) => f.position === i);
    const red = mine.filter(([, color]) => color === 'red').map(([f]) => f);
    const heard = mine.map(([f, color]) => (color === 'red' ? f.told : 'not sure')).join(' ');
    return (
      <span key={i}>
        <span className="inline-block max-w-full align-top">
          <button type="button" disabled={locked} onClick={() => say(word)} title="Hear this word" aria-label={mine.length ? `${word}: ${heard}` : word}
            className={`max-w-full break-words rounded text-left ${good(result) && !mine.length ? 'text-good' : ''}`}><Word text={word} marks={mine} /></button>
          {red.length > 0 && (
            <span className="block max-w-44 pb-4 pt-2 text-left text-base font-normal leading-snug">
              {red.some((f) => f.say) && <strong className="block text-xl font-extrabold text-good">Say {red.find((f) => f.say).say}</strong>}
              {red.map((f) => <span key={f.sound} className="block text-soft">{f.say ? `You said ${f.said}` : f.told}</span>)}
            </span>
          )}
        </span>{' '}
      </span>
    );
  });
}

const Line = ({ icon: Icon, tone, children, action }) => (
  <li className="flex flex-wrap items-start justify-between gap-x-4 gap-y-1 py-4 text-left">
    <span className="flex min-w-0 flex-1 basis-56 gap-3"><Icon aria-hidden className={`mt-1 h-5 w-5 shrink-0 ${tone}`} /><span className="min-w-0 text-ink">{children}</span></span>
    {action}
  </li>
);

/** The student does not agree with a red word. Only a mark beside the recording that is kept: no score changes. */
function SaidRight({ id, position }) {
  const [on, setOn] = useState(false);
  const [problem, setProblem] = useState('');
  const press = async () => {
    setProblem('');
    try {
      await api.saidRight(id, position, !on);
      setOn(!on);
    } catch (e) {
      setProblem(e.message);
    }
  };
  return (
    <span className="mt-1 block">
      <button type="button" aria-pressed={on} onClick={press} className={`-ml-3 min-h-11 rounded-lg px-3 font-bold hover:bg-ink/10 ${on ? 'text-good' : 'text-soft'}`}>{on ? 'Marked: I said it right' : 'I said it right'}</button>
      {problem && <span role="alert" className="text-bad">{problem}</span>}
    </span>
  );
}

/** What to change, word by word. `before` is the try before this one: a word that was wrong there says how it is now. `blob`: the recording of this try. */
export function Feedback({ text, result, before, blob, disabled }) {
  if (!good(result)) return null;
  const words = text.split(' ');
  const marks = marksOf(result);
  const was = good(before) ? [...new Set(before.findings.map((f) => f.position))] : [];
  const better = was.filter((p) => !marks.some(([f]) => f.position === p));
  const judged = [...new Set(marks.map(([f]) => f.position))];
  if (!judged.length && !better.length) return null;
  return (
    <ul className="divide-y divide-line rounded-xl bg-sunken px-4">
      {judged.map((p) => {
        const red = at(p, result.findings);
        const unsure = at(p, result.unsure);
        const { word } = [...red, ...unsure][0];
        return (
          <Line key={p} icon={red.length ? CircleX : CircleHelp} tone={red.length ? 'text-bad' : 'text-warn'} action={(
            <span className="flex flex-wrap items-center"><Listen text={word} slow label="Hear the word" />{blob && result.times?.[p] && <HearYourself blob={blob} text={word} span={result.times[p]} disabled={disabled} />}</span>
          )}>
            <strong className="block text-xl"><Word text={word} marks={marks.filter(([f]) => f.position === p)} /></strong>
            {red.map((f) => (
              <span key={f.sound} className="mt-1 block">
                {f.told} {f.hint}
                {f.say && <span className="block">Say <strong>{f.say}</strong>. <span className="text-soft">You said {f.said}.</span></span>}
              </span>
            ))}
            {unsure.length > 0 && <span className="mt-1 block">{was.includes(p) && !red.length ? 'It was wrong before. Now ' : ''}I'm not sure about {red.length ? `the "${unsure[0].letters ? word.slice(...unsure[0].letters) : word}"` : 'this one'}. Try once more.</span>}
            {red.length > 0 && result.kept && <SaidRight key={`${result.kept}-${p}`} id={result.kept} position={p} />}
          </Line>
        );
      })}
      {better.map((p) => <Line key={p} icon={CircleCheck} tone="text-good"><strong className="text-xl">{words[p].replace(/[^\p{L}\p{N}'’-]/gu, '')}</strong><span className="block">Better!</span></Line>)}
    </ul>
  );
}
