<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/hero-dark.png">
    <img src="docs/images/hero-light.png" width="100%" alt="Local Tutor: speak English for work, with a tutor that lives on your Mac. The logo stands beside the tutor and drawn scenes of meetings, travel and job interviews.">
  </picture>
</p>

<h3 align="center">Speak English for work, with a tutor who listens, corrects you and never leaves your Mac.</h3>

<p align="center">
  Talk by voice, see your mistakes while you speak, and fix the sounds that are hard for Brazilians.<br>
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

Tudo roda no seu Mac com Apple Silicon. Depois do primeiro download (cerca de 7 GB de modelos), funciona sem internet. Para começar, instale Node.js 20+, `uv` e `ffmpeg`, clone o projeto e rode `./start.sh`.

</details>

## Why it exists

Many Brazilian professionals read English every day and still freeze in a meeting. Speaking is what needs practice, and practice needs somebody patient who corrects you. Local Tutor gives you that on your own computer: no account, no subscription, and no recording of your voice sent to a server.

## Quick start

You need a Mac with Apple Silicon, Node.js 20+, [`uv`](https://docs.astral.sh/uv/) and `ffmpeg`.

```bash
brew install node uv ffmpeg     # only what you do not have yet

git clone https://github.com/pauloemmanuel/local-tutor.git
cd local-tutor
./start.sh
```

The first start installs the dependencies and downloads about 7 GB of models. Then it opens **http://localhost:3000**. Allow the microphone, take the level test, and start talking. Stop it with <kbd>Ctrl</kbd>+<kbd>C</kbd>.

> [!NOTE]
> Tested on one machine: a Mac with an M5 Pro and 24 GB of memory. Other Macs are not verified yet. See [how much memory it needs](#models-and-memory).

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

Read a sentence aloud. The app marks the words with sounds that Brazilian speakers often change, and tells you what to do with your mouth.

Ten groups of sounds, from *think* to the extra "ee" in *Facebook*.

</td>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pronunciation-dark.webp">
  <img src="docs/images/pronunciation-light.webp" width="100%" alt="The sentence 'I think the bath is ready', with 'think' and 'bath' marked in red, the sound that was heard, and a tip for each word.">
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

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lessons-dark.webp">
  <img src="docs/images/lessons-light.webp" width="100%" alt="The lessons page: the next lesson, 'Present a demo to a client', and a list of illustrated lessons with their scores.">
</picture>

Twelve handwritten lessons, from *Introduce yourself to the team* to *Negotiate an offer*. Each one takes about 15 minutes and has five parts: listening, vocabulary, grammar, speaking and a live conversation. When you have made mistakes before, the lesson starts with up to three of them.

After every third lesson, the tutor writes a new one around your most frequent recent mistake. You can also ask for any situation: *"a call with a client who is angry"*.

### Every new lesson gets its own picture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/lesson-scenes-dark.webp">
  <img src="docs/images/lesson-scenes-light.webp" width="100%" alt="Twelve sample scenes in one drawing style: a hotel desk, a demo, a night incident, a team dinner, a raise, a video call, a cancelled flight, a release and more.">
</picture>

There is no image model here. The local language model reads the lesson and chooses the scene: the layout, the people, the objects and the color. The app then draws it as SVG with its own drawing kit. The scenes above are samples made with that kit.

## How it works

```mermaid
flowchart LR
    YOU(["<b>You speak</b>"])
    STT["<b>Transcriber</b><br/>Whisper"]
    FIX["<b>Corrections</b><br/>on the screen"]
    LLM["<b>Teacher</b><br/>Qwen, 4B"]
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

| Part | Model | In memory | Free memory to start |
| --- | --- | --- | --- |
| Teacher | [`Qwen3.5-4B-MLX-4bit`](https://huggingface.co/mlx-community/Qwen3.5-4B-MLX-4bit) | about 3 GB | 4.5 GB |
| Transcriber | [`whisper-large-v3-turbo`](https://huggingface.co/mlx-community/whisper-large-v3-turbo) | about 1.6 GB | 2.5 GB |
| Pronunciation ear | [`wav2vec2-lv-60-espeak-cv-ft`](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft), with OpenPronounce and our own comparison | about 1.5 GB | 2.5 GB |
| English voice | [`chatterbox-turbo-4bit`](https://huggingface.co/mlx-community/chatterbox-turbo-4bit) | about 1 GB | 2.2 GB |
| Portuguese, second speaker and slow speech | [`Kokoro-82M-bf16`](https://huggingface.co/mlx-community/Kokoro-82M-bf16) | about 0.4 GB | 1 GB |

The app is careful with your memory and your SSD:

- Models load only when needed, and leave after 10 minutes without use.
- Before it loads a model, it checks the free memory. If there is not enough, it unloads its own idle models first. If that does not help, the page tells you, instead of pushing the Mac into swap.
- When memory is short, the light voice speaks for everybody. In a call with the teacher already loaded, the transcriber and the light voice can start with less: 1.6 GB and 0.35 GB.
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
| Voice in the app | In memory only. It is never written to disk |
| Mistakes, sounds, notes, level, scores | Markdown files in `~/english` that you can read, edit and delete |
| Lessons written for you | `~/english/course` and `~/english/lessons` |
| The open conversation and an unfinished level test | The storage of your browser, on this Mac |

The server accepts only this computer and refuses requests from other websites. The internet is needed to install, to download the models and to update.

<details>
<summary><b>All the files, and one exception for recordings</b></summary>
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
| `TUTOR_MODEL` | `mlx-community/Qwen3.5-4B-MLX-4bit` | Teacher model. `mlx-community/Qwen3.5-9B-MLX-4bit` is better, but uses about 6 GB. The memory check still uses the numbers of the 4B model |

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
  teacher.py          prompts: conversation, corrections, notes, lessons
  memory.py           the graph memory
  ear.py              pronunciation: expected sound or typical mistake
  voice.py            the voices
  course.py           the twelve lessons and the level test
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

Issues and pull requests are welcome. Reports from other Macs help a lot: tell the chip, the memory and what happened. Please keep two rules: everything stays local, and the quick tests pass.

## Credits

Local Tutor stands on open work: [Qwen](https://huggingface.co/Qwen), [Whisper](https://github.com/openai/whisper), [Chatterbox](https://github.com/resemble-ai/chatterbox), [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [wav2vec 2.0](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft), [MLX](https://github.com/ml-explore/mlx) and the [mlx-community](https://huggingface.co/mlx-community) conversions, OpenPronounce, the [Overpass](https://github.com/RedHatOfficial/Overpass) font and [Lucide](https://lucide.dev) icons. Each model has its own license.

> [!IMPORTANT]
> OpenPronounce is AGPL-3.0. It is not included in this repository: `./start.sh` installs it separately. Check its license before you distribute a product with it.

## License

[MIT](LICENSE) © pauloemmanuel
