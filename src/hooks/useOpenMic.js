import { useEffect, useMemo, useRef, useState } from 'react';
import { micProblem } from './useAudioRecorder';

const RATE = 16000;
const FRAME = 512;
const MS = (1000 * FRAME) / RATE; // 32
const BEFORE = Math.ceil(900 / MS); // kept from before the voice was noticed, so the first word is whole
const PAUSE = 700; // a breath: what was said so far can already be understood
const END = 1500; // the turn is over
const LONGEST = 25000;
const ROOM = 4000; // speech always has a quiet moment in this time: what is left is the noise of the room

const WORKLET = `registerProcessor('frames', class extends AudioWorkletProcessor {
  constructor() { super(); this.buffer = new Float32Array(${FRAME}); this.size = 0; }
  process([input]) {
    const channel = input[0];
    if (channel) for (const sample of channel) {
      this.buffer[this.size++] = sample;
      if (this.size === ${FRAME}) { this.port.postMessage(this.buffer.slice()); this.size = 0; }
    }
    return true;
  }
});`;

const wav = (frames) => {
  const size = frames.length * FRAME;
  const view = new DataView(new ArrayBuffer(44 + size * 2));
  const text = (at, value) => [...value].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)));
  text(0, 'RIFF'); view.setUint32(4, 36 + size * 2, true); text(8, 'WAVEfmt ');
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, RATE, true); view.setUint32(28, RATE * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true);
  text(36, 'data'); view.setUint32(40, size * 2, true);
  let at = 44;
  frames.forEach((frame) => frame.forEach((s) => { view.setInt16(at, Math.max(-1, Math.min(1, s)) * 32767, true); at += 2; }));
  return new Blob([view], { type: 'audio/wav' });
};

/**
 * An open microphone that notices when a person starts, breathes and finishes. Nothing is saved to disk.
 * `events` (a ref): onStart(), onPause(blob), onEnd(blob or null), teacherSpeaking() -> boolean.
 */
export function useOpenMic(events) {
  const [isOpen, setIsOpen] = useState(false);
  const meter = useRef(null); // an element that shows the volume
  const line = useRef(null);
  const state = useRef({});

  const api = useMemo(() => {
    const reset = () => {
      state.current = { ...state.current, talking: false, frames: [], before: [], onset: 0, voiced: 0, quiet: 0, end: END, lowest: Infinity, measured: 0 };
    };
    const take = () => {
      const s = state.current;
      const blob = s.voiced >= 250 ? wav(s.frames) : null;
      s.frames = [];
      s.voiced = 0;
      return blob;
    };
    const end = () => {
      const blob = take();
      reset();
      events.current.onEnd(blob);
    };
    const hear = (frame) => {
      const s = state.current;
      const volume = Math.sqrt(frame.reduce((sum, x) => sum + x * x, 0) / frame.length);
      if (meter.current) meter.current.style.transform = `scaleX(${Math.min(1, volume * 12).toFixed(2)})`;
      const speaking = events.current.teacherSpeaking();
      // The room sets the limit. Over the teacher's voice, only a clear voice counts: an "uh-huh" does not stop the teacher.
      const limit = Math.max(speaking ? 0.03 : 0.009, s.floor * (speaking ? 5 : 3));
      if (!s.talking) {
        s.before.push(frame);
        if (s.before.length > BEFORE) s.before.shift();
        if (volume > limit) s.onset += MS;
        else {
          s.onset = Math.max(0, s.onset - MS);
          s.floor = 0.96 * s.floor + 0.04 * Math.min(volume, 0.03);
        }
        if (s.onset < (speaking ? 600 : 160)) return;
        s.talking = true;
        s.frames = s.before;
        s.before = [];
        s.voiced = s.onset;
        s.quiet = 0;
        s.end = END;
        events.current.onStart();
        return;
      }
      s.frames.push(frame);
      if (volume > limit * 0.6) {
        s.voiced += MS;
        s.quiet = 0;
      } else s.quiet += MS;
      s.lowest = Math.min(s.lowest, volume);
      s.measured += MS;
      if (s.measured >= ROOM) {
        s.floor = Math.min(s.lowest, 0.03);
        s.lowest = Infinity;
        s.measured = 0;
      }
      if (s.quiet >= s.end) end();
      else if ((s.quiet >= PAUSE && s.voiced >= 1200) || s.frames.length * MS > LONGEST) {
        const blob = take();
        if (blob) events.current.onPause(blob);
      }
    };
    let token = 0; // close() changes it, so an opening that is still waiting knows it was cancelled
    let opening = null;
    const close = () => {
      token += 1;
      opening = null;
      const open = line.current;
      line.current = null;
      open?.stream.getTracks().forEach((track) => track.stop());
      open?.context.close();
      reset();
      setIsOpen(false);
    };
    const start = async () => {
      const mine = token;
      let stream;
      const cancelled = () => {
        if (mine === token) return false;
        stream?.getTracks().forEach((track) => track.stop());
        return true;
      };
      try {
        // The echo filter keeps the teacher's own voice out of the microphone.
        stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
        if (cancelled()) return false;
        const context = new AudioContext({ sampleRate: RATE });
        line.current = { stream, context };
        const url = URL.createObjectURL(new Blob([WORKLET], { type: 'text/javascript' }));
        await context.audioWorklet.addModule(url);
        URL.revokeObjectURL(url);
        if (cancelled()) return false;
        const node = new AudioWorkletNode(context, 'frames');
        node.port.onmessage = (e) => line.current?.context === context && hear(e.data);
        context.createMediaStreamSource(stream).connect(node);
        state.current.floor = 0.004;
        reset();
        await context.resume();
        if (cancelled()) return false;
        setIsOpen(true);
        return true;
      } catch (error) {
        if (cancelled()) return false;
        stream?.getTracks().forEach((track) => track.stop());
        close();
        throw new Error(micProblem(error));
      }
    };
    return {
      meter,
      close,
      /** What was said so far is the whole turn: the student closes the microphone. */
      end: () => { if (state.current.talking) end(); },
      /** Forget what is being said: the teacher took the turn. */
      drop: reset,
      /** Wait longer for the end: the last word was "because", "and"... */
      patience: (ms) => { state.current.end = ms || END; },
      /** True when it is open, false when close() came first. Pressing twice opens it once. */
      open: () => {
        opening ??= start().catch((error) => { opening = null; throw error; });
        return opening;
      },
    };
  }, [events]);

  useEffect(() => api.close, [api]);
  return { ...api, isOpen };
}
