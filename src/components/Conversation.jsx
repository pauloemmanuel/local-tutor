import { useState } from 'react';
import { Languages, Mic, MicOff, Send, SkipForward } from 'lucide-react';
import { api } from '../services/api';
import { Teacher } from './art';
import { Button, Corrections, Input, Listen } from './ui';

const LABEL = {
  idle: ['Mic closed', 'Open it and just talk, or type'],
  listening: ['Your turn', 'Just speak. I know when you finish'],
  hearing: ['Listening to you', 'Take your time'],
  thinking: ['Thinking', 'You can still add something'],
  speaking: ['Speaking', 'You can interrupt me'],
};

function FromTeacher({ text, tone }) {
  const [help, setHelp] = useState('');
  const [work, setWork] = useState(false);
  const explain = async () => {
    setWork(true);
    try {
      const { text: meaning } = await api.explain(text);
      setHelp(meaning);
      setWork(false);
      await api.say(meaning);
    } catch (e) {
      setHelp(e.message);
    }
    setWork(false);
  };
  return (
    <div className="mr-auto max-w-[88%] sm:max-w-[75%]">
      <p className={`w-fit whitespace-pre-wrap break-words rounded-2xl rounded-bl-sm px-4 py-3 text-lg leading-relaxed text-ink ${tone}`}>{text}</p>
      {help && <p lang="pt-BR" className="mt-2 border-l-4 border-listen pl-4 text-lg leading-relaxed text-ink">{help}</p>}
      <div className="flex flex-wrap items-center">
        <Listen text={text} label="Listen again" />
        {!help && (
          <button type="button" lang="pt-BR" onClick={explain} disabled={work}
            className="inline-flex min-h-11 items-center gap-2 rounded-lg px-3 text-base font-bold text-ink transition-colors hover:bg-ink/10 disabled:opacity-60">
            <Languages aria-hidden className="h-5 w-5" />{work ? 'Explicando…' : 'Explicar em português'}
          </button>
        )}
      </div>
    </div>
  );
}

export function Messages({ messages, tone = 'bg-panel' }) {
  return messages.map((m, i) => (m.role === 'user' ? (
    <div key={m.id || i} className="ml-auto max-w-[88%] space-y-3 sm:max-w-[75%]">
      <p className="ml-auto w-fit whitespace-pre-wrap break-words rounded-2xl rounded-br-sm bg-talk px-4 py-3 text-lg leading-relaxed text-onaccent">{m.content}</p>
      <Corrections items={m.corrections} />
    </div>
  ) : <FromTeacher key={m.id || i} text={m.content} tone={tone} />));
}

// The color of the whole stage says who has the floor, so it is clear from across the room.
const STAGE = {
  idle: 'bg-sunken text-ink',
  listening: 'bg-talk text-onaccent',
  hearing: 'bg-listen text-onaccent',
  thinking: 'bg-grammar-soft text-ink',
  speaking: 'bg-speak text-onaccent',
};
const STAGE_BUTTON = 'flex items-center justify-center gap-x-2 rounded-xl border-2 font-bold leading-tight transition-colors';
const OUTLINE = 'border-current hover:bg-ink/10 focus-visible:outline-current';
// Small bars, cut out of one element: the hook only changes its width.
const BARS = 'repeating-linear-gradient(90deg, #000 0 5px, transparent 5px 10px)';

/**
 * The teacher in the call, what happens now, your volume, and the button that opens and closes the microphone.
 * `side`: a tall column on wide screens. Every part keeps its place in all phases, so nothing jumps.
 */
export function Stage({ talk, side }) {
  const { phase, isOpen } = talk;
  const Icon = isOpen ? MicOff : Mic;
  const [title, hint] = !isOpen && phase !== 'idle' ? [LABEL[phase][0], ''] : LABEL[phase];
  const live = phase === 'hearing' || phase === 'speaking';
  return (
    <section aria-label="Call" className={`flex shrink-0 items-center gap-3 p-3 transition-colors duration-300 sm:gap-6 sm:p-5 ${STAGE[phase]} ${
      side ? 'lg:w-[23rem] lg:flex-col lg:justify-center lg:gap-5 lg:overflow-y-auto lg:p-8 lg:text-center xl:w-[26rem]' : 'rounded-xl'}`}>
      <div className="relative shrink-0">
        {live && <span aria-hidden className="absolute -inset-1.5 animate-pulseDot rounded-full border-4 border-current sm:-inset-2.5 sm:border-[6px]" />}
        <Teacher mood={phase === 'speaking' && talk.stopping ? 'stopping' : moodOf(phase)} className={`relative h-20 w-20 sm:h-32 sm:w-32 ${side ? 'md:h-40 md:w-40 lg:h-[min(17rem,34vh)] lg:w-[min(17rem,34vh)]' : ''}`} />
      </div>
      <div className={`min-w-0 flex-1 ${side ? 'lg:w-full lg:flex-none' : ''}`}>
        <div role="status">
          <strong className={`block text-2xl font-extrabold leading-none sm:text-4xl ${side ? 'lg:text-[2.5rem]' : ''}`}>{title}</strong>
          <span className="mt-1 block min-h-[2lh] text-sm leading-tight sm:mt-2 sm:min-h-[1lh] sm:text-lg">{hint}</span>
        </div>
        <span aria-hidden className={`relative mt-1 block h-4 overflow-hidden sm:mt-3 sm:h-7 ${isOpen ? '' : 'invisible'}`} style={{ maskImage: BARS, WebkitMaskImage: BARS }}>
          <span className="absolute inset-0 bg-current opacity-30" />
          <span ref={talk.meter} className={`relative block h-full bg-current ${side ? 'origin-left lg:origin-center' : 'origin-left'}`} style={{ transform: 'scaleX(0)' }} />
        </span>
      </div>
      <div className={`flex w-20 shrink-0 flex-col gap-2 sm:w-36 ${side ? 'lg:w-48' : ''}`}>
        <button type="button" onClick={isOpen ? talk.closeMic : talk.open}
          className={`${STAGE_BUTTON} h-14 flex-col text-sm sm:flex-row sm:text-base ${phase === 'idle' && !isOpen ? 'border-ink bg-ink text-onaccent hover:bg-ink/85' : OUTLINE}`}>
          <Icon aria-hidden className="h-6 w-6 shrink-0" />{isOpen ? 'Close mic' : 'Open mic'}
        </button>
        <button type="button" onClick={talk.hush} title="Skip what the teacher is saying"
          className={`${STAGE_BUTTON} ${OUTLINE} h-11 text-sm sm:text-base ${phase === 'speaking' ? '' : 'invisible'}`}>
          <SkipForward aria-hidden className="hidden h-5 w-5 shrink-0 sm:block" />Skip
        </button>
      </div>
    </section>
  );
}

/** Typing always works too, with the microphone open or closed. */
export function CallBar({ talk, disabled }) {
  const [text, setText] = useState('');
  return (
    <form className="flex items-center gap-2" onSubmit={(e) => {
      e.preventDefault();
      if (!text.trim() || disabled) return;
      talk.send(text);
      setText('');
    }}>
      <Input aria-label="Your message" value={text} disabled={disabled} maxLength={2000} autoComplete="off" onChange={(e) => setText(e.target.value)} placeholder="Or type in English" />
      <Button type="submit" variant="quiet" className="min-h-12" aria-label="Send" disabled={disabled || !text.trim()}><Send aria-hidden className="h-5 w-5" /></Button>
    </form>
  );
}

export const moodOf = (phase) => ({ listening: 'listening', hearing: 'listening', thinking: 'thinking', speaking: 'speaking' }[phase] || 'idle');
