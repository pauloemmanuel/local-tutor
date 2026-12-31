import { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { ArrowLeft } from 'lucide-react';
import { api } from '../services/api';
import { Button, Input, Notice, Panel, Working } from './ui';

const numbered = (text = '') =>
  [...text.matchAll(/^\d+\.\s+(.+)$/gm)].map((m) => m[1].replace(/\*\*/g, '').trim());

/** An extra lesson: a Markdown file in ~/english/lessons, usually written by Claude. */
export default function ExtraLesson({ name, changed, onClose, onError }) {
  const [text, setText] = useState('');
  const [mine, setMine] = useState({});
  const [results, setResults] = useState({});
  const [checking, setChecking] = useState(false);

  useEffect(() => {
    let current = true;
    setText('');
    setMine({});
    setResults({});
    api.lesson(name).then((l) => current && setText(l.text)).catch((e) => onError(e.message));
    return () => { current = false; };
  }, [name, changed, onError]);

  const [before, rest = ''] = text.split(/^## Exercises\s*$/m);
  const [exercises, answers = ''] = rest.split(/^## Answers\s*$/m);
  const questions = numbered(exercises);
  const solutions = numbered(answers);

  const check = async (e) => {
    e.preventDefault();
    setChecking(true);
    onError('');
    try {
      const next = {};
      for (let i = 0; i < questions.length; i += 1) {
        if (mine[i]?.trim()) next[i] = await api.check(questions[i], solutions[i] || '', mine[i]);
      }
      setResults(next);
    } catch (error) {
      onError(error.message);
    }
    setChecking(false);
  };

  return (
    <div className="mx-auto w-full max-w-3xl space-y-6 p-4 md:p-8">
      <Button variant="ghost" onClick={onClose}><ArrowLeft className="h-4 w-4" />Back to the course</Button>
      <Panel className="p-6 md:p-8">
        {!text ? <Working>Opening the lesson…</Working> : <div className="prose-chat"><ReactMarkdown>{before}</ReactMarkdown></div>}
        {questions.length > 0 && (
          <form className="mt-8 space-y-6" onSubmit={check}>
            <h2 className="text-xl font-bold">Exercises</h2>
            {questions.map((q, i) => (
              <label key={q} className="block space-y-2">
                <span>{q}</span>
                <Input value={mine[i] || ''} autoComplete="off" onChange={(e) => {
                  setMine({ ...mine, [i]: e.target.value });
                  setResults({ ...results, [i]: undefined });
                }} />
                {results[i] && (
                  <Notice tone={results[i].right ? 'good' : 'warn'}>
                    {results[i].right ? 'Correct.' : <>One good answer: <strong>{solutions[i]}</strong> {results[i].note}</>}
                  </Notice>
                )}
              </label>
            ))}
            {checking ? <Working>Checking your answers…</Working> : <Button type="submit" skill="grammar">Check my answers</Button>}
          </form>
        )}
      </Panel>
    </div>
  );
}
