"""The study plan: what the student trains now, and why.

The rules are here: the focus comes from the last level test and follows the results. level.md already has the five skills at
the test and after each lesson, so the same files always give the same focus. The words and the lessons come from the teacher
(teacher.write_plan), and stay in study-plan.md.
"""

from collections import Counter

import store
from level import LEVELS, SKILLS, name

NAMES = {"listen": "listening", "words": "vocabulary", "grammar": "grammar", "speak": "speaking", "talk": "conversation"}
CLOSE = 0.4  # skills closer than this are balanced
KEEP = 3  # lessons with one focus. Then another weak skill has its turn, and the scores decide again


def _focus(skills, level, old=""):
    """The weakest skill, or "" when they are close to each other. ``old`` had its turn: it stays only when every other
    skill is already at the next level."""
    order = sorted(SKILLS, key=lambda s: skills[s])
    if round(skills[order[-1]] - skills[order[0]], 2) < CLOSE:
        return ""
    return next((s for s in order if s != old and skills[s] < LEVELS.index(level) + 1), order[0]) if old else order[0]


def _place(skills, skill):
    """How weak a skill is, in words."""
    behind = sum(skills[s] < skills[skill] for s in SKILLS)
    return ("weakest", "second weakest")[behind] if behind < 2 else "next weak"


def _change(old, new, now, lessons):
    """One sentence about why the focus is another one."""
    if not new:
        return f"{lessons} lessons on {NAMES[old]} done. Your skills are close to each other now, so the plan is balanced."
    if not old:
        return f"The plan was balanced, and now the focus is {NAMES[new]}, because it is behind the others."
    return f"{lessons} lessons on {NAMES[old]} done, now {NAMES[new]}, your {_place(now, new)} skill."


def plan(skills, level, mistakes, completed):
    """The focus of the study. ``skills`` are the values at the level test, ``completed`` the values after each lesson
    since then, with the "level" of that day, ``mistakes`` the lines of the mistakes log. ``focus`` is "" in a balanced plan."""
    focus, seen, looked, changed, turn = _focus(skills, level), skills, 0, "", 0
    for at in range(KEEP, len(completed) + 1, KEEP):
        seen, looked, turn = completed[at - 1], at, turn + KEEP
        new = _focus(seen, seen.get("level", level), focus)
        changed = _change(focus, new, seen, turn) if new != focus else ""
        if new != focus:
            focus, turn = new, 0
    count = Counter(m["type"] for m in mistakes[-30:] if m["type"] in store.MISTAKE_TYPES)
    often = [kind.replace("-", " ") for kind, _ in count.most_common(3)]
    others = sorted((s for s in SKILLS if s != focus), key=lambda s: seen[s])
    # The second is the skill of the next turn, so the lessons written ahead still fit when the turn comes.
    second = _focus(seen, seen.get("level", level), focus) if focus else "grammar" if often else ""
    if focus and second == focus:
        second = "grammar" if often and focus != "grammar" else others[0]
    when = f"After {looked} lessons" if looked else "In the level test"
    if focus:
        best = others[-1]
        why = (f"{when}, {NAMES[focus]} was your {_place(seen, focus)} skill: {seen[focus]:.1f} of 5 ({name(seen[focus])}). Your level is {level}, "
               f"and your strongest skill is {NAMES[best]}: {seen[best]:.1f} of 5 ({name(seen[best])}).")
        trains = [focus] * KEEP + [second] * KEEP
    else:
        why = f"{when}, your five skills were close to each other, so you train all of them."
        trains = [*others, second or others[0]]
    return {"focus": focus, "second": second, "why": why, "changed": changed, "often": often, "trains": trains, "looked": looked,
            "level": level, "scores": {s: seen[s] for s in SKILLS}}


def current():
    """The plan of today, or None before the first level test."""
    rows = store.level_rows()
    if not rows:
        return None
    tests = [i for i, r in enumerate(rows) if r["event"] == "test"]
    start = tests[-1] if tests else 0
    values = lambda row: {**{s: float(row[s]) for s in SKILLS}, "level": row["level"]}
    made = plan(values(rows[start]), rows[-1]["level"], store.mistakes(), [values(r) for r in rows[start + 1:] if r["event"] == "lesson"])
    if len(tests) > 1 and not any(r["event"] == "lesson" for r in rows[start:]):
        made["changed"] = "You took the level test again, so this is a new plan."
    return {**made, "test": len(tests), "made": f"test {len(tests)}, lesson {made['looked']}"}


def focus_text(focus, second):
    """For the file: a short plan does not show its focus by its lines."""
    return f"{NAMES[focus]}, then {NAMES[second]}" if focus else "balanced"


def saved():
    """The plan that the teacher wrote, or None. ``made`` says when: it is old when current() has another one."""
    found = store.study_plan()
    if not found:
        return None
    skills = {name: s for s, name in NAMES.items()}
    steps = [{**row, "skill": skills.get(row["skill"], "")} for row in found["steps"]]
    known = {focus_text(f, s): (f, s) for f in SKILLS for s in SKILLS} | {"balanced": ("", "")}
    said = known.get(found["focus"])
    if not (KEEP if said else 2 * KEEP) <= len(steps) <= 2 * KEEP or not all(s["skill"] and s["situation"] for s in steps):
        return None  # edited by hand
    if said:
        return {**found, "steps": steps, "focus": said[0], "second": said[1]}
    # From before the file said it.
    turns = [{s["skill"] for s in steps[:KEEP]}, {s["skill"] for s in steps[KEEP:]}]
    focus, second = (t.pop() if len(t) == 1 else "" for t in turns)
    return {**found, "steps": steps, "focus": focus, "second": second if focus else ""}


def rank(trains, focus="", second=""):
    """How well something that trains these skills fits the plan: the smallest is the best. Equal in a balanced plan."""
    if not focus:
        return 0
    if focus in trains:
        return trains.index(focus)
    return len(SKILLS) + (trains.index(second) if second in trains else len(SKILLS))
