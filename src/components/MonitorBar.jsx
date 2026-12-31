import { useEffect, useState } from 'react';
import { ChevronUp } from 'lucide-react';
import { api } from '../services/api';
import { Button, Meter } from './ui';

const FILL = { good: 'bg-good', warn: 'bg-warn', bad: 'bg-bad' };
const TEXT = { good: 'text-good', warn: 'text-warn', bad: 'text-bad' };
const HEARD = { good: '', warn: ' (high)', bad: ' (too high)' };
const grade = (value, warn, bad) => (value >= bad ? 'bad' : value >= warn ? 'warn' : 'good');
const PRESSURE = { normal: 'good', warning: 'warn', critical: 'bad' };
const MODELS = { teacher: 'Teacher', transcriber: 'Transcriber', ear: 'Ear', voice: 'Voice' };
const DOT = { ready: 'bg-good', loading: 'bg-warn animate-pulseDot', asleep: 'border-2 border-soft', error: 'bg-bad' };

/** Ten blocks, like a terminal bar. */
function Blocks({ percent, tone, className = 'flex' }) {
  const full = Math.max(percent > 0 ? 1 : 0, Math.min(10, Math.round(percent / 10)));
  return (
    <span aria-hidden className={`${className} gap-0.5`}>
      {Array.from({ length: 10 }, (_, i) => <span key={i} className={`h-3 w-1.5 ${i < full ? FILL[tone] : 'bg-line'}`} />)}
    </span>
  );
}

function Reading({ label, tone, bar, children, title, className = 'flex' }) {
  return (
    <span className={`${className} items-center gap-2 whitespace-nowrap`} title={title}>
      <span className="text-soft">{label}</span>
      {bar}
      <b className={TEXT[tone]}>{children}<span className="sr-only">{HEARD[tone]}</span></b>
    </span>
  );
}

function Models({ models, className }) {
  return (
    <span className={className}>
      {Object.entries(MODELS).filter(([key]) => models[key]).map(([key, label]) => (
        <span key={key} className="flex items-center gap-1.5 whitespace-nowrap text-soft" title={`${label}: ${models[key]}`}>
          <span aria-hidden className={`h-2.5 w-2.5 rounded-full ${DOT[models[key]]}`} />{label} {models[key]}
        </span>
      ))}
    </span>
  );
}

function advice(data) {
  if (data.memory.pressure === 'critical') return 'Memory is full. Close one of these apps now: the Mac is using the SSD as memory.';
  if (data.memory.pressure === 'warning') return 'Memory is tight. Closing the first app you do not need will make everything faster.';
  if (data.size.warning) return data.size.warning;
  if (data.models.teacher !== 'ready' && data.memory.available < data.size.teacher_gb) return 'There is still room, but not for loading the teacher. Close an app first.';
  return 'Your Mac has enough memory for the tutor.';
}

export default function MonitorBar({ onError }) {
  const [data, setData] = useState(null);
  const [open, setOpen] = useState(false);
  const [lost, setLost] = useState(false);

  useEffect(() => {
    let timer;
    let alive = true;
    const tick = async () => {
      // A hidden page does not measure anything.
      if (!document.hidden) {
        const next = await api.monitor(open).catch(() => null);
        if (alive) {
          setLost(!next);
          if (next) setData(next);
        }
      }
      if (alive) timer = setTimeout(tick, open ? 5000 : 3000);
    };
    tick();
    return () => { alive = false; clearTimeout(timer); };
  }, [open]);

  if (lost || !data) {
    return (
      <footer className="sign flex min-h-11 shrink-0 items-center px-4 font-mono text-[13px] md:px-8">
        <span className={lost ? 'text-bad' : 'text-soft'}>
          {lost ? 'The tutor is not running. Start it with ./start.sh' : 'Measuring your Mac…'}
        </span>
      </footer>
    );
  }

  const { memory, swap, cpu, disk, models, apps, size } = data;
  const tones = {
    memory: size.warning && memory.pressure === 'normal' ? 'warn' : PRESSURE[memory.pressure],
    swap: swap.growing ? 'warn' : 'good', // old swap that nobody touches is not a problem
    cpu: grade(cpu, 60, 85),
    disk: disk.free < 30 ? 'bad' : grade(disk.writing, 50, 200),
  };
  const swapped = `${swap.used.toFixed(1)} GB${swap.growing ? ', growing' : swap.used >= 0.05 ? ', old' : ''}`;
  const biggest = Math.max(1, ...(apps || []).map((a) => a.gb));
  const details = [
    ['Memory', tones.memory, `${memory.used.toFixed(1)} of ${memory.total.toFixed(0)} GB`, `macOS memory pressure: ${memory.pressure}`],
    ['Swap', tones.swap, swapped, swap.growing ? 'Memory is moving to the SSD now, which makes the Mac slower.' : 'macOS leaves old data on the SSD until an app needs it.'],
    ['CPU', tones.cpu, `${cpu.toFixed(0)}%`, 'How busy the processor is.'],
    ['SSD', tones.disk, `${disk.writing.toFixed(1)} MB/s written`, `By all apps, now. ${disk.free.toFixed(0)} GB free.`],
  ];

  return (
    <footer className="sign shrink-0">
      {open && (
        <div id="monitor-details" className="max-h-[55dvh] overflow-y-auto px-4 pb-6 pt-5 md:px-8">
          <p className={`text-lg font-bold ${TEXT[tones.memory]}`}>{advice(data)}</p>
          <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-3">
            <Button variant="quiet" disabled={!Object.values(models).includes('ready')}
              onClick={() => api.sleep().catch((e) => onError(e.message))}>
              Free the tutor's memory
            </Button>
            <span className="text-soft">The models also leave memory after 10 minutes without use, or sooner when memory is short.</span>
          </div>
          <dl className="mt-6 grid grid-cols-2 gap-x-8 gap-y-5 lg:grid-cols-4">
            {details.map(([label, tone, value, note]) => (
              <div key={label}>
                <dt className="text-soft">{label}</dt>
                <dd className={`font-mono font-bold ${TEXT[tone]}`}>{value}<span className="sr-only">{HEARD[tone]}</span></dd>
                <dd className="text-sm text-soft">{note}</dd>
              </div>
            ))}
          </dl>
          <h2 className="mt-7 text-lg font-bold">Apps using the most memory</h2>
          {!apps && <p className="mt-3 text-soft">Measuring apps…</p>}
          <ul className="mt-3 grid gap-x-10 gap-y-3 md:grid-cols-2">
            {apps?.map((a) => (
              <li key={a.name}>
                <div className="mb-1 flex justify-between gap-4">
                  <span className="min-w-0 truncate">{a.name}</span>
                  <span className={`shrink-0 font-mono text-sm ${TEXT[grade(a.gb, 2, 5)]}`}>{a.gb.toFixed(1)} GB</span>
                </div>
                <Meter label={`${a.name}, GB of memory`} value={a.gb} max={biggest} tone={grade(a.gb, 2, 5)} />
              </li>
            ))}
          </ul>
          <h2 className="mt-7 text-lg font-bold">The tutor's models</h2>
          <Models models={models} className="mt-2 flex flex-wrap gap-x-6 gap-y-1 font-mono text-sm" />
          <p className="mt-2 text-sm text-soft"><span className="capitalize">{size.name}</span> size: {size.why}. {size.teacher && `${size.teacher}. `}{size.note}</p>
        </div>
      )}
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} aria-controls={open ? 'monitor-details' : undefined}
        className="flex min-h-11 w-full items-center gap-x-5 px-4 text-left font-mono text-[13px] transition-colors hover:bg-ink/10 focus-visible:outline-offset-[-3px] md:px-8">
        <Reading label="Memory" tone={tones.memory} title={`macOS memory pressure: ${memory.pressure}`}
          bar={<Blocks percent={memory.percent} tone={tones.memory} />}>
          {memory.used.toFixed(1)}/{memory.total.toFixed(0)} GB
        </Reading>
        <Reading label="Swap" tone={tones.swap} className="hidden sm:flex" title={swap.growing ? 'Memory is moving to the SSD now.' : 'Old data that macOS left on the SSD.'}>
          {swapped}
        </Reading>
        <Reading label="CPU" tone={tones.cpu} className="hidden sm:flex" bar={<Blocks percent={cpu} tone={tones.cpu} className="hidden 2xl:flex" />}>
          <span className="inline-block min-w-[3ch]">{cpu.toFixed(0)}%</span>
        </Reading>
        <Reading label="SSD" tone={tones.disk} className="hidden md:flex" title="Writing now by all apps, and free space">
          {disk.writing.toFixed(1)} MB/s<span className="hidden min-[1360px]:inline"> written, {disk.free.toFixed(0)} GB free</span>
        </Reading>
        <Models models={models} className="hidden items-center gap-4 xl:flex" />
        <span className="ml-auto flex items-center gap-1.5 whitespace-nowrap font-bold">
          {open ? 'Hide' : 'Show'} apps
          <ChevronUp aria-hidden className={`h-4 w-4 transition-transform ${open ? 'rotate-180' : ''}`} />
        </span>
      </button>
    </footer>
  );
}
