"""The Markdown files in ~/english: the only memory of the tutor. Other tools read and write them too."""

import json
import os
import re
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(os.environ.get("ENGLISH_DIR", Path.home() / "english"))
MISTAKE_TYPES = ["missing-subject", "missing-word", "wrong-word", "portuguese-word", "verb-tense", "verb-form",
                 "article", "preposition", "word-order", "plural", "spelling"]
MISTAKES_HEADER = """# Mistakes log

One line per mistake, newest at the end.

| Date | Type | They wrote | Correct form | Why |
|---|---|---|---|---|
"""
PRONUNCIATION_HEADER = """# Pronunciation log

One line per word, newest at the end. Sounds in IPA.

| Date | Sound | Word | Expected | Heard | Result |
|---|---|---|---|---|---|
"""
NOTES_HEADER = """# Notes about me

Short facts from the conversations, so the teacher can remember them. Delete any line you do not want.

| Date | Topic | Note |
|---|---|---|
"""
LEVEL_KEYS = ["date", "level", "listen", "words", "grammar", "speak", "talk", "event", "why"]
LEVEL_HEADER = """# My level

Measured by the tutor from lessons and conversations. From 0 to 5: 1 starts A2, 2 starts B1, 3 starts B2, 4 starts C1.

| Date | Level | Listening | Vocabulary | Grammar | Speaking | Conversation | Event | Why |
|---|---|---|---|---|---|---|---|---|
"""
COMPLETED_KEYS = ["date", "id", "title", "listen", "words", "grammar", "speak", "talk", "total"]
COMPLETED_HEADER = """# Completed lessons

Scores from 0 to 100. "-" means the step was skipped.

| Date | Lesson | Title | Listening | Vocabulary | Grammar | Speaking | Conversation | Total |
|---|---|---|---|---|---|---|---|---|
"""
PLAN_HEADER = """# My study plan

Written by the teacher ({by}) after: {made}.{focus} A new plan takes its place after 3 lessons or a new level test.

{why}

| Date | Skill | Lesson | Situation |
|---|---|---|---|
"""
_ROW = re.compile(r"^\|\s*\d{4}-\d{2}-\d{2}\s*\|")
_LESSON = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z0-9-]+)\.md$")


def _cell(value):
    return re.sub(r"\s+", " ", str(value)).replace("|", "/").strip()[:300]


def _rows(name, keys):
    path = ROOT / name
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if _ROW.match(line) and len(cells) >= len(keys):
            rows.append(dict(zip(keys, cells)))
    return rows


def _append(name, header, rows):
    if not rows:
        return
    ROOT.mkdir(parents=True, exist_ok=True)
    path = ROOT / name
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    lead = header if not text else ("" if text.endswith("\n") else "\n")
    lines = "".join("| " + " | ".join(_cell(c) for c in row) + " |\n" for row in rows)
    with path.open("a", encoding="utf-8") as out:
        out.write(lead + lines)


def mistakes():
    return _rows("mistakes.md", ["date", "type", "wrote", "correct", "why"])


def add_mistakes(items):
    today = str(date.today())
    known = {(m["date"], m["wrote"].lower()) for m in mistakes()}
    fresh = [m for m in items if (today, _cell(m["wrote"]).lower()) not in known]
    _append("mistakes.md", MISTAKES_HEADER, [(today, m["type"], m["wrote"], m["correct"], m["why"]) for m in fresh])


def pronunciation():
    return _rows("pronunciation.md", ["date", "sound", "word", "expected", "heard", "result"])


def add_pronunciation(items):
    today = str(date.today())
    _append("pronunciation.md", PRONUNCIATION_HEADER,
            [(today, i["sound"], i["word"], i["expected"], i["heard"], i["result"]) for i in items])


def notes():
    return _rows("notes.md", ["date", "topic", "note"])


def add_notes(topic, items):
    known = {n["note"].lower() for n in notes()}
    fresh = [i for i in dict.fromkeys(items) if _cell(i).lower() not in known]
    _append("notes.md", NOTES_HEADER, [(date.today(), topic or "-", i) for i in fresh])


def lessons():
    folder = ROOT / "lessons"
    found = []
    for path in sorted(folder.glob("*.md"), reverse=True) if folder.exists() else []:
        match = _LESSON.match(path.name)
        if match:
            first = path.read_text(encoding="utf-8").split("\n", 1)[0]
            found.append({"name": path.name, "date": match[1], "type": match[2], "title": first.lstrip("# ").strip(),
                          "changed": path.stat().st_mtime})
    return found


def lesson(name):
    """Text of a lesson, or None. The strict name keeps requests inside the folder."""
    path = ROOT / "lessons" / name
    return path.read_text(encoding="utf-8") if _LESSON.match(name) and path.exists() else None


def level_rows():
    return _rows("level.md", LEVEL_KEYS)


def add_level(level, skills, event, why):
    values = [f"{skills[s]:.2f}" for s in LEVEL_KEYS[2:7]]
    _append("level.md", LEVEL_HEADER, [(date.today(), level, *values, event, why)])


def live_level(level, skills, why):
    """Replace today's live line, or start a new one after any other event."""
    rows = level_rows()
    count = 1
    if rows and rows[-1]["date"] == str(date.today()) and rows[-1]["event"].startswith("live "):
        count += int(rows[-1]["event"][5:])
        path = ROOT / "level.md"
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        last = max(i for i, line in enumerate(lines) if _ROW.match(line))
        draft = path.with_suffix(".tmp")
        draft.write_text("".join(lines[:last] + lines[last + 1:]), encoding="utf-8")
        draft.replace(path)
    add_level(level, skills, f"live {count}", why)


def completed():
    return _rows("completed.md", COMPLETED_KEYS)


def add_completed(lesson, scores):
    known = [s for s in scores.values() if s is not None]
    total = round(sum(known) / len(known)) if known else 0
    cells = ["-" if scores.get(s) is None else scores[s] for s in LEVEL_KEYS[2:7]]
    _append("completed.md", COMPLETED_HEADER, [(date.today(), lesson["id"], lesson["title"], *cells, total)])
    return total


def personal_lessons():
    """Course lessons written by the local teacher, oldest first."""
    folder, found = ROOT / "course", []
    for path in sorted(folder.glob("*.json")) if folder.exists() else []:
        try:
            lesson = json.loads(path.read_text(encoding="utf-8"))
            if lesson["id"] == path.stem and lesson["dialogue"] and lesson["title"]:
                found.append(lesson)
        except (ValueError, KeyError, TypeError):
            continue  # half-written or edited by hand
    return found


def save_personal(lesson):
    folder = ROOT / "course"
    folder.mkdir(parents=True, exist_ok=True)
    number = 1
    while (folder / f"personal-{number:03d}.json").exists():
        number += 1
    lesson = {**lesson, "id": f"personal-{number:03d}", "created": str(date.today())}
    path = folder / f"{lesson['id']}.json"
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(lesson, ensure_ascii=False, indent=1), encoding="utf-8")
    draft.rename(path)
    return lesson["id"]


def replace_personal(lesson):
    """The new text of a personal lesson. The old one stays until the new one is complete."""
    path = ROOT / "course" / f"{lesson['id']}.json"
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(lesson, ensure_ascii=False, indent=1), encoding="utf-8")
    draft.replace(path)
    return lesson["id"]


def set_personal(id, **more):
    """Add something to the file of a personal lesson, such as its picture."""
    replace_personal({**next(l for l in personal_lessons() if l["id"] == id), **more})


def study_plan():
    """The plan written by the teacher, or None. The rules about it are in study.py."""
    path = ROOT / "study-plan.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    head = re.search(r"^Written by the teacher \((.*?)\) after: (test (\d+), lesson \d+)\.(?: Focus: (.*?)\.)?.*\n+(.+)$", text, re.M)
    rows = _rows("study-plan.md", ["date", "skill", "title", "situation"])
    return {"by": head[1], "made": head[2], "test": int(head[3]), "focus": head[4] or "", "why": head[5].strip(), "steps": rows} if head and rows else None


def save_study_plan(made, by, why, steps, focus=""):
    ROOT.mkdir(parents=True, exist_ok=True)
    path = ROOT / "study-plan.md"
    draft = path.with_suffix(".tmp")
    rows = "".join(f"| {date.today()} | {_cell(s['skill'])} | {_cell(s['title'])} | {_cell(s['situation'])} |\n" for s in steps)
    draft.write_text(PLAN_HEADER.format(by=by, made=made, focus=f" Focus: {focus}." if focus else "", why=" ".join(why.split())) + rows, encoding="utf-8")
    draft.replace(path)


def last_test():
    """What the last level test asked: question numbers and the text of the tasks."""
    try:
        seen = json.loads((ROOT / "last-test.json").read_text(encoding="utf-8"))["seen"]
        return seen if isinstance(seen, list) else []
    except (OSError, ValueError, KeyError, TypeError):
        return []  # no test yet, or edited by hand


def save_last_test(seen):
    ROOT.mkdir(parents=True, exist_ok=True)
    path = ROOT / "last-test.json"
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps({"date": str(date.today()), "seen": seen}, ensure_ascii=False), encoding="utf-8")
    draft.replace(path)


def frequent_mistake():
    """The mistake type that shows up most in the last 30 lines, skipping the subject of the last two personal lessons."""
    done = {lesson.get("kind") for lesson in personal_lessons()[-2:]}
    count = Counter(m["type"] for m in mistakes()[-30:] if m["type"] in MISTAKE_TYPES and m["type"] not in done)
    return count.most_common(1)[0][0] if count else None


def fingerprint():
    files = [ROOT / "mistakes.md", ROOT / "pronunciation.md", ROOT / "notes.md", ROOT / "level.md", ROOT / "completed.md", ROOT / "study-plan.md",
             *(ROOT / "course").glob("*.json"), *(ROOT / "lessons").glob("*.md")]
    return tuple((str(f), f.stat().st_mtime_ns) for f in sorted(files) if f.exists())
