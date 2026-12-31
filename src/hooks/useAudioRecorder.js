import { useEffect, useRef, useState } from 'react';

const LIMIT = 60;

/** 75 -> "1:15" */
export const clock = (seconds) => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

export const micProblem = (error) => {
  if (!navigator.mediaDevices) return 'This address cannot use the microphone. Open the tutor at http://localhost:3000.';
  if (error.name === 'NotFoundError') return 'No microphone found. Connect one and press the button again.';
  if (error.name === 'NotReadableError') return 'The microphone did not start. Close other apps that use it and press the button again.';
  return 'The microphone is blocked. Allow it for this page next to the address bar, then press the button again. '
    + 'If it is still blocked, look in System Settings, Privacy & Security, Microphone.';
};

/**
 * Records the microphone. `onDone` gets the recording when it stops. It is only in the memory of the page.
 * It stops by itself after `limit` seconds; `seconds` is the time so far.
 */
export const useAudioRecorder = (onDone, onError) => {
  const [isRecording, setIsRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const recorder = useRef(null);
  const starting = useRef(false);
  const mounted = useRef(false);
  const callback = useRef(onDone);
  callback.current = onDone;

  const release = () =>
    recorder.current?.stream.getTracks().forEach((track) => track.stop());
  const stop = () => {
    if (recorder.current?.state === 'recording') recorder.current.stop();
  };

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      if (recorder.current) recorder.current.onstop = null;
      release();
    };
  }, []);

  useEffect(() => {
    if (!isRecording) return undefined;
    const start = Date.now();
    const timer = setInterval(() => {
      const passed = Math.floor((Date.now() - start) / 1000);
      setSeconds(Math.min(passed, LIMIT));
      if (passed >= LIMIT) stop();
    }, 250);
    return () => clearInterval(timer);
  }, [isRecording]);

  const toggle = async () => {
    if (isRecording) {
      stop();
      return;
    }
    // The browser may be asking for permission: a second press must not open a second recording.
    if (starting.current) return;
    starting.current = true;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        // Noise filters change the sounds we want to judge.
        audio: { echoCancellation: false, noiseSuppression: false },
      });
      if (!mounted.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      const chunks = [];
      const current = new MediaRecorder(stream);
      current.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      // Also runs when the microphone is unplugged.
      current.onstop = () => {
        release();
        setIsRecording(false);
        callback.current(new Blob(chunks, { type: current.mimeType }));
      };
      recorder.current = current;
      current.start();
      setSeconds(0);
      setIsRecording(true);
    } catch (error) {
      onError(micProblem(error));
    } finally {
      starting.current = false;
    }
  };

  return { isRecording, seconds, limit: LIMIT, toggle, stop };
};
