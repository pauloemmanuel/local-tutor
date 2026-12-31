"""The teacher: a local language model (MLX) that talks, corrects and writes lessons."""

import difflib
import json
import random
import re

import level as levels
import memory
import models
import store
import study

MODEL = models.TEACHERS[0].repo  # the server may choose a lighter one when it loads
_loaded = None

# The one description of the student and the goal, for every prompt that needs it.
STUDENT = "a Brazilian software engineer who wants to work in international teams"
GOAL = "Senior engineer"

TALK = """You are on a live voice call in American English with a student: {student}. Student's level: {level}. Focus: {goal}.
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
{facts}""".replace("{student}", STUDENT)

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

LESSON = f"""Write a 5-minute English lesson for {STUDENT}.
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
# Two pairs that show each rule, only for the prompt: the student never gets them.
SHOWN = {
    "missing-subject": [("Está chovendo.", "It is raining."), ("Tem um erro nesta página.", "There is an error on this page.")],
    "missing-word": [("Você trabalha aqui?", "Do you work here?"), ("Eu testei e funcionou.", "I tested it and it worked.")],
    "wrong-word": [("Pretendo terminar hoje.", "I intend to finish today."), ("Posso fazer uma pergunta?", "Can I ask a question?")],
    "portuguese-word": [("Preciso de um grampeador.", "I need the thing you use to join papers."), ("O corredor é estreito.", "The corridor is the opposite of wide.")],
    "verb-tense": [("Moro aqui há dois anos.", "I have lived here for two years."), ("Terminei o relatório ontem.", "I finished the report yesterday.")],
    "verb-form": [("Ela trabalha de casa.", "She works from home."), ("Ele não foi à reunião.", "He didn't go to the meeting.")],
    "article": [("Sou engenheiro.", "I am an engineer."), ("Gosto de café.", "I like coffee.")],
    "preposition": [("Depende do cliente.", "It depends on the client."), ("Precisamos discutir o plano.", "We need to discuss the plan.")],
    "word-order": [("Como eu posso ajudar?", "How can I help?"), ("É uma consulta lenta.", "It is a slow query.")],
    "plural": [("Preciso de mais informações.", "I need more information."), ("Temos dois servidores diferentes.", "We have two different servers.")],
    "spelling": [("O servidor parou.", "The server stopped."), ("Estamos planejando a reunião.", "We are planning the meeting.")],
}


PLAN = f"""You are an English teacher. Write the study plan of one student: {STUDENT}. The goal: fluent at work as a {GOAL.lower()}.
- "why": one or two short sentences to the student ("you") about why this plan is right now. Name the focus. Copy a score exactly as it is given, or write no number.
- "lessons": one lesson for each skill in the list of the request. "skill": copied from the list, in the same order. "title": up to 6 words, starts with a verb.
  "situation": one sentence of 8 to 25 words that starts with "You": who you talk to, what they want, and what makes it difficult.
Each lesson is a conversation between two people at work, about a different subject each time, and it needs its skill:
conversation: an opinion with reasons. listening: the other person explains details that you need. speaking: you explain or tell something step by step.
vocabulary: a subject with precise words. grammar: a real situation where the student cannot avoid the weak structures, such as telling what happened or agreeing on a date. Never name a tense or a rule.
Never repeat a lesson that is already done. No names. Correct, simple American English.
Answer with JSON only."""

# Another job, so its situations are not copied into the plan.
PLAN_EXAMPLE = [("""Level: A2
Scores, from 0 to 5: listening 0.9, vocabulary 1.8, grammar 1.5, speaking 1.7, conversation 1.6
Focus: listening. After it: grammar.
Why this focus: In the level test, listening was your weakest skill: 0.9 of 5 (A1).
Frequent mistakes: article
Already done: Greet a new patient""", {
    "why": "Listening is your weakest skill now, at 0.9 of 5, so we train it first. Then we work on grammar, because articles are your most frequent mistake.",
    "lessons": [
        {"skill": "listening", "title": "Take a message by phone", "situation": "You answer the phone, and a worried daughter gives you many details about her father's medicine."},
        {"skill": "listening", "title": "Follow the doctor's instructions", "situation": "You start your shift, and a doctor in a hurry explains what each patient needs."},
        {"skill": "listening", "title": "Learn the new machine", "situation": "You need to use a new machine, and a technician explains the steps only once."},
        {"skill": "grammar", "title": "Describe a patient's room", "situation": "You tell a colleague what is in the room, because something important is missing."},
        {"skill": "grammar", "title": "Order supplies for the week", "situation": "You ask the supplier for a list of things, and one of them is not available."},
        {"skill": "grammar", "title": "Report a small accident", "situation": "You explain to your manager how a glass broke, and she asks for every detail."}]})]

# What the focus of the study plan changes in a personal lesson: one more line for the writer, and the smallest number of
# lines, questions and phrases that a good answer has. Grammar and a balanced plan stay as they are.
MORE = {"speak": ("Write 10 lines in the dialogue, not 8. The lines of \"you\" have 10 to 16 words.", 10, 1, 3),
        "words": ("Write 8 phrases, not 5.", 6, 1, 6),
        "listen": ("Write 5 questions, not 3. Ask about details: a reason, a time, a number, a decision.", 6, 3, 3)}
# For the actor of a personal lesson. Built here and not by the teacher, which gave the actor the goal of the student.
ROLE = ('You are {other}. The student is {you}. The student read this about the scene: "{situation}" '
        "Stay in your own role, react to what the student says, and ask one question at a time about the situation.")
LONGER = " After each answer, ask a follow-up question about it. During the call, ask the student for a reason and for an example."

# What the teacher asks for in a free call, by the focus of the study plan.
FREE = {"talk": "Train longer answers: when the student gives an opinion or a fact, ask for the reason or for an example.",
        "speak": "Train speaking for longer: ask the student to explain something step by step or to tell what happened.",
        "words": 'Use one common work expression in each reply, like "wrapped up" here.\nStudent: I finished the report.\n'
                 "You: Nice, so you wrapped it up early. What did you have to leave out?",
        "listen": "Give your own opinion and its reason before the question, like this.\nStudent: My team wants to go back to the office.\n"
                  "You: I'd keep two days at home, because hard problems need quiet. Do you see it the same way?",
        "grammar": "Ask about the past, or about what the student would do, like this.\nStudent: I like to cook.\n"
                   "You: Me too, it clears my head. What did you cook last weekend, and how did it turn out?"}

DIALOGUE = """Write a realistic work dialogue to teach spoken American English to a Brazilian software engineer.
"you" is the student (natural, correct, professional English). The request says who "you" and "other" are. They never change places:
each one says only what this person would say. Who sells sends the invoice, and who buys pays. Who knows the project explains it to the new person.
Match the level: A2 very short sentences, B1 everyday work language, B2 fluent with some idioms, C1 nuanced.
- "title": up to 6 words, sentence case. "situation": one sentence that starts the scene, where "You" is the student
- "dialogue": 8 lines, alternating, "other" first. Specific technical details, not generic politeness
- "questions": 3 comprehension questions, 3 short options each, "answer" is the index (0, 1 or 2) of the only right one
- "phrases": 5 useful expressions copied word for word from one line of the dialogue, with the same meaning in natural Brazilian Portuguese
Answer with JSON only."""

DIALOGUE_EXAMPLE = [("""Topic: asking for access to a system
"you": an engineer who needs the production logs to fix a bug
"other": the security engineer who protects the logs and decides who gets access
Level: B1""", {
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
                {"en": "I'll let you know when I'm done.", "pt": "Te aviso quando terminar."}]})]

PEOPLE = """A Brazilian engineer practices a situation in English. Say who the two people are, in one short line each, without names.
"you" is the student, the person who does what the topic says. "other" is the person they talk to.
Say what each one has, needs or decides, so nobody can mix them up.
Answer with JSON only."""
PEOPLE_EXAMPLES = [("A call with a client who is angry", {"you": "the engineer responsible for the client's project", "other": "an angry client who pays for the project"}),
                   ("Rent an apartment", {"you": "a person who wants to rent an apartment", "other": "the owner, who shows the apartment and sets the price"})]

AGREE = """Check an English lesson. The first two lines say who "you" and "other" are. Did they change places in the situation, in a line or in the role?
Look at who is new and who explains, who sells and who pays, who asks and who decides. The role is for the actor who plays "other".
"wrong": the first sentence that only the other person could say, copied, or "" when there is none. "agree": true when "wrong" is empty.
A polite, short or strange line is not wrong. Answer with JSON only."""
AGREE_EXAMPLES = [("""you: an engineer who needs the production logs
other: the security engineer who decides who gets access
situation: You need the production logs, and the security team is careful.
other: Hi, why do you need the logs?
you: We have a bug that only happens in production.
other: Okay, I'll give you access for two days.
role: You are the security engineer who decides who gets access. You want to know how the data will be protected.""", {"wrong": "", "agree": True}),
                  ("""you: a customer whose order is late
other: a support agent of the store
situation: Your order did not arrive, and you call the store.
other: Hi, how can I help you?
you: Hello, my order is two weeks late.
other: I'm sorry. What would you like to do?
you: I will send you the refund today.
role: You are a support agent of the store. You want the number of the order.""", {"wrong": "I will send you the refund today.", "agree": False})]

SPEAKS = """You are a Brazilian translator. A student will learn this English sentence and its Portuguese translation by heart.
"same": true when the Portuguese means the same. Another day, time, person, number or action is not the same.
"natural": true when the Portuguese is correct and a Brazilian would really say it. A word by word translation is not natural.
"better": when one of them is false, the sentence that a Brazilian would say, with the same meaning. If not, "".
Answer with JSON only."""
SPEAKS_EXAMPLES = [("English: I'll get back to you tomorrow.\nPortuguese: Te respondo amanhã.", {"same": True, "natural": True, "better": ""}),
                   ("English: Can you send me the report?\nPortuguese: Posso te enviar o relatório?", {"same": False, "natural": True, "better": "Você pode me enviar o relatório?"}),
                   ("English: It works like a charm.\nPortuguese: Funciona como um charme.", {"same": True, "natural": False, "better": "Funciona perfeitamente."}),
                   ("English: Two days should be enough.\nPortuguese: Dois dias devem ser suficientes.", {"same": True, "natural": True, "better": ""}),
                   ("English: He made himself clear.\nPortuguese: Ele fez isso claro.", {"same": False, "natural": False, "better": "Ele foi bem claro."})]

SHOWS = """A grammar lesson for Brazilians teaches one rule. Is this sentence a good example of that rule? Yes only when the rule decides how the English sentence is written, so a student who does not know the rule would get it wrong. A correct sentence about something else is not a good example. Answer only yes or no."""
_IT = "An English sentence needs a subject. When there is no person or thing, use 'it'."
SHOWS_EXAMPLES = [(f"Rule: {_IT}\nPortuguese: Está chovendo.\nEnglish: It is raining.", "yes"), (f"Rule: {_IT}\nPortuguese: Correr faz bem.\nEnglish: Running is good for you.", "no"),
                  ("Rule: Jobs need an article.\nPortuguese: Sou médico.\nEnglish: I am a doctor.", "yes"), ("Rule: Jobs need an article.\nPortuguese: Eu moro aqui.\nEnglish: I live here.", "no"),
                  (f"Rule: {_IT}\nWith the mistake: Is late.\nCorrect: It is late.", "yes"), (f"Rule: {_IT}\nWith the mistake: She work here.\nCorrect: She works here.", "no")]

PHRASES = """Read the dialogue. Copy 6 useful expressions from it, word for word, each from one line, with the same meaning in natural Brazilian Portuguese.
Answer with JSON only: {"phrases": [{"en": "...", "pt": "..."}]}"""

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


def load(model=None, cache_mb=models.TEACHERS[0].cache_mb):
    global MODEL, _loaded
    if model and model != MODEL:
        MODEL, _loaded = model, None
    if _loaded is None:
        import mlx.core as mx
        from mlx_lm import load as mlx_load

        mx.set_cache_limit(cache_mb * 1024 ** 2)  # give memory back between answers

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
    text = "".join(r.text for r in stream_generate(model, tokenizer, prompt, max_tokens=max_tokens, sampler=sampler,
                                                 prefill_step_size=models.PREFILL_STEP))
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def _json(system, user, max_tokens, temperature=0.0, examples=(), rescue=None):
    """The answer as JSON. ``rescue`` reads what is good in the text of a broken answer."""
    messages = [{"role": "system", "content": system}]
    for question, answer in examples:
        messages += [{"role": "user", "content": question},
                     {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)}]
    text = _generate([*messages, {"role": "user", "content": user}], max_tokens, temperature)
    start, end = text.find("{"), text.rfind("}")
    try:
        return json.loads(text[start:end + 1])
    except ValueError:
        try:
            return json.loads(text[start:].rstrip("` \n") + "}")  # the 4B often forgets the last one
        except ValueError:
            if not rescue:
                raise
            return rescue(text)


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


def talk(history, text, level, goal, topic="", role="", phrases=(), focus=""):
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
    if focus in FREE and not role:
        system += "\n" + FREE[focus]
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


def correct(text, reasons=True):
    """The mistakes in ``text``. Without ``reasons`` the "why" is empty: see check."""
    found = [] if is_portuguese(text) else _correct(text)
    return found if reasons else [{**m, "why": ""} for m in found]


def _corrected(text, fits=lambda text: True):
    """``text`` with the corrections in it. The corrector also changes good English, so a correction never costs the whole
    text, and one that breaks a rule (``fits``) is not used."""
    for m in correct(text):
        found = re.search(r"\b" + r"\W+".join(map(re.escape, m["wrote"].split())) + r"(?!\w)", text, re.I)
        if not found:
            continue
        right = m["correct"][:1].upper() + m["correct"][1:] if found[0][0].isupper() else m["correct"]
        better = text[:found.start()] + right + text[found.end():]
        if fits(better):
            text = better
    return text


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
    """The complete pairs of a list. One without a part costs only itself."""
    items = data.get(key)
    pairs = [(str(p[first]).strip(), str(p[second]).strip()) for p in (items if isinstance(items, list) else []) if isinstance(p, dict) and p.get(first) and p.get(second)]
    return [p for p in dict.fromkeys(pairs) if all(p) and p[0].lower() != p[1].lower()]


def _translation(en, pt):
    """``(pt, problem)``: the Portuguese that the student may learn, better than the first one when that was wrong, or "" when
    there is none. ``problem`` says what was wrong with the first."""
    problem = ""
    for _ in range(2):  # the better one is checked once more
        if re.search(r"[()\[\]]", en + pt):
            return "", problem or "it has a note in brackets"
        try:
            data = _json(SPEAKS, f"English: {en}\nPortuguese: {pt}", 80, examples=SPEAKS_EXAMPLES)
            same, natural, better = data["same"] is True, data["natural"] is True, str(data.get("better") or "").strip()
        except (ValueError, KeyError, TypeError, AttributeError):
            return "", problem or "the check gave no answer"
        fact = _other_fact(en, pt)
        if same and natural and not fact:
            return pt, problem
        problem = problem or (f"not the same in Portuguese: {fact}" if fact else "a Brazilian would not say it" if same else "the Portuguese means something else")
        if not better or better == pt:
            break
        pt = better
    return "", problem


# Verbs that need "it" or "there" before them, and the questions where it comes after the helper verb.
_HELPERS = r"(?:is|are|was|were|has|had|will|would|can|could|may|might|must|should|does|do|did)(?:n't)?"
_NO_PERSON = re.compile(rf"\b(?:it|there)(?:'s|'ll|'d|'re| (?:\w+ly |also |always |never |often |still |just )?(?:{_HELPERS}|won't|can't|\w+s|\w+ed)\b)|\b(?!do )(?:{_HELPERS}|won't|can't) (?:it|there)\b", re.I)
_INFINITIVE = re.compile(r"\W*(?!(?:quer|qualquer|lugar|mulher)\b)(?:\w*[aei]r|pôr)\b", re.I)


def _shows(kind, first, second, fix=False):
    """Does this pair really teach the rule of the lesson? About 0.2 seconds."""
    if kind == "missing-subject":  # code knows this one: "Falar é bom" has a subject in both languages
        return bool(_NO_PERSON.search(second.replace("’", "'"))) and (fix or not _INFINITIVE.match(first))
    ask = f"Rule: {RULES[kind]}\n" + (f"With the mistake: {first}\nCorrect: {second}" if fix else f"Portuguese: {first}\nEnglish: {second}")
    messages = [{"role": "system", "content": SHOWS}]
    for question, answer in SHOWS_EXAMPLES:
        messages += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
    return _generate([*messages, {"role": "user", "content": ask}], 3, 0.0).lower().startswith("yes")


def _taught(kind, pt, en):
    """``(pt, problem)`` for an example or a translation exercise, as in _translation, but it must also show the rule."""
    good, problem = _translation(en, pt)
    if good and not _shows(kind, good, en):
        return "", "it does not show the rule"
    return good, problem


def write_grammar(kind, note=lambda text: None):
    """Rule, examples and checked exercises for one mistake type. What is good stays from one attempt to the next, and only the
    rest is asked again. There is always a lesson: with too little, it has the rule and what was good."""
    own = [f'- "{m["wrote"]}" -> "{m["correct"]}"' for m in store.mistakes() if m["type"] == kind][-4:]
    first = f"Topic of the lesson: {kind}\nRule: {RULES[kind]}\nThese sentences show the rule. Write others:\n" + "\n".join(f"- {pt} = {en}" for pt, en in SHOWN[kind])
    if own:
        first += "\nMistakes this student made. Build the \"fix\" sentences around them:\n" + "\n".join(own)
    title, examples, translate, fix = "", [], [], []
    used = {en.lower() for _, en in SHOWN[kind]}

    def pair(where, pt, en):
        if en.lower() in used:
            return
        good, problem = ("", "a mistake in the English") if correct(en) else _taught(kind, pt, en)
        if problem:
            note(f'{f"changed to {good!r}" if good else "dropped"}, {problem}: "{pt}" = "{en}"')
        if good:
            used.add(en.lower())
            where.append((good, en))

    for attempt, temperature in enumerate((0.2, 0.5, 0.7), 1):
        request = first
        if attempt > 1:
            request += f"\nMissing now: {max(0, 2 - len(examples))} for \"examples\" and {max(0, 3 - len(fix + translate))} for \"translate\". Already used: " + "; ".join(sorted(used))
        try:
            data = _json(LESSON, request, 1400, temperature, LESSON_EXAMPLE)
            title = title or str(data.get("title") or "").strip()
            for pt, en in _pairs(data, "examples", "pt", "en"):
                pair(examples, pt, en)
            for a, b in _pairs(data, "fix", "wrong", "right"):
                if is_portuguese(a):  # a good pair in the wrong place
                    pair(translate, a, b)
                # The corrector is the more reliable half of the teacher: it checks the exercises.
                elif b.lower() not in used and correct(a) and not correct(b) and _shows(kind, a, b, fix=True):
                    used.add(b.lower())
                    fix.append((a, b))
                else:
                    note(f'fix dropped: "{a}" = "{b}"')
            for pt, en in _pairs(data, "translate", "pt", "en"):
                pair(translate, pt, en)
        except (ValueError, TypeError, AttributeError) as error:
            note(f"grammar, attempt {attempt}: a bad answer, {error!r}")
        note(f"grammar, attempt {attempt}: {len(examples)} examples, {len(fix)} to fix, {len(translate)} to translate")
        if len(examples) > 1 and len(fix + translate) > 2:
            break
    exercises = [{"question": f"Fix: {a}", "answer": b} for a, b in fix[:3]] + [{"question": f"Translate: {pt}", "answer": en} for pt, en in translate[:3]]
    return {"title": title or kind.replace("-", " ").capitalize(), "idea": RULES[kind], "examples": [{"pt": pt, "en": en} for pt, en in examples[:4]], "exercises": exercises}


_DAYS = {"monday": "segunda", "tuesday": "terça", "wednesday": "quarta", "thursday": "quinta", "friday": "sexta", "saturday": "sábado", "sunday": "domingo"}
_MONTHS = {"January": "janeiro", "February": "fevereiro", "March": "março", "April": "abril", "May": "maio", "June": "junho", "July": "julho",
           "August": "agosto", "September": "setembro", "October": "outubro", "November": "novembro", "December": "dezembro"}
# Without one: "um" and "uma" are also articles.
_NUMBERS = {word: value for value, group in {
    2: "two dois duas", 3: "three três", 4: "four quatro", 5: "five cinco", 6: "six seis", 7: "seven sete", 8: "eight oito", 9: "nine nove",
    10: "ten dez", 11: "eleven onze", 12: "twelve doze", 15: "fifteen quinze", 20: "twenty vinte", 30: "thirty trinta", 40: "forty quarenta",
    50: "fifty cinquenta", 60: "sixty sessenta", 70: "seventy setenta", 80: "eighty oitenta", 90: "ninety noventa",
    100: "hundred cem cento", 1000: "thousand mil"}.items() for word in group.split()}


def _numbers(text):
    text = re.sub(r"(?<=\d)[.,](?=\d{3}\b)", "", text.lower())
    found, last = set(), 0
    for word in re.findall(r"\d+|[^\W\d_]+", text):
        value = int(word) if word.isdigit() else _NUMBERS.get(word, 0)
        if last in range(20, 100, 10) and 0 < value < 10:  # twenty-five, vinte e cinco
            found.discard(last)
            value += last
        if value > 1:
            found.add(value)
        last = value or (last if word == "e" else 0)
    return found


def _other_fact(en, pt):
    """A day, a month or a number that is not the same in the two languages, or ""."""
    low = pt.lower()
    days = {d for d in _DAYS if re.search(rf"\b{d}s?\b", en.lower())}
    for day, word in _DAYS.items():
        # "segunda" alone is also "second": it counts against the translation only as "segunda-feira".
        if day in days and not re.search(rf"\b{word}", low) or day not in days and re.search(rf"\b{word}{'' if day[0] == 's' else '[- ]feira'}", low):
            return day.capitalize()
    for month, word in _MONTHS.items():
        # "May I" and "march" are not months.
        said = re.search(rf"\b{month}\b" if month != "May" else r"\b(?i:in|by|until|since|last|next|this|of) May\b|\bMay \d", en)
        if bool(said) != bool(re.search(rf"\b{word}\b", low)):
            return month
    one, two = _numbers(en), _numbers(pt)
    if re.search(r"\bp\.?m\b", en.lower()):
        one, two = {n % 12 for n in one}, {n % 12 for n in two}  # 2 PM is 14h
    return ", ".join(map(str, sorted(one ^ two)))


def _phrase(en, pt, lines):
    """``(pt, problem)`` as in _translation, for a phrase that must also be in the dialogue."""
    words = " ".join(_same(en))
    if not words or not any(f" {words} " in f" {' '.join(_same(d['text']))} " for d in lines):
        return "", "it is not in the dialogue"
    return _translation(en, pt)


def _people(topic):
    """Who the student is and who the other person is, decided before anything is written."""
    try:
        data = _json(PEOPLE, topic, 100, examples=PEOPLE_EXAMPLES)
        you, other = (" ".join(str(data[k]).split()).rstrip(".") for k in ("you", "other"))
        if you and other:
            return you, other
    except (ValueError, KeyError, TypeError):
        pass
    return "the student, a software engineer", "the person that the student talks to in this situation"


def _places_problem(lesson, you, other):
    """The sentence where the student and the other person changed places, or "". Only a clear swap counts: a sentence of the
    lesson, in a lesson that is right with the two people the other way round. A doubt or a bad answer never costs a lesson."""
    lines = [f"situation: {lesson['situation']}", *(f"{d['who']}: {d['text']}" for d in lesson["dialogue"])]

    def wrong(you, other, *more):
        text = "\n".join([f"you: {you}", f"other: {other}", *lines, *more])
        try:
            data = _json(AGREE, text, 80, examples=AGREE_EXAMPLES)
            found = str(data.get("wrong") or "").strip()
        except (ValueError, TypeError, AttributeError):
            return ""
        return found if data.get("agree") is False and len(found) > 8 and found.lower() in text.lower() else ""
    found = wrong(you, other, f"role: {lesson['role']}")
    return "" if found and wrong(other, you) else found


def review(lesson):
    """Problems in a lesson that is already written. It only tells: the lesson stays as it is."""
    found = [f'phrase "{p["en"]}" = "{p["pt"]}": {problem}' for p in lesson["phrases"] if (problem := _phrase(p["en"], p["pt"], lesson["dialogue"])[1])]
    kind, grammar = lesson.get("kind"), lesson.get("grammar") or {}
    if kind in RULES:
        shown = [(e["pt"], e["en"]) for e in grammar.get("examples", [])]
        for e in grammar.get("exercises", []):
            what, _, text = e["question"].partition(": ")
            if what == "Translate":
                shown.append((text, e["answer"]))
            elif not _shows(kind, text, e["answer"], fix=True):
                found.append(f'exercise "{text}" = "{e["answer"]}": it does not show the rule')
        found += [f'grammar "{pt}" = "{en}": {problem}' for pt, en in shown if (problem := _taught(kind, pt, en)[1])]
    if swapped := _places_problem(lesson, *lesson.get("people") or _people(lesson["topic"])):
        found.append(f"the two people changed places: {swapped}")
    return found


def _checked(data, people, least, focus, note):
    """The parts of a dialogue that are good to learn from. ValueError when too little is left."""
    you, other = people
    lines = [{"who": "you" if d["who"] == "you" else "other", "text": str(d["text"]).strip()} for d in data["dialogue"]]
    lines = [d for d in lines if d["text"]][:max(8, least[0])]
    mine = [d for d in lines if d["who"] == "you"]
    if len(lines) < least[0] or len(mine) < 3:
        raise ValueError(f"only {len(lines)} lines")
    for d in mine:
        if (better := _corrected(d["text"])) != d["text"]:
            note(f'line corrected: "{d["text"]}" -> "{better}"')
            d["text"] = better
    if not all(str(data[k]).strip() for k in ("title", "situation")):
        raise ValueError("a part is empty")
    situation = str(data["situation"]).strip()
    lesson = {"title": str(data["title"])[:60], "situation": situation, "people": [you, other],
              "role": ROLE.format(you=you, other=other, situation=situation), "dialogue": lines}
    script = "\n".join(d["text"] for d in lines)
    phrases, most = [], 8 if focus == "words" else 5

    def keep(data):
        for en, pt in _pairs(data, "phrases", "en", "pt")[:most]:
            en, pt = (re.sub(r"\s*(?:\.\.\.|…)$", "", t) for t in (en, pt))  # the start of a line
            if len(phrases) == most or any(_same(p["en"]) == _same(en) for p in phrases):
                continue
            good, problem = _phrase(en, pt, lines)
            if problem:
                note(f'phrase {f"changed to {good!r}" if good else "dropped"}, {problem}: "{en}" = "{pt}"')
            if good:
                phrases.append({"en": en, "pt": good})
    keep(data)
    if not phrases:  # the 4B sometimes forgets this part: ask only for it
        note("asking for the phrases again")
        try:
            keep(_json(PHRASES, script, 500))
        except (ValueError, KeyError, TypeError, AttributeError):
            pass
    if len(phrases) < least[2]:
        raise ValueError(f"only {len(phrases)} good phrases")
    if swapped := _places_problem(lesson, you, other):
        raise ValueError(f"the two people changed places: {swapped}")
    questions = []
    for q in data["questions"][:5 if focus == "listen" else 3]:
        options = [str(o).strip() for o in q["options"]]
        if len(set(options)) != 3 or not isinstance(q["answer"], int) or not 0 <= q["answer"] < 3:
            note(f"question dropped, bad options: {q['question']}")
            continue
        # Ask again without showing the answer: keep the question only when both agree.
        again = _json(ANSWER, json.dumps({"dialogue": script, "question": q["question"], "options": options}), 20)
        if again.get("answer") == q["answer"]:
            questions.append({"question": str(q["question"]), "options": options, "answer": q["answer"]})
        else:
            note(f"question dropped, two different answers: {q['question']}")
    if len(questions) < least[1]:
        raise ValueError(f"only {len(questions)} good questions")
    if focus == "talk":
        lesson["role"] += LONGER
    return {**lesson, "questions": questions, "phrases": phrases}


def _dialogue(topic, level, focus="", note=lambda text: None, people=None):
    """``note`` hears what was dropped and why, and each new attempt."""
    more, *least = MORE.get(focus, ("", 6, 1, 3))
    people = people or _people(topic)
    request = f'Topic: {topic}\n"you": {people[0]}\n"other": {people[1]}\nLevel: {level}' + (f"\n{more}" if more else "")
    for attempt, temperature in enumerate((0.5, 0.7, 0.9), 1):
        if attempt == 3:
            least = 6, 1, 3  # a normal lesson is better than no lesson, but a wrong one is not
        try:
            lesson = _checked(_json(DIALOGUE, request, 1500 if more else 1100, temperature, DIALOGUE_EXAMPLE), people, least, focus, note)
            note(f"attempt {attempt}: good")
            return lesson
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            note(f"attempt {attempt}: not used, {error}")
    raise RuntimeError("The teacher could not write this lesson. Try again, or start with a lesson that is ready.")


def write_course_lesson(level, topic, focus="", more=None, old=None):
    """A complete personal lesson for this situation, with grammar from the student's own mistakes. ``more`` is saved with it.
    With ``old``, a lesson that failed the checks, the new one takes its place when it is ready."""
    if old:
        level, topic, focus = old["level"], old["topic"], old.get("focus", "")
        kind = old["kind"] if old.get("kind") in RULES else "preposition"
    else:
        kind = store.frequent_mistake() or "preposition"
    lesson = {**_dialogue(topic, level, focus, people=old and old.get("people")), "grammar": write_grammar(kind)}
    lesson = {**(old or {}), **lesson, "level": level, "minutes": 15, "topic": topic, "kind": kind, "focus": focus, "checked": True, **(more or {})}
    if old:
        return store.replace_personal(lesson)
    return store.save_personal(lesson)


def _alike(one, two):
    """The same subject in other words."""
    one, two = memory.words(one), memory.words(two)
    return bool(one and two) and len(one & two) / len(one | two) >= 0.6


def _why_problem(why, facts):
    """Numbers and levels in the reason must be the real ones, each beside its own skill."""
    scores = {study.NAMES[s]: f"{v:.1f}" for s, v in facts["scores"].items()}
    if facts["focus"] and study.NAMES[facts["focus"]] not in why.lower():
        return "the reason does not name the focus"
    if not 5 < len(why.split()) < 60 or len(_sentences(why)) > 3:
        return "the reason is too short or too long"
    known = {facts["level"], *levels.LEVELS[levels.LEVELS.index(facts["level"]):][1:2], *(levels.name(v) for v in facts["scores"].values())}
    if wrong := set(re.findall(r"\b[ABC][12]\b", why)) - known:
        return f"a level that is not real: {min(wrong)}"
    for part in re.split(r"[,;]\s|(?<=[.!?])\s|\b(?:and|but|while)\b", re.sub(r"\b[36] (?:\w+ )?lessons", "", why)):
        named = {n for n in scores if n in part.lower()}
        for number in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", re.sub(r"\b(?:of|out of|from 0 to) 5\b|/5\b", "", part)):
            if number not in {scores[n] for n in named or scores}:
                return f"a number that is not real: {number}"
    return ""


_GRAMMAR_WORDS = re.compile(r"\b(?:grammar|tenses?|prepositions?|verbs?|conditional|(?:past|present|future) (?:simple|perfect|continuous|progressive)|"
                            r"(?:simple|perfect|continuous) (?:past|present|future))\b", re.I)


def _step_problem(step, before):
    """Why this line of the plan cannot be used, or "". ``before``: titles and situations that the student already has."""
    title, situation = step["title"], step["situation"]
    if not situation.startswith("You ") or not 5 < len(situation.split()) < 36 or not 0 < len(title.split()) < 9:
        return "not a title and a situation"
    if is_portuguese(f"{title}. {situation}"):
        return "not in English"
    if _GRAMMAR_WORDS.search(f"{title}. {situation}"):
        return "it names the grammar"
    return "a repeated lesson" if any(_same(t) == _same(title) or _alike(s, situation) for t, s in before) else ""


def _cut_plan(text):
    """The reason and every complete lesson of an answer that was cut or is broken."""
    why = re.search(r'"why"\s*:\s*("(?:[^"\\]|\\.)*")', text)
    lessons, at, read = [], text.find("{", max(0, text.find('"lessons"'))), json.JSONDecoder(strict=False)
    while at >= 0:
        try:
            line, end = read.raw_decode(text, at)
        except ValueError:
            end = at + 1
        else:
            lessons.append(line)
        at = text.find("{", end)
    if not why and not lessons:
        raise ValueError("nothing complete in the answer")
    return {"why": read.decode(why[1]) if why else "", "lessons": lessons}


def _plan_request(facts, skills):
    """The last lines of the request. The example has as many lessons as the request, or the teacher always writes six."""
    count = f"Write {len(skills)} lesson{'s' * (len(skills) != 1)}, no more." if skills else 'Write only "why". "lessons" is an empty list.'
    return f"{facts}\n{count}\nSkills of the lessons, in order: {', '.join(skills)}"


ENOUGH = 3  # lessons in a plan: a new one comes after three


def write_plan(facts, note=lambda text: None):
    """The reason for the plan and its next 6 lessons, at least 3. ``facts`` come from study.current: what is measured is never
    decided here. What is good stays from one attempt to the next, and only the rest is asked again."""
    asked, answer = PLAN_EXAMPLE[0]
    after = f" After it: {study.NAMES[facts['second']]}." if facts["second"] else ""
    names = {name: s for s, name in study.NAMES.items()}
    before = [*facts["seen"], *((l["title"], l["situation"]) for l in PLAN_EXAMPLE[0][1]["lessons"])]
    clean = lambda text: " ".join(str(text).replace("|", "/").split())
    why, steps = "", [None] * len(facts["trains"])
    for attempt, temperature in enumerate((0.4, 0.6, 0.8, 0.6, 0.8), 1):
        missing = [i for i, step in enumerate(steps) if not step]
        done = [*facts["done"], *(s["title"] for s in steps if s)]
        request = _plan_request("\n".join([
            f"Level: {facts['level']}", "Scores, from 0 to 5: " + ", ".join(f"{study.NAMES[s]} {v:.1f}" for s, v in facts["scores"].items()),
            f"Focus: {study.NAMES[facts['focus']]}.{after}" if facts["focus"] else "Focus: balanced, all the skills.",
            f"Why this focus: {facts['changed'] or facts['why']}", f"Frequent mistakes: {', '.join(facts['often']) or 'none yet'}",
            f"Already done: {'; '.join(done) or 'nothing yet'}"]), [study.NAMES[facts["trains"][i]] for i in missing])
        shown = answer["lessons"][:len(missing)]
        example = [(_plan_request(asked, [l["skill"] for l in shown]), {**answer, "lessons": shown})]
        try:
            data = _json(PLAN, request, 160 + 90 * len(missing), temperature, example, _cut_plan)
            if not why:
                true = lambda text: not _why_problem(text, facts)
                reason = _corrected(clean(data.get("why") or ""), true)
                problem = "not in English" if is_portuguese(reason) else _why_problem(reason, facts)
                why = "" if problem else reason
                if problem:
                    note(f"attempt {attempt}: reason not used, {problem}: {reason}")
            for line in data.get("lessons") or []:
                if not isinstance(line, dict) or not all(line.get(k) for k in ("skill", "title", "situation")):
                    continue  # it costs only itself
                skill = names.get(clean(line["skill"]).lower())
                place = next((i for i in missing if not steps[i] and facts["trains"][i] == skill), None)
                if place is None:
                    continue  # not asked for
                step = {"skill": skill, "title": _corrected(clean(line["title"])), "situation": _corrected(clean(line["situation"]), lambda text: text.startswith("You "))}
                if problem := _step_problem(step, before):
                    note(f"attempt {attempt}: line not used, {problem}: {step['title']}. {step['situation']}")
                else:
                    steps[place] = step
                    before.append((step["title"], step["situation"]))
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            note(f"attempt {attempt}: a bad answer, {error!r}")
        if all(steps) and (why or attempt > 2):
            note(f"attempt {attempt}: good")
            return {"why": why or facts["why"], "steps": steps}  # the measured reason is always true
        note(f"attempt {attempt}: {sum(map(bool, steps))} of {len(steps)} lessons are good")
    if sum(map(bool, steps)) >= min(ENOUGH, len(steps)):
        note("a shorter plan is good too")
        return {"why": why or facts["why"], "steps": [s for s in steps if s]}
    raise RuntimeError("The teacher could not write the plan.")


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


def marked(expected, answer):
    """Where the answer is not like ours: ``wrong`` words of it, and ``gaps``, the words of it with one missing before them."""
    shown = answer.split()
    given, place = [], []
    for i, word in enumerate(shown):
        for part in _same(word):
            given.append(part)
            place.append(i)
    place.append(len(shown))
    wrong, gaps = set(), set()
    for what, i, j, _, _ in difflib.SequenceMatcher(None, given, _same(expected), autojunk=False).get_opcodes():
        if what == "insert":
            gaps.add(place[i])
        elif what != "equal":
            wrong.update(place[i:j])
    return {"wrong": sorted(wrong), "gaps": sorted(gaps - wrong)}


def _surely_wrong(question, expected, answer):
    """Without the teacher, only what is certain: Portuguese, nothing of our answer, or the mistake of a "Fix" still there."""
    given, ours = _same(answer), _same(expected)
    if is_portuguese(answer) or not given or len(set(ours)) > 2 and not set(given) & set(ours):
        return True
    kind, _, source = question.partition(": ")
    if kind != "Fix":
        return False
    old = _same(source)
    around = lambda words: set(zip(["", *words], words, [*words[1:], ""]))  # each word between its neighbours
    return given == old or bool(around(given) & {t for t in around(old) - around(ours) if t[1] not in ours})


def _hint(note, expected):
    """The reason, but not the full answer: the student writes it."""
    ours, text = " ".join(_same(expected)), " ".join(_same(note))
    return "" if len(ours.split()) > 2 and f" {ours} " in f" {text} " else str(note)[:200]


def quick_check(question, expected, answer, why=""):
    """``check`` without the teacher. ``doubt``: only the teacher can say if it is good."""
    right = _same(answer) == _same(expected)
    wrong = not right and _surely_wrong(question, expected, answer)
    return {"right": right, "doubt": not right and not wrong, "note": _hint(why, expected) if wrong else "", **(marked(expected, answer) if wrong else {"wrong": [], "gaps": []})}


def check(question, expected, answer, why="", reasons=True):
    """Is this answer to an exercise right? Other correct wordings are accepted. ``why``: the reason that we already have.
    Without ``reasons`` the teacher only says right or wrong: the lightest one judges well, but its reasons are often false."""
    quick = quick_check(question, expected, answer, why)
    if quick["right"]:
        return quick
    wrong = lambda note: {"right": False, "doubt": False, "note": reasons and _hint(note, expected) or _hint(why, expected), **marked(expected, answer)}
    mistakes = correct(answer)
    if mistakes:
        return wrong(mistakes[0]["why"])
    try:
        data = _json(CHECK, json.dumps({"exercise": question, "model": expected, "student": answer}, ensure_ascii=False), 100,
                     examples=CHECK_EXAMPLES)
        return {"right": True, "doubt": False, "note": "", "wrong": [], "gaps": []} if data["right"] is True else wrong(str(data.get("note") or ""))
    except (ValueError, KeyError, TypeError):
        return quick
