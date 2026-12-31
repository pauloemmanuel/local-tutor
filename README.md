<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/hero-dark.png">
    <img src="docs/images/hero-light.png" width="100%" alt="Local Tutor: speak English for work, with a tutor that lives on your Mac. The logo stands beside the tutor and drawn scenes of meetings, travel and job interviews.">
  </picture>
</p>

<h3 align="center">Speak English for work.<br>Your tutor listens, corrects you and never leaves your Mac.</h3>

<p align="center">
  Talk by voice, see your mistakes corrected on the screen, and fix the sounds that are hard for Brazilians.<br>
  Made for Portuguese speakers. After the first download, it works offline.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-10203a" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/macOS-Apple_Silicon-0b62c4" alt="macOS on Apple Silicon">
  <img src="https://img.shields.io/badge/Python-3.12-7038b8" alt="Python 3.12">
  <img src="https://img.shields.io/badge/Node.js-20%2B-007368" alt="Node.js 20 or newer">
  <img src="https://img.shields.io/badge/works-offline-be1e68" alt="Works offline after the first download">
</p>

<p align="center">
  <a href="#quick-start"><b>Quick start</b></a> &nbsp;·&nbsp;
  <a href="#what-you-can-do">Features</a> &nbsp;·&nbsp;
  <a href="#how-it-works">How it works</a> &nbsp;·&nbsp;
  <a href="#privacy">Privacy</a> &nbsp;·&nbsp;
  <a href="#development">Development</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/images/call-still-dark.webp">
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/call-still-light.webp">
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/call-demo-dark.webp">
    <img src="docs/images/call-demo-light.webp" width="100%" alt="Animation of a live call. The tutor listens, thinks and answers by voice, and the correction 'depends of' to 'depends on' appears under the student's sentence.">
  </picture>
</p>
<p align="center"><sub>The real interface, recorded with sample data and scripted answers. The speed here is not a benchmark.</sub></p>

<details>
<summary><b>Leia em português</b></summary>
<br>

**Treine inglês para o trabalho com um professor que escuta, corrige e nunca sai do seu Mac.**

- **Converse por voz.** O microfone fica aberto, como em uma ligação. Você pode interromper o professor, e cada erro aparece corrigido na tela.
- **Peça ajuda em português.** O professor explica em português quando você pede.
- **Treine a pronúncia.** O app procura os erros típicos de brasileiros, como "sink" no lugar de "think".
- **Faça lições de 15 minutos** com situações reais de trabalho. O professor também escreve lições novas a partir dos seus erros.
- **Acompanhe seu nível**, de A1 a C1. É uma estimativa, não um certificado.

Tudo roda no seu Mac com Apple Silicon. Depois do primeiro download, funciona sem internet.

**Qual versão o seu Mac recebe?** Com 24 GB de memória ou mais, a grande (12,1 GB de download), com o melhor professor. Com 16 GB, a completa (6,1 GB). Com 8 GB, a pequena (3,9 GB), com um professor mais simples. A escolha é automática, e o app reserva cerca de 10% da memória para o sistema. Os testes foram feitos em um só Mac, de 24 GB: ninguém testou ainda em um Mac de 16 GB ou de 8 GB de verdade.

**Para instalar:** copie o prompt de [Quick start](#quick-start) e cole no Claude Code, no Cursor ou em outro agente de código. Ele confere o seu Mac, pergunta antes de instalar qualquer coisa e abre o app. O prompt está em inglês, mas o agente pode responder em português.

</details>

## Quick start

### Copy this prompt to set it up

Paste it into Claude Code, Cursor or another coding agent on your Mac. It checks your Mac, asks before it installs anything, and starts the app.

```text
Set up Local Tutor on this Mac: https://github.com/pauloemmanuel/local-tutor
Go step by step, and stop to ask me if a check fails.

1. Check for macOS on Apple Silicon (`sysctl -n hw.optional.arm64` prints 1). Read the memory
   (`sysctl -n hw.memsize`, in bytes) and tell me in one line which version my Mac gets:
   - 24 GB or more: large, 12.1 GB to download, 17 GB of free disk space.
   - From 16 GB to less than 24 GB: full, 6.1 GB to download, 11 GB of free disk space.
   - From 8 GB to less than 16 GB: small, 3.9 GB to download, 8 GB of free disk space. Say
     that its teacher is simpler, that nobody tried it on a real 8 GB Mac yet, and that I
     should close heavy apps first.
   - Less than 8 GB: stop and explain that the models do not fit.
   Let me choose another version, then check the free disk space for my choice.
2. Check git, Node.js 20 or newer, uv and ffmpeg. Tell me what is missing, and ask me before
   you install it with Homebrew. If Homebrew is missing, stop and send me to
   https://brew.sh.
3. Clone the repository into ./local-tutor and work inside that folder. If it is already
   there, use it as it is. Never delete or overwrite anything.
4. Run `lsof -nP -iTCP:3000 -sTCP:LISTEN`. If another program uses port 3000, do not stop
   it: use 3001 instead of 3000 in every step below.
5. Start the app in the background, because it keeps running, and note its PID:
   PORT=3000 nohup ./start.sh > /tmp/local-tutor.log 2>&1 & echo $!
   Only if I chose another version, put TUTOR_SIZE=small, full or large before PORT.
6. Tell me the size of the first download. Follow the log, and wait until
   http://localhost:3000/api/state answers. If the process stops or the log shows an
   error, show it to me. The same command continues an interrupted download.
7. Run the quick tests: `ear/.venv/bin/python -m unittest discover -s ear`
8. Tell me to open http://localhost:3000, allow the microphone and take the level test.
   Explain how to stop the app now (`kill` and the PID) and how to use it later
   (`./start.sh` in this folder, with the same TUTOR_SIZE if I chose one, Ctrl+C to stop).

Rules: no sudo, and no scripts piped from the internet. Outside the folder, change only
Homebrew packages, the package and model caches, that log file, and ~/english, where the app
keeps my progress.
```

#### Which version will my Mac get?

| Your Mac | Version | Teacher | Voice | Download | Status |
| --- | --- | --- | --- | --- | --- |
| 24 GB or more | **Large** | Qwen3.5 9B, with the 4B in reserve | Expressive and light | 12.1 GB | Tested on a real 24 GB Mac |
| 16 GB | **Full** | Qwen3.5 4B | Expressive and light | 6.1 GB | Its models ran on a 24 GB Mac, expected to run on 16 GB |
| 8 GB | **Small** | Qwen3.5 2B | Light | 3.9 GB | Experimental |

The app reads your memory and chooses. To choose yourself, put `TUTOR_SIZE=small`, `full` or `large` before the command, for example `TUTOR_SIZE=full ./start.sh`.

> [!NOTE]
> All the tests ran on one machine, an M5 Pro with 24 GB. There, a level test with the large version used 7.3 GB, with a peak of 8.3 GB, and swap did not grow. The large version needs about 10.7 GB of free memory for a call with the 9B teacher. A level test and a call with the small version used up to 2.7 GB. Nobody tried the app on a real 16 GB or 8 GB Mac yet.

<details>
<summary><b>Set it up by hand</b></summary>
<br>

You need a Mac with Apple Silicon, enough free disk space (17 GB for the large version, 11 GB for the full one, 8 GB for the small one), Node.js 20+, [`uv`](https://docs.astral.sh/uv/) and `ffmpeg`.

```bash
brew install node uv ffmpeg     # only what you do not have yet

git clone https://github.com/pauloemmanuel/local-tutor.git
cd local-tutor
./start.sh
```

The first start installs the dependencies and downloads the models: 12.1 GB for the large version, 6.1 GB for the full one, 3.9 GB for the small one. Then it opens **http://localhost:3000**. Allow the microphone, take the level test, and start talking. Stop it with <kbd>Ctrl</kbd>+<kbd>C</kbd>. If port 3000 is busy, use `PORT=3001 ./start.sh`.

</details>

## Why it exists

Many Brazilian professionals read English every day and still freeze in a meeting. Speaking is what needs practice, and practice needs somebody patient who corrects you. Local Tutor gives you that on your own computer: no account, no subscription, and no recording of your voice sent to a server.

## What you can do

<table>
<tr>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/corrections-dark.webp">
  <img src="docs/images/corrections-light.webp" width="100%" alt="A conversation where 'depends of' is corrected to 'depends on' with a reason, and the tutor's answer is explained in Portuguese.">
</picture>
</td>
<td width="50%">

### Have a real conversation

The microphone stays open, so you just talk. You can interrupt the tutor. Corrections stay on the screen, with a short reason.

Lost? Ask for the explanation in Portuguese.

</td>
</tr>
<tr>
<td width="50%">

### Fix the sounds that give you away

Read a sentence aloud. The app marks only the letters with a sound that Brazilian speakers often change, and tells you what to do with your mouth. When it is not sure, it asks for one more try. You can also hear your own recording and compare it with the teacher.

Ten groups of sounds, from *think* to the extra "ee" in *Facebook*.

</td>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pronunciation-dark.webp">
  <img src="docs/images/pronunciation-light.webp" width="100%" alt="The sentence 'I think the bath is ready', with the 'th' of 'think' and 'bath' marked in red, what was said and what to say in normal letters, and a tip for each word.">
</picture>
</td>
</tr>
<tr>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/level-test-dark.webp">
  <img src="docs/images/level-test-light.webp" width="100%" alt="A level test result: B1, with one bar each for listening, vocabulary, grammar, speaking and conversation.">
</picture>
</td>
<td width="50%">

### Find your level

About 15 minutes: 24 questions, one text, three sentences read aloud and a spoken interview.

Take it again when you want. The questions change.

</td>
</tr>
<tr>
<td width="50%">

### See what is getting better

Your level by skill, the score of each lesson, this week against last week, and what the tutor remembers about you.

</td>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/progress-dark.webp">
  <img src="docs/images/progress-light.webp" width="100%" alt="The progress page: level B1, 71 percent of the way to B2, what is missing to move up, and the level of each skill.">
</picture>
</td>
</tr>
</table>

### Lessons from real work situations

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lessons-dark.webp">
  <img src="docs/images/lessons-light.webp" width="100%" alt="The lessons page: the next lesson, 'Present a demo to a client', and a list of illustrated lessons with their scores.">
</picture>
</p>

Your level test decides what you study first. The local teacher writes **your plan** from your scores and your most frequent mistakes, and then writes each lesson. The focus starts with your weakest skill and changes every three lessons.

Each lesson takes about 15 minutes and has five parts: listening, vocabulary, grammar, speaking and a live conversation. It starts with up to three of your own past mistakes. Before a lesson is saved, the app checks its translations, its phrases and its grammar examples. A small model still makes mistakes sometimes, so please [report a bad lesson](https://github.com/pauloemmanuel/local-tutor/issues). If the teacher cannot write one yet, you get one of twelve ready-made lessons.

You can also ask for any situation: *"a call with a client who is angry"*.

### Every new lesson gets its own picture

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lesson-scenes-dark.webp">
  <img src="docs/images/lesson-scenes-light.webp" width="100%" alt="Twelve sample scenes in one drawing style: a hotel desk, a demo, a night incident, a team dinner, a raise, a video call, a cancelled flight, a release and more.">
</picture>
</p>

There is no image model here. The local language model reads the lesson and chooses the scene: the layout, the people, the objects and the color. The app then draws it as SVG with its own drawing kit. The scenes above are samples made with that kit.

## How it works

```mermaid
flowchart LR
    YOU(["<b>You speak</b>"])
    STT["<b>Transcriber</b><br/>Whisper"]
    FIX["<b>Corrections</b><br/>on the screen"]
    LLM["<b>Teacher</b><br/>Qwen"]
    MEM[("<b>Graph memory</b><br/>notes and lessons")]
    TTS["<b>Voice</b><br/>Chatterbox, Kokoro"]
    HEAR(["<b>You hear<br/>the answer</b>"])
    EAR["<b>Pronunciation ear</b><br/>expected sound or<br/>typical mistake?"]
    TIP(["<b>Marked words<br/>and tips</b>"])

    YOU -->|conversation| STT --> LLM --> TTS --> HEAR
    LLM --> FIX
    MEM <-->|a few related facts| LLM
    YOU -->|sentence read aloud| EAR --> TIP

    classDef you fill:#be1e68,stroke:#ff86b0,color:#fff
    classDef listen fill:#0b62c4,stroke:#6db1ff,color:#fff
    classDef think fill:#7038b8,stroke:#c09bff,color:#fff
    classDef speak fill:#007368,stroke:#3fcfb9,color:#fff
    classDef memory fill:#a94008,stroke:#ff9a57,color:#fff
    class YOU,HEAR,TIP you
    class STT,EAR listen
    class LLM,FIX think
    class TTS speak
    class MEM memory
```

Everything in this diagram runs on your Mac: a React page, a FastAPI server on `127.0.0.1`, and the models, most of them with [MLX](https://github.com/ml-explore/mlx).

**A small memory, on purpose.** A local model works best with a short context. For each answer, the teacher gets the last 6 messages and at most 6 related facts from a small graph of its notes about you and your short lessons (`ear/memory.py`). Your old mistakes do not go into the conversation. They go to the warm-up of the lessons, to the grammar of new lessons and to the progress page.

**An ear for Brazilian accents.** A normal recognizer guesses the word from the context, so it can hear "think" when you said "sink". The ear asks a narrower question: is this audio closer to the expected sound, or to the usual mistake? (`ear/ear.py`)

### Models and memory

| Part | Model | Version | Memory in use, about |
| --- | --- | --- | --- |
| Teacher | [`Qwen3.5-9B-MLX-4bit`](https://huggingface.co/mlx-community/Qwen3.5-9B-MLX-4bit) | Large | 5.2 GB |
| | [`Qwen3.5-4B-MLX-4bit`](https://huggingface.co/mlx-community/Qwen3.5-4B-MLX-4bit) | Full, and the reserve teacher of Large | 3 GB |
| | [`Qwen3.5-2B-MLX-4bit`](https://huggingface.co/mlx-community/Qwen3.5-2B-MLX-4bit) | Small | 1.8 GB |
| Transcriber | [`whisper-large-v3-turbo-q4`](https://huggingface.co/mlx-community/whisper-large-v3-turbo-q4) | All | 0.5 GB |
| Pronunciation ear | [`wav2vec2-lv-60-espeak-cv-ft`](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft), with OpenPronounce and our own comparison | All | 1.3 GB |
| English voice | [`chatterbox-turbo-4bit`](https://huggingface.co/mlx-community/chatterbox-turbo-4bit) | Large and Full | 1 GB |
| Light voice, also for Portuguese | [`Kokoro-82M-bf16`](https://huggingface.co/mlx-community/Kokoro-82M-bf16) | All | 0.4 GB |

When a Mac has no free memory, it uses the SSD as memory. This is called swap: it is slow, and it wears the SSD. The app is built to avoid it:

- **It keeps some memory for the system.** Before it loads a model, the app checks that about 10% of your memory (at least 1 GB) will still be free for macOS and your other apps.
- **It steps down when memory is short.** First its own idle models leave. Then the large version uses the 4B teacher instead of the 9B, and the light voice speaks instead of the expressive one. If a call still does not fit, the teacher works alone and you type. If that does not fit either, nothing loads: the page says how much memory is missing and which app to close.
- **It stops adding.** If swap grows while its models are loaded, the app unloads the ones it can before it loads anything else.
- Models load only when needed, and leave after 10 minutes without use. The 9B leaves after 3 minutes if memory is short.
- In the small version, the pronunciation ear loads alone, in place of the other models.
- A bar at the bottom shows memory, swap, CPU and SSD writes. Open it to see which apps use the most memory.

<details>
<summary><b>How the level works</b></summary>
<br>

Every answer moves the value of each skill a little. The level itself, from A1 to C1, is steady. It changes only when all of this is true:

- at least 14 days have passed since the last test or change;
- there is evidence worth 8 lessons. Conversation and pronunciation practice can count for up to 4 of them;
- your average is over the line, and no skill is far behind.

It can also go down, after a clear drop. You cannot choose your level. Only the full test sets it directly.

The estimate comes from a small local model. It is a good guide, not a certificate.

</details>

<details>
<summary><b>When the teacher stops you</b></summary>
<br>

A teacher who stops you for everything kills the conversation. This one interrupts in two cases only: a mistake with verbs or a missing subject that came back in the same conversation, or a turn longer than one minute. All the other corrections wait on the screen.

</details>

## Privacy

After the download, your voice, your texts and your progress stay on your Mac.

| What | Where it stays |
| --- | --- |
| Voice in the app | In memory only, unless you turn on "Keep my last practice" |
| Your last pronunciation practice (off by default) | `~/english/last-practice`. A new practice replaces it, and turning it off deletes it |
| Mistakes, sounds, notes, level, scores | Markdown files in `~/english` that you can read, edit and delete |
| Lessons written for you | `~/english/course` and `~/english/lessons` |
| The open conversation and an unfinished level test | The storage of your browser, on this Mac |

The server accepts only this computer and refuses requests from other websites. The internet is needed to install, to download the models and to update.

<details>
<summary><b>All the files, and the terminal practice</b></summary>
<br>

In `~/english`: `mistakes.md`, `pronunciation.md`, `notes.md`, `level.md`, `completed.md`, `last-test.json`, `lessons/` and `course/`. Delete a line in `notes.md` and the teacher forgets it.

The optional terminal practice (`ear/practice.py`) is different from the app: it writes each recording to a temporary file and deletes it after it checks your sounds.

</details>

## Settings

Set them as environment variables, for example `PORT=3001 ./start.sh`.

| Variable | Default | What it does |
| --- | --- | --- |
| `PORT` | `3000` | Port of the page |
| `ENGLISH_DIR` | `~/english` | Folder with your files |
| `TUTOR_IDLE_MINUTES` | `10` | Minutes without use before the models leave memory |
| `TUTOR_SIZE` | by memory | `large`, `full` or `small`. Without it: large from 24 GB, full from 16 GB, small below |
| `TUTOR_MODEL` | from the size | Another teacher model. The memory check still uses the numbers of the chosen size, and there is no lighter teacher to step down to |

## Development

```bash
npm run dev                                          # interface on :5173, needs ./start.sh running
ear/.venv/bin/python -m unittest discover -s ear     # quick tests, no models
ear/.venv/bin/python ear/practice.py                 # pronunciation practice in the terminal
```

<details>
<summary><b>Project structure</b></summary>
<br>

```text
ear/                  Python: the server and the models
  server.py           API, model loading, memory check
  models.py           large, full or small: which models, how much memory
  teacher.py          prompts: conversation, corrections, notes, lessons
  memory.py           the graph memory
  ear.py              pronunciation: expected sound or typical mistake
  voice.py            the voices
  study.py            the study plan: what to train now, and why
  course.py           the level test and twelve backup lessons
  level.py            how the level moves
  picture.py          the teacher chooses the scene of a lesson
  store.py            the files in ~/english
  monitor.py          numbers for the bar at the bottom
src/                  React: the page
  hooks/              open microphone and live conversation
  components/         lessons, call, level test, pronunciation, progress
  components/art.jsx, picture.jsx    all the drawings
start.sh              installs, downloads, builds and opens the app
```

</details>

## Contributing

See what changed in each version in the [changelog](CHANGELOG.md).

Issues and pull requests are welcome. Reports from other Macs help a lot: tell the chip, the memory and what happened. Please keep two rules: everything stays local, and the quick tests pass.

## Credits

Local Tutor stands on open work: [Qwen](https://huggingface.co/Qwen), [Whisper](https://github.com/openai/whisper), [Chatterbox](https://github.com/resemble-ai/chatterbox), [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [wav2vec 2.0](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft), [MLX](https://github.com/ml-explore/mlx) and the [mlx-community](https://huggingface.co/mlx-community) conversions, OpenPronounce, the [Overpass](https://github.com/RedHatOfficial/Overpass) font and [Lucide](https://lucide.dev) icons. Each model has its own license.

> [!IMPORTANT]
> OpenPronounce is AGPL-3.0. It is not included in this repository: `./start.sh` installs it separately. Check its license before you distribute a product with it.

## License

[MIT](LICENSE) © pauloemmanuel
