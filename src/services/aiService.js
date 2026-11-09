const SYSTEM_PROMPT = `You are a strict, expert English phonetics and grammar coach. 
The user is a native Portuguese speaker practicing English speaking skills.
Analyze the transcription of their voice input. 
1. If they made structural, tense, or plural errors that stem from pronunciation slips (e.g., leaving out 's' in third person, mixing up 'th' sounds, irregular past tense like 'buyed' instead of 'bought'), isolate them.
2. Output a clear markdown block format at the absolute beginning of your response:
   ### 🛠️ Corrections:
   - **O que você disse:** "[User mistake]" -> **O correto é:** "[Correction]" (Explique o motivo gramatical brevemente em português).
3. Then, write a friendly conversation reply in English keeping the topic flowing. Ask ONE natural follow-up question.
If there are no corrections, still start with:
### 🛠️ Corrections:
- No structural errors detected — great job!`;

export const aiService = {
  transcribe: async (blob) => {
    const formData = new FormData();
    formData.append('file', blob, 'audio.webm');
    formData.append('model', 'whisper-base');
    formData.append('language', 'en');

    const response = await fetch('/api/whisper', {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) throw new Error('Whisper transcription failed');
    const data = await response.json();
    return data.text;
  },

  chat: async (history, userText, modelName = 'llama3.2') => {
    const messages = [
      { role: 'system', content: SYSTEM_PROMPT },
      ...history,
      { role: 'user', content: userText },
    ];

    const response = await fetch('/api/llm', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: modelName,
        messages,
        temperature: 0.7,
        stream: false,
      }),
    });

    if (!response.ok) throw new Error('LLM completion failed');
    const data = await response.json();

    if (data?.choices?.[0]?.message?.content) {
      return data.choices[0].message.content;
    }
    if (data?.message?.content) {
      return data.message.content;
    }
    throw new Error('Unexpected LLM response shape');
  },
};
