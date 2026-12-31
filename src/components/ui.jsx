import { forwardRef, useState } from 'react';
import {
  AlertTriangle, BookA, Check, CheckCircle2, ChevronDown, Headphones, Info, Loader2, MessagesSquare, Mic, PencilRuler,
  Square, Volume2, X, XCircle,
} from 'lucide-react';
import { api } from '../services/api';

export const SKILLS = {
  listen: { label: 'Listening', Icon: Headphones },
  words: { label: 'Vocabulary', Icon: BookA },
  grammar: { label: 'Grammar', Icon: PencilRuler },
  speak: { label: 'Speaking', Icon: Mic },
  talk: { label: 'Conversation', Icon: MessagesSquare },
};

// Written in full so Tailwind finds the class names.
const FILL = {
  accent: 'bg-accent', ink: 'bg-ink', soft: 'bg-soft', line: 'bg-line',
  good: 'bg-good', warn: 'bg-warn', bad: 'bg-bad',
  listen: 'bg-listen', words: 'bg-words', grammar: 'bg-grammar', speak: 'bg-speak', talk: 'bg-talk',
};
const VARIANTS = {
  primary: 'bg-accent text-onaccent enabled:hover:bg-accent/85',
  quiet: 'border-2 border-ink text-ink enabled:hover:bg-ink enabled:hover:text-onaccent',
  ghost: 'text-ink enabled:hover:bg-ink/10',
};

export const Button = forwardRef(function Button(
  { variant = 'primary', size = 'md', skill, type = 'button', className = '', ...props }, ref,
) {
  const look = skill && variant === 'primary'
    ? `${FILL[skill]} text-onaccent enabled:hover:brightness-90`
    : VARIANTS[variant];
  return <button ref={ref} type={type} className={`btn ${size === 'lg' ? 'btn-lg' : ''} ${look} ${className}`} {...props} />;
});

export function Panel({ as: Tag = 'section', className = '', children, ...props }) {
  return <Tag className={`panel ${className}`} {...props}>{children}</Tag>;
}

export const Input = forwardRef(function Input({ className = '', ...props }, ref) {
  return <input ref={ref} className={`field ${className}`} {...props} />;
});

export function Select({ label, options, value, onChange, className = '', ...props }) {
  return (
    <label className={`block font-bold ${className}`}>
      {label}
      <span className="relative mt-1.5 block">
        <select className="field appearance-none pr-11 font-normal" value={value} onChange={(e) => onChange(e.target.value)} {...props}>
          {options.map((option) => <option key={option}>{option}</option>)}
        </select>
        <ChevronDown aria-hidden className="pointer-events-none absolute right-3.5 top-1/2 h-5 w-5 -translate-y-1/2" />
      </span>
    </label>
  );
}

export function MicButton({ recording, disabled, onClick, size = 'md' }) {
  const large = size === 'lg';
  const Icon = recording ? Square : Mic;
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      aria-label={recording ? 'Stop recording' : 'Start recording'}
      className={`relative flex shrink-0 items-center justify-center rounded-full text-onaccent transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${
        large ? 'h-20 w-20' : 'h-12 w-12'} ${recording ? 'bg-bad' : 'bg-accent enabled:hover:bg-accent/85'}`}
    >
      {recording && <span aria-hidden className={`absolute animate-pulseDot rounded-full border-bad ${large ? '-inset-2.5 border-[6px]' : '-inset-1.5 border-4'}`} />}
      <Icon aria-hidden className={large ? 'h-8 w-8' : 'h-5 w-5'} fill={recording ? 'currentColor' : 'none'} />
    </button>
  );
}

export function Listen({ text, slow, label = 'Listen' }) {
  const [state, setState] = useState('');
  const play = async () => {
    setState('loading');
    try {
      await api.say(text, { slow });
      setState('');
    } catch {
      setState('failed');
    }
  };
  const Icon = state === 'loading' ? Loader2 : Volume2;
  return (
    <button type="button" onClick={play} disabled={state === 'loading'}
      className="inline-flex min-h-11 items-center gap-2 rounded-lg px-3 align-middle text-base font-bold text-ink transition-colors hover:bg-ink/10">
      <Icon aria-hidden className={`h-5 w-5 ${state === 'loading' ? 'animate-spin' : ''}`} />
      {label}
      {state === 'failed' && <span role="alert" className="font-normal text-bad">No sound. Try again.</span>}
    </button>
  );
}

export function Working({ children }) {
  return (
    <p role="status" className="flex items-center gap-3 text-soft">
      <Loader2 aria-hidden className="h-5 w-5 shrink-0 animate-spin text-ink" />
      {children}
    </p>
  );
}

const NOTICES = {
  info: ['bg-sunken', 'text-ink', Info],
  good: ['bg-good-soft', 'text-good', CheckCircle2],
  warn: ['bg-warn-soft', 'text-warn', AlertTriangle],
  bad: ['bg-bad-soft', 'text-bad', XCircle],
};

export function Notice({ tone = 'info', children, onClose }) {
  const [background, color, Icon] = NOTICES[tone];
  return (
    <div role={tone === 'bad' ? 'alert' : 'status'} className={`flex items-start gap-3 rounded-xl px-4 py-2 text-ink ${background}`}>
      <Icon aria-hidden className={`mt-2.5 h-6 w-6 shrink-0 ${color}`} />
      <div className="min-w-0 flex-1 break-words py-2.5">{children}</div>
      {onClose && (
        <button type="button" aria-label="Close message" onClick={onClose}
          className="-mr-2 flex h-11 w-11 shrink-0 items-center justify-center rounded-lg hover:bg-ink/10">
          <X aria-hidden className="h-5 w-5" />
        </button>
      )}
    </div>
  );
}

export function Meter({ value, max = 100, tone = 'accent', label }) {
  const share = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0;
  return (
    <div role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={max} aria-valuenow={Math.min(value, max)}
      className="h-2.5 w-full overflow-hidden rounded-full bg-line/60">
      <div className={`h-full rounded-full ${FILL[tone]}`} style={{ width: `${share}%` }} />
    </div>
  );
}

/**
 * Where you are in a sequence. `items`: [{ id, label, tone, skipped }], `at`: the index of the open one. `share` (0 to 1) fills
 * only a part of the open one. Small screens name only that one.
 */
export function Steps({ items, at, label, share = 1 }) {
  const open = items[at];
  return (
    <div>
      <ol aria-label={label} className="flex gap-2">
        {items.map(({ id, label: name, tone = 'accent', skipped }, i) => (
          <li key={id} aria-current={i === at ? 'step' : undefined} className="min-w-0 flex-1">
            <span aria-hidden className="block h-2 overflow-hidden rounded-full bg-line">
              {i <= at && !skipped && <span className={`block h-full rounded-full ${FILL[tone]}`} style={{ width: `${i === at ? share * 100 : 100}%` }} />}
            </span>
            <span className={`mt-2 hidden items-center gap-1.5 text-sm sm:flex ${i === at ? 'font-extrabold text-ink' : 'text-soft'}`}>
              {i < at && !skipped && <Check aria-label="Done:" className="h-4 w-4 shrink-0" strokeWidth={3} />}
              {name}{skipped && ', skipped'}
            </span>
          </li>
        ))}
      </ol>
      {open && <p className="mt-2 text-sm text-soft sm:hidden">Step {at + 1} of {items.length}: <strong className="text-ink">{open.label}</strong></p>}
    </div>
  );
}

/** `items` is undefined while the check has not finished: then nothing shows. */
export function Corrections({ items }) {
  if (!items) return null;
  if (!items.length) {
    return <p className="flex items-center gap-2 font-bold text-good"><Check aria-hidden className="h-5 w-5" strokeWidth={3} />No mistakes found</p>;
  }
  return (
    <ul aria-label="Corrections" className="space-y-4">
      {items.map((m, i) => (
        <li key={i} className="grid grid-cols-[1.25rem_1fr] gap-x-2.5 gap-y-1">
          <X aria-hidden className="mt-0.5 h-5 w-5 text-bad" strokeWidth={3} />
          <p><span className="sr-only">You wrote: </span><del className="decoration-bad decoration-2">{m.wrote}</del></p>
          <Check aria-hidden className="mt-0.5 h-5 w-5 text-good" strokeWidth={3} />
          <p><span className="sr-only">Correct: </span><strong className="font-bold text-good">{m.correct}</strong></p>
          {m.why && <p className="col-start-2 text-soft">{m.why}</p>}
        </li>
      ))}
    </ul>
  );
}
