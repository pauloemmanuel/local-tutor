# Changelog

All notable changes to Local Tutor are listed here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the versions follow [Semantic Versioning](https://semver.org/).

## [1.3.0] - 2026-12-31

Hear your own voice, and fix your own mistakes.

### Added

- **Fix your answer, then continue.** After a wrong written answer in a lesson, your first answer stays on the page with the wrong words marked. You get a hint, write it again, and see both versions.
- **Hear yourself.** On the Pronunciation page you can play your recording, or only one word of it, and compare it with the teacher.
- **Keep my last practice.** Off by default. When you turn it on, the recordings of your last practice stay in `~/english/last-practice`, so the feedback can be checked with a real voice. A new practice replaces the old one, and turning it off deletes everything.
- **"I said it right".** With the last practice on, you can mark a red word that you do not agree with.

### Changed

- When the teacher cannot check a written answer, the app says so and shows its own answer, instead of deciding alone.
- The lightest teacher (2B) still corrects you, but no longer shows its reasons, because some of them were false.
- A study plan written by the lightest teacher is written again when a better one fits in memory.

### Fixed

- The study plan could be lost: when one of its six lessons was not good, the app threw away the other five.
- An old tab could show the level test again after the result was saved.

### Known limits

- With the lightest teacher, 2 of 10 good answers were marked as wrong in the last test. You can always continue.
- "Hear yourself" is not offered for a word when the app is not sure where it starts and ends.

## [1.2.0] - 2026-12-31

A better teacher for Macs with 24 GB, a study plan that comes from your level test, fairer pronunciation feedback, and much less pressure on your memory and your SSD.

### Added

- **Large version for Macs with 24 GB or more.** It uses the Qwen3.5 9B teacher, and steps down to the 4B when memory is short.
- **Your plan.** The level test now decides what you study. The plan starts with your weakest skill, changes focus every 3 lessons, and tells you why.
- **Plan and lessons written by the local teacher.** They come from your scores and your own mistakes. The twelve ready-made lessons are now only a backup.
- **Checks before a lesson is saved.** Wrong translations, phrases that are not in the dialogue and grammar examples that do not show the rule are removed or written again.
- **The teacher in use is always visible.** Before a call or a test, one line says which teacher will answer, and which app to close to get a better one. The app moves up by itself when memory is free, never during a call, a lesson or a test.
- Automatic tests on GitHub for every pull request, and this changelog.

### Changed

- The app always leaves about 10% of the memory free for macOS and your other apps.
- The performance bar shows the memory that is really free. It also tells old swap from swap that is growing now.
- The level test records which teacher judged it, and warns you when only the smallest one fits, because that one is too generous.
- The test, the lessons and the calls prepare the next sound in advance, so you wait less.
- The transcriber is now the compressed Whisper in every version: 0.5 GB instead of 1.6 GB.
- **Pronunciation feedback in normal letters**, without phonetic symbols: "Say teemz. You said timz." Only the letters with the wrong sound are marked.
- **Three answers instead of two.** When the app is not sure about a sound, it asks for one more try, and nothing is counted as a mistake.

### Fixed

- The app could push other apps into swap: about 2 GB in one test. It counted memory that other apps were still using as free.
- A finished level test could be lost when no teacher fitted in memory. The answers now stay saved, and the result comes when there is room.
- Right sounds were often marked as wrong. In tests with synthetic voices, a correct "th" was red 34% of the time, and now less than 1%.
- "Hear the word" added a small sound before single words, like "a three".
- "Listen" on the Pronunciation page used the light voice even when there was memory for the natural one.
- The app could keep running, and keep its memory, after it was stopped with a page still open.

### Known limits

- Everything was tested on one Mac with 24 GB, and the pronunciation limits come from synthetic voices.
- The app misses some real mistakes, mainly "bad" said like "bed", and close to half of the wrong "th" sounds.
- In the last measure, the 4B teacher wrote 9 of 10 lessons. When it cannot, you get a ready-made one. A written lesson can still have a mistake.

## [1.1.0] - 2026-12-31

The app was rebuilt from zero as a full teacher.

### Added

- **Live voice call** with an open microphone. You can interrupt the teacher, and the teacher can politely stop you when a mistake comes back.
- **Corrections during the conversation**, with the reason, and explanations in Portuguese by a separate voice.
- **Level test** with questions, writing, pronunciation and an interview. The level moves only with weeks of evidence, or with a new test.
- **Lessons** with listening, vocabulary, grammar, speaking and a live conversation, each with its own picture.
- **Pronunciation practice** for the sounds that are hard for Brazilians.
- **Graph memory**, so a small local model remembers what matters about you.
- **Performance bar** with memory, swap, CPU and SSD writes.
- Full and small versions, chosen by the memory of your Mac.
- One prompt to set everything up with a coding agent.

### Fixed

- A clean install failed on Python 3.12, because it picked an old version of a package.
- `start.sh` now stops with a clear message when a step fails.

## [1.0.0] - 2026-11-09

- First release: a local English tutor for Apple Silicon.

[1.3.0]: https://github.com/pauloemmanuel/local-tutor/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/pauloemmanuel/local-tutor/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/pauloemmanuel/local-tutor/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/pauloemmanuel/local-tutor/releases/tag/v1.0.0
