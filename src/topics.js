export const TOPICS = {
  'Senior engineer': [
    'Daily standup: what I did, what is next, what blocks me',
    'Explain a system design and defend its trade-offs',
    'Code review: give and receive feedback politely',
    'Disagree with a teammate about a technical decision',
    'Lead an incident call and write the postmortem',
    'Tell a manager that a deadline is not realistic',
    'Mentor a junior engineer who is stuck',
    'Explain a technical problem to a non-technical client',
  ],
  'Job interview': [
    'Introduce myself as a senior software engineer',
    'Behavioral question: a conflict and how I solved it',
    'System design interview: design a URL shortener',
    'The project I am most proud of and my impact',
    'Ask good questions to the interviewer',
    'Negotiate salary and remote work conditions',
  ],
  'Daily Conversation': [
    'Small talk before a meeting starts',
    'Talk about my weekend and my hobbies',
    'Describe my city to a foreign colleague',
    'Dinner with the team on a business trip',
    'Tell a funny story from the past',
  ],
  Travel: [
    'Airport, immigration and customs questions',
    'A problem with the hotel booking',
    'Order food and ask for recommendations',
    'Handle a cancelled flight',
  ],
};

/** The drawing (see components/art.jsx) that fits each situation. */
const SCENES = {
  'Senior engineer': ['standup', 'design', 'review', 'disagree', 'incident', 'delay', 'mentor', 'clarify'],
  'Job interview': ['intro', 'interview', 'design', 'interview', 'clarify', 'negotiate'],
  'Daily Conversation': ['intro', 'personal', 'personal', 'personal', 'personal'],
  Travel: ['clarify', 'clarify', 'personal', 'delay'],
};
export const sceneOf = (goal, topic) => SCENES[goal]?.[TOPICS[goal].indexOf(topic)] || 'intro';

/** "Daily standup: what I did" is a title and a detail. The full text still goes to the teacher. */
export const splitTopic = (topic) => {
  const [title, ...rest] = topic.split(': ');
  const detail = rest.join(': ');
  return { title, detail: detail && detail[0].toUpperCase() + detail.slice(1) };
};
