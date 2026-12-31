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

let player = null;
let turn = 0; // the newest say() or silence() wins, even while a voice is still being prepared

export const api = {
  state: () => json('state'),
  monitor: (apps) => json(`monitor?apps=${apps}`),
  wake: (models, force = false) => post('wake', { models, force }),
  sleep: () => post('sleep', {}),
  talk: (body) => post('talk', body),
  remember: (messages, topic) => post('remember', { messages, topic }),
  correct: (text, options = {}) => post('correct', { text, ...options }),
  explain: (text) => post('explain', { text }),
  transcribe: (blob, portuguese = false) => upload('transcribe', blob, { portuguese }),
  pronounce: (blob, text, lesson = '') => upload('pronounce', blob, { text, lesson }),
  logPronunciation: (items) => post('pronunciation', items),
  lesson: (name) => json(`lessons/${encodeURIComponent(name)}`),
  createLesson: (topic) => post('lessons', { topic }),
  courseLesson: (id) => json(`course/${encodeURIComponent(id)}`),
  completeLesson: (id, scores) => post(`course/${encodeURIComponent(id)}/complete`, scores),
  drawTest: () => json('test'),
  finishTest: (body) => post('test', body),
  check: (question, expected, answer) => post('check', { question, expected, answer }),
  /** The voice for a text, ready to play. */
  voice: async (text, { slow = false, who = 'teacher', inside = false } = {}) => (await request('say', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, slow, who, inside }),
  })).blob(),
  /** Ends when the voice ends or is stopped, so a dialogue can play line by line. True if something was heard. */
  play: async (blob) => {
    player?.pause();
    const url = URL.createObjectURL(blob);
    const current = new Audio(url);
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
  say: async (text, options) => {
    api.silence();
    const mine = turn;
    const blob = await api.voice(text, options);
    return mine === turn && api.play(blob);
  },
};
