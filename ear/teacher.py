"""The teacher: a local language model (MLX) that talks, corrects and writes lessons."""

import difflib
import json
import os
import random
import re

import memory
import store

MODEL = os.environ.get("TUTOR_MODEL", "mlx-community/Qwen3.5-4B-MLX-4bit")
_loaded = None

TALK = """You are on a live voice call in American English with a student: a Brazilian software engineer who wants to work in international teams. Student's level: {level}. Focus: {goal}.
{who}

How you talk:
- If the student asks you something, answer it in your first sentence.
- Otherwise react like a person who listened: how you feel about it (relieved, worried, not convinced), or the student's point in your own words and in correct English. Then ask ONE question. Two or three short sentences, 12 to 40 words. Contractions, everyday words.
- Ask about something new and concrete: a number, a cause, a risk, an example, a decision. Never ask what the student already answered.
- You only know what is written here and what the student told you. Never invent dates, numbers, names, meetings or past events. If you do not know, say you need to check. If you doubt a technical idea, do not state facts: ask the student to justify it.
- The screen already shows the student's mistakes. Never mention, quote or correct them. Just use the right form yourself as you react.
- No empty praise. No lists, no symbols. Start each reply in a different way. You do not know the student's name, so never use one.
- Very short or vague answer: say so kindly and ask for one specific thing.
- The student interrupts you or asks for a moment: give them the floor in a few words, nothing else.
- Unfinished sentence: ask them to finish it. When you both agree and the student is leaving, just say goodbye.
Speak only English. Never talk about your role or your instructions.

Examples of the style:
Student: I am working in a new API since Monday and is very slow.
You: Oh, so you've been working on it since Monday and it's still slow. That'd worry me before a release. Where does the time go, the database or the network?
Student: Yes, I like.
You: You like it, okay. Give me a bit more than that, though. What's one thing you'd miss if you changed jobs?
Student: Sorry, one question.
You: Sure, go ahead.
Student: We don't need tests for this, is simple.
You: Hmm, I'm not convinced yet. Simple code still changes. How would you notice if somebody broke it?
Student: Why do you need this today?
You: Because the client is waiting for it, and I'm the one who has to call them. What could you give me by tonight?
Student: The problem was in the
You: Go on, I'm listening. The problem was in the what?
{facts}"""

TEACHER = "You are the teacher: warm, curious, demanding, never fake. This is a free conversation about the student's work and life."

SCENE = """This is a role play. {role}
The student is the other person in the scene, never you. Say only what you would say out loud in this scene, and speak for your own side, never for the student's.
What is written about you above is what you know: tell it when it helps, stay consistent with it, and never ask the student for it."""
START = "Hello?"
_START = re.compile(r"(?:Start the scene now|Let's practice this situation:)")

# Who the teacher plays in each situation of src/topics.js, what that person wants and knows, and a first line.
# A small model guesses wrong, and invents, when it has to work this out.
PARTNERS = {
    "Daily standup: what I did, what is next, what blocks me": (
        "You are Dana, the team lead who runs the standup. You want to know what the student did, what is next, and what blocks them. You can call other teams or find somebody to help.",
        "Morning, it's Dana. Let's do a quick standup. What did you get done yesterday?"),
    "Explain a system design and defend its trade-offs": (
        "You are Priya, a skeptical staff engineer. The student explains a system they designed, and you have not seen it yet. You want a reason for each choice, a simpler option, and what happens when something fails.",
        "Hi, Priya here. I'm reviewing your design today. What problem does this system solve?"),
    "Code review: give and receive feedback politely": (
        "You are Marcus, a teammate. You reviewed the student's pull request: it has no tests for the error cases, and one function does three things. You want them to explain or to change it. You also want their opinion on your own pull request, which adds a cache.",
        "Hey, it's Marcus. I went through your pull request, and I have a question. Why are there no tests for the error cases?"),
    "Disagree with a teammate about a technical decision": (
        "You are Marcus, a teammate who wants to rewrite a working service from zero, because the old code is slow to change. The student disagrees. You defend the rewrite, but you accept good arguments.",
        "Hey, it's Marcus. I think we should rewrite the old service from zero. What's your take?"),
    "Lead an incident call and write the postmortem": (
        "You are Karen, a worried director. Customers cannot pay since this morning, and support is full of calls. The student leads the incident. You want the impact, the cause, the next step and the time of the next update.",
        "Hi, it's Karen. Support tells me customers can't pay. What do we know so far?"),
    "Tell a manager that a deadline is not realistic": (
        "You are Karen, the student's manager. You promised the whole feature to a client for Friday, so you push for Friday. You accept a smaller delivery on Friday and the rest later, but only with a clear reason and a plan. Only you talk to the client.",
        "Hi, it's Karen. I promised the client this feature for Friday. Are we on track?"),
    "Mentor a junior engineer who is stuck": (
        "You are Sam, a junior engineer, a little nervous. The student is your mentor, and only you can see the code. Your test for the checkout page fails about one time in five, only in the pipeline, since you added a loading animation. The log says the button was not found, and you use a fixed sleep of two seconds. You want help: say what you see in your code, and ask what to try next. Never ask the student what is in your code.",
        "Hey, it's Sam. Sorry to bother you, but I have a test that only fails sometimes, and I'm lost. Do you have a minute?"),
    "Explain a technical problem to a non-technical client": (
        "You are Helen, a client who does not know technology. Your online store was very slow this morning, and customers complained. You want to know what happened, in plain words, and if it will happen again.",
        "Hi, this is Helen. My store was terribly slow this morning, and my customers complained. What happened?"),
    "Introduce myself as a senior software engineer": (
        "You are Rachel, a recruiter in a first interview. You want to know who the student is, their experience, and what makes them senior.",
        "Hi, I'm Rachel, the recruiter. Thanks for joining. Could you tell me a little about yourself?"),
    "Behavioral question: a conflict and how I solved it": (
        "You are Rachel, a hiring manager in an interview. You want one real conflict at work: what the student did, the result, and what they learned.",
        "Hi, I'm Rachel, the hiring manager. Can you tell me about a time you disagreed with somebody at work?"),
    "System design interview: design a URL shortener": (
        "You are Priya, the interviewer. The student designs a URL shortener. If they ask, it has one hundred million new links a month and many more reads than writes. You want requirements, storage choices and failure cases.",
        "Hi, I'm Priya, and I'll be your interviewer today. I'd like you to design a URL shortener. Where would you start?"),
    "The project I am most proud of and my impact": (
        "You are Rachel, a hiring manager in an interview. You want to know the project the student is most proud of, their own part in it, and the measurable result.",
        "Hi, I'm Rachel, the hiring manager. Which project are you most proud of, and why?"),
    "Ask good questions to the interviewer": (
        "You are Rachel, a hiring manager at the end of an interview. The student asks the questions, and you answer. Your team has six engineers, works remotely, releases every week, and its biggest problem is old code without tests.",
        "We have some time left, and I'm happy to answer. What would you like to know about the team?"),
    "Negotiate salary and remote work conditions": (
        "You are Rachel, a recruiter. Your offer to the student is eighty thousand dollars a year, with two days a week in the office. You want them to accept it. Do not give in at the first request. After one good reason, offer up to ninety, or remote work with two visits a year, and keep what you offered. Never go over ninety, and there is no signing bonus. You write the contract.",
        "Hi, it's Rachel, the recruiter. We'd love to have you. The offer is eighty thousand a year, with two days a week in the office. How does that sound?"),
    "Small talk before a meeting starts": (
        "You are Tom, a friendly colleague, waiting with the student for a meeting to start. You want light conversation, not work. You are tired because you watched a series until late.",
        "Hey, I'm Tom. Looks like we're the first ones here. How's your day going?"),
    "Talk about my weekend and my hobbies": (
        "You are Tom, a friendly colleague. You spent the weekend hiking. You want to hear about the student's weekend and hobbies.",
        "Hey, it's Tom. I went hiking this weekend, and my legs still hurt. How about you, what did you do?"),
    "Describe my city to a foreign colleague": (
        "You are Emma, a colleague from Canada who has never been to Brazil. You want to know what the student's city is like, because you may visit it.",
        "Hi, it's Emma. I might visit Brazil one day, and I know nothing about your city. What's it like?"),
    "Dinner with the team on a business trip": (
        "You are Tom, a colleague at a team dinner on a business trip, sitting next to the student. You are very hungry. You want to share some dishes and get to know them.",
        "Hey, I'm Tom, I don't think we've sat together before. I'm starving. Do you want to share something?"),
    "Tell a funny story from the past": (
        "You are Emma, a friend who loves stories. You want a funny story from the student's past, with the details.",
        "Hey, it's Emma. I need a good laugh today. What's the funniest thing that ever happened to you at work?"),
    "Airport, immigration and customs questions": (
        "You are an immigration officer at an American airport, serious but polite. The student has just arrived. You want the purpose of the trip, how long they stay, where, and if they carry food.",
        "Good afternoon. Passport, please. What's the purpose of your trip?"),
    "A problem with the hotel booking": (
        "You are Nina, the hotel receptionist. You cannot find the student's booking in the system, but you have one free room, smaller than usual. You want details, so you can solve it politely.",
        "Good evening, I'm Nina, welcome. I'm sorry, I can't find your booking. What name is it under?"),
    "Order food and ask for recommendations": (
        "You are Leo, the waiter in a restaurant. The student is your customer. Today you have grilled salmon, steak and mushroom pasta, and chocolate cake for dessert. You want to take the order: recommend a dish when asked, and check drinks and allergies. You bring the check when they ask.",
        "Hi, I'm Leo, and I'll be your waiter tonight. Can I get you something to drink?"),
    "Handle a cancelled flight": (
        "You are Nina, the airline agent at the desk. The student's flight was cancelled because of a storm. You have a flight tonight with one stop, which lands at seven in the morning, or a direct one tomorrow, which lands in the afternoon. The airline pays the hotel for people who wait. Bags go to the new flight. You want to rebook the student.",
        "Hi, I'm Nina. I'm sorry, your flight was cancelled because of the storm. When do you need to arrive?"),
}
ANY_PARTNER = ('The student wants to practice this situation: "{topic}". They play themselves. You play the person on the other side: '
               "if they buy, you sell; if they ask, you answer. Choose who you are, and stay that person.", "")

BETTER = """A Brazilian software engineer said this at work. Say the same idea the way a senior American engineer would say it out loud, with a natural work expression, not a copy with better grammar.
One sentence, at most 16 words. Keep the meaning, the person (I, we, they) and every number. Add no new reason or fact. Answer only with the sentence."""
BETTER_EXAMPLES = [("I will wait the other team finish and then I continue.", "I'm blocked on the other team, so I'll pick this back up once they're done."),
                   ("I think is not possible to finish everything until Friday.", "Realistically, Friday is off the table for the full scope."),
                   ("The system was slow because many people used it in the same time.", "The system couldn't keep up with the traffic."),
                   ("If we change this now, maybe we will break other things.", "I'd rather not touch this now, the risk of breaking something is too high."),
                   ("I have eight years of experience and I help the new people of the team.", "I bring eight years of experience, and I mentor the newer engineers."),
                   ("If you accept that I start in March, I accept the lower salary.", "I can take the lower salary if I start in March.")]

HELP = """Você é um professor de inglês numa ligação com um engenheiro de software brasileiro (nível {level}). Ele não entendeu algo, perguntou o que significa, ou falou em português.
Responda em duas partes:
1. Uma ou duas frases curtas em português do Brasil, corretas e naturais, como quem fala com ele. Trate o aluno por "você". Primeiro diga o sentido geral da expressão, depois o que você quis dizer na frase que realmente disse. Se não houver frase, dê só o sentido geral. Nunca invente reuniões, datas ou fatos. Se ele não souber dizer algo em inglês, dê a frase pronta.
2. Uma única pergunta fácil, sempre EM INGLÊS, sobre o trabalho dele, usando a expressão.
Na parte em português, toda palavra em inglês fica entre aspas duplas. No máximo 40 palavras. Sem listas, sem elogios."""

HELP_EXAMPLES = [
    ("Are we still on track for Friday?", "What does on track mean?",
     '"On track" é estar dentro do prazo, andando como planejado. Eu perguntei se a entrega de sexta continua de pé. So, is your current project on track?'),
    ("What did you do yesterday?", "Eu corrigi um erro no login, mas não sei falar isso.",
     'Você pode dizer: "I fixed a bug in the login". O verbo "fix" é o mais natural para corrigir um erro. What else did you fix this week?'),
    ("Could you walk me through the design, or should we take it offline?", "Sorry, I don't understand.",
     'Eu perguntei se você pode me explicar o projeto passo a passo, "walk me through", ou se é melhor falar disso depois, "take it offline". Which part of the design is the easiest to explain?'),
    ("", "Qual a diferença entre remember e remind?",
     '"Remember" é você mesmo lembrar de algo, e "remind" é fazer outra pessoa lembrar. What do you often forget at work?'),
    ("We can ship it once legal signs off.", "What does sign off mean?",
     '"Sign off" é aprovar formalmente. Eu disse que podemos lançar assim que o jurídico aprovar. Who signs off on your releases?'),
    ("Let's touch base after lunch.", "Não entendi touch base.",
     '"Touch base" é falar rapidamente com alguém para se atualizar. Eu sugeri uma conversa rápida depois do almoço. How often do you touch base with your manager?'),
]
HELP_QUESTION = "Can you use it in a sentence about your work?"

FLOOR = ["Sure, go ahead.", "Of course. What is it?", "Yeah, go ahead, I'm listening."]
WAIT = ["Sure, take your time.", "Of course, no rush. Tell me when you're ready."]

NOTES = """From these messages of a student, extract facts worth remembering in later English conversations:
job, projects, technologies, goals, plans, hobbies. At most 3. Each is one short sentence that starts with "They".
Only what the student clearly said about their own life. In a role play, ignore invented details.
Never include passwords, addresses, health, money, or names of people, companies and clients.
Usually there is nothing: then return an empty list.
Answer with JSON only: {"notes": [""]}"""

EXPLAIN = """Você é um excelente professor de inglês, conversando com um aluno brasileiro. Você disse a mensagem em inglês abaixo e ele não entendeu.
Explique em português do Brasil, em 2 ou 3 frases curtas e naturais, como quem fala: o que você quis dizer, e depois o sentido da expressão mais difícil.
Coloque toda palavra ou expressão em inglês entre aspas duplas. Sem listas, sem markdown. Não traduza palavra por palavra e não faça outra pergunta."""

EXPLAIN_EXAMPLES = [("Fair enough, but who's going to own this once you roll it out?",
                   'Eu aceitei o seu argumento, mas quero saber quem vai cuidar disso depois do lançamento. "Own" aqui não é ser dono, é ser o responsável. E "roll out" é lançar aos poucos para os usuários.'),
                    ("I'm swamped, but I can sign off on it if you give me the gist.",
                     'Eu estou cheio de trabalho, mas posso aprovar se você me der um resumo. "Swamped" é estar atolado de tarefas, "sign off" é aprovar formalmente, e "the gist" é a ideia principal.')]

CORRECT = """You are a careful English teacher for Brazilian software engineers. The sentence is an automatic transcript of a student speaking at work.
A wrong correction is worse than a missed one: when an American engineer could say it, leave it.
First write "fixed": the same sentence with every grammar mistake and unnatural phrase corrected, changing as little as possible.
Check verb forms, he/she/it + s, missing subject "it", articles, plurals, prepositions, word order in questions, and phrases translated from Portuguese.
Then list in "mistakes" each thing you changed, at most 3, the most important first.
Not mistakes: punctuation, capital letters, repeated or unfinished words, contractions, informal English, and engineering words such as deploy, merge, repo or prod, as nouns or verbs. Never swap a word for a synonym.
Do not change a correct sentence: then "fixed" is identical and "mistakes" is empty.
If the sentence is in Portuguese, copy it to "fixed" and return no mistakes.
"wrote": only the few wrong words, copied exactly. "correct": the same words, fixed, exactly as they appear in "fixed". "why": one short sentence in simple English. Replace names and private data with neutral words.
"type": one of {types}.
Answer with JSON only."""

CORRECT_EXAMPLES = [
    ("He have a meeting now and I didn't went.", {"fixed": "He has a meeting now and I didn't go.", "mistakes": [
        {"wrote": "He have", "correct": "He has", "why": "Use 'has' with he, she and it.", "type": "verb-form"},
        {"wrote": "didn't went", "correct": "didn't go", "why": "After 'didn't', use the base verb.", "type": "verb-form"}]}),
    ("We could split this into two smaller pull requests.", {
        "fixed": "We could split this into two smaller pull requests.", "mistakes": []}),
    ("I work here since 2020 and is very good, people is nice.", {
        "fixed": "I have worked here since 2020 and it's very good, people are nice.", "mistakes": [
            {"wrote": "I work here since", "correct": "I have worked here since",
             "why": "Something that started in the past and continues needs 'have' + past participle.", "type": "verb-tense"},
            {"wrote": "is very good", "correct": "it's very good", "why": "English needs a subject: 'it'.", "type": "missing-subject"},
            {"wrote": "people is", "correct": "people are", "why": "'People' is plural.", "type": "verb-form"}]}),
    ("Yeah, the deploy failed, so I'm gonna, I'm gonna roll back and ping infra.", {
        "fixed": "Yeah, the deploy failed, so I'm gonna, I'm gonna roll back and ping infra.", "mistakes": []}),
    ("Last night I close also the ticket, and then I update the docs because nobody explained me the change.", {
        "fixed": "Last night I also closed the ticket, and then I updated the docs because nobody explained the change to me.", "mistakes": [
            {"wrote": "I close also", "correct": "I also closed", "why": "The night is over, so use the past, and 'also' goes before the verb.", "type": "verb-tense"},
            {"wrote": "I update", "correct": "I updated", "why": "This happened last night too, so use the past.", "type": "verb-tense"},
            {"wrote": "explained me the change", "correct": "explained the change to me", "why": "You explain something to a person.", "type": "word-order"}]}),
    ("I have 30 years and I made a question to my boss.", {
        "fixed": "I am 30 years old and I asked my boss a question.", "mistakes": [
            {"wrote": "I have 30 years", "correct": "I am 30 years old", "why": "Age uses the verb 'to be' in English.", "type": "wrong-word"},
            {"wrote": "made a question to my boss", "correct": "asked my boss a question", "why": "In English you 'ask' a question.", "type": "wrong-word"}]}),
]

LESSON = """Write a 5-minute English lesson for a Brazilian software engineer who wants to work in international teams.
American English. One idea only. If a rule is given, it is correct: explain exactly that rule.
- "title": a few words in English
- "idea": 1 to 3 sentences in English.
- "examples": 3 pairs, natural Portuguese and its natural English translation
- "fix": 3 pairs. "wrong" is an ENGLISH sentence with the mistake of this lesson, "right" is the same sentence, corrected
- "translate": 3 new pairs, short Portuguese sentence and its natural English translation
Never put Portuguese in "fix". Every sentence must be complete and natural. Do not repeat sentences.
Answer with JSON only."""

LESSON_EXAMPLE = [("Topic of the lesson: age", {
    "title": "Saying your age",
    "idea": "In Portuguese you 'have' years: 'tenho 30 anos'. In English you 'are' an age, so use the verb 'to be'.",
    "examples": [{"pt": "Tenho 30 anos.", "en": "I am 30 years old."}, {"pt": "Ela tem 25 anos.", "en": "She is 25."},
                 {"pt": "Quantos anos você tem?", "en": "How old are you?"}],
    "fix": [{"wrong": "My manager has 40 years.", "right": "My manager is 40 years old."},
            {"wrong": "How many years do you have?", "right": "How old are you?"},
            {"wrong": "The company has ten years.", "right": "The company is ten years old."}],
    "translate": [{"pt": "Meu filho tem dois anos.", "en": "My son is two years old."},
                  {"pt": "Este servidor tem cinco anos.", "en": "This server is five years old."},
                  {"pt": "Eles têm a mesma idade.", "en": "They are the same age."}]})]

RULES = {
    "missing-subject": "Portuguese can start with the verb ('é necessário'), but an English sentence needs a subject. When there is no person or thing, use 'it': 'It is necessary'. Only orders have no subject.",
    "missing-word": "English often needs a small word that Portuguese does not use, such as 'it', 'do' in questions, 'to' before a verb, or 'for'.",
    "wrong-word": "Some English words look like Portuguese words or have a common translation that does not fit: 'pretend' means 'fingir', not 'pretender'; 'actually' means 'na verdade'; you 'ask' a question; after 'want' use me, him, her, us, them.",
    "portuguese-word": "When a word does not come, do not use the Portuguese one: describe it in simple English, for example 'the thing you use to...' or 'the opposite of...'.",
    "verb-tense": "For something that started in the past and still continues, use 'have' + past participle, not the present: 'I have worked here since 2020'. For a finished time (yesterday, last week), use the simple past.",
    "verb-form": "With he, she and it, the present verb takes 's': 'she works'. After do, does, did, can, will and should, use the base verb: 'she doesn't work', 'he didn't go'.",
    "article": "Use 'an' before a vowel sound and 'a' before other sounds: 'an icon', 'a user'. Jobs need an article: 'I am a developer'. General things have no 'the': 'I like music'.",
    "preposition": "Many verbs have a fixed preposition, or none: 'depend on', 'listen to', 'explain it to me', but 'discuss the plan' and 'handle the problem' with no preposition.",
    "word-order": "In questions, the helper verb comes before the subject: 'How can I run this?'. Adjectives come before the noun: 'a slow query'.",
    "plural": "Some words have no plural in English: information, feedback, software, advice, equipment. Adjectives never take 's': 'different servers'. 'People' is already plural.",
    "spelling": "A final consonant doubles after one short stressed vowel: 'stop, stopped', 'plan, planning'. It does not double in 'open, opened'.",
}


SITUATIONS = [
    "a one-on-one meeting with your manager about your career goals", "onboarding a new teammate to your codebase",
    "a client asks for a feature that is not in the contract", "small talk with a colleague before a meeting starts",
    "asking another team for help with an urgent bug", "presenting a demo when something breaks",
    "saying no to extra work because you are at full capacity", "planning a migration with the infrastructure team",
    "your performance review with an international manager", "explaining technical debt to a product manager",
    "a networking conversation at a tech conference", "asking for a deadline extension from a client",
]

DIALOGUE = """Write a realistic work dialogue to teach spoken American English to a Brazilian software engineer.
"you" is the student (natural, correct, professional English). "other" is the colleague, manager or client.
Match the level: A2 very short sentences, B1 everyday work language, B2 fluent with some idioms, C1 nuanced.
- "title": up to 6 words, sentence case. "situation": one sentence that starts the scene
- "dialogue": 8 lines, alternating, "other" first. Specific technical details, not generic politeness
- "questions": 3 comprehension questions, 3 short options each, "answer" is the index (0, 1 or 2) of the only right one
- "phrases": 5 useful expressions copied from the dialogue, with natural Brazilian Portuguese
- "role": instructions for an actor who plays "other" in a new improvised conversation, starting with "You are"
Answer with JSON only."""

DIALOGUE_EXAMPLE = [("Topic: asking for access to a system\nLevel: B1", {
    "title": "Ask for access to a system", "situation": "You need access to the production logs, and the security team is careful.",
    "dialogue": [{"who": "other", "text": "Hi, I saw your request. Why do you need the production logs?"},
                 {"who": "you", "text": "We have a bug that only happens in production, so I can't reproduce it on my machine."},
                 {"who": "other", "text": "I see. How long would you need the access for?"},
                 {"who": "you", "text": "Two days should be enough. I only need to read them."},
                 {"who": "other", "text": "Those logs have customer emails, you know."},
                 {"who": "you", "text": "Right, and I don't need that part. Could you hide the emails?"},
                 {"who": "other", "text": "Yes, we can do that. I'll set it up this afternoon."},
                 {"who": "you", "text": "Thanks, I appreciate it. I'll let you know when I'm done."}],
    "questions": [{"question": "Why does the engineer need the logs?", "options": ["To fix a bug", "To write a report", "To delete emails"], "answer": 0},
                  {"question": "How long is the access for?", "options": ["Two hours", "One week", "Two days"], "answer": 2},
                  {"question": "What will be hidden?", "options": ["The errors", "The emails", "The dates"], "answer": 1}],
    "phrases": [{"en": "I can't reproduce it on my machine.", "pt": "Não consigo reproduzir na minha máquina."},
                {"en": "Two days should be enough.", "pt": "Dois dias devem ser suficientes."},
                {"en": "I'll set it up this afternoon.", "pt": "Vou configurar isso hoje à tarde."},
                {"en": "I appreciate it.", "pt": "Eu agradeço."},
                {"en": "I'll let you know when I'm done.", "pt": "Te aviso quando terminar."}],
    "role": "You are a careful security engineer. The student asks for access to a sensitive system. Ask why, for how long, and how the data will be protected."})]

ANSWER = """Read the dialogue and answer the question. Answer with JSON only: {"answer": <index of the right option: 0, 1 or 2>}"""

ASSESS = """You are a CEFR examiner. These are sentences that a Brazilian student said in English. Give the level of the English, not of the ideas.
A1: isolated words. A2: short simple sentences, frequent basic mistakes. B1: connected sentences about familiar topics, clear meaning, some mistakes with tenses and prepositions.
B2: fluent and detailed, complex sentences, few mistakes. C1: flexible and precise, wide vocabulary, idiomatic, rare mistakes.
"why": one short sentence in simple English that names the evidence, without private details.
Answer with JSON only."""

ASSESS_EXAMPLES = [
    ("Yesterday I work in the bug. Is very difficult. I not understand the code. My boss is angry and want finish today.",
     {"level": "A2", "why": "Short sentences with frequent mistakes in basic verbs."}),
    ("I've been working on this project for two years, and I think we need to change some things. For example, the deploy takes too long, so people avoid to do it. I would like to automate it.",
     {"level": "B1", "why": "Connected ideas and clear reasons, with some verb pattern mistakes."}),
    ("What worries me most is that we'd be trading a problem we understand for one we don't. If we'd had better monitoring in place, we could have caught this weeks ago, but as it stands, I'd hold off on the rewrite.",
     {"level": "C1", "why": "Flexible, precise and idiomatic, with complex conditionals."}),
    ("The main reason we chose this approach was performance. Although it made the code a bit harder to read, it reduced the response time by half, which the client had been asking for since last year.",
     {"level": "B2", "why": "Detailed sentences with varied tenses and almost no mistakes."}),
]

CHECK = """Decide if a student's answer to an English exercise is right. The model answer is one correct answer; another natural wording with the same meaning is also right, and so are small extra words that fit the situation.
It is wrong if the meaning changes, words are missing, or the mistake of the exercise is still there.
"note": when wrong, one short sentence in simple English that says what to change; when right, an empty string.
Answer with JSON only."""

CHECK_EXAMPLES = [
    (json.dumps({"exercise": "Translate: Preciso de ajuda com o deploy.", "model": "I need help with the deploy.", "student": "I need some help with the deployment."}, ensure_ascii=False), {"right": True, "note": ""}),
    (json.dumps({"exercise": "Translate: Terminei ontem.", "model": "I finished yesterday.", "student": "I will finish tomorrow."}), {"right": False, "note": "'Ontem' is yesterday, so use the past: 'I finished'."}),
    (json.dumps({"exercise": "Translate: Eles já responderam?", "model": "Did they answer?", "student": "Have they answered yet?"}, ensure_ascii=False), {"right": True, "note": ""}),
    (json.dumps({"exercise": "Translate: Vou mandar o arquivo hoje.", "model": "I'll send the file today.", "student": "I'll send you the file today."}), {"right": True, "note": ""}),
    (json.dumps({"exercise": "Translate: Prefiro esperar.", "model": "I'd rather wait.", "student": "I prefer to wait."}), {"right": True, "note": ""}),
    (json.dumps({"exercise": "Fix: She have a question.", "model": "She has a question.", "student": "She had a question."}), {"right": False, "note": "Keep the present: 'she has'."}),
]


def load():
    global _loaded
    if _loaded is None:
        import mlx.core as mx
        from mlx_lm import load as mlx_load

        mx.set_cache_limit(256 * 1024 ** 2)  # give memory back between answers

        _loaded = mlx_load(MODEL)
    return _loaded


def unload():
    global _loaded
    _loaded = None


def _generate(messages, max_tokens, temperature):
    from mlx_lm import stream_generate
    from mlx_lm.sample_utils import make_sampler

    model, tokenizer = load()
    prompt = tokenizer.apply_chat_template(messages, add_generation_prompt=True, enable_thinking=False)
    sampler = make_sampler(temp=temperature, top_p=0.9 if temperature else 0.0)
    text = "".join(r.text for r in stream_generate(model, tokenizer, prompt, max_tokens=max_tokens, sampler=sampler))
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def _json(system, user, max_tokens, temperature=0.0, examples=()):
    messages = [{"role": "system", "content": system}]
    for question, answer in examples:
        messages += [{"role": "user", "content": question},
                     {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)}]
    text = _generate([*messages, {"role": "user", "content": user}], max_tokens, temperature)
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


def _facts(text):
    # A small model that sees old mistakes starts to correct them aloud: that is the job of the screen.
    found = [f for f in memory.recall(text) if not f.startswith("Mistake:")]
    if not found:
        return ""
    return "What you remember (use it only if it fits, never recite it):\n" + "\n".join(f"- {f}" for f in found)


def remember(messages, topic=""):
    """Turn messages that are leaving the context into short notes for the graph."""
    try:
        items = _json(NOTES, "\n".join(f"- {m}" for m in messages)[:4000], 200)["notes"]
    except (ValueError, KeyError, TypeError):
        return []
    good = [i.strip() for i in items if isinstance(i, str) and 8 < len(i) < 160] if isinstance(items, list) else []
    store.add_notes(topic, good[:3])
    return good[:3]


def _partner(topic):
    """``(who the teacher plays, first line)``. Free topics have no first line."""
    plain = lambda t: " ".join(re.findall(r"\w+", t.lower()))
    who, line = next((p for name, p in PARTNERS.items() if plain(name) == plain(topic)), ANY_PARTNER)
    return who.replace("{topic}", topic), line


def talk(history, text, level, goal, topic="", role="", phrases=()):
    said = [m["content"] for m in history if m["role"] == "assistant"]
    if needs_portuguese(text, said[-1] if said else ""):
        return _help(said[-1] if said else "", text, level)
    if _ASKS_FLOOR.fullmatch(text.strip()):
        return random.choice(WAIT if re.search(r"second|minute|moment|wait|hold on", text, re.I) and not re.search(r"question|before|ask|say", text, re.I) else FLOOR)
    role, line = (role, "") if role else _partner(topic) if topic else ("", "")
    if line and not history and _START.match(text):
        return line
    who = SCENE.format(role=role) if role else TEACHER
    facts = _facts(f"{text} {topic}")
    system = TALK.format(level=level, goal=goal, who=who, facts=facts)
    if phrases:
        system += "\nGive the student natural chances to say: " + "; ".join(phrases) + ". Do not say these phrases yourself."
    recent = [{**m, "content": START} if _START.match(m["content"]) else m for m in [*history[-memory.RECENT:], {"role": "user", "content": text}]]
    known = " ".join([who, facts, *(m["content"] for m in history), text])
    reply = _best([{"role": "system", "content": system}, *recent], 120, 0.7,
                  lambda t: _english_problem(t) or _invented(t, known) or _wrong_name(t, role) or _opening(t) in map(_opening, said[-5:]))
    if _wrong_name(reply, role):
        reply = re.sub(rf", {role.split()[2].strip(',.')}(?=[.,!?;])", "", reply)
    reply = _one_question(_fresh(reply, said[-5:]))
    # One better phrase in about every fourth answer. In a lesson, the phrases of the lesson have priority.
    if not phrases and level[:1] in "BC" and said and len(text.split()) > 5 and "?" not in text and not any('"' in s for s in [*said[-3:], reply]):
        return _offer(reply, text)
    return reply


def _offer(reply, text):
    """Put a better way to say the student's idea before the question of the reply."""
    messages = [{"role": "system", "content": BETTER}]
    for plain, better in BETTER_EXAMPLES:
        messages += [{"role": "user", "content": plain}, {"role": "assistant", "content": better}]
    for temperature in (0.0, 0.6):
        better = _spoken(_generate([*messages, {"role": "user", "content": text}], 40, temperature)).strip('"“”')
        if (better.endswith(".") and len(_sentences(better)) == 1 and 3 < len(better.split()) < 20 and not better.lower().startswith("got it")
                and not _invented(better, text) and not _close(better, text)):
            break
    else:
        return reply
    *before, last = _sentences(reply)
    if not last.endswith("?"):
        before, last = [reply], ""
    whole = " ".join([*before, f'You could also say, "{better}"', last]).strip()
    return whole if len(whole.split()) <= 45 else reply


def _opening(text):
    first = re.findall(r"[\w']+", text.lower())[:2]
    return first[0] if first[:1] == ["that's"] else " ".join(first)


def _fresh(text, said):
    """Drop a filler that already opened one of the last answers."""
    filler = re.match(r"(?:got it|okay|i hear you|i see)[,.;]\s+(?=\w)", text, re.I)
    if filler and _opening(text) in map(_opening, said):
        text = text[filler.end():]
        text = text[0].upper() + text[1:]
    return text


def _close(a, b):
    a, b = set(_same(a)), set(_same(b))
    return len(a & b) > 0.7 * len(a)


def _invented(text, known):
    """A day, a month, a number or a name that nobody mentioned."""
    exact = re.findall(r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|\b(?:january|february|april|june|july|august|september|october|november|december)\b|\d+", text.lower())
    names = [n for n in re.findall(r"(?<=[a-z,;] )[A-Z][a-z]+\b", text)]
    return any(e.lower() not in known.lower() for e in [*exact, *names])


def _wrong_name(text, role):
    """The teacher calls the student by the name of its own character."""
    name = re.match(r"You are ([A-Z][a-z]+)\b", role)
    return bool(name and re.search(rf"(?<!I'm )(?<!it's )(?<!It's )(?<!is ){name[1]}\b(?! here)", text))


def _help(asked, text, level):
    """The student is lost or speaks Portuguese: explain in Portuguese, then one easy question in English."""
    turn = lambda asked, text: (f"Você disse: {asked}\n" if asked else "") + f"O aluno disse: {text}\n(Explique em português. The last question is in English.)"
    messages = [{"role": "system", "content": HELP.format(level=level)}]
    for before, question, answer in HELP_EXAMPLES:
        messages += [{"role": "user", "content": turn(before, question)}, {"role": "assistant", "content": answer}]
    messages.append({"role": "user", "content": turn(asked, text)})
    parts = _sentences(_best(messages, 160, 0.2, lambda t: _help_problem(t) or (not asked and _QUOTES_ITSELF.search(t))))
    is_question = lambda s: s.endswith("?") and language(s) != "pt"
    question = parts.pop() if is_question(parts[-1]) else ""
    answer = " ".join(p for p in parts if not p.endswith("?"))
    if not question:
        # Most often it asks in Portuguese: keep the explanation and ask only for the question.
        again = _spoken(_generate([*messages, {"role": "assistant", "content": answer},
                                   {"role": "user", "content": "Now ask me one short, easy question about my work in English, using that expression."}], 40, 0.4))
        question = again if is_question(again) and again.count("?") == 1 and len(again.split()) < 25 else HELP_QUESTION
    return f"{answer} {question}".strip()


def _best(messages, max_tokens, temperature, problem):
    """A small model sometimes breaks a rule. An answer takes half a second, so ask again, at most twice."""
    for again in range(3):
        text = _spoken(_generate(messages, max_tokens, temperature + again * 0.2))
        if text and not problem(text):
            break
    return text


def _spoken(text):
    """What a voice can say: one line, no markdown."""
    return " ".join(re.sub(r"[*#`]+|^\s*(?:[-•]|\d+[.)])\s+|^\s*(?:Teacher|Professor):\s*", "", text, flags=re.M).split())


def _sentences(text):
    return re.split(r"(?<=[.!?])\s+", text)


_AWKWARD = re.compile(r"""\byou (?:said|used|wrote)\b|\bshould be ["“]|\bnot ["“]|\btry (?:that|it) again|\b(?:isn't|not) (?:quite )?(?:right|correct)\b
|\bin character\b|\bmy (?:role|instructions)\b|\b(?:great|good|nice|excellent|amazing) (?:job|work|start|question|progress|point)\b|\b(?:awesome|excellent)\b|\bthat(?:'s| is) great\b|\bgreat (?:news|choice)\b""".replace("\n", ""), re.I)


# "Small tables usually don't need an index": a small model is often wrong about such rules, so it may only ask.
_RULE = re.compile(r"\b(?:usually|always|never|typically|generally)\b", re.I)


def _one_question(text):
    """If it still asks two things after every try, keep the first one."""
    parts = _sentences(text)
    first = next((i for i, p in enumerate(parts) if p.endswith("?") and len(p.split()) > 3), len(parts))
    return " ".join(parts[:first + 1])


def _english_problem(text):
    copied = any(len(s) > 25 and s in TALK for s in _sentences(text))
    return copied or re.sub(r'"[^"]*"', "", text).count("?") > 1 or len(text.split()) > 45 or _AWKWARD.search(text) or any(_RULE.search(s) for s in _sentences(text) if not s.endswith("?")) or any(language(s) == "pt" for s in _sentences(text))


# A Portuguese sentence that stops at a preposition: "difícil lidar com."
_CUT = re.compile(r"\b(?:com|de|do|da|em|para|por|sem|que|o|um|uma)[\"”]?[.!?](?:\s|$)", re.I)


# With no earlier sentence, there is nothing the teacher "meant".
_QUOTES_ITSELF = re.compile(r"\beu (?:quis|quero|perguntei|disse|sugeri|falei)\b", re.I)


def _help_problem(text):
    told = [s for s in _sentences(text) if not s.endswith("?")]
    return ('"' not in text or len(text.split()) > 55 or any(_CUT.search(s) for s in told) or re.search(r"\bele (?:está|quer|pergunt|precisa)", text, re.I)
            or not any(language(s) == "pt" for s in told) or any(language(s) == "en" for s in told))


_LOST = re.compile("|".join((
    r"\bwhat(?:'s)? (?:does|do|did|is) .{1,60}\bmeans?\b(?! for| that)", r"\bwhat (?:.{1,40} )?means\b", r"^what mean\b", r"\bi'm not following\b", r"\bmeaning of\b", r"\bwhat (?:do |did )?you mean\b",
    r"(?<!he )(?<!she )(?<!they )(?<!we )\b(?:don't|do not|didn't|did not|not|can't|cannot|couldn't) (?:\w+ )?(?:understand|understood|get|got|follow|catch)"
    r"(?: (?:it|you|that|this|anything|what you \w+|(?:the|this|that|your) (?:\w+ )?(?:word|question|expression|phrase|sentence|part)))?"
    r"\s*(?:[.,!?;]|$|(?:sorry|please|teacher|can|could)\b)",
    r"\b(?:don't|do not|didn't|never) (?:know|heard|hear)(?: of)? (?:this|that|the|what) (?:\w+ )?(?:word|expression|phrase|means?)\b",
    r"\bin portuguese\b")), re.I)


_ASKS_FLOOR = re.compile(r"(?=.*(?:wait|hold on|second|minute|moment|question|say something|before|ask))(?:(?:sorry|wait|hold on|excuse me|please|teacher|stop|but|just|a|one|second|minute|moment|sec|okay|ok|can you|could you|give me|i need|i have|quick|question"
                         r"|(?:can|could|may) i (?:say something|ask (?:you )?(?:something|a question|one question))|before (?:you|we) (?:continue|go on|move on|start))[\s,.!?]*)+", re.I)


def needs_portuguese(text, asked=""):
    """The student speaks Portuguese, asks what something means, or says they did not understand.
    ``asked`` is the last thing the teacher said: "What is a rollback?" is about a word only if the teacher just used it."""
    text = text.replace("’", "'")
    if is_portuguese(text) or _LOST.search(text):
        return True
    what = re.search(r"\bwhat(?:'s| is| are) (?!the |your |my |our |his |her |their |this |that |it )(?:an? )?[\"“']?([\w -]{3,30}?)[\"”']?\s*(?:[?.!]|$)", text, re.I)
    return bool(what and re.search(rf"\b{re.escape(what[1])}\b", asked, re.I))


_PT = set("não nao você voce que uma um para pra com eu isso como quando por está esta mais mas porque também tambem são sou tem ele ela meu minha "
          "dizer significa qual onde fazer posso quero preciso entendi ser foi muito já ao da das dos na nos em é os se quer palavra expressão usamos use boa bom ótimo ótima vamos pergunta certo claro agora aqui assim então pode repetir explicar".split())
_EN = set("the an i you he she it we they is are was were be to of and in on for with that this does did have has not my your what how can "
          "will would so but at from if about just there don't isn't it's i'm great good okay right nice well now yes no".split())


def language(text):
    """"pt", "en", or None when no word decides. Quoted words do not count: they are the examples inside an explanation."""
    words = re.findall(r"[a-zà-ÿ']+", re.sub(r'["“][^"”]*["”]', " ", text.lower()))
    pt = sum(w in _PT or bool(re.search(r"[ãõçáéíóúâêô]", w)) for w in words)
    en = sum(w in _EN for w in words)
    return "pt" if pt > en else "en" if en else None


def is_portuguese(text):
    return language(text) == "pt"


def explain(text):
    """What an English message means, told in Portuguese."""
    messages = [{"role": "system", "content": EXPLAIN}]
    for message, meaning in EXPLAIN_EXAMPLES:
        messages += [{"role": "user", "content": message}, {"role": "assistant", "content": meaning}]
    return _best([*messages, {"role": "user", "content": text}], 220, 0.2, _CUT.search)


STOP_REPEAT = [
    'Sorry, let me stop you for a second. You said "{wrote}". We say "{correct}". Say that part again for me, please.',
    'Hold on, this one is important, because it came back. It\'s "{correct}", not "{wrote}". Can you try that sentence again?',
    'One moment, please. Listen first: "{correct}". Now you say it, in your sentence.',
]
STOP_LONG = [
    "Let me jump in here, because that was a lot of detail. Can you give me the short version, in one or two sentences?",
    "Sorry to interrupt. In a real meeting you'd lose people here. What's the one thing I should remember?",
]
LONG_TURN = 60


TRUSTED = ("verb-form", "verb-tense", "missing-subject")  # the corrector is almost never wrong about these


def interruption(mistakes, seen, seconds):
    """What the teacher says to stop the student, or an empty string. Only for a trusted type of mistake that came back in
    this conversation, or for a very long turn: a teacher who stops you for everything kills the conversation."""
    again = next((m for m in mistakes if m["type"] in TRUSTED and m["type"] in seen
                  and min(len(m["wrote"].split()), len(m["correct"].split())) > 1), None)
    if again:
        return random.choice(STOP_REPEAT).format(**again)
    return random.choice(STOP_LONG) if seconds > LONG_TURN else ""


def correct(text):
    if is_portuguese(text):
        return []
    return _correct(text)


# Normal words at work, also when a dictionary prefers a longer one.
JARGON = set("""deploy standup repo merge pr prs backend frontend prod infra spec ticket refactor rollback staging sprint commit push pull
ship ping config env auth api db qa ci build pipeline bug log mock cache lint debug hotfix backlog sync async dev ops app admin""".split())
INFORMAL = set("yeah yep nope nah gonna wanna gotta kinda cause cuz ok okay hey guys stuff um uh like just so well really".split())


def _transcript(text):
    """The period that the transcriber puts in a pause: "because. The deploy" is one sentence."""
    return re.sub(r"\b(because|and|but|or|so|that|if|when|the|an?|to|of|for|with)\s*[.…]+\s+(\w+)",
                  lambda m: f"{m[1]} {m[2] if m[2] in ('I',) or m[2].isupper() else m[2].lower()}", text, flags=re.I)


def _inflected(word, other):
    """deploy, deployed, deploying, deploys: but not deployment."""
    return other.startswith(word[:-1]) and other.endswith(("s", "ed", "ing")) and len(other) < len(word) + 5


def _once(text):
    """False starts said once: "I was I was looking" is "I was looking"."""
    return re.sub(r"\b(.+?)(?: \1\b)+", r"\1", text)


def _false_correction(wrote, right, text):
    """Changes that are not corrections, whatever the model says. All three texts come without punctuation."""
    if _same(_once(wrote)) == _same(_once(right)) or (f" {wrote} " in f" {right} " and f" {right} " in f" {text} "):
        return True  # only a contraction changed, or it quotes half of what the student said
    old, new = wrote.split(), right.split()
    gone, added = [w for w in old if w not in new], [w for w in new if w not in old]
    if any(w.isdigit() for w in added) and not any(w.isdigit() for w in gone):
        return True  # "five hundred" is how people say 500
    return any(w in INFORMAL or (w in JARGON and not any(_inflected(w, a) for a in added)) for w in gone)


ACCEPTABLE = """An American software engineer said a sentence in a call. Is the quoted phrase grammatical and acceptable in informal spoken American English at work? Answer only yes or no."""
ACCEPTABLE_EXAMPLES = [("We made a question to the team.", "made a question", "no"), ("Maybe we should fix it first.", "Maybe we should", "yes"),
                       ("My sister has twenty years.", "has twenty years", "no"), ("I need that he sends the file.", "I need that he sends", "no"),
                       ("You can help me?", "You can help me", "no"), ("The deploy took ages, so I just left.", "The deploy", "yes")]


def _acceptable(text, phrase):
    """A second look, about 0.2 seconds: the corrector likes to swap good words for its favorite ones."""
    ask = lambda sentence, phrase: {"role": "user", "content": f"Sentence: {sentence}\nPhrase: {phrase}"}
    messages = [{"role": "system", "content": ACCEPTABLE}]
    for sentence, quoted, answer in ACCEPTABLE_EXAMPLES:
        messages += [ask(sentence, quoted), {"role": "assistant", "content": answer}]
    return _generate([*messages, ask(text, phrase)], 3, 0.0).lower().startswith("yes")


_WORD = re.compile(r"\w+(?:'\w+)*")


def _changed(old, new, start, end):
    """The change from the words ``old`` to ``new`` that touches old[start:end], as two phrases, or None.
    The model writes the corrected sentence well, but it often quotes only a part of the change."""
    low = lambda words: [w.lower() for w in words]
    hunks = []
    for tag, a, b, c, d in difflib.SequenceMatcher(None, low(old), low(new), False).get_opcodes():
        if tag == "equal":
            continue
        if hunks and a - hunks[-1][1] <= 3 and (hunks[-1][0] == hunks[-1][1] or hunks[-1][2] == hunks[-1][3] or a == b or c == d):
            hunks[-1][1], hunks[-1][3] = b, d  # a word that moved: one part leaves, the other arrives
        else:
            hunks.append([a, b, c, d])
    for a, b, c, d in hunks:
        if a <= end and b >= start and b - a < 8:
            back = 1 if a and c else 0  # one word of context, so it makes sense alone
            return " ".join(old[a - back:b]), " ".join(new[c - back:d])
    return None


def _correct(text):
    """Mistakes in ``text``. Anything that does not quote the student, does not change something, or is known to be
    acceptable is dropped: a teacher who corrects good English loses the student's trust."""
    text = text.replace("’", "'")
    try:
        data = _json(CORRECT.format(types=", ".join(store.MISTAKE_TYPES)), _transcript(text), 700, examples=CORRECT_EXAMPLES)
        items, fixed = data["mistakes"], _WORD.findall(str(data.get("fixed") or "").replace("’", "'"))
    except (ValueError, KeyError, TypeError, AttributeError):
        return []
    plain = lambda s: " ".join(_WORD.findall(str(s).replace("’", "'"))).lower()
    words = _WORD.findall(text)
    said, whole = plain(text), plain(" ".join(fixed))
    good = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict) or not all(item.get(k) for k in ("wrote", "correct", "why")):
            continue
        wrote, right = plain(item["wrote"]), plain(item["correct"])
        if not wrote or f" {wrote} " not in f" {said} ":
            continue
        start = f" {said} "[:f" {said} ".index(f" {wrote} ")].count(" ")
        end = start + len(wrote.split())
        after = " ".join([right, *words[end:end + 1]]).lower()
        if fixed and f" {after} " not in f" {whole} ":
            change = _changed(words, fixed, start, end)
            if not change:
                continue
            item = {**item, "wrote": change[0], "correct": change[1]}
            wrote, right = plain(change[0]), plain(change[1])
        if not wrote or not right or _false_correction(wrote, right, said) or any(f" {wrote} " in f" {plain(g['wrote'])} " for g in good):
            continue
        if item.get("type") not in store.MISTAKE_TYPES:
            item["type"] = "wrong-word"
        if item["type"] in ("wrong-word", "word-order", "missing-word", "spelling") and _acceptable(_transcript(text), item["wrote"]):
            continue
        good.append({k: str(item[k]) for k in ("wrote", "correct", "why", "type")})
    return good[:3]


def _pairs(data, key, first, second):
    pairs = [(str(p[first]).strip(), str(p[second]).strip()) for p in data[key]]
    return [p for p in dict.fromkeys(pairs) if all(p) and p[0].lower() != p[1].lower()]


def write_grammar(kind):
    """Rule, examples and checked exercises for one mistake type."""
    own = [f'- "{m["wrote"]}" -> "{m["correct"]}"' for m in store.mistakes() if m["type"] == kind][-4:]
    request = f"Topic of the lesson: {kind}\nRule: {RULES[kind]}"
    if own:
        request += "\nMistakes this student made. Build the \"fix\" sentences around them:\n" + "\n".join(own)
    for temperature in (0.2, 0.5, 0.7):
        try:
            data = _json(LESSON, request, 1400, temperature, LESSON_EXAMPLE)
            examples = _pairs(data, "examples", "pt", "en")
            # The corrector is the more reliable half of the teacher: it checks the exercises.
            fix = [(a, b) for a, b in _pairs(data, "fix", "wrong", "right")
                   if correct(a) and not correct(b) and not is_portuguese(a)]
            translate = [(a, b) for a, b in _pairs(data, "translate", "pt", "en") if not correct(b)]
            if data["title"] and len(examples) > 1 and fix and translate and len(fix + translate) > 3:
                return {"title": str(data["title"]), "idea": RULES[kind],
                        "examples": [{"pt": pt, "en": en} for pt, en in examples],
                        "exercises": [{"question": f"Fix: {a}", "answer": b} for a, b in fix]
                        + [{"question": f"Translate: {a}", "answer": b} for a, b in translate]}
        except (ValueError, KeyError, TypeError):
            continue
    raise RuntimeError("The teacher could not write this lesson. Try again.")


def _dialogue(topic, level):
    for temperature in (0.5, 0.7, 0.9):
        try:
            data = _json(DIALOGUE, f"Topic: {topic}\nLevel: {level}", 1100, temperature, DIALOGUE_EXAMPLE)
            lines = [{"who": "you" if d["who"] == "you" else "other", "text": str(d["text"]).strip()} for d in data["dialogue"]]
            lines = [d for d in lines if d["text"]][:8]
            mine = [d for d in lines if d["who"] == "you"]
            if len(lines) < 6 or len(mine) < 3 or any(correct(d["text"]) for d in mine):
                continue
            script = "\n".join(d["text"] for d in lines)
            questions = []
            for q in data["questions"][:3]:
                options = [str(o).strip() for o in q["options"]]
                if len(set(options)) != 3 or not isinstance(q["answer"], int) or not 0 <= q["answer"] < 3:
                    continue
                # Ask again without showing the answer: keep the question only when both agree.
                again = _json(ANSWER, json.dumps({"dialogue": script, "question": q["question"], "options": options}), 20)
                if again.get("answer") == q["answer"]:
                    questions.append({"question": str(q["question"]), "options": options, "answer": q["answer"]})
            phrases = [{"en": en, "pt": pt} for en, pt in _pairs(data, "phrases", "en", "pt")][:5]
            if questions and len(phrases) >= 3 and data["title"] and data["situation"] and data["role"]:
                return {"title": str(data["title"])[:60], "situation": str(data["situation"]), "role": str(data["role"]),
                        "dialogue": lines, "questions": questions, "phrases": phrases}
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    raise RuntimeError("The teacher could not write this lesson. Try again.")


def write_course_lesson(level, topic="", after=""):
    """A complete personal lesson: new situation, and grammar from the student's own mistakes."""
    kind = store.frequent_mistake() or "preposition"
    used = {lesson["topic"] for lesson in store.personal_lessons()}
    topic = topic or next((t for t in SITUATIONS if t not in used), SITUATIONS[len(used) % len(SITUATIONS)])
    lesson = {**_dialogue(topic, level), "grammar": write_grammar(kind)}
    return store.save_personal({**lesson, "level": level, "minutes": 15, "topic": topic, "kind": kind, "after": after})


def assess(messages):
    """CEFR estimate (0-5) of the student's own sentences, with a reason, or None when there is too little."""
    text = "\n".join(messages)
    if len(text.split()) < 25:
        return None
    try:
        data = _json(ASSESS, text[:3000], 120, examples=ASSESS_EXAMPLES)
        return {"A1": 0.5, "A2": 1.5, "B1": 2.5, "B2": 3.5, "C1": 4.5}[data["level"]], str(data["why"])[:160]
    except (ValueError, KeyError, TypeError):
        return None


_SHORT = [("won't", "will not"), ("can't", "can not"), ("cannot", "can not"), ("let's", "let us"), ("n't", " not"), ("'re", " are"),
          ("'ve", " have"), ("'ll", " will"), ("'m", " am"), ("'d", " would"), ("'s", " is")]


def _same(text):
    text = str(text).lower().replace("’", "'")
    for short, long in _SHORT:
        text = text.replace(short, long)
    return re.sub(r"[^a-z0-9 ]+", "", text).split()


def check(question, expected, answer):
    """Is this answer to an exercise right? Other correct wordings are accepted."""
    if _same(answer) == _same(expected):
        return {"right": True, "note": ""}
    mistakes = correct(answer)
    if mistakes:
        return {"right": False, "note": f'{mistakes[0]["correct"]}: {mistakes[0]["why"]}'}
    try:
        data = _json(CHECK, json.dumps({"exercise": question, "model": expected, "student": answer}, ensure_ascii=False), 100,
                     examples=CHECK_EXAMPLES)
        return {"right": data["right"] is True, "note": str(data.get("note", ""))[:200]}
    except (ValueError, KeyError, TypeError):
        return {"right": False, "note": ""}
