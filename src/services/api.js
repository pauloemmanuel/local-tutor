async function request(path, options) {
  let response;
  try {
    response = await fetch(`/api/${path}`, options);
  } catch {
    throw new Error('The tutor is not running. Start it with ./start.sh');
  }
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    const error = new Error(typeof detail === 'string' ? detail : 'Something went wrong. See the terminal.');
    error.status = response.status;
    throw error;
  }
  return response;
}

const json = async (path, options) => (await request(path, options)).json();
const post = (path, body) =>
  json(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
const upload = (path, blob, fields = {}) => {
  const form = new FormData();
  form.append('file', blob, 'voice');
  Object.entries(fields).forEach(([key, value]) => form.append(key, value));
  return json(path, { method: 'POST', body: form });
};

// The server never changes the teacher while a page is in the middle of something. It forgets a page when its events close.
const page = Math.random().toString(36).slice(2);
const open = new Map(); // what: how many parts of the page are doing it
let sent = Promise.resolve();
const tell = () => {
  sent = sent.then(() => post('doing', { page, what: [...open.keys()] })).catch(() => {}); // one at a time, in order
};

let player = null;
const sounds = new Map(); // made before they are needed. Only in memory
let plan = 0;
const soundOf = (text, { who = 'teacher' } = {}) => JSON.stringify([text, who]);
const SLOW = 0.8; // the finished sound, stretched: a voice that speaks slowly adds sounds that are not there
let context = null; // to play only one word of a recording
let turn = 0; // the newest say() or silence() wins, even while a voice is still being prepared

export const api = {
  state: () => json('state'),
  events: () => {
    const events = new EventSource(`/api/events?page=${page}`);
    events.onopen = () => { if (open.size) tell(); }; // also after the server started again
    return events;
  },
  /** The student is in the middle of a "call", a "lesson" or a "test", or on the page of the "sounds". Returns the function that ends it. */
  doing: (what) => {
    open.set(what, (open.get(what) || 0) + 1);
    tell();
    return () => {
      if (open.get(what) > 1) open.set(what, open.get(what) - 1);
      else open.delete(what);
      tell();
    };
  },
  teacher: () => json('teacher'),
  bestTeacher: () => post('teacher/best', {}),
  monitor: (apps) => json(`monitor?apps=${apps}`),
  wake: (models) => post('wake', { models }),
  /** This model is needed soon: load it now if it fits. Nobody waits for it. */
  ready: (model) => { post('ready', { model }).catch(() => {}); },
  sleep: () => post('sleep', {}),
  talk: (body) => post('talk', body),
  remember: (messages, topic) => post('remember', { messages, topic }),
  correct: (text, options = {}) => post('correct', { text, ...options }),
  explain: (text) => post('explain', { text }),
  transcribe: (blob, portuguese = false) => upload('transcribe', blob, { portuguese }),
  pronounce: (blob, text, lesson = '', practice = '') => upload('pronounce', blob, { text, lesson, practice }),
  /** The recordings of the last practice on the disk: off until the student turns it on. */
  practice: () => json('practice'),
  keepPractice: (on) => post('practice', { on }),
  clearPractice: () => post('practice/clear', {}),
  saidRight: (id, position, right) => post('practice/right', { id, position, right }),
  logPronunciation: (items) => post('pronunciation', items),
  lesson: (name) => json(`lessons/${encodeURIComponent(name)}`),
  createLesson: (topic) => post('lessons', { topic }),
  courseLesson: (id) => json(`course/${encodeURIComponent(id)}`),
  completeLesson: (id, scores) => post(`course/${encodeURIComponent(id)}/complete`, scores),
  drawTest: () => json('test'),
  finishTest: (body) => post('test', body),
  check: (question, expected, answer, why = '') => post('check', { question, expected, answer, why }),
  /** The voice for a text, ready to play. */
  voice: async (text, { who = 'teacher', inside = false, ahead = false } = {}) => (await request('say', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, who, inside, ahead }),
  })).blob(),
  /** Make these sounds, [text, options], before they are needed: one at a time, in this order. The ones that are not here are dropped. */
  prepare: async (list) => {
    plan += 1;
    const mine = plan;
    const keep = list.map((one) => soundOf(...one));
    [...sounds.keys()].filter((id) => !keep.includes(id)).forEach((id) => sounds.delete(id));
    for (const [text, options] of list) {
      const id = soundOf(text, options);
      if (!sounds.has(id)) sounds.set(id, api.voice(text, { ...options, ahead: true }));
      const sound = sounds.get(id);
      const made = await sound.catch(() => null);
      if (!made && sounds.get(id) === sound) sounds.delete(id);
      if (!made || mine !== plan) return;
    }
  },
  /** Ends when the voice ends or is stopped, so a dialogue can play line by line. True if something was heard. */
  play: async (blob, slow = false) => {
    player?.pause();
    const url = URL.createObjectURL(blob);
    const current = new Audio(url);
    current.preservesPitch = true;
    current.playbackRate = slow ? SLOW : 1;
    player = current;
    await new Promise((resolve) => {
      current.addEventListener('ended', resolve);
      current.addEventListener('pause', resolve);
      current.addEventListener('error', resolve);
      current.play().catch(resolve);
    });
    URL.revokeObjectURL(url);
    return current.currentTime > 0;
  },
  silence: () => {
    turn += 1;
    player?.pause();
  },
  /** The student's own recording, from the memory of this page. `span`: only from here to there, in seconds. */
  hear: async (blob, span) => {
    api.silence();
    if (!span) return api.play(blob);
    const mine = turn;
    context = context || new AudioContext();
    await context.resume();
    const sound = await context.decodeAudioData(await blob.arrayBuffer());
    if (mine !== turn) return false;
    const source = context.createBufferSource();
    source.buffer = sound;
    source.connect(context.destination);
    player = { pause: () => source.stop() };
    await new Promise((resolve) => {
      source.onended = resolve;
      source.start(0, span[0], span[1] - span[0]);
    });
    return true;
  },
  /** The teacher, and then the student. */
  compare: async (text, blob, span) => {
    const teacher = api.say(text);
    const mine = turn;
    await teacher;
    await new Promise((resolve) => { setTimeout(resolve, 250); });
    return mine === turn && api.hear(blob, span);
  },
  /** `onPlay` is called when the sound is ready and starts. */
  say: async (text, { onPlay, slow, ...options } = {}) => {
    api.silence();
    const mine = turn;
    const blob = await sounds.get(soundOf(text, options))?.catch(() => null) || await api.voice(text, options);
    if (mine !== turn) return false;
    onPlay?.();
    return api.play(blob, slow);
  },
};
