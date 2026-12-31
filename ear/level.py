"""The student's level, earned by evidence and never chosen.

Each skill has a value from 0 to 5: 1 is the start of A2, 2 of B1, 3 of B2, 4 of C1. Every result moves it like a
chess rating, all the time: lessons move it most, and every message or pronunciation try moves it a little.
A good score on a lesson above your level moves it a lot, an easy lesson almost nothing, and a bad
score on an easy one moves it down. The level shown is steady: it changes only when the average crosses a line, no skill
is far behind, AND there are weeks of evidence since the last test or change. A few good lessons never change it.
The student can also take the full test again: the questions are drawn from a bigger bank each time.
"""

import math
from datetime import date

import store

SKILLS = ["listen", "words", "grammar", "speak", "talk"]
LEVELS = ["A1", "A2", "B1", "B2", "C1"]
WEIGHT = {"listen": 1, "words": 1, "grammar": 1, "speak": 1, "talk": 2}  # real conversation counts double
MERIT_POINTS = 8
SIGNALS_PER_POINT = 25
MAX_LIVE_POINTS = 4  # at least half of the evidence comes from full lessons
MIN_DAYS = 14
MARGIN = 0.15  # going down needs a clear drop


def name(value):
    return LEVELS[max(0, min(4, int(value)))]


def middle(level):
    return LEVELS.index(level) + 0.5


def expected(value, difficulty):
    """Score (0-1) that somebody at ``value`` should get on ``difficulty``: 75% on their own level."""
    return 1 / (1 + math.exp(-1.6 * (value - difficulty) - 1.1))


def update(value, difficulty, score, step=0.2):
    return max(0.0, min(4.99, value + step * (score - expected(value, difficulty))))


def average(skills):
    return sum(skills[s] * WEIGHT[s] for s in SKILLS) / sum(WEIGHT.values())


def current():
    rows = store.level_rows()
    if not rows:
        return None
    last = rows[-1]
    return {"level": last["level"], "skills": {s: float(last[s]) for s in SKILLS}}


def _merit(rows):
    """Evidence since the last change: one point per lesson, one per 25 live signals."""
    lessons = signals = 0
    for row in reversed(rows):
        if row["event"] in ("up", "down", "test"):
            break
        if row["event"] == "lesson":
            lessons += 1
        elif row["event"].startswith("live "):
            signals += int(row["event"][5:])
    return lessons + min(MAX_LIVE_POINTS, signals // SIGNALS_PER_POINT)


def _days(rows):
    """Days since the last test or change of level."""
    start = next((r["date"] for r in reversed(rows) if r["event"] in ("up", "down", "test")), None)
    return (date.today() - date.fromisoformat(start)).days if start else 0


def _decide(old, skills):
    """Change the level when it is deserved."""
    rows = store.level_rows()
    mean, index = average(skills), LEVELS.index(old)
    if _merit(rows) < MERIT_POINTS or _days(rows) < MIN_DAYS:
        return
    if index < 4 and mean >= index + 1:
        weakest = min(SKILLS, key=lambda s: skills[s])
        if skills[weakest] >= index + 0.4:
            store.add_level(LEVELS[index + 1], skills, "up", f"Earned: your average skill reached {LEVELS[index + 1]} and stayed consistent")
    elif index > 0 and mean < index - MARGIN:
        store.add_level(LEVELS[index - 1], skills, "down", "Recent work was too hard: a step back to build a stronger base")


def _quiz(answers, questions, skill):
    """0.5 (nothing right) to 4.5 (all right). Two questions per level: one right is half a level, and a level with none
    right ends the climb, so lucky answers on hard questions do not count."""
    value = 0.5
    for at in ("A2", "B1", "B2", "C1"):
        right = sum(answers.get(i) == q["answer"] for i, q in enumerate(questions) if q["skill"] == skill and q["level"] == at)
        if not right:
            break
        value += min(right, 2) / 2
    return value


def _mix(*parts):
    """Weighted average of (value, weight), without the parts that were not measured."""
    known = [(v, w) for v, w in parts if v is not None]
    return sum(v * w for v, w in known) / sum(w for _, w in known)


def place(answers, questions, writing=None, speaking=None, pace=None, sounds=None, judge=""):
    """The level from a full test. ``answers`` maps question number to chosen option. ``writing`` and ``speaking`` are the
    teacher's CEFR estimates (0-5), ``pace`` is words per minute, ``sounds`` the pronunciation mistakes per sentence read,
    ``judge`` the teacher that read the texts: a small one can be more generous."""
    quiz = {skill: _quiz(answers, questions, skill) for skill in ("listen", "words", "grammar")}
    base = sum(quiz.values()) / 3
    if speaking is not None and pace is not None and pace < 70:
        speaking -= 0.5  # right sentences with long pauses are not fluent yet
    clear = None if not sounds else max(1.0, 4.5 - 0.9 * sum(sounds) / len(sounds))
    skills = {
        "listen": quiz["listen"],
        "words": _mix((quiz["words"], 6), (writing, 2), (speaking, 2)),
        "grammar": _mix((quiz["grammar"], 5), (writing, 3), (speaking, 2)),
        "talk": _mix((speaking, 1)) if speaking is not None else _mix((base, 1), (writing, 1)),
    }
    skills["speak"] = _mix((clear, 1), (skills["talk"], 1))
    skills = {s: max(0.0, min(4.9, v)) for s, v in skills.items()}
    done = [n for n, v in (("writing", writing), ("speaking", speaking), ("pronunciation", clear)) if v is not None]
    store.add_level(name(average(skills)), skills, "test", "Level test: " + ", ".join(["questions", *done]) + (f". Judged by the {judge} teacher" if judge else ""))
    return current()


def after_lesson(lesson, scores):
    now = current()
    if not now:
        return
    skills = dict(now["skills"])
    for skill, score in scores.items():
        if skill in skills and score is not None:
            skills[skill] = update(skills[skill], middle(lesson["level"]), score / 100)
    store.add_level(now["level"], skills, "lesson", f"Lesson: {lesson['title']}")
    _decide(now["level"], skills)


def _live(skills, now, why):
    """Constant small updates share one line per day, so the file stays readable."""
    store.live_level(now["level"], skills, why)
    _decide(now["level"], skills)


def after_message(words, mistakes):
    """Every message counts a little for grammar. It is measured against the complexity of how the student talks,
    so a hundred perfect but easy sentences do not lift the level."""
    now = current()
    if not now or words < 6:
        return
    skills = dict(now["skills"])
    score = max(0.0, 1 - 4 * mistakes / words)
    skills["grammar"] = update(skills["grammar"], min(skills["grammar"], skills["talk"]), score, step=0.02)
    ceiling = max(now["skills"]["grammar"], skills["talk"] + 0.5)
    skills["grammar"] = min(skills["grammar"], ceiling)
    _live(skills, now, "Conversation and practice")


def after_pronunciation(findings):
    now = current()
    if not now:
        return
    skills = dict(now["skills"])
    skills["speak"] = update(skills["speak"], middle("B1"), max(0.0, 1 - 0.35 * findings), step=0.02)
    _live(skills, now, "Conversation and practice")


def after_talk(estimate, why):
    """The teacher's estimate of how the student really speaks."""
    now = current()
    if not now:
        return
    skills = dict(now["skills"])
    skills["talk"] += 0.05 * (estimate - skills["talk"])
    _live(skills, now, why)


def summary():
    now = current()
    if not now:
        return None
    rows, index = store.level_rows(), LEVELS.index(now["level"])
    mean, top = average(now["skills"]), index == 4
    left = max(0, MERIT_POINTS - _merit(rows))
    weakest = min(SKILLS, key=lambda s: now["skills"][s])
    names = {"listen": "listening", "words": "vocabulary", "grammar": "grammar", "speak": "speaking", "talk": "conversation"}
    needs = []
    if left:
        needs.append(f"{left} more lesson{'s' if left > 1 else ''}")
    if (days := MIN_DAYS - _days(rows)) > 0:
        needs.append(f"{days} more day{'s' if days > 1 else ''} of practice")
    if mean < index + 1:
        needs.append(f"higher scores, mainly in {names[weakest]}")
    elif now["skills"][weakest] < index + 0.4:
        needs.append(f"stronger {names[weakest]}")
    return {
        "level": now["level"], "next": None if top else LEVELS[index + 1],
        "progress": 100 if top else round(100 * max(0, min(1, mean - index))),
        "needs": "You are at the top level of this course." if top else "To move up: " + (", ".join(needs) or "finish the next lesson") + ".",
        "skills": {s: {"level": name(v), "value": round(v, 2)} for s, v in now["skills"].items()},
        "today": next((r["why"] for r in reversed(rows) if r["event"].startswith("live ")), ""),
        "history": [{"date": r["date"], "level": r["level"], "why": r["why"]} for r in reversed(rows) if r["event"] in ("test", "up", "down")],
    }
