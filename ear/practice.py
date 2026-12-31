"""Read and repeat: say a sentence, see the sounds to fix, listen, try again.

    ear/.venv/bin/python ear/practice.py                 one round
    ear/.venv/bin/python ear/practice.py --sound th      train one sound
    ear/.venv/bin/python ear/practice.py --file a.wav --text "The ship is big."
"""

import argparse
import os
import random
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # the model is already here: never call the network

from sentences import SENTENCES

LOG = Path(os.environ.get("ENGLISH_DIR", Path.home() / "english")) / "pronunciation.md"
HEADER = """# Pronunciation log

One line per word, newest at the end. Sounds in IPA.

| Date | Sound | Word | Expected | Heard | Result |
|---|---|---|---|---|---|
"""
TRIES = 3


def say(text, voice="Samantha", rate=150):
    subprocess.run(["say", "-v", voice, "-r", str(rate), text], check=False)


def record(path):
    input("   Press Enter and speak. ")
    process = subprocess.Popen(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "avfoundation", "-i", ":default",
         "-ar", "16000", "-ac", "1", str(path)])
    try:
        input("   Recording... press Enter to stop. ")
    finally:
        process.terminate()
        process.wait()
    return path.exists() and path.stat().st_size > 1000


def show(findings):
    for f in findings:
        print(f"   x {f.word}: expected /{f.expected}/, sounded like /{f.heard}/. {f.hint}")


def log(findings, result):
    if not findings:
        return
    LOG.parent.mkdir(parents=True, exist_ok=True)
    new = not LOG.exists()
    with LOG.open("a", encoding="utf-8") as out:
        if new:
            out.write(HEADER)
        for f in findings:
            out.write(f"| {date.today()} | {f.sound} | {f.word} | {f.expected} | {f.heard} | {result(f)} |\n")


def hardest_first():
    """Sounds ordered by how often they were still wrong lately; the others in random order."""
    sounds = random.sample(list(SENTENCES), len(SENTENCES))
    if LOG.exists():
        rows = [line.split("|") for line in LOG.read_text(encoding="utf-8").splitlines()[-60:]]
        hard = Counter(r[2].strip() for r in rows if len(r) > 6 and r[6].strip() == "still hard")
        sounds.sort(key=lambda s: -hard[s])
    return sounds


def exercise(sentence, workdir):
    import ear
    from openpronounce import load_audio

    print(f"\n   {sentence}\n")
    say(sentence)
    first, wrong = None, []
    attempt = 0
    while attempt < TRIES:
        path = Path(workdir) / "take.wav"
        path.unlink(missing_ok=True)
        if not record(path):
            sys.exit("   No audio. Allow the microphone for your terminal in System Settings > Privacy & Security.")
        waveform = load_audio(str(path))
        path.unlink()
        reasons = ear.problems(waveform, sentence)
        if reasons:
            print(f"   I could not judge that one ({'; '.join(reasons)}).")
            if input("   Enter to try again, s to skip: ").strip().lower() == "s":
                break
            continue
        attempt += 1
        wrong = [f for f in ear.listen(waveform, sentence) if f.sure]
        first = wrong if first is None else first
        if not wrong:
            print("   Good! I found no mistake in the sounds I check.")
            break
        show(wrong)
        if attempt < TRIES:
            for word in dict.fromkeys(f.word for f in wrong):
                say(word, rate=110)
            print("   Try again.")
    still = {(f.position, f.sound) for f in wrong}
    log(first or [], lambda f: "still hard" if (f.position, f.sound) in still else "fixed after retry")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sound", choices=SENTENCES)
    parser.add_argument("--count", type=int, default=5, help="sentences in the round (default 5)")
    parser.add_argument("--file", help="judge a recording instead of the microphone (nothing is logged)")
    parser.add_argument("--text", help="the sentence in --file")
    args = parser.parse_args()

    if args.file:
        if not args.text:
            parser.error("--file needs --text")
        import ear
        from openpronounce import load_audio

        waveform = load_audio(args.file)
        reasons = ear.problems(waveform, args.text)
        if reasons:
            print(f"Cannot judge: {'; '.join(reasons)}")
            return 2
        wrong = [f for f in ear.listen(waveform, args.text) if f.sure]
        show(wrong)
        print(f"{len(wrong)} mistake(s) found.")
        return 0

    if args.sound:
        picked = random.sample(SENTENCES[args.sound], min(args.count, len(SENTENCES[args.sound])))
    else:
        picked = [random.choice(SENTENCES[s]) for s in hardest_first()[:args.count]]
    try:
        with tempfile.TemporaryDirectory() as workdir:
            for sentence in picked:
                exercise(sentence, workdir)
    except (KeyboardInterrupt, EOFError):
        print()
    print(f"\n   Done. Your log: {LOG}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
