"""Quick checks without loading any model: ear/.venv/bin/python -m unittest discover -s ear"""

import asyncio
import importlib.util
import json
import os
import random
import re
import sys
import tempfile
import threading
import time
import unittest
import wave
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

os.environ["ENGLISH_DIR"] = tempfile.mkdtemp()
os.environ["TUTOR_SIZE"] = "full"  # the same tests on every Mac
os.environ.pop("TUTOR_MODEL", None)

import numpy as np

import course
import check_practice
import download
import last_practice
import letters
import level
import memory
import models
import picture
import respell
import store
import study
import teacher
import voice

MISTAKE = {"type": "article", "wrote": "a icon", "correct": "an icon", "why": "Vowel | sound"}


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(store, "ROOT", Path(folder.name))
        patch.start()
        self.addCleanup(patch.stop)

    def test_mistakes_are_appended_and_old_lines_stay(self):
        old = store.MISTAKES_HEADER + "| 2026-12-01 | plural | two car | two cars | More than one. |"
        (store.ROOT / "mistakes.md").write_text(old)
        store.add_mistakes([MISTAKE])
        store.add_mistakes([MISTAKE])  # the same mistake on the same day counts once
        text = (store.ROOT / "mistakes.md").read_text()
        self.assertTrue(text.startswith(old + "\n"))
        self.assertEqual([m["wrote"] for m in store.mistakes()], ["two car", "a icon"])
        self.assertEqual(store.mistakes()[1]["why"], "Vowel / sound")

    def test_lesson_names_cannot_leave_the_folder(self):
        (store.ROOT / "secret.md").write_text("x")
        for name in ("../secret.md", "..%2Fsecret.md", "/etc/passwd", "secret.md"):
            self.assertIsNone(store.lesson(name))

    def test_personal_lessons_survive_bad_files(self):
        base = {"title": "T", "dialogue": [{"who": "you", "text": "Hi"}], "topic": "x", "kind": "article"}
        self.assertEqual([store.save_personal(base), store.save_personal(base)], ["personal-001", "personal-002"])
        (store.ROOT / "course" / "personal-003.json").write_text("{half")
        self.assertEqual([l["id"] for l in store.personal_lessons()], ["personal-001", "personal-002"])


LESSON = {"title": "Lost luggage", "situation": "Your bag did not arrive.", "dialogue": [{"who": "you", "text": "Hi"}],
          "topic": "a hotel booking", "kind": "article", "level": "B1", "minutes": 15}
SCENE = {"layout": "talk", "people": [{"role": "engineer", "mood": "talk"}, {"role": "manager", "mood": "flat"}],
         "props": ["lock", "server"], "tone": "purple", "bubble": "question"}


class Pictures(Files):
    """The teacher chooses from fixed lists, and every lesson has a picture that the page can draw."""

    def test_the_page_knows_the_same_names(self):
        page = (Path(__file__).parent.parent / "src/components/picture.jsx").read_text()
        block = lambda name: re.search(rf"const {name} = {{(.*?)^}};", page, re.S | re.M)[1]
        for name, names in (("PROPS", picture.PROPS), ("SYMBOLS", picture.SYMBOLS), ("LAYOUTS", picture.LAYOUTS)):
            self.assertEqual(sorted(re.findall(r"^  (\w+)[:(]", block(name), re.M)), sorted(names))
        self.assertEqual(sorted(re.findall(r"(\w+): '", re.search(r"TONES = {(.*?)}", page)[1])), sorted(picture.TONES))

    def test_small_errors_are_repaired(self):
        people = [{"role": "king", "mood": 3}, "x", {"role": "client", "mood": "flat"}, {"role": "client", "mood": "flat"}]
        fixed = picture.scene({"layout": "talk", "people": people, "props": ["dragon", "lock", "lock", ["bug"]], "tone": "gold", "bubble": None})
        self.assertEqual(fixed, {"layout": "talk", "people": [{"role": "colleague", "mood": "smile"}, {"role": "client", "mood": "flat"}],
                                 "props": ["lock"], "tone": "blue", "bubble": ""})
        self.assertEqual(len(picture.scene({**SCENE, "layout": "table", "people": SCENE["people"][:1]})["people"]), 2)

    def test_wrong_answers_are_refused(self):
        for change in ({"layout": "beach"}, {"layout": ["talk"]}, {"people": []}, {"people": "two"}, {"props": []}, {"props": ["dragon"]}, {"props": None}):
            with self.assertRaises(ValueError):
                picture.scene({**SCENE, **change})
        for answer in (None, [], "talk", {}):
            with self.assertRaises(ValueError):
                picture.scene(answer)

    def test_any_scene_gets_different_people(self):
        chance = random.Random(1)
        before = []
        for i in range(400):
            layout = chance.choice(list(picture.LAYOUTS))
            made = picture.dress(picture.scene({
                "layout": layout, "people": [{"role": chance.choice(picture.ROLES), "mood": "talk"} for _ in range(chance.randint(1, 4))],
                "props": chance.sample(list(picture.PROPS), chance.randint(1, 3)), "tone": chance.choice(picture.TONES), "bubble": ""}), i, before)
            self.assertTrue(picture.valid(made))
            for key in ("skin", "top"):
                self.assertEqual(len({p[key] for p in made["people"]}), len(made["people"]))
            before.append(made)
        shown = Counter((p["skin"], p["hair"], p["style"], p["extra"]) for m in before for p in m["people"])
        self.assertEqual(len(shown), len(picture.PEOPLE))

    def test_the_teacher_sees_a_short_list_close_to_the_lesson(self):
        for title, thing in (("A visit to the dentist", "tooth"), ("A guitar class", "guitar"), ("Barbecue with the team", "grill"),
                             ("Your drone project", "drone"), ("A baby on a video call", "stroller"), ("A soccer game", "ball")):
            things, close = picture._choices({"title": title})
            self.assertIn(thing, close[:3])
            self.assertEqual(len(set(things)), 20)
            self.assertIn(thing, picture.fallback({"title": title})["props"])

    def test_the_big_thing_is_the_closest_to_the_lesson(self):
        plan = lambda *props: {**SCENE, "props": list(props)}
        self.assertEqual(picture.scene(plan("baby", "Soccer ball", "ghost"))["props"], ["stroller", "ball"])
        hotel = {"title": "A problem with the hotel booking", "situation": "They cannot find your reservation."}
        self.assertEqual(picture._sharpen(plan("document", "key"), hotel)["props"], ["bed", "key", "document"])
        self.assertEqual(picture._sharpen(plan("laptop", "coffee"), {"title": "Hello"})["props"], ["laptop", "coffee"])
        shirt = {"title": "Return a shirt", "situation": "It is too small, and you want another size."}
        self.assertEqual(picture._sharpen(plan("airplane", "suitcase", "shirt"), shirt)["props"], ["shirt"])  # copied from an example

    def test_notes_help_the_picture_without_private_details(self):
        store.add_notes("weekend", ["Plays guitar with Ana every weekend", "Sees a doctor about his guitar arm", "Has a dog",
                                    "Guitar teacher lives at 12 Main Street"])
        kept = picture._interests({"title": "A guitar class"})
        self.assertIn("Plays guitar with every weekend", kept)
        self.assertLessEqual(len(kept), 2)
        self.assertNotRegex(" ".join(kept), "Ana|doctor|12|Main|dog")
        self.assertEqual(picture._interests({"title": "Plan a migration"}), [])

    def test_edited_pictures_are_not_sent_to_the_page(self):
        good = picture.dress(SCENE, 1)
        self.assertTrue(picture.valid(json.loads(json.dumps(good))))
        for bad in (None, 3, [], {}, SCENE, {**good, "props": ["dragon"]}, {**good, "people": good["people"] * 3}, {**good, "tone": {}},
                    {**good, "people": [{**good["people"][0], "skin": "green"}, good["people"][1]]}):
            self.assertFalse(picture.valid(bad), bad)

    def test_keywords_when_the_answer_is_bad(self):
        for topic in ["a one-on-one meeting with your manager about your career goals", "planning a migration with the infrastructure team", "", "a dinner", "my flight was cancelled", "xyz"]:
            plan = picture.fallback({"topic": topic, "title": "T", "situation": ""})
            self.assertEqual((picture.scene(plan), picture.fallback({"topic": topic, "title": "T", "situation": ""})), (plan, plan))
        self.assertEqual(picture.fallback({"title": "A problem with the hotel booking"})["props"][0], "bed")
        for answer in ({"layout": "beach"}, ValueError("no JSON"), RuntimeError("model")):
            with mock.patch.object(teacher, "_json", side_effect=[answer]), mock.patch("builtins.print"):
                self.assertTrue(picture.valid(picture.create(LESSON)))

    def write(self, **json_mock):
        import server

        seen = []

        def answer(*_, **__):  # the lesson is on the disk now, but the page must not see it
            seen.append([len(store.personal_lessons()), sum(s["personal"] for s in server._stops())])
            return SCENE

        async def here(_, function, *args):
            return function(*args)
        with mock.patch.object(server, "_on_writer", lambda *what: here("teacher", *what)), mock.patch.object(teacher, "_json", side_effect=json_mock.get("fails") or answer), \
                mock.patch.object(teacher, "write_course_lesson", lambda *_: store.save_personal(LESSON)), mock.patch("builtins.print"):
            id = asyncio.run(server._write_lesson("x"))
        return id, seen, next(s for s in server._stops() if s["id"] == id)

    def test_a_new_lesson_appears_with_its_picture(self):
        id, seen, stop = self.write()
        self.assertEqual(seen, [[1, 0]])
        self.assertEqual(stop["picture"]["props"], ["suitcase", "lock", "server"])
        self.assertEqual(store.personal_lessons()[0]["picture"], stop["picture"])
        _, _, other = self.write(fails=ValueError("bad"))
        self.assertEqual(other["picture"]["props"][0], "bed")
        self.assertNotEqual(other["picture"]["people"], stop["picture"]["people"])

    def test_old_lessons_get_one_picture_once(self):
        import server

        first, second = store.save_personal(LESSON), store.save_personal(LESSON)
        self.assertEqual([s["picture"] for s in server._stops() if s["personal"]], [None, None])
        with mock.patch.object(teacher, "_json", return_value=SCENE) as asked:
            with mock.patch.dict(server.status, teacher="asleep"):
                server._draw_missing()
            self.assertEqual(asked.call_count, 0)
            with mock.patch.dict(server.status, teacher="ready"):
                server._draw_missing()
                before = store.personal_lessons()[0]
                for _ in range(3):
                    server._draw_missing()
            server._draw(first)
            self.assertEqual(asked.call_count, 2)
        self.assertEqual(store.personal_lessons()[0], before)
        self.assertEqual({k: v for k, v in before.items() if k not in ("picture", "created", "id")}, LESSON)
        self.assertTrue(picture.valid(server.course_lesson(second)["picture"]))


class Study(Files):
    """The plan comes from the test, follows the results, and does not jump."""

    ANA = {"listen": 3.9, "words": 2.7, "grammar": 2.2, "speak": 2.6, "talk": 1.4}  # an invented student
    TENSES = [{**MISTAKE, "type": "verb-tense"}] * 3 + [MISTAKE]
    DIALOGUE = {"title": "T", "situation": "S",
                "dialogue": [{"who": ("other", "you")[i % 2], "text": f"Line {i}."} for i in range(12)],
                "questions": [{"question": f"Q{i}", "options": ["a", "b", "c"], "answer": 0} for i in range(6)],
                "phrases": [{"en": f"Line {i}.", "pt": f"Linha {i}."} for i in range(8)]}

    def test(self, skills=None, at="B1"):
        store.add_level(at, skills or self.ANA, "test", "Level test: questions")

    def lessons(self, *values):
        for skills in values:
            store.add_level("B1", skills, "lesson", "Lesson: T")

    def test_the_weakest_skill_is_the_focus_and_the_frequent_mistake_is_second(self):
        plan = study.plan(self.ANA, "B1", self.TENSES, [])
        self.assertEqual((plan["focus"], plan["second"], plan["changed"]), ("talk", "grammar", ""))
        self.assertIn("In the level test, conversation was your weakest skill: 1.4 of 5 (A2). Your level is B1", plan["why"])
        self.assertIn("listening: 3.9 of 5 (B2)", plan["why"])
        self.assertEqual((plan["often"], plan["trains"]), (["verb tense", "article"], ["talk"] * 3 + ["grammar"] * 3))
        weak = study.plan({**self.ANA, "grammar": 1.0}, "B1", self.TENSES, [])
        self.assertEqual((weak["focus"], weak["second"]), ("grammar", "talk"))

    def test_close_skills_make_a_balanced_plan(self):
        plan = study.plan({**dict.fromkeys(level.SKILLS, 2.5), "talk": 2.2}, "B1", [], [])
        self.assertEqual((plan["focus"], plan["second"]), ("", ""))
        self.assertEqual((plan["trains"][0], set(plan["trains"]), len(plan["trains"])), ("talk", set(level.SKILLS), 6))
        self.assertEqual(study.plan({**dict.fromkeys(level.SKILLS, 2.5), "talk": 2.1}, "B1", [], [])["focus"], "talk")

    def test_the_focus_has_turns_of_three_lessons(self):
        focus = lambda *done: study.plan(self.ANA, "B1", [], done)
        same = [self.ANA] * 9
        self.assertEqual([focus(*same[:n])["focus"] for n in range(10)], ["talk"] * 3 + ["grammar"] * 3 + ["talk"] * 3 + ["grammar"])
        self.assertEqual(focus(*same[:3])["changed"], "3 lessons on conversation done, now grammar, your second weakest skill.")
        self.assertIn("After 3 lessons, grammar was your second weakest skill: 2.2 of 5", focus(*same[:3])["why"])
        self.assertEqual(focus(*same[:6])["changed"], "3 lessons on grammar done, now conversation, your weakest skill.")
        good = {**dict.fromkeys(level.SKILLS, 3.2), "talk": 1.4}  # only one skill is below B2
        self.assertEqual([study.plan(good, "B1", [], [good] * n)["focus"] for n in (0, 3, 6)], ["talk"] * 3)
        self.assertEqual(study.plan(good, "B1", [], [good] * 3)["changed"], "")
        better = {**self.ANA, "talk": 2.9}
        self.assertEqual(focus(*[better] * 6)["focus"], "speak")  # the scores decide again
        even = dict.fromkeys(level.SKILLS, 3.0)
        self.assertEqual(focus(even, even, even)["focus"], "")
        self.assertIn("balanced", focus(even, even, even)["changed"])

    def test_a_new_level_does_not_change_the_turns_before_it(self):
        done = {**dict.fromkeys(level.SKILLS, 3.2), "talk": 1.4, "level": "B1"}
        self.assertEqual(study.plan(done, "B2", [], [done] * 3)["focus"], "talk")

    def test_the_files_give_the_plan(self):
        self.assertIsNone(study.current())
        (store.ROOT / "level.md").write_text(store.LEVEL_HEADER + "| 2026-01-02 | B1 | 3.90 | 2.70 | 2.20 | 2.60 | 1.40 | test | Level test: questions |\n"
                                             "| 2026-01-03 | B1 | 3.90 | 2.70 | 2.21 | 2.60 | 1.40 | live 7 | Conversation and practice |\n")
        self.assertEqual(study.current()["focus"], "talk")
        self.lessons(*[{**self.ANA, "talk": 2.9}] * 3)
        self.assertEqual(study.current()["focus"], "grammar")
        self.test({**self.ANA, "listen": 0.5})
        self.assertEqual((study.current()["focus"], study.current()["changed"]), ("listen", "You took the level test again, so this is a new plan."))
        self.lessons(self.ANA)
        self.assertEqual((study.current()["focus"], study.current()["changed"]), ("listen", ""))

    def test_a_starter_lesson_only_when_nothing_written_is_ready(self):
        import server

        ids = lambda: [(s["id"], s["status"]) for s in server._stops()]
        self.assertEqual(set(course.TRAINS), {l["id"] for l in course.LESSONS})
        self.assertEqual(ids(), [("intro", "current")])  # no test yet
        self.assertIsNone(server.state()["plan"])
        self.test({**self.ANA, "talk": 3.0, "listen": 1.4})
        self.assertEqual(ids(), [("mentor", "current")])  # the best one of the level for listening
        store.add_completed(course.BY_ID["mentor"], {"talk": 80})
        self.assertEqual(ids(), [("delay", "current"), ("mentor", "done")])
        store.save_personal(LESSON)
        self.assertEqual(ids(), [("mentor", "done"), ("personal-001", "current")])
        store.add_completed({"id": "personal-001", "title": "T"}, {"talk": 80})
        self.assertEqual(ids()[-1], ("personal-001", "done"))
        self.assertIn(("delay", "current"), ids())
        for l in course.LESSONS:  # everything is done and nothing is written: there is still a lesson
            store.add_completed(l, {"talk": 60 if l is course.LESSONS[1] else 80})
        self.assertEqual([s for s in ids() if s[1] != "done"], [(course.LESSONS[1]["id"], "current")])

    def write(self, focus, *answers, topic=""):
        """The lesson for this focus, and what the writer was asked."""
        asked = []

        def answer(prompt, request, *_, **__):
            if prompt == teacher.ANSWER:
                return {"answer": 0}
            if prompt == teacher.AGREE:
                return {"wrong": "", "agree": True}
            if prompt == teacher.PEOPLE:
                return {"you": "the seller", "other": "the buyer."}
            asked.append(request)
            return answers[min(len(asked), len(answers)) - 1]
        with mock.patch.object(teacher, "_json", answer), mock.patch.object(teacher, "correct", return_value=[]), \
                mock.patch.object(teacher, "_generate", return_value="A"), mock.patch.object(teacher, "_translation", lambda en, pt: (pt, "")), mock.patch.object(teacher, "write_grammar", return_value={}):
            id = teacher.write_course_lesson("B1", topic, focus)
        return next(l for l in store.personal_lessons() if l["id"] == id), asked

    def test_the_personal_lesson_trains_the_focus(self):
        size = lambda l: (len(l["dialogue"]), len(l["questions"]), len(l["phrases"]))
        for focus, wanted in (("", (8, 3, 5)), ("grammar", (8, 3, 5)), ("talk", (8, 3, 5)), ("speak", (10, 3, 5)), ("words", (8, 3, 8)), ("listen", (8, 5, 5))):
            lesson, asked = self.write(focus, self.DIALOGUE)
            self.assertEqual((size(lesson), len(asked), lesson["focus"]), (wanted, 1, focus))
            self.assertEqual("follow-up" in lesson["role"], focus == "talk")
            self.assertEqual(len(asked[0].splitlines()), 5 if focus in teacher.MORE else 4)

    def test_a_short_answer_is_tried_again_and_then_accepted(self):
        short = {**self.DIALOGUE, "phrases": self.DIALOGUE["phrases"][:4]}
        self.assertEqual(len(self.write("words", short, self.DIALOGUE)[0]["phrases"]), 8)
        lesson, asked = self.write("words", short)
        self.assertEqual((len(lesson["phrases"]), len(asked)), (4, 3))

    def test_the_two_people_are_decided_before_the_lesson(self):
        lesson, asked = self.write("talk", self.DIALOGUE, topic="Sell my car")
        self.assertIn('"you": the seller\n"other": the buyer\n', asked[0])
        self.assertTrue(lesson["role"].startswith('You are the buyer. The student is the seller. The student read this about the scene: "S" Stay in your own role'))
        self.assertTrue(lesson["role"].endswith(teacher.LONGER))
        with mock.patch.object(teacher, "_json", side_effect=ValueError("bad")):
            self.assertEqual(len(teacher._people("Sell my car")), 2)

    def test_a_free_call_asks_for_what_the_plan_needs(self):
        import server

        self.assertEqual(set(teacher.FREE), set(level.SKILLS))
        self.test()

        async def here(_, function, *args):
            return function(*args)

        def system(**more):
            with mock.patch.object(server, "on_models", here), mock.patch.object(teacher, "_best", return_value="Why is that?") as best:
                asyncio.run(server.talk(server.Talk(text="I think it is good", **more)))
            return best.call_args[0][0][0]["content"]
        self.assertIn(teacher.FREE["talk"], system())
        self.assertNotIn(teacher.FREE["talk"], system(topic="Handle a cancelled flight"))
        self.assertNotIn(teacher.FREE["talk"], system(lesson="delay"))

    def plan_facts(self, skills=None, done=(), **more):
        return {**study.plan(skills or self.ANA, "B1", self.TENSES, []), "done": [t for t, _ in done], "seen": list(done), **more}

    WHY = "Conversation is your weakest skill now, at 1.4 of 5, so we train it first. Then we work on grammar."
    WORK = [("Explain a late release", "You tell a client why the release is late, and she is not happy."),
            ("Defend your design", "You present a new design, and a senior engineer wants something simpler."),
            ("Choose a database", "You and a colleague want different databases, and you must decide today."),
            ("Report an outage", "You describe to your director what happened during the outage last night."),
            ("Plan the next quarter", "You tell your manager what the team will build in the next three months."),
            ("Compare two offers", "You ask a recruiter about two jobs, because one of them pays less.")]

    def draft(self, why=None, trains=None, work=None):
        trains = trains or ["talk"] * 3 + ["grammar"] * 3
        return {"why": why or self.WHY, "lessons": [{"skill": study.NAMES[s], "title": t, "situation": x} for s, (t, x) in zip(trains, work or self.WORK)]}

    def write_plan(self, *drafts, facts=None, wrong=()):
        """The plan or None, what was noted, and what the teacher was asked."""
        notes = []
        with mock.patch.object(teacher, "_json", side_effect=drafts) as asked, \
                mock.patch.object(teacher, "correct", lambda text: [{"wrote": w, "correct": c} for w, c in wrong if w in text]):
            try:
                plan = teacher.write_plan(facts or self.plan_facts(), notes.append)
            except RuntimeError:
                plan = None
        return plan, notes, [c[0][1] for c in asked.call_args_list]

    def test_the_teacher_writes_the_plan_from_the_measures(self):
        plan, notes, asked = self.write_plan(self.draft(), facts=self.plan_facts(done=[("Tell a story", "You tell a story at dinner.")]))
        self.assertEqual((plan["why"], notes), (self.WHY, ["attempt 1: good"]))
        self.assertEqual(plan["steps"][0], {"skill": "talk", "title": self.WORK[0][0], "situation": self.WORK[0][1]})
        for part in ("Level: B1", "conversation 1.4", "Focus: conversation. After it: grammar.", "verb tense, article", "Already done: Tell a story",
                     "in order: conversation, conversation, conversation, grammar, grammar, grammar"):
            self.assertIn(part, asked[0])
        self.assertEqual(teacher.PLAN.count(teacher.STUDENT), 1)
        self.assertIn(teacher.STUDENT, teacher.TALK)
        even = self.plan_facts({**dict.fromkeys(level.SKILLS, 2.5), "talk": 2.3})
        self.assertTrue(self.write_plan(self.draft("You are strong and even in all the skills, so we train all five.", even["trains"]), facts=even)[0])

    def test_what_is_not_true_or_not_new_is_asked_again_alone(self):
        again = lambda i, title, text: [*self.WORK[:i], (title, text), *self.WORK[i + 1:]]
        story = "You tell a story at dinner."
        reasons = {"not real: 2.4": "Your conversation is at 2.4 of 5, so we start with it now.", "not real: 3.9": "Your conversation is at 3.9 and your listening is at 1.4 of 5.",
                   "not real: C1": "We train conversation first, because you are already at C1.", "does not name": "We start with the most important thing for your work."}
        for problem, why in reasons.items():
            plan, notes, asked = self.write_plan(self.draft(why), self.draft())
            self.assertIn(problem, notes[0])
            self.assertEqual((plan["why"], [s["title"] for s in plan["steps"]], len(asked)), (self.WHY, [t for t, _ in self.WORK], 2))
            self.assertTrue(asked[1].endswith("in order: "))
        lines = {"repeated lesson: Explain a late release": again(3, "Explain a late release", "You ask a friend about something else today."),
                 "repeated lesson: Talk to a client": again(3, "Talk to a client", "You tell a client why the release is so late, and she is not happy."),
                 "repeated lesson: Tell a story": again(3, "Tell a story", "You tell a colleague about a trip to another country."),
                 "not a title": again(3, "Talk", "A meeting."), "not in English": again(3, "Fale com o time", "You e o seu chefe conversam sobre o novo projeto da empresa."),
                 "names the grammar: Plan a team": again(3, "Plan a team meeting", "You schedule a meeting, and you need to use the future continuous to describe what will happen during the event."),
                 "names the grammar: Describe": again(3, "Describe a bug report", "You write a report about a bug, and you must use the correct past tense to explain when it happened.")}
        for problem, work in lines.items():
            fourth = {"why": "", "lessons": [{"skill": "grammar", "title": "Ask for a day off", "situation": "You ask your manager for a day off, and she needs a reason."}]}
            with mock.patch.object(teacher, "is_portuguese", lambda text: "chefe" in text):
                plan, notes, asked = self.write_plan(self.draft(work=work), fourth, facts=self.plan_facts(done=[("Tell a story", story)]))
            self.assertIn(problem, notes[0])
            self.assertEqual(notes[1], "attempt 1: 5 of 6 lessons are good")
            self.assertTrue(asked[1].endswith("in order: grammar"))
            self.assertIn("Tell a story; Explain a late release; Defend your design", asked[1])
            self.assertEqual([s["title"] for s in plan["steps"]], [*(t for i, (t, _) in enumerate(self.WORK) if i != 3), "Ask for a day off"])

    def test_a_plan_from_the_good_parts_of_bad_attempts(self):
        few = lambda *numbers: {"why": "no", "lessons": [self.draft()["lessons"][i] for i in numbers]}
        plan, notes, _ = self.write_plan(few(0, 4), {"why": "x"}, ValueError("bad"), few(3, 5, 1, 2))
        self.assertEqual(({s["situation"] for s in plan["steps"]}, [s["skill"] for s in plan["steps"]]), ({x for _, x in self.WORK}, ["talk"] * 3 + ["grammar"] * 3))
        self.assertIn("conversation was your weakest skill: 1.4 of 5", plan["why"])  # no good reason: the measured one
        self.assertEqual(self.write_plan(*[few(0)] * 5)[0], None)

    def test_a_cut_answer_gives_its_complete_lessons(self):
        whole = json.dumps(self.draft(), ensure_ascii=False)
        cut = whole[:whole.index("Plan the next quarter") + 40]
        odd = whole.replace("Choose a database", 'Choose a "good" database').replace("\\", "")
        for text, titles, why in ((cut, [0, 1, 2, 3], self.WHY), (odd, [0, 1, 3, 4, 5], self.WHY), (cut[cut.index('"lessons"'):], [0, 1, 2, 3], ""), (whole[:whole.index('"lessons"')], [], self.WHY)):
            with mock.patch.object(teacher, "_generate", return_value="```json\n" + text):
                data = teacher._json("", "", 1, rescue=teacher._cut_plan)
                self.assertEqual(([l["title"] for l in data["lessons"]], data["why"]), ([self.WORK[i][0] for i in titles], why))
                self.assertRaises(ValueError, teacher._json, "", "", 1)  # only for the plan
        self.assertRaises(ValueError, teacher._cut_plan, "I can't do that")

    def test_the_live_failure_of_the_plan(self):
        """5 of 6 lessons, and then only answers that were cut, because the teacher wrote six lessons for the missing one."""
        asked = []

        def generate(*answers):
            answers = iter(answers)
            return lambda messages, tokens, _: (asked.append((messages, tokens)), next(answers))[1]
        lessons = self.draft()["lessons"]
        first = json.dumps({"why": self.WHY, "lessons": lessons[:5]})
        with mock.patch.object(teacher, "correct", return_value=[]):
            with mock.patch.object(teacher, "_generate", generate(first, json.dumps({"why": "", "lessons": [lessons[5], *lessons[:5]]})[:300])):
                self.assertEqual(len(teacher.write_plan(self.plan_facts())["steps"]), 6)
            (one, many), (two, few) = asked
            self.assertGreater(many, 2 * few)
            for messages, count, skills in ((one, "Write 6 lessons, no more.", 6), (two, "Write 1 lesson, no more.", 1)):
                self.assertIn(count, messages[-1]["content"])
                self.assertIn(count, messages[1]["content"])  # the example too
                self.assertEqual(len(json.loads(messages[2]["content"])["lessons"]), skills)

    def test_a_lesson_that_never_comes_does_not_cost_the_plan(self):
        import server

        for good, why in ((5, self.WHY), (3, self.WHY), (2, "")):
            some = {"why": self.WHY, "lessons": self.draft()["lessons"][6 - good:]}
            plan, notes, _ = self.write_plan(some, *[ValueError("cut")] * 4)
            if not why:
                self.assertIsNone(plan)
                continue
            self.assertEqual((len(plan["steps"]), all(plan["steps"]), plan["why"]), (good, True, self.WHY))
            self.test()
            rules = study.current()

            async def writer(*_):
                return plan, "4B"
            with mock.patch.object(server, "_on_writer", writer):
                asyncio.run(server._write_next("plan", rules))
            saved = study.saved()
            self.assertEqual((saved["focus"], saved["second"], len(saved["steps"])), (rules["focus"], rules["second"], good))  # also when the lessons of the focus are the missing ones
            shown = server.state()["plan"]
            self.assertEqual((len(shown["steps"]), shown["writing"], shown["focus"]), (good, "", rules["focus"]))
            self.assertEqual(server._to_write()[0], "lesson")

    def test_one_bad_line_costs_only_itself(self):
        lessons = self.draft()["lessons"]
        plan, notes, _ = self.write_plan({"lessons": [{"skill": "conversation"}, "x", *lessons]}, {"why": self.WHY, "lessons": None})
        self.assertEqual((len(plan["steps"]), plan["why"], notes[-1]), (6, self.WHY, "attempt 2: good"))

    def test_a_correction_does_not_cost_the_plan(self):
        """The corrections of the first real run: some are not needed, one breaks the form."""
        work = [("Ask a client", "You ask a client about the new screen, and he is in a hurry."), ("Present to people", "You present the numbers to a team that does not know you."), *self.WORK[2:]]
        wrong = [("1.4 of 5", "1.4 out of 5"), ("You ask", "Ask"), ("to a team", "to the team"), ("1.4 out", "1.5 out")]
        plan, notes, _ = self.write_plan(self.draft(work=work), wrong=wrong)
        self.assertEqual((notes, plan["why"]), (["attempt 1: good"], self.WHY.replace("1.4 of 5", "1.4 out of 5")))
        self.assertEqual([s["situation"] for s in plan["steps"][:2]], [work[0][1], "You present the numbers to the team that does not know you."])
        with mock.patch.object(teacher, "correct", return_value=[{"wrote": "at 1.4", "correct": "at 1.5"}]):
            self.assertEqual(teacher._corrected(self.WHY, lambda t: not teacher._why_problem(t, self.plan_facts())), self.WHY)  # the scores stay

    def test_the_plan_file_can_be_read_and_edited(self):
        self.assertIsNone(study.saved())
        steps = [{"skill": study.NAMES[s], "title": t, "situation": x} for s, (t, x) in zip(["talk"] * 3 + ["grammar"] * 3, self.WORK)]
        store.save_study_plan("test 2, lesson 3", "4B", self.WHY, steps)
        plan = study.saved()
        self.assertEqual((plan["by"], plan["made"], plan["test"], plan["why"], plan["focus"], plan["second"]), ("4B", "test 2, lesson 3", 2, self.WHY, "talk", "grammar"))
        self.assertEqual(plan["steps"][5]["situation"], self.WORK[5][1])
        path = store.ROOT / "study-plan.md"
        text = path.read_text()
        for edited in (text.replace("conversation |", "magic |"), text.replace("after: test", "x"), text.rsplit("| 2", 1)[0], ""):
            path.write_text(edited)
            self.assertIsNone(study.saved())

    def ahead(self, *drafts, quiet=True, lessons=None, review=()):
        """One look of the background work, with a teacher that writes these plans. What it wrote, in order."""
        import server

        done, drafts = [], iter(drafts)

        async def writer(function, *args):
            return function(*args)

        async def sleep(_, naps=[]):
            naps.append(1)
            if len(naps) > 1:
                raise asyncio.CancelledError

        def plan(facts, note):
            done.append("plan")
            draft = next(drafts, None)
            if not draft:
                raise RuntimeError("no plan")
            names = {n: s for s, n in study.NAMES.items()}
            return {"why": draft["why"], "steps": [{**l, "skill": names[l["skill"]]} for l in draft["lessons"]]}

        def lesson(level, topic, focus="", more=None, old=None):
            done.append(old["id"] if old else more["title"])
            if lessons:
                raise lessons
            new = {**LESSON, **(old or {}), "topic": topic, "focus": focus, "checked": True, **more}
            return store.replace_personal({**new, "title": "New"}) if old else store.save_personal(new)
        with mock.patch.multiple(server, _on_writer=writer, _quiet=lambda urgent: quiet, active=models.MIDDLE, _draw=lambda id: None, _give_back=mock.AsyncMock()), \
                mock.patch.object(server.asyncio, "sleep", sleep), mock.patch.multiple(teacher, write_plan=plan, write_course_lesson=lesson, review=lambda l: list(review)), \
                mock.patch("builtins.print"):
            with self.assertRaises(asyncio.CancelledError):
                asyncio.run(server._write_ahead())
        return done

    def finish(self, id):
        import server

        asyncio.run(server.complete(id, server.Scores(talk=80)))

    def setUp(self):
        super().setUp()
        import server

        server.tried.clear()

    def test_the_lessons_come_from_the_plan_one_ahead(self):
        import server

        self.assertEqual(self.ahead(self.draft()), [])  # no test yet
        self.test()
        self.assertEqual(server.state()["plan"]["writing"], "soon")
        self.assertEqual(self.ahead(self.draft(), quiet=False), [])
        titles = [t for t, _ in self.WORK]
        self.assertEqual(self.ahead(self.draft()), ["plan", *titles[:2]])
        now = server.state()
        self.assertEqual([(s["id"], s["status"]) for s in now["stops"]], [("personal-001", "current"), ("personal-002", "ready")])
        self.assertEqual([s["status"] for s in now["plan"]["steps"]], ["current", "ready"] + ["planned"] * 4)
        self.assertEqual((now["plan"]["why"], now["plan"]["writing"], now["plan"]["focus"]), (self.WHY, "", "talk"))
        self.assertEqual((store.personal_lessons()[0]["teacher"], study.saved()["by"]), ("4B", "4B"))
        self.assertEqual(self.ahead(), [])
        self.finish("personal-001")
        self.assertEqual(self.ahead(), [titles[2]])
        self.finish("personal-002")
        self.assertEqual(self.ahead(), [titles[3]])
        self.finish("personal-003")  # three lessons: a new plan, and the lesson written ahead comes first
        other = [(f"New {t}", f"You {i} {'abcdef'[i] * 5} {'ghijkl'[i] * 5} today.") for i, (t, _) in enumerate(self.WORK)]
        self.assertEqual(self.ahead(self.draft(trains=["grammar"] * 3 + ["talk"] * 3, work=other)), ["plan", other[0][0]])
        plan = server.state()["plan"]
        self.assertEqual([(s["id"], s["status"]) for s in plan["steps"][:3]], [("personal-004", "current"), ("personal-005", "ready"), (None, "planned")])
        self.assertEqual((plan["focus"], plan["changed"][:31]), ("grammar", "3 lessons on conversation done,"))

    def test_a_plan_that_fails_leaves_the_old_one_until_the_next_lesson(self):
        import server

        self.test()
        self.assertEqual(self.ahead(), ["plan"])
        self.assertEqual((server.state()["plan"]["writing"], server.state()["plan"]["steps"]), ("later", []))
        self.assertEqual(server.state()["stops"][0]["id"], "delay")  # a starter lesson
        self.assertEqual(self.ahead(self.draft()), [])
        self.finish("delay")
        self.assertEqual(self.ahead(self.draft())[0], "plan")
        self.test({**self.ANA, "listen": 0.5})
        self.assertEqual(self.ahead(), ["plan"])
        self.assertEqual(server.state()["plan"]["why"], self.WHY)
        self.assertEqual(server.state()["plan"]["focus"], "talk")

    def weak(self, better=True, **more):
        import server

        return mock.patch.multiple(server, _better_writer=lambda: better, **more)

    OTHER = [(f"New {i}", f"You {i} {'abcdef'[i] * 5} {'ghijkl'[i] * 5} today.") for i in range(6)]

    def test_a_better_teacher_writes_a_weak_plan_again_once(self):
        import server

        self.test()
        store.save_study_plan("test 1, lesson 0", "2B", "Weak.", [{"skill": study.NAMES[s], "title": t, "situation": x} for s, (t, x) in zip(["talk"] * 3 + ["grammar"] * 3, self.WORK)], "conversation, then grammar")
        with self.weak(better=False):
            self.assertEqual(len(self.ahead()), 2)  # two lessons, and no new plan
        lines = lambda: [s["title"] for s in study.saved()["steps"]]
        old, new = [t for t, _ in self.WORK], [t for t, _ in self.OTHER]
        with self.weak(doing={"page": ["lesson"]}):
            self.assertIsNone(server._to_write())
        again = self.draft(trains=["talk"] + ["grammar"] * 2, work=self.OTHER)  # one line never came
        with self.weak():
            self.assertEqual(server._to_write()[1]["trains"], ["talk"] + ["grammar"] * 3)
            self.assertEqual(self.ahead(again), ["plan"])
            self.assertEqual((lines(), study.saved()["by"], study.saved()["why"]), ([*old[:2], *new[:3], old[5]], "4B", self.WHY))
            self.assertEqual([s["status"] for s in server.state()["plan"]["steps"]], ["current", "ready"] + ["planned"] * 4)
            server.tried.clear()
            self.assertEqual(self.ahead(again), [])

    def test_a_weak_plan_that_cannot_be_better_stays(self):
        import server

        self.test()
        store.save_study_plan("test 1, lesson 0", "2B", "Weak.", [{"skill": study.NAMES[s], "title": t, "situation": x} for s, (t, x) in zip(["talk"] * 3 + ["grammar"] * 3, self.WORK)], "conversation, then grammar")
        with self.weak(active=models.LITTLE), self.assertRaises(server.HTTPException):
            server._write_plan(server._to_write()[1])  # the better one did not load: this was not a try
        with self.weak():
            self.assertEqual(self.ahead()[0], "plan")
            self.assertEqual((study.saved()["why"], study.saved()["by"], [s["title"] for s in study.saved()["steps"]]), ("Weak.", "2B, tried again", [t for t, _ in self.WORK]))
            server.tried.clear()  # the app opened again
            self.assertNotIn("plan", self.ahead(self.draft()))

    def test_looking_for_a_better_writer_loads_nothing(self):
        import server

        for ready, active, writer, call, found in (("ready", models.MIDDLE, None, 0, True), ("ready", models.LITTLE, models.LITTLE, 1, False), ("ready", models.LITTLE, models.MIDDLE, -1, True),
                                                   ("ready", models.LITTLE, models.MIDDLE, 1, False), ("asleep", None, models.MIDDLE, 1, True), ("asleep", models.MIDDLE, None, 1, False)):
            with mock.patch.dict(server.status, teacher=ready), mock.patch.multiple(server, active=active, _writer=lambda: writer, _call_room=lambda _: call, _start=mock.AsyncMock()):
                self.assertEqual(server._better_writer(), found)
                server._start.assert_not_called()

    def test_a_lesson_that_fails_is_not_tried_again_and_again(self):
        self.test()
        self.assertEqual(self.ahead(self.draft(), lessons=RuntimeError("bad")), ["plan", *(t for t, _ in self.WORK)])
        self.assertEqual(self.ahead(), [])

    def test_without_memory_it_waits_and_tries_later(self):
        import server

        self.test()
        self.assertEqual(self.ahead(self.draft(), lessons=server.HTTPException(409, "no memory")), ["plan", self.WORK[0][0]])
        self.assertEqual(self.ahead(), [t for t, _ in self.WORK[:2]])

    def test_an_old_lesson_that_fails_the_checks_is_written_again_once(self):
        import server

        old = lambda id="personal-001": next(l for l in store.personal_lessons() if l["id"] == id)
        id = store.save_personal(LESSON)
        self.assertEqual(self.ahead(), [])  # no level test
        self.test()
        self.assertEqual(self.ahead(self.draft(), review=["bad phrase"])[-1], id)
        self.assertEqual((old()["title"], old()["checked"], len(store.personal_lessons())), ("New", True, 3))
        self.assertEqual(self.ahead(review=["bad phrase"]), [])
        server.tried.clear()
        self.assertEqual(self.ahead(review=["bad phrase"]), [])
        good = store.save_personal(LESSON)
        self.assertEqual(self.ahead(), [])
        self.assertEqual((old(good)["title"], old(good)["checked"]), ("Lost luggage", True))
        broken = store.save_personal(LESSON)
        self.assertEqual(self.ahead(review=["bad"], lessons=RuntimeError("no")), [broken])
        self.assertEqual((old(broken)["title"], old(broken)["checked"]), ("Lost luggage", False))
        store.add_completed({"id": store.save_personal(LESSON), "title": "T"}, {"talk": 80})
        self.assertEqual([x for x in self.ahead(review=["bad"]) if x.startswith("personal")], [])  # completed lessons stay

    def test_the_teacher_writes_only_in_a_quiet_moment(self):
        import server

        with mock.patch.multiple(server, _spare=lambda: True, _swapping=lambda: False, _room=lambda *_, **__: 1, last_use=float("-inf")):
            self.assertTrue(server._quiet(False))
            for what, urgent, normal in (("call", False, False), ("test", False, False), ("lesson", True, False)):
                with mock.patch.object(server, "doing", {"page": [what]}):
                    self.assertEqual((server._quiet(True), server._quiet(False)), (urgent, normal), what)
            with mock.patch.multiple(server, doing={"page": ["lesson"]}, last_use=time.monotonic()):
                self.assertFalse(server._quiet(True))  # the student is using a model in this lesson
            with mock.patch.object(server, "_room", lambda *_, **__: -1):
                self.assertFalse(server._quiet(True))


class LessonChecks(Files):
    """Bad cases that the 9B really wrote."""

    LINES = [{"who": "other", "text": t} for t in (
        "Great, just run the automated tests before you start making any code changes.", "How about next Saturday at 2 AM? Traffic is usually low then.",
        "I noticed the changes, and I will update my local environment to match the new version.", "I checked the contract, and Apple Pay is not listed there.",
        "Thanks, I'll let you know.")]

    def problem(self, en, pt, means=True):
        with mock.patch.object(teacher, "_json", return_value={"same": means, "natural": True, "better": ""}):
            return teacher._phrase(en, pt, self.LINES)[1]

    def test_a_wrong_day_is_dropped(self):
        self.assertIn("Friday", self.problem("How about next Saturday?", "Que tal na próxima sexta-feira?"))
        self.assertEqual(self.problem("How about next Saturday?", "Que tal no próximo sábado?"), "")

    def test_a_phrase_that_is_not_in_the_dialogue_is_dropped(self):
        for en in ("Please run the automated tests before you start making changes.", "It is not listed there.", "...", "I notice the changes"):
            self.assertIn("not in the dialogue", self.problem(en, "x"), en)
        for en in ("I noticed the changes, and I will update my local environment.", "Traffic is usually low then.", "How about next...", "I will let you know."):
            self.assertNotIn("not in the dialogue", self.problem(en, "x"), en)

    def test_the_teacher_checks_the_meaning(self):
        self.assertIn("something else", self.problem("Traffic is usually low then.", "O tráfego é sempre alto.", means=False))

    def judge(self, answers):
        """The check of translations, with these answers by Portuguese sentence. Others are good."""
        def json_(prompt, text, *_, **__):
            self.assertEqual(prompt, teacher.SPEAKS)
            return answers.get(text.split("Portuguese: ")[1], {"same": True, "natural": True, "better": ""})
        return mock.patch.object(teacher, "_json", json_)

    def test_portuguese_that_nobody_says_gets_a_better_one(self):
        """From the first real lesson of the 4B."""
        lines = [{"who": "other", "text": "That sounds ambitious. Can you see yourself doing that in six months?"}, {"who": "you", "text": "Things are moving well, but I need more."}]
        no = lambda better, same=True: {"same": same, "natural": False, "better": better}
        bad = {"Você consegue ver isso fazendo isso?": no("Você consegue se ver fazendo isso?", False), "Funciona como um charme": no("Funciona perfeitamente")}
        with self.judge(bad):
            self.assertEqual(teacher._phrase("Can you see yourself doing that?", "Você consegue ver isso fazendo isso?", lines),
                             ("Você consegue se ver fazendo isso?", "the Portuguese means something else"))
            self.assertEqual(teacher._translation("It works like a charm", "Funciona como um charme"), ("Funciona perfeitamente", "a Brazilian would not say it"))
            for en, pt in (("That sounds ambitious", "Isso soa ambicioso"), ("Things are moving well", "As coisas estão se movendo bem")):
                self.assertEqual(teacher._phrase(en, pt, lines), (pt, ""))  # literal, but fine
        with self.judge({**bad, "Funciona perfeitamente": no("Outra coisa")}):  # the better one is checked too, once
            self.assertEqual(teacher._translation("It works like a charm", "Funciona como um charme")[0], "")
        with self.judge({"Na terça": {"same": False, "natural": True, "better": "Na quarta"}}):
            self.assertEqual(teacher._translation("On Monday", "Na terça"), ("", "not the same in Portuguese: Monday"))

    GRAMMAR = {"title": "Missing Subjects in English",
               "examples": [{"pt": "É necessário entregar o relatório hoje.", "en": "It is necessary to submit the report today."},
                            {"pt": "Falar mais alto é melhor.", "en": "Speaking louder is better."}, {"pt": "O que fazer? (Comando)", "en": "Do it."}]}
    BASICS = {"fix": [{"wrong": "Is late.", "right": "It is late."}, {"wrong": "Is good.", "right": "It is good."}],
              "translate": [{"pt": "É importante ser pontual.", "en": "It is important to be punctual."}, {"pt": "Está frio.", "en": "It is cold."},
                            {"pt": "Falar inglês é essencial para este trabalho.", "en": "Speaking English is essential for this job."}]}

    def test_code_knows_when_a_subject_was_missing(self):
        for pt, en in (("É necessário entregar o relatório hoje.", "It is necessary to submit the report today."), ("É importante ser pontual.", "It is important to be punctual."),
                       ("Tem um erro aqui.", "There's a bug here."), ("Está pronto?", "Is it ready?"), ("Parece difícil.", "It looks hard."), ("Quer dizer que falhou.", "It means that it failed."),
                       ("Hoje está frio.", "Today it is cold."), ("Não funcionou.", "It didn't work.")):
            self.assertTrue(teacher._shows("missing-subject", pt, en), en)
        for pt, en in (("Falar mais alto é melhor.", "Speaking louder is better."), ("Falar inglês é essencial para este trabalho.", "Speaking English is essential for this job."),
                       ("O que fazer?", "Do it."), ("Ter tempo é bom.", "It is good to have time."), ("Eu gosto disso.", "I like it."), ("Ela trabalha aqui.", "She works here.")):
            self.assertFalse(teacher._shows("missing-subject", pt, en), en)
        self.assertTrue(teacher._shows("missing-subject", "is good, but I want more", "it is good, but I want more", fix=True))
        self.assertFalse(teacher._shows("missing-subject", "She work here.", "She works here.", fix=True))

    def grammar(self, *drafts, kind="missing-subject"):
        """The grammar part from these drafts, the notes and what the writer was asked."""
        drafts, notes, asked = iter(drafts), [], []

        def json_(prompt, request, *_, **__):
            if prompt == teacher.SPEAKS:
                return {"same": True, "natural": True, "better": ""}
            asked.append(request)
            return next(drafts)
        with mock.patch.object(teacher, "_json", json_), mock.patch.object(teacher, "correct", lambda text: [1] if text.startswith("Is ") else []):
            return teacher.write_grammar(kind, notes.append), notes, asked

    def test_only_the_missing_part_of_the_grammar_is_asked_again(self):
        grammar, notes, asked = self.grammar({**self.GRAMMAR, **self.BASICS}, {"examples": [{"pt": "É tarde.", "en": "It is late today."}]})
        self.assertEqual([e["en"] for e in grammar["examples"]], ["It is necessary to submit the report today.", "It is late today."])
        self.assertEqual([e["answer"] for e in grammar["exercises"]], ["It is late.", "It is good.", "It is important to be punctual.", "It is cold."])
        self.assertNotIn("Falar", json.dumps(grammar))
        self.assertIn('dropped, it does not show the rule: "Falar mais alto é melhor." = "Speaking louder is better."', notes)
        self.assertIn('dropped, it has a note in brackets: "O que fazer? (Comando)" = "Do it."', notes)
        self.assertIn('Missing now: 1 for "examples" and 0 for "translate"', asked[1])
        self.assertIn(teacher.SHOWN["missing-subject"][0][1], asked[0])

    def test_a_missing_key_costs_one_item_and_a_translation_among_the_fixes_moves(self):
        """"É necessário terminar o projeto." is right, but the 4B put it in "fix"."""
        grammar, _, asked = self.grammar({"title": "T", "examples": [{"pt": "É tarde."}, {"pt": "É cedo.", "en": "It is early."}, {"pt": "Está frio.", "en": "It is cold."}],
                                          "fix": [{"wrong": "É necessário terminar o projeto.", "right": "It is necessary to finish the project."}, {"wrong": "Is late.", "right": "It is late."}],
                                          "translate": [{"pt": "Está pronto.", "en": "It is ready."}, "x"]})
        self.assertEqual((len(asked), len(grammar["examples"])), (1, 2))
        self.assertEqual([e["question"] for e in grammar["exercises"]], ["Fix: Is late.", "Translate: É necessário terminar o projeto.", "Translate: Está pronto."])

    def test_the_rule_alone_when_the_teacher_wrote_nothing_good(self):
        grammar, _, asked = self.grammar({}, {"examples": None}, {"title": "T"})
        self.assertEqual((len(asked), grammar), (3, {"title": "T", "idea": teacher.RULES["missing-subject"], "examples": [], "exercises": []}))
        self.assertEqual(set(teacher.SHOWN), set(teacher.RULES))

    def test_the_grammar_of_a_written_lesson_is_reviewed(self):
        exercises = [{"question": "Translate: Falar inglês é essencial.", "answer": "Speaking English is essential."}, {"question": "Fix: Is late.", "answer": "It is late."}]
        lesson = {**self.lesson("x", "S", "R"), "people": ["a", "b"], "kind": "missing-subject", "grammar": {**self.GRAMMAR, "exercises": exercises}}
        with mock.patch.object(teacher, "_json", lambda prompt, *_, **__: {"same": True, "natural": True, "agree": True}):
            found = teacher.review(lesson)
        self.assertEqual([f.split('"')[1] for f in found], ["Falar mais alto é melhor.", "O que fazer? (Comando)", "Falar inglês é essencial."])

    def test_a_new_version_takes_the_place_only_when_it_is_ready(self):
        id = store.save_personal({**LESSON, "people": ["you", "them"], "picture": SCENE, "after": ""})
        old = store.personal_lessons()[0]
        with mock.patch.object(teacher, "_dialogue", side_effect=RuntimeError("bad")), self.assertRaises(RuntimeError):
            teacher.write_course_lesson("C1", "", old=old)
        self.assertEqual(store.personal_lessons(), [old])
        with mock.patch.object(teacher, "_dialogue", return_value={"title": "Better", "dialogue": LESSON["dialogue"]}) as asked, mock.patch.object(teacher, "write_grammar", return_value={}):
            self.assertEqual(teacher.write_course_lesson("C1", "", more={"teacher": "9B"}, old=old), id)
        self.assertEqual((asked.call_args[0][:2], asked.call_args[1]["people"]), ((LESSON["topic"], "B1"), ["you", "them"]))
        new = store.personal_lessons()
        self.assertEqual((len(new), new[0]["title"], new[0]["teacher"], new[0]["picture"], new[0]["checked"]), (1, "Better", "9B", SCENE, True))

    def test_days_months_and_numbers(self):
        for en, pt in (("On Monday", "Na segunda"), ("The second time", "Pela segunda vez"), ("In May", "Em maio"), ("May I ask?", "Posso perguntar?"),
                       ("It costs $2,000", "Custa 2.000 dólares"), ("At 2 PM", "Às 14h"), ("Twenty-five days", "25 dias"), ("25 days", "Vinte e cinco dias"),
                       ("One day", "Um dia"), ("Two weeks", "Duas semanas"), ("At 2 AM", "Às 2h da manhã"), ("In March", "Em março"), ("Every Friday", "Toda sexta")):
            self.assertEqual(teacher._other_fact(en, pt), "", (en, pt))
        for en, pt in (("On Monday", "Na terça"), ("Next week", "Na sexta-feira"), ("In May", "Em março"), ("Three days", "Dois dias"), ("At 2 PM", "Às 15h"),
                       ("Today", "No sábado"), ("It costs $2,000", "Custa 200 dólares"), ("Three days", "Alguns dias")):
            self.assertTrue(teacher._other_fact(en, pt), (en, pt))

    def lesson(self, topic, situation, role, *dialogue, phrases=()):
        return {"topic": topic, "situation": situation, "role": role, "phrases": [{"en": en, "pt": pt} for en, pt in phrases],
                "dialogue": [{"who": ("other", "you")[i % 2], "text": t} for i, t in enumerate(dialogue)]}

    def test_a_written_lesson_is_reviewed_and_not_changed(self):
        lesson = self.lesson("a client asks for a feature that is not in the contract", "A client emails you.",
                             "You are a project manager reviewing the contract. The client wants a feature that is not agreed upon.",
                             "Can we start next Saturday?", "Yes, send the invoice and I will start coding right away.",
                             phrases=[("Can we start next Saturday?", "Podemos começar na próxima sexta-feira?")])
        people = ["the engineer who sends the invoice", "the client, who wants the extra feature and pays for it"]
        id = store.save_personal({**LESSON, **lesson, "people": people})
        file = (store.ROOT / "course" / f"{id}.json").read_text()
        answers = [{"same": True, "natural": True}, {"wrong": "Yes, send the invoice", "agree": False}, {"wrong": "", "agree": True}]
        lesson = {**store.personal_lessons()[0], "kind": ""}
        with mock.patch.object(teacher, "_json", side_effect=answers) as asked, mock.patch.object(teacher, "_generate", return_value="A"):
            found = teacher.review(lesson)
        self.assertEqual(len(found), 2)
        self.assertIn("Friday", found[0])
        self.assertIn("send the invoice", found[1])
        sent = asked.call_args_list[-2][0][1]
        for part in ("other: the client, who wants the extra feature and pays for it", "you: Yes, send the invoice", "role: You are a project manager"):
            self.assertIn(part, sent)
        self.assertEqual((store.ROOT / "course" / f"{id}.json").read_text(), file)

    def draft(self, **more):
        return {"title": "Onboarding a new teammate", "situation": "You are guiding a new developer.",
                "dialogue": [{"who": ("other", "you")[i % 2], "text": t} for i, t in enumerate((
                    "Welcome to the team, I've just shared the credentials.", "Thanks for the access.", "How about next Saturday?", "That works.",
                    "The schema changed last month.", "I will wait for your feedback."))],
                "questions": [{"question": "When?", "options": ["Saturday", "Friday", "Sunday"], "answer": 0}],
                "phrases": [{"en": "Welcome to the team", "pt": "Bem-vindo à equipe"}, {"en": "Thanks for the access.", "pt": "Obrigado pelo acesso."},
                            {"en": "How about next Saturday?", "pt": "Que tal no próximo sábado?"}, {"en": "That works.", "pt": "Pode ser."}], **more}

    PEOPLE = "the engineer who knows the code", "a new teammate on the first day"

    def attempts(self, drafts, agree):
        """What was noted, with these drafts and these answers about the two people."""
        notes, drafts, agree = [], iter(drafts), iter(agree)

        def answer(prompt, request, *_, **__):
            if prompt == teacher.ANSWER:
                return {"answer": 0}
            if prompt == teacher.DIALOGUE:
                return next(drafts)
            good = not request.startswith(f"you: {self.PEOPLE[0]}") or next(agree)
            return {"wrong": "" if good else "Welcome to the team", "agree": good}
        with mock.patch.object(teacher, "_json", answer), mock.patch.object(teacher, "correct", return_value=[]), \
                mock.patch.object(teacher, "_generate", return_value="C"), mock.patch.object(teacher, "_translation", lambda en, pt: (pt, teacher._other_fact(en, pt)) if not teacher._other_fact(en, pt) else ("", f"not the same in Portuguese: {teacher._other_fact(en, pt)}")):
            try:
                lesson = teacher._dialogue("onboarding", "B1", "", notes.append, self.PEOPLE)
            except RuntimeError:
                lesson = None
        return lesson, notes

    def test_an_answer_without_its_last_brace_is_read(self):
        for text, found in (('{"a": [{"b": 1}]', {"a": [{"b": 1}]}), ('```json\n{"a": [{"b": 1}]\n```', {"a": [{"b": 1}]}), ('{"a": 1} ok', {"a": 1})):
            with mock.patch.object(teacher, "_generate", return_value=text):
                self.assertEqual(teacher._json("", "", 1), found)
        with mock.patch.object(teacher, "_generate", return_value="nothing"), self.assertRaises(ValueError):
            teacher._json("", "", 1)

    def test_a_doubt_about_the_people_never_costs_a_lesson(self):
        lesson = self.lesson("x", "You are guiding a new developer.", "R", "Welcome to the team.", "Thanks for the access.")
        for answer, problem in (({"wrong": "Thanks for the access.", "agree": False}, "Thanks for the access."), ({"wrong": "Thanks for the access.", "agree": True}, ""),
                                ({"wrong": "", "agree": False}, ""), ({"wrong": "A line of nobody", "agree": False}, ""), ({}, ""), ([], "")):
            with mock.patch.object(teacher, "_json", side_effect=[answer, {"wrong": "", "agree": True}]):
                self.assertEqual(teacher._places_problem(lesson, *self.PEOPLE), problem)
        both = {"wrong": "Thanks for the access.", "agree": False}  # wrong in both ways: it only guesses
        with mock.patch.object(teacher, "_json", side_effect=[both, both]):
            self.assertEqual(teacher._places_problem(lesson, *self.PEOPLE), "")
        with mock.patch.object(teacher, "_json", side_effect=ValueError):
            self.assertEqual(teacher._places_problem(lesson, *self.PEOPLE), "")

    def test_a_mistake_in_a_line_is_corrected_in_the_lesson(self):
        with mock.patch.object(teacher, "_corrected", lambda text: text.replace("That works", "That works for me")):
            lesson, notes = self.attempts([self.draft()], [True])
        self.assertEqual(lesson["dialogue"][3]["text"], "That works for me.")
        self.assertEqual(notes[0], 'line corrected: "That works." -> "That works for me."')
        self.assertEqual(notes[-1], "attempt 1: good")

    def test_people_who_changed_places_are_written_again_and_never_saved(self):
        lesson, notes = self.attempts([self.draft()] * 2, [False, True])
        self.assertEqual(notes, ["attempt 1: not used, the two people changed places: Welcome to the team", "attempt 2: good"])
        self.assertIn("You are a new teammate on the first day", lesson["role"])
        self.assertIsNone(self.attempts([self.draft()] * 3, [False] * 3)[0])

    def test_the_role_never_has_a_goal_from_the_model(self):
        goal = "You want the client to agree to sign a new contract."
        lesson, _ = self.attempts([self.draft(wants=goal, role=goal)], [True])
        you, other = self.PEOPLE
        self.assertEqual(lesson["role"], teacher.ROLE.format(you=you, other=other, situation="You are guiding a new developer."))
        self.assertNotIn("You want", lesson["role"])
        self.assertNotIn("wants", teacher.DIALOGUE + json.dumps(teacher.DIALOGUE_EXAMPLE))

    def test_bad_phrases_are_dropped_and_too_few_mean_write_again(self):
        bad = {"en": "How about next Saturday?", "pt": "Que tal na próxima sexta-feira?"}
        good = self.draft()["phrases"]
        lesson, notes = self.attempts([self.draft(phrases=[*good[:2], bad, good[3]])], [True])
        self.assertEqual((len(lesson["phrases"]), len(notes)), (3, 2))
        self.assertIn("phrase dropped, not the same in Portuguese: Friday", notes[0])
        lesson, notes = self.attempts([self.draft(phrases=[good[0], bad]), self.draft()], [True])
        self.assertIn("attempt 1: not used, only 1 good phrases", notes)
        self.assertEqual(len(lesson["phrases"]), 4)


class Level(Files):
    """The level is steady: weeks of evidence move it, not luck, one good week or easy work."""

    def place(self, *known, **more):
        answers = {i: q["answer"] if q["level"] in known else (q["answer"] + 1) % 3 for i, q in enumerate(course.PLACEMENT)}
        return level.place(answers, course.PLACEMENT, **more)["level"]

    def finish(self, lesson_level, score, times=1, **scores):
        for _ in range(times):
            level.after_lesson({"title": "T", "level": lesson_level}, {**dict.fromkeys(level.SKILLS, score), **scores})
        return level.current()["level"]

    def weeks_pass(self, days=15):
        path = store.ROOT / "level.md"
        path.write_text(path.read_text().replace(str(date.today()), str(date.today() - timedelta(days))))

    def test_questions_find_the_level(self):
        for known, result in (([], "A1"), (["A2"], "A2"), (["A2", "B1"], "B1"), (["A2", "B1", "B2"], "B2"), (["A2", "B1", "B2", "C1"], "C1")):
            self.assertEqual(self.place(*known), result, known)

    def test_an_old_tab_can_see_that_its_test_is_old(self):
        import server

        self.assertEqual((server.state()["tests"], server.draw_test()["tests"]), (0, 0))
        store.add_level("B1", dict.fromkeys(level.SKILLS, 2.5), "test", "x")
        store.add_level("B1", dict.fromkeys(level.SKILLS, 2.5), "lesson x", "x")
        self.assertEqual((server.state()["tests"], server.draw_test()["tests"]), (1, 1))

    def test_the_file_says_which_teacher_judged_the_test(self):
        self.place("A2", writing=2.5, judge="2B")
        self.assertEqual(level.summary()["history"][0]["why"], "Level test: questions, writing. Judged by the 2B teacher")
        self.place("A2")  # nothing to judge, as in the old files
        self.assertEqual(level.summary()["history"][0]["why"], "Level test: questions")

    def test_lucky_answers_on_hard_questions_do_not_count(self):
        self.assertEqual(self.place("C1"), "A1")

    def test_writing_speaking_and_sounds_count(self):
        self.assertIn(self.place("A2", "B1", "B2", writing=1.5, speaking=1.5, pace=60, sounds=[3, 3, 3]), ("A2", "B1"))
        self.assertLess(level.current()["skills"]["talk"], 1.5)

    def test_the_test_can_be_taken_again(self):
        self.place("A2")
        self.assertEqual(self.place("A2", "B1", "B2"), "B2")

    def test_drawn_tests_are_complete_different_and_hide_the_answers(self):
        one = course.draw_test()
        self.assertEqual(len(one["questions"]), 24)
        self.assertFalse(any("answer" in q for q in one["questions"]))
        self.assertGreater(len({json.dumps(course.draw_test()) for _ in range(5)}), 1)

    def test_two_tests_in_a_row_share_nothing(self):
        def asked(test):
            return {q["question"] + q.get("say", "") for q in test["questions"]} | {test["writing"], *test["read"], *test["speak"]}

        before = asked(course.draw_test())
        for _ in range(30):
            now = asked(course.draw_test())
            self.assertEqual(len(now), 24 + 1 + 3 + 3)
            self.assertFalse(before & now)
            before = now

    def test_a_broken_last_test_file_does_not_stop_a_new_test(self):
        for text in ("{half", "[]", '{"seen": 3}'):
            (store.ROOT / "last-test.json").write_text(text)
            self.assertEqual(len(course.draw_test()["questions"]), 24)

    def test_the_bank_is_big_enough_and_well_formed(self):
        cells = Counter((q["level"], q["skill"]) for q in course.PLACEMENT)
        self.assertEqual(len(cells), 12)
        self.assertGreaterEqual(min(cells.values()), 5)
        self.assertEqual(len({q["question"] for q in course.PLACEMENT}), len(course.PLACEMENT))
        for q in course.PLACEMENT:
            self.assertEqual((len(set(q["options"])), q["answer"] in range(3), "say" in q), (3, True, q["skill"] == "listen"), q)

    def test_perfect_lessons_do_not_promote_before_two_weeks(self):
        self.place("A2", "B1")
        self.assertEqual(self.finish("B2", 100, 20), "B1")
        self.assertIn("days", level.summary()["needs"])

    def test_two_lessons_never_change_the_level(self):
        self.place("A2", "B1", "B2")
        self.weeks_pass()
        self.assertEqual(self.finish("C1", 100, 2), "B2")
        self.assertEqual(self.finish("A2", 0, 2), "B2")

    def test_weeks_of_good_work_promote(self):
        self.place("A2", "B1")
        self.weeks_pass()
        self.assertEqual(self.finish("B2", 95, 10), "B2")
        self.assertEqual(level.summary()["history"][0]["level"], "B2")

    def test_easy_lessons_do_not_promote(self):
        self.place("A2", "B1")
        self.weeks_pass()
        self.assertEqual(self.finish("A2", 90, 12), "B1")

    def test_a_weak_skill_blocks_the_promotion(self):
        self.place("A2", "B1")
        self.weeks_pass()
        self.assertEqual(self.finish("B2", 100, 14, speak=0), "B1")
        self.assertIn("speaking", level.summary()["needs"])

    def test_conversation_counts_but_cannot_promote_alone(self):
        self.place("A2", "B1")
        self.weeks_pass()
        before = level.current()["skills"]["talk"]
        for _ in range(300):
            level.after_talk(4.5, "fluent")
            level.after_message(8, 0)
        self.assertGreater(level.current()["skills"]["talk"], before)
        self.assertEqual(level.current()["level"], "B1")

    def test_mistakes_lower_the_grammar_at_once_and_use_one_line_a_day(self):
        self.place("A2", "B1")
        values = [level.current()["skills"]["grammar"]]
        for _ in range(5):
            level.after_message(10, 2)
            values.append(level.current()["skills"]["grammar"])
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertEqual([r["event"] for r in store.level_rows()], ["test", "live 5"])


# Lines of CMUdict, so that these tests do not need the package of the ear.
CMUDICT = ("\n"
           "bad B AE1 D\nbath B AE1 TH\nbed B EH1 D\nbefore B IH0 F AO1 R\nbook B UH1 K\nboth B OW1 TH\nbrother B R AH1 DH ER0\nbuilding B IH1 L D IH0 NG\n"
           "business B IH1 Z N AH0 S\ncity S IH1 T IY0\nclothes K L OW1 DH Z\ncomputer K AH0 M P Y UW1 T ER0\ndeveloper D IH0 V EH1 L AH0 P ER0\n"
           "english IH1 NG G L IH0 SH\nfacebook F EY1 S B UH2 K\nhappy HH AE1 P IY0\nhouse HH AW1 S\nlanguage L AE1 NG G W AH0 JH\nnothing N AH1 TH IH0 NG\n"
           "people P IY1 P AH0 L\nphoto F OW1 T OW2\nplayed P L EY1 D\nred R EH1 D\nsheep SH IY1 P\nship SH IH1 P\nteacher T IY1 CH ER0\nteam T IY1 M\n"
           "teams T IY1 M Z\nthank TH AE1 NG K\nthink TH IH1 NG K\nthis DH IH1 S\nthree TH R IY1\ntime T AY1 M\nwomen W IH1 M AH0 N\nworked W ER1 K T\n"
           "world W ER1 L D\nyear Y IH1 R\n")


class Letters(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.object(respell, "_dictionary", lambda: CMUDICT)
        patch.start()
        self.addCleanup(patch.stop)

    """The marked letters of a word. The phones are the ones that openpronounce gives."""

    WORDS = (  # word, phones, sound, index of the phone, letters: "" is not certain
        ("three", "θ ɹ i", "th", 0, "th"), ("three", "θ ɹ i", "long-ee", 2, "ee"), ("nothing", "n ʌ θ ɪ ŋ", "th", 2, "th"), ("nothing", "n ʌ θ ɪ ŋ", "short-i", 3, "i"),
        ("both", "b oʊ θ", "th", 2, "th"), ("clothes", "k l oʊ ð z", "dh", 3, "th"), ("teams", "t i m z", "long-ee", 1, "ea"), ("teams", "t i m z", "extra-i", 3, "s"),
        ("these", "ð i z", "long-ee", 1, "e"), ("these", "ð i z", "extra-i", 2, "se"), ("people", "p i p əl", "long-ee", 1, "eo"), ("ship", "ʃ ɪ p", "short-i", 1, "i"),
        ("building", "b ɪ l d ɪ ŋ", "short-i", 1, "ui"), ("building", "b ɪ l d ɪ ŋ", "short-i", 4, "i"), ("women", "w ɪ m ə n", "short-i", 1, "o"), ("bad", "b æ d", "bad-bed", 1, "a"),
        ("worked", "w ɚ k t", "ed-ending", 3, "ed"), ("worked", "w ɚ k t", "extra-i", 3, "ed"), ("wanted", "w ɑ n t ɪ d", "ed-ending", 5, "ed"), ("played", "p l eɪ d", "ed-ending", 3, "ed"),
        ("house", "h aʊ s", "h-start", 0, "h"), ("who", "h u", "h-start", 0, ""), ("red", "ɹ ɛ d", "r-start", 0, "r"), ("red", "ɹ ɛ d", "bed-bad", 1, "e"), ("write", "ɹ aɪ t", "r-start", 0, "r"),
        ("stop", "s t ɑ p", "extra-i", 3, "p"), ("big", "b ɪ ɡ", "extra-i", 2, "g"), ("truck", "t ɹ ʌ k", "extra-i", 3, "ck"), ("friend", "f ɹ ɛ n d", "bed-bad", 2, "ie"),
        ("laugh", "l æ f", "extra-i", 2, "gh"), ("said", "s ɛ d", "bed-bad", 1, "ai"), ("quick", "k w ɪ k", "short-i", 2, "i"), ("business", "b ɪ z n ə s", "short-i", 1, ""),
        ("evening", "i v n ɪ ŋ", "short-i", 3, ""), ("Thomas", "t ɑ m ə s", "th", 0, ""), ("English", "ɪ ŋ ɡ l ɪ ʃ", "short-i", 4, "i"), ("system", "s ɪ s t ə m", "short-i", 1, "y"))

    def test_the_letters_of_the_sound(self):
        self.assertGreaterEqual(len({w for w, *_ in self.WORDS}), 25)
        for word, phones, sound, index, part in self.WORDS:
            where = letters.place(word, sound, phones.split(), index)
            self.assertEqual(word[slice(*where)] if where else "", part, (word, sound))

    def test_the_right_one_of_two(self):
        phones = "θ ɚ t i ə θ".split()
        self.assertEqual([letters.place("thirtieth", "th", phones, i) for i in (0, 5)], [(0, 2), (7, 9)])
        self.assertEqual(letters.place("write", "r-start", ["ɹ", "aɪ", "t"], 0), (1, 2))

    def test_what_was_heard_in_plain_letters(self):
        for sound, part, change, told in (
                ("th", "th", "t", 'The "th" sounded like "t".'), ("dh", "", "d", 'The "th" sounded like "d".'), ("h-start", "h", "", 'The "h" was missing.'), ("h-start", "h", "ɹ", 'The "h" sounded like "r".'),
                ("long-ee", "ea", "ɪ", 'The "ea" sounded like the short "i" of "ship".'), ("short-i", "", "i", 'The short "i" sounded like the long "ee" of "sheep".'),
                ("extra-i", "k", "i", 'There was an extra "ee" after the "k".'), ("ed-ending", "ed", "", 'The "ed" was missing.')):
            self.assertEqual(letters.tell(sound, part, change), told)

    def test_sounds_that_nobody_can_judge(self):
        self.assertTrue(letters.in_a_cluster("m ʌ n θ s".split(), 3))
        self.assertTrue(letters.in_a_cluster("s ɪ k s θ".split(), 4))
        for phones, index in (("θ ɹ i", 0), ("h ɛ l θ", 3), ("s ʌ m θ ɪ ŋ", 3), ("b oʊ θ", 2)):
            self.assertFalse(letters.in_a_cluster(phones.split(), index), phones)
        self.assertTrue(letters.weak_start("report", "ɹ i p oɹ t".split(), 1))
        for word in ("worked", "played", "wanted", "need", "bed", "red"):
            self.assertEqual(letters.has_ending(word), len(word) > 4, word)
        for word, phones, index in (("leaves", "l i v z", 1), ("believe", "b ɪ l i v", 3), ("read", "ɹ i d", 1), ("be", "b i", 1)):
            self.assertFalse(letters.weak_start(word, phones.split(), index), word)

    def test_a_word_in_plain_letters(self):
        for word, text in {
                "teams": "teemz", "three": "three", "thank": "thangk", "nothing": "NUH-thing", "ship": "ship", "sheep": "sheep", "bath": "bath", "both": "bohth", "world": "wurld",
                "developer": "duh-VEH-luh-pr", "book": "buk", "time": "taim", "house": "hows", "people": "PEE-puhl", "building": "BIL-ding", "women": "WIH-muhn", "clothes": "klohthz",
                "business": "BIZ-nuhs", "English": "ING-glish", "teacher": "TEE-chr", "year": "yeer", "worked": "wurkt", "played": "playd", "think": "thingk", "this": "this",
                "brother": "BRUH-thr", "happy": "HA-pee", "city": "SIH-tee", "Facebook": "FAYS-buk", "computer": "kuhm-PYOO-tr", "photo": "FOH-toh", "before": "buh-FOR",
                "language": "LANG-gwuhj", "team's": "teemz", "bad": "bad", "bed": "bed", "Kubernetxyz": ""}.items():
            self.assertEqual(respell.like(word), text)

    def test_what_was_said_looks_different_from_what_to_say(self):
        for what, both in (
                (("teams", 4, 1, "ɪ"), ("timz", "teemz")), (("three", 3, 0, "t"), ("tree", "three")), (("ship", 3, 1, "i"), ("sheep", "ship")), (("bad", 3, 1, "ɛ"), ("bed", "bad")),
                (("Facebook", 6, 6, "i"), ("FAYS-bu-kee", "FAYS-buk")), (("worked", 4, 3, "", 1), ("wurk", "wurkt")), (("house", 3, 0, ""), ("ows", "hows")), (("red", 3, 0, "h"), ("hed", "red"))):
            self.assertEqual(respell.compare(*what), both)
        self.assertIsNone(respell.compare("teams", 5, 1, "ɪ"))  # the ear counted other sounds
        self.assertIsNone(respell.compare("Kubernetxyz", 5, 1, "ɪ"))
        self.assertIsNone(respell.compare("teams", 4, 1, "i"))  # they look the same

    def test_only_sure_mistakes_count(self):
        import server
        with mock.patch.dict(sys.modules):
            if not importlib.util.find_spec("torch"):  # the light environment of CI: nothing here runs a model
                sys.modules.update({name: mock.MagicMock() for name in ("torch", "openpronounce")})
            import ear
            self.sure_and_unsure(ear, server)
            self.word_times(ear)

    def word_times(self, ear):
        def at(*spans, seconds=2.0, clear=()):
            """Words of two sounds on 100 frames of 0.02 s. ``clear``: the sounds that are heard well."""
            frames = np.full((100, 9), np.log(0.01))
            for i in clear:
                frames[spans[i][0], i + 1] = np.log(0.9)
            score = mock.Mock(index={str(i): i + 1 for i in range(8)}, frames=mock.Mock(numpy=lambda: frames))
            words = [[str(i), str(i + 1)] for i in range(0, len(spans), 2)]
            with mock.patch.object(ear.phones, "normalize_phones", lambda s: s), mock.patch.object(ear.alignment, "fits", return_value=True), \
                    mock.patch.object(ear.alignment, "forced_align", return_value=(list(spans), 0.0)):
                return ear.times((["w"] * len(words), words, score), seconds)

        spans = (10, 11), (15, 16), (20, 21), (30, 31)
        self.assertEqual(at(*spans, clear=range(4)), [[0.1, 0.36], [0.36, 0.9]])  # some air, but nothing of the word beside it
        self.assertEqual(at(*spans, clear=(0, 1, 2)), [[0.1, 0.36], None])  # half of the sounds: not certain
        self.assertEqual(at((0, 1), (1, 2), clear=(0, 1)), [None])  # too short for a word
        self.assertEqual(at((2, 3), (98, 99), clear=(0, 1)), [None])  # too long

    def sure_and_unsure(self, ear, server):
        found = [ear.Finding("three", 0, "th", "θɹi", "tɹi", 3.1, (0, 2), "T"), ear.Finding("thank", 1, "th", "θæŋk", "tæŋk", 2.9, (0, 2), "T"), ear.Finding("ship", 2, "short-i", "", "", 0.4)]
        self.assertEqual(set(ear.LIMITS), set(ear.HINTS))
        with mock.patch.object(ear, "problems", return_value=[]), mock.patch.object(ear, "hear", return_value=((), (), None)), \
                mock.patch.object(ear, "margins", return_value=[*found, found[0], ear.Finding("dog", 3, "th", "", "", -2.0)]), mock.patch.object(ear, "times", return_value=[[0, 1]]):
            result = server._judge(np.zeros(16000), "x")
        self.assertEqual((len(result["margins"]), result["margins"][-1]["margin"], result["times"]), (5, -2.0, [[0, 1]]))  # also what the page does not show
        self.assertEqual(([f["word"] for f in result["findings"]], [f["word"] for f in result["unsure"]]), (["three"], ["thank", "ship"]))
        self.assertEqual((result["findings"][0]["say"], result["findings"][0]["letters"], result["findings"][0]["told"]), ("", (0, 2), "T"))


class Answers(unittest.TestCase):
    """A written answer that the student can fix."""

    FIX = "Fix: The lessons is too simple.", "The lessons are too simple."

    def test_only_the_wrong_words_are_marked(self):
        for ours, answer, wrong, gaps in (
                (self.FIX[1], "The lessons is too simple", [2], []), ("They are not ready.", "they aren't  ready", [], []), ("They are not ready yet.", "They isn't ready yet", [1], []),
                ("I need help with the deploy.", "I need help the deploy", [], [3]), ("I will wait here.", "I will wait", [], [3]), ("I go home.", "I go to home", [2], []), ("Yes, I agree.", "Yes , I am agree", [3], [])):
            self.assertEqual(teacher.marked(ours, answer), {"wrong": wrong, "gaps": gaps}, answer)

    GOOD = ((  # what a student can write, and our answer: another good way
        "Could you help me?", "Can you help me?"), ("I have finished.", "I finished."), ("We must test it.", "We need to test it."), ("Our team is ready", "The team is ready."),
        ("He works at home", "He works from home."), ("We need to test that.", "We need to test it."), ("I'd prefer to wait.", "I'd rather wait."), ("I completed the task.", "I finished the task."),
        ("I'll send you the file today.", "I'll send the file today."), ("The lesson is too simple.", "The lessons are too simple."))
    BAD = (("I am agree with you", "I agree with you."), ("He has 30 years", "He is 30 years old."), ("Depends of the client", "It depends on the client."), ("I work here since two years", "I have worked here for two years."),
           ("She don't like", "She doesn't like it."), ("Explain me it", "Explain it to me."), ("I need help the deploy", "I need help with the deploy."), ("I finish yesterday", "I finished yesterday."))

    def found(self, question, ours, answer):
        result = teacher.quick_check(question, ours, answer, "The reason")
        wrong = not result["right"] and not result["doubt"]
        self.assertEqual((result["note"], bool(result["wrong"] or result["gaps"])), ("The reason", True) if wrong else ("", False), answer)  # marks only on what is wrong
        return "wrong" if wrong else "right" if result["right"] else "doubt"

    def test_without_the_teacher_only_what_is_certain_is_wrong(self):
        for answer, ours in self.GOOD:
            for question in ("Translate: x", "Fix: The lessons is too simple."):
                self.assertEqual(self.found(question, ours, answer), "doubt", answer)
        for answer, ours in self.BAD:
            self.assertEqual(self.found("Translate: x", ours, answer), "doubt", answer)  # never right
            self.assertEqual(self.found(f"Fix: {answer}.", ours, answer), "wrong", answer)
        fix = self.FIX
        for question, ours, answer, found in (
                (*fix, "the lessons are too simple", "right"), ("Translate: x", "They are not ready.", "They aren't ready", "right"), ("Translate: x", "I can't go.", "I cannot go", "right"),
                (*fix, "Well, the lessons is too simple.", "wrong"), ("Translate: x", "I finished the task.", "asdf", "wrong"), ("Translate: x", "I have to go now.", "Eu tenho que ir agora", "wrong"),
                ("Translate: x", "Thanks.", "Thank you", "doubt"), ("Fix: I am agree with you.", "I agree with you.", "I am sure I agree with you", "doubt")):
            self.assertEqual(self.found(question, ours, answer), found, answer)

    def test_the_reason_never_gives_the_answer(self):
        self.assertEqual(teacher.quick_check(*self.FIX, "The lessons is too simple", "Say: the lessons are too simple.")["note"], "")
        with mock.patch.object(teacher, "correct", return_value=[{"wrote": "is", "correct": self.FIX[1], "why": "'Lessons' is plural"}]):
            self.assertEqual(teacher.check(*self.FIX, "The lessons is too simple")["note"], "'Lessons' is plural")

    def test_the_lightest_teacher_gives_no_reasons(self):
        import server

        async def here(_, function, *args):
            return function(*args)
        body = server.Check(question="Translate: x", expected="I agree with you.", answer="I am agree with you", why="Agree is a verb")
        for one, why, note in ((models.LITTLE, "Agree is a verb", "Agree is a verb"), (models.LITTLE, "", ""), (models.MIDDLE, "", "Missing 'am'")):
            for found, says in (([{"wrote": "am", "correct": "", "why": "Missing 'am'"}], None), ([], {"right": False, "note": "Missing 'am'"})):
                with mock.patch.object(server, "on_models", here), mock.patch.object(server, "active", one), mock.patch.object(teacher, "correct", return_value=found), mock.patch.object(teacher, "_json", return_value=says):
                    result = asyncio.run(server.check(body.model_copy(update={"why": why})))
                self.assertEqual((result["right"], result["note"], result["wrong"]), (False, note, [1]))

    def test_the_teacher_decides_a_different_answer(self):
        with mock.patch.object(teacher, "correct", return_value=[]):
            for said, found in (({"right": True}, (True, False)), ({"right": False, "note": "No."}, (False, False)), (ValueError(), (False, True))):
                with mock.patch.object(teacher, "_json", side_effect=[said]):
                    result = teacher.check("Translate: x", "I'd rather wait.", "I prefer to wait.")
                self.assertEqual((result["right"], result["doubt"]), found)

    def test_the_teacher_is_asked_unless_it_cannot(self):
        import server

        body = lambda answer: server.Check(question="Translate: x", expected="I'd rather wait.", answer=answer)
        before, no = store.fingerprint(), server.HTTPException(409, "Not enough free memory")
        for answer, writing, says, asked, found in (("i'd rather wait", False, None, 0, "right"), ("I prefer to wait.", False, {"right": True, "doubt": False}, 1, "right"),
                                                    ("I prefer to wait.", True, None, 0, "doubt"), ("I prefer to wait.", False, no, 1, "doubt"), ("I prefer to wait.", False, ValueError("x"), 1, "doubt")):
            with mock.patch.dict(server.writing, on=writing), mock.patch.object(server, "on_models", mock.AsyncMock(side_effect=[says])) as models_, mock.patch("builtins.print"):
                result = asyncio.run(server.check(body(answer)))
            self.assertEqual((models_.call_count, "right" if result["right"] else "doubt" if result["doubt"] else ""), (asked, found))
        self.assertEqual(store.fingerprint(), before)


class NoReasons(Files):
    def test_a_correction_of_the_lightest_teacher_has_no_reason(self):
        import server

        async def here(_, function, *args):
            return function(*args)
        found = {"wrote": "I am agree", "correct": "I agree", "why": "It does not take a subject.", "type": "verb-form"}
        for one, text, why in ((models.MIDDLE, "I am agree", found["why"]), (models.LITTLE, "So I am agreed", "")):
            with mock.patch.multiple(server, on_models=here, active=one), mock.patch.object(teacher, "_correct", return_value=[{**found, "wrote": text}]):
                shown = asyncio.run(server.correct(server.Correct(text=f"{text} with you.")))["mistakes"]
            self.assertEqual(shown, [{**found, "wrote": text, "why": why}])
        self.assertEqual([(m["wrote"], m["type"], m["why"]) for m in store.mistakes()], [("I am agree", "verb-form", found["why"]), ("So I am agreed", "verb-form", "")])  # the saved reason stays


class LastPractice(Files):
    """Recordings on the disk: only the last practice, only when the student turned it on."""

    SOUND = np.zeros(1600, np.float32)
    MARGINS = [{"word": "three", "position": 1, "sound": "th", "expected": "θɹi", "heard": "tɹi", "margin": 3.4}, {"word": "ship", "position": 0, "sound": "short-i", "expected": "ʃɪp", "heard": "ʃip", "margin": -1.2}]

    def keep(self, practice="a", sentence="Ship three."):
        return last_practice.keep(practice, self.SOUND, sentence, self.MARGINS, {"reasons": [], "findings": [], "unsure": []})

    def files(self):
        return sorted(p.name for p in last_practice.folder().iterdir()) if last_practice.folder().exists() else None

    def test_off_means_no_file_at_all(self):
        self.assertEqual((self.keep(), last_practice.info()["on"], self.files()), ("", False, None))
        last_practice.clear()
        last_practice.turn(False)
        self.assertEqual(list(store.ROOT.iterdir()), [])

    def test_the_server_keeps_nothing_unless_it_is_on(self):
        import server

        result = lambda *_: {"reasons": [], "findings": [], "unsure": [], "times": [], "margins": self.MARGINS}
        ask = lambda lesson="", practice="a": asyncio.run(server.pronounce(None, "Ship three.", lesson, practice))
        with mock.patch.object(server, "_audio", mock.AsyncMock(return_value=self.SOUND)), mock.patch.object(server, "on_models", mock.AsyncMock(side_effect=result)), mock.patch.object(server.level, "after_pronunciation"):
            self.assertEqual((ask()["kept"], self.files()), ("", None))
            last_practice.turn(True)
            self.assertEqual((ask("intro")["kept"], ask(practice="")["kept"], self.files()), ("", "", ["keep.on"]))  # a lesson and a test are not a practice
            one = ask()
            self.assertEqual((one["kept"], "margins" in one), (last_practice.tries()[0]["id"], False))
            with mock.patch.object(last_practice, "keep", side_effect=OSError("disk full")), mock.patch("builtins.print"):
                self.assertEqual(ask()["kept"], "")  # the feedback still comes

    def test_a_new_practice_replaces_the_old_one(self):
        last_practice.turn(True)
        self.keep()
        self.keep()
        self.assertEqual(self.files(), ["keep.on", "tries.jsonl", "try-001.wav", "try-002.wav"])
        self.keep("b", "Another one.")
        self.assertEqual((self.files(), [t["sentence"] for t in last_practice.tries()]), (["keep.on", "tries.jsonl", "try-001.wav"], ["Another one."]))
        with wave.open(str(last_practice.folder() / "try-001.wav")) as sound:
            self.assertEqual((sound.getframerate(), sound.getnchannels(), sound.getnframes()), (16000, 1, 1600))
        self.assertEqual((last_practice.folder() / "try-001.wav").stat().st_mode & 0o077, 0)  # only for this user

    def test_the_oldest_tries_leave(self):
        last_practice.turn(True)
        for _ in range(last_practice.TRIES + 2):
            self.keep()
        self.assertEqual((len(last_practice.tries()), last_practice.tries()[0]["file"], len(self.files())), (30, "try-003.wav", 32))
        with mock.patch.object(last_practice, "BYTES", 12_000):
            self.keep()
            self.assertLessEqual(last_practice._size(), 12_000)
        self.assertEqual(last_practice.tries()[-1]["file"], "try-033.wav")
        self.assertEqual(len(self.files()), len(last_practice.tries()) + 2)

    def test_deleting_takes_only_our_files(self):
        last_practice.turn(True)
        self.keep()
        (last_practice.folder() / "my notes.txt").write_text("mine")
        last_practice.clear()
        self.assertEqual((self.files(), last_practice.info()["on"]), (["keep.on", "my notes.txt"], True))
        self.keep()
        last_practice.turn(False)
        self.assertEqual((self.files(), last_practice.info()["on"], self.keep()), (["my notes.txt"], False, ""))

    def test_a_link_is_never_followed(self):
        with tempfile.TemporaryDirectory() as other:
            other = Path(other)
            for name in ("keep.on", "tries.jsonl", "try-001.wav"):
                (other / name).write_text("mine")
            last_practice.folder().symlink_to(other)  # the folder itself
            self.assertEqual((last_practice.info()["on"], self.keep()), (False, ""))
            self.assertRaises(OSError, last_practice.turn, True)
            last_practice.clear()
            last_practice.turn(False)
            last_practice.folder().unlink()
            last_practice.turn(True)
            for name in ("try-001.wav", "tries.jsonl"):
                (last_practice.folder() / name).symlink_to(other / name)
            self.assertRaises(OSError, self.keep)
            (last_practice.folder() / "tries.jsonl").unlink()
            last_practice.clear()
            self.keep()
            last_practice.turn(False)
            self.assertEqual(self.files(), ["try-001.wav"])  # the link stays, and what it shows too
            self.assertEqual({p.read_text() for p in other.iterdir()}, {"mine"})

    def test_i_said_it_right_changes_only_the_mark(self):
        last_practice.turn(True)
        id = self.keep()
        before, scores = last_practice.tries()[0], store.fingerprint()
        self.assertTrue(last_practice.mark(id, 1, True))
        self.assertEqual(last_practice.tries()[0], {**before, "said_right": [1]})
        self.assertIn("I said it right", "\n".join(check_practice.report(last_practice.tries(), {"th": 3.0, "short-i": 1.0})))
        self.assertTrue(last_practice.mark(id, 1, False))
        self.assertEqual((last_practice.tries()[0]["said_right"], store.fingerprint()), ([], scores))
        last_practice.clear()
        self.keep()
        self.assertFalse(last_practice.mark(id, 1, True))  # a try that was deleted

    def test_the_report_uses_the_limits_of_today(self):
        last_practice.turn(True)
        self.keep()
        for limit, found in ((3.0, "red"), (4.0, "yellow")):
            lines = check_practice.report(last_practice.tries(), {"th": limit, "short-i": 1.0})
            self.assertIn("Ship three.", lines[1])
            self.assertTrue(lines[2].endswith("ok") and lines[3].endswith(found), lines)


class Voices(unittest.TestCase):
    def test_a_word_that_was_not_said_well_gets_the_other_voice(self):
        import server

        self.addCleanup(voice._known.clear)
        patch = mock.patch.object(voice, "_for_ear", lambda audio: audio)  # it needs scipy
        patch.start()
        self.addCleanup(patch.stop)
        for expressive, answers, voices in ((True, [True], ["af_bella"]), (True, [False, True], ["af_bella", "af_kore"]), (False, [False, False], ["af_bella", "af_kore"]), (True, [False, False, True], ["af_bella", "af_kore", "expressive"])):
            voice._known.clear()
            with mock.patch.object(voice, "_light", return_value=np.full(voice.RATE, 0.1, np.float32)) as light, mock.patch.object(voice, "_expressive", lambda text: light(text, "expressive")):
                voice.speak("three", expressive=expressive, good=mock.Mock(side_effect=answers))
                voice.speak("three", expressive=expressive, good=mock.Mock(side_effect=AssertionError("checked again")))
            self.assertEqual([c[0][1] for c in light.call_args_list], voices)
        with mock.patch.dict(server.status, dict.fromkeys(server.status, "asleep")), mock.patch.object(server, "_transcribe", return_value="A three."):
            self.assertTrue(server._good_word(None, "three"))  # nothing loads for this
            server.status["transcriber"] = "ready"
            self.assertFalse(server._good_word(None, "three"))

    def test_a_word_alone_is_said_like_a_sentence_at_normal_speed(self):
        for text, who, level_, expected in (("three", "teacher", "A1", ("Three.", "af_bella", 1.0)), ("API", "teacher", "A1", ("API.", "af_bella", 1.0)), ("ready?", "other", "A1", ("Ready?", "am_michael", 1.0)),
                                            ("thank you", "teacher", "A1", ("Thank you.", "af_heart", 1.0)), ("Tell me more, please.", "teacher", "A1", ("Tell me more, please.", "af_heart", 0.85))):
            with mock.patch.object(voice, "_light", return_value=np.full(voice.RATE, 0.1, np.float32)) as light:
                voice._known.clear()
                voice.speak(text, who, level_, expressive=False)
            asked = (*light.call_args[0], 1.0)[:3]
            self.assertEqual(asked, expected)
        voice._known.clear()

    def test_each_language_gets_its_voice(self):
        self.assertEqual(voice.segments('Boa pergunta. A palavra "deadline" quer dizer prazo final. When is yours?'),
                         [("pt", "Boa pergunta."), ("pt", "A palavra"), ("en", "deadline"), ("pt", "quer dizer prazo final."), ("en", "When is yours?")])

    def test_load_really_loads_after_the_models_slept(self):
        def model(text, *_):
            voice._models["expressive"] = "loaded"
            return np.full(voice.RATE, 0.1, np.float32)

        self.addCleanup(voice._known.clear)
        self.addCleanup(voice._models.clear)
        with mock.patch.object(voice, "_expressive", side_effect=model), mock.patch.object(voice, "_light", side_effect=model):
            voice.speak("Hello there, are you ready?")
            voice.unload()
            voice.load()
        self.assertTrue(voice._models)

    def test_names_do_not_make_a_sentence_portuguese(self):
        self.assertFalse(teacher.is_portuguese("I am from São Paulo and I do backend"))

    def test_the_teacher_stops_only_for_repeated_mistakes_or_long_turns(self):
        mistake = {"wrote": "I finish", "correct": "I finished", "type": "verb-tense", "why": ""}
        self.assertEqual(teacher.interruption([mistake], [], 10), "")
        self.assertIn("I finished", teacher.interruption([mistake], ["verb-tense"], 10))
        self.assertTrue(teacher.interruption([], [], 90))


class Memory(Files):
    def test_recall_is_relevant_linked_and_small(self):
        store.add_mistakes([{**MISTAKE, "wrote": "deploy a icon", "correct": "deploy an icon"},
                            {**MISTAKE, "wrote": "a umbrella", "correct": "an umbrella"}])
        store.add_notes("", ["They maintain a payments service in Go."] + [f"They like hobby number{i}." for i in range(200)])
        found = memory.recall("I deployed something")
        self.assertIn("deploy an icon", found[0])
        self.assertTrue(any("umbrella" in f for f in found))  # reached through the shared type
        self.assertIn("payments", memory.recall("Our payment service was down")[0])
        self.assertEqual(memory.recall("zebra"), [])
        self.assertLessEqual(sum(map(len, memory.recall("hobby"))), memory.BUDGET)


class Corrections(unittest.TestCase):
    def answer(self, text, sentence="I sended a icon to you"):
        with mock.patch.object(teacher, "_generate", return_value=text):
            return teacher.correct(sentence)

    def test_invented_or_empty_corrections_are_dropped(self):
        reply = ('{"mistakes": [{"wrote": "a icon", "correct": "an icon", "why": "Vowel.", "type": "article"},'
                 '{"wrote": "never said", "correct": "x", "why": "y", "type": "article"},'
                 '{"wrote": "to you", "correct": "To you.", "why": "y", "type": "article"}]}')
        self.assertEqual([m["wrote"] for m in self.answer(reply)], ["a icon"])

    def corrected(self, sentence, fixed, *mistakes, acceptable="no"):
        items = [{"wrote": w, "correct": c, "why": "x", "type": t} for w, c, t in mistakes]
        with mock.patch.object(teacher, "_generate", side_effect=[json.dumps({"fixed": fixed, "mistakes": items}), *[acceptable] * 3]):
            return [(m["wrote"], m["correct"]) for m in teacher.correct(sentence)]

    def test_good_engineer_talk_is_not_corrected(self):
        said = "I fix it because. The deploy was broken, yeah, I was, I was there"
        fixed = "I fixed it because the deployment was broken, yes, I was there"
        self.assertEqual(self.corrected(said, fixed, ("I fix", "I fixed", "verb-tense"), ("because", "because the deploy", "missing-word"),
                                        ("deploy", "deployment", "wrong-word"), ("yeah", "yes", "wrong-word"),
                                        ("I was, I was", "I was", "wrong-word")), [("I fix", "I fixed")])
        self.assertEqual(self.corrected("Somebody changed it", "Someone changed it", ("Somebody", "Someone", "wrong-word"), acceptable="yes"), [])
        self.assertEqual(self.corrected("Yesterday I deploy it", "Yesterday I deployed it", ("deploy", "deployed", "verb-tense")), [("deploy", "deployed")])

    def test_a_half_quoted_change_is_completed_from_the_fixed_sentence(self):
        self.assertEqual(self.corrected("How I can run it?", "How can I run it?", ("How I can", "How can", "word-order")), [("How I can", "How can I")])
        self.assertEqual(self.corrected("I finish also the docs", "I also finished the docs", ("also", "removed", "word-order")),
                         [("I finish also", "I also finished")])

    def test_only_trusted_mistakes_stop_the_student(self):
        for kind, wrote, stops in (("verb-tense", "I fix", True), ("wrong-word", "I fix", False), ("preposition", "I fix", False), ("verb-form", "fix", False)):
            mistake = {"wrote": wrote, "correct": wrote + "ed", "type": kind, "why": ""}
            self.assertEqual(bool(teacher.interruption([mistake], [kind], 10)), stops, kind)

    def test_bad_json_means_no_corrections(self):
        for reply in ("", "sorry", '{"mistakes": 3}', '{"mistakes": [1, null]}', '{"other": []}'):
            self.assertEqual(self.answer(reply), [])


class Downloads(unittest.TestCase):
    """The real cache lookup, in an empty folder and without internet."""

    REPO = "a/b"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "models--a--b"
        self.snapshot = self.root / "snapshots" / ("a" * 40)
        for patch in (mock.patch("huggingface_hub.constants.HF_HUB_CACHE", folder.name), mock.patch("builtins.print")):
            patch.start()
            self.addCleanup(patch.stop)

    def leave_a_snapshot(self):
        self.snapshot.mkdir(parents=True, exist_ok=True)
        (self.root / "refs").mkdir(exist_ok=True)
        (self.root / "refs" / "main").write_text("a" * 40)
        return str(self.snapshot)

    def ensure(self, online, arrives=True):
        """How many times it asked the internet, and how many times it downloaded."""
        downloads = []
        cached = download.snapshot_download

        def fetch(repo, local_files_only=False):
            if local_files_only:
                return cached(repo, local_files_only=True)
            downloads.append(repo)
            path = self.leave_a_snapshot()
            if not arrives:
                raise OSError("interrupted")
            return path

        with mock.patch.object(download, "snapshot_download", side_effect=fetch), \
                mock.patch.object(download, "model_info", side_effect=None if online else OSError("offline")) as asked:
            download.ensure(self.REPO)
        return asked.call_count, len(downloads)

    def test_an_interrupted_download_is_completed_once(self):
        with self.assertRaises(OSError):
            self.ensure(online=True, arrives=False)
        self.assertEqual(self.ensure(online=True), (1, 1))
        self.assertTrue(download.complete(self.REPO))
        self.assertEqual(self.ensure(online=False), (0, 0))  # complete: a normal start does not need internet

    def test_offline_uses_the_copy_but_does_not_call_it_complete(self):
        self.leave_a_snapshot()
        self.assertEqual(self.ensure(online=False), (1, 0))
        self.assertFalse((self.snapshot / download.DONE).exists())
        self.assertEqual(self.ensure(online=True), (1, 1))

    def test_offline_without_a_copy_stops(self):
        with self.assertRaises(OSError):
            self.ensure(online=False)

    def test_the_tokenizer_of_chatterbox_is_in_the_list(self):
        self.assertIn("mlx-community/S3TokenizerV2", download.REPOS)


REAL_SLEEP = asyncio.sleep


class Room(unittest.TestCase):
    """What loads with each amount of free memory. Nothing ever uses the reserve, and a call never changes its models."""

    CALL = ["transcriber", "teacher", "voice"]  # as the page asks for them

    def setUp(self):
        import server

        self.server, self.base, self.lost, self.loads, self.swap, self.on_disk, self.broken, self.python = server, 0, [], [], 0, False, (), 0
        for patch in (mock.patch.dict(server.status), mock.patch.dict(server.used, clear=True), mock.patch.object(server, "call", set()),
                      mock.patch.object(server, "expressive", False), mock.patch.object(server, "active", None), mock.patch.object(server, "failed", None), mock.patch.object(server, "_tidy", lambda: None),
                      mock.patch.object(server, "swap_before", None), mock.patch.object(server, "swapped", False),
                      mock.patch.object(server, "swap_last", 0), mock.patch.object(server, "swap_grew", float("-inf")), mock.patch.object(server, "saying", 0),
                      mock.patch.object(server.monitor, "available", self.free), mock.patch.object(server.monitor, "footprint", self.footprint), mock.patch.object(server.monitor, "swap", lambda: self.swap),
                      mock.patch.object(server.monitor, "apps", lambda *_: [{"name": n, "gb": g} for n, g in (("Local Tutor", 9), ("WindowServer", 6), ("Docker", 5.24))]),
                      mock.patch.object(server, "fits", None), mock.patch.object(server, "moved", float("-inf")),
                      mock.patch.object(server, "borrowed", False), mock.patch.object(server, "unfit", set()),
                      mock.patch.object(server, "jobs", 0), mock.patch.dict(server.doing, clear=True), mock.patch.dict(server.writing, on=False),
                      mock.patch.object(server, "_warm", self.warm), mock.patch.object(server, "_unload", mock.Mock(side_effect=self.unload)),
                      mock.patch.object(server.asyncio, "sleep", mock.AsyncMock()),
                      *(mock.patch.object(models, name, getattr(models, name)) for name in ("current", "TEACHERS", "SPARE", "RESERVE_GB")),
                      mock.patch.object(server.download, "complete", lambda repo: self.on_disk), mock.patch.object(server, "last_use", 0)):
            patch.start()
            self.addCleanup(patch.stop)

    def mac(self, memory_gb, free, on_disk=False):
        """A Mac just started, with this memory in total and free."""
        models.current = models.choose(memory_gb)[0]
        models.TEACHERS, models.RESERVE_GB = models.current.teachers, models.reserve(memory_gb)
        models.SPARE, self.on_disk = None if models.current.name == "small" else models.LITTLE, on_disk
        self.server.status.update(dict.fromkeys(self.server.status, "asleep"))
        self.server.expressive, self.server.active, self.base, self.python, self.server.failed = False, None, free, 0, None
        for group in (self.lost, self.loads, self.server.call):
            group.clear()

    def footprint(self):
        """What the process really uses: the models, and Python with its libraries from the first model on."""
        size = {"teacher": self.server.active.keeps if self.server.active else 0, "transcriber": 0.46, "ear": 1.3,
                "voice": 1.35 if self.server.expressive else 0.35}
        return self.python + sum(size[m] for m, s in self.server.status.items() if s == "ready")

    def free(self):
        return round(self.base - self.footprint(), 2)

    def peak(self):
        """The reserve, and the work of the models that are loaded."""
        work = self.server.active.work_gb if self.server.status["teacher"] == "ready" else 0.15
        return models.RESERVE_GB + max(work, 0.75 if self.server.expressive and self.server.status["voice"] == "ready" else 0)

    def warm(self, name, *_):
        if name == "teacher" and self.server.active.label in self.broken:
            self.server.status[name] = "error"
            return
        self.loads.append(name)
        self.server.status[name] = "ready"
        if name == "teacher" or not self.python:
            self.python = (self.server.active or models.TEACHERS[0]).base_gb
        self.assertGreaterEqual(self.free(), self.peak() - 0.01, f"the {name} used the reserve")

    def unload(self, name, keep_light=False):
        self.lost.append((name, "light") if keep_light else name)
        if name == "voice":
            self.server.expressive = False
        if name == "teacher":
            self.server.borrowed = False
        if not keep_light:
            self.server.status[name] = "asleep"

    def ask(self, *jobs):
        """Each job is a model, or the list of models that the page wakes for a call. The errors, in order."""
        async def one(job):
            try:
                await (self.server.wake(self.server.Wake(models=job)) if isinstance(job, list) else self.server.on_models(job, lambda: None))
            except self.server.HTTPException as error:
                self.detail = error.detail
                return error.status_code

        async def everything():
            return [await one(job) for job in jobs]

        with mock.patch.object(self.server, "_waking", asyncio.Lock()):
            return asyncio.run(everything())

    def loaded(self):
        names = {"voice": "expressive" if self.server.expressive else "light", "teacher": self.server.active and self.server.active.label}
        return {names.get(m, m) for m, s in self.server.status.items() if s == "ready"}

    def write(self, back=True):
        """The teacher that writes now, or the error."""
        async def job():
            try:
                label = await self.server._on_writer(lambda: self.server.active.label)
            except self.server.HTTPException as error:
                return error.status_code
            if back:
                await self.server._give_back()
            return label

        with mock.patch.object(self.server, "_waking", asyncio.Lock()):
            return asyncio.run(job())

    def test_a_better_teacher_writes_when_it_fits_alone(self):
        """24 GB: the 9B needs 9.9 alone and 10.7 in a call. The reserve is checked at each load."""
        for free, writer, caller in ((9.8, "4B", "4B"), (10, "9B", "4B"), (10.6, "9B", "4B"), (10.8, "9B", "9B"), (7, 409, "")):
            for before in ((), ("voice", "ear"), ("teacher", "voice")):
                with self.subTest(free=free, before=before):
                    self.mac(24, free)
                    self.ask(*before)
                    self.assertEqual(self.write(), writer)
                    self.assertFalse(self.server.borrowed)
                    self.assertEqual("9B" in self.loaded(), caller == "9B")  # too big for a call: it does not stay
                    self.assertEqual(self.ask(self.CALL), [None if caller else 409])
                    if caller:
                        self.assertIn(caller, self.loaded())

    def test_a_call_during_the_writing_gets_its_own_teacher(self):
        self.mac(24, 10.2)
        self.assertEqual(self.write(back=False), "9B")
        self.assertEqual((self.server.borrowed, self.loaded()), (True, {"9B"}))
        self.assertEqual((self.server.read_teacher()["teacher"], self.server._better()), ("4B", None))  # what a call would get
        self.assertEqual(self.write(back=False), "9B")
        self.assertEqual(self.loads, ["teacher"])  # the next text does not load it again
        self.assertEqual(self.ask(self.CALL), [None])
        self.assertEqual(self.loaded(), {"4B", "transcriber", "expressive"})
        self.assertFalse(self.server.borrowed)

    def test_the_writer_takes_nothing_from_a_student_who_is_here(self):
        for what in ("lesson", "test", "call"):
            self.mac(24, 10.2)
            self.ask("voice")
            self.server._now_doing("page", [what])
            self.assertEqual(self.write(), "4B", what)
            self.assertIn("voice", {m for m, s in self.server.status.items() if s == "ready"})
            self.server._now_doing("page", [])

    def test_a_writer_that_does_not_load_is_not_tried_again(self):
        self.mac(24, 10.2)
        self.broken = ("9B",)
        self.assertEqual((self.write(), self.write()), ("4B", "4B"))
        self.assertEqual(self.server.unfit, {models.BIG})

    def test_a_call_on_every_mac(self):
        table = [  # memory, free, what is loaded, what stays free, and if the 2B is on the disk
            (8, 2.8, set(), 2.8), (8, 3, {"2B"}, 1.25), (8, 3.8, {"2B", "transcriber", "light"}, 1.24),
            (16, 6.9, set(), 6.9), (16, 7.1, {"4B"}, 3), (16, 7.9, {"4B", "transcriber", "light"}, 2.99), (16, 9, {"4B", "transcriber", "expressive"}, 3.09),
            (18, 8.1, {"4B", "transcriber", "light"}, 3.19),
            (24, 7.7, set(), 7.7), (24, 7.9, {"4B"}, 3.8), (24, 8.7, {"4B", "transcriber", "light"}, 3.79), (24, 9.7, {"4B", "transcriber", "expressive"}, 3.79),
            (24, 10.6, {"4B", "transcriber", "expressive"}, 4.69), (24, 10.8, {"9B", "transcriber", "light"}, 3.69), (24, 11.8, {"9B", "transcriber", "expressive"}, 3.69), (36, 12, {"9B", "transcriber", "light"}, 4.89),
            (16, 3.6, {"2B"}, 1.85, True), (16, 4.4, {"2B", "transcriber", "light"}, 1.84, True), (16, 7.9, {"4B", "transcriber", "light"}, 2.99, True), (18, 5, {"2B", "transcriber", "light"}, 2.44, True),
            (24, 4.2, set(), 4.2, True), (24, 5, {"2B"}, 3.25, True), (24, 5.2, {"2B", "transcriber", "light"}, 2.64, True), (24, 8.7, {"4B", "transcriber", "light"}, 3.79, True)]
        for memory_gb, free, loaded, stays, *on_disk in table:
            with self.subTest(mac=memory_gb, free=free, on_disk=on_disk):
                self.mac(memory_gb, free, bool(on_disk))
                whole = len(loaded) == 3
                self.assertEqual(self.ask(self.CALL), [None if whole else 409])
                loads = len(self.loads)
                errors = self.ask(*self.CALL * 3)
                self.assertEqual(errors[1::3], [None if loaded else 409] * 3)  # typing works with the teacher alone
                self.assertEqual(errors[0::3] + errors[2::3], [None if whole else 409] * 6)
                self.assertEqual((self.loaded(), self.free(), self.lost, len(self.loads)), (loaded, stays, [], loads))
                self.assertGreaterEqual(self.free(), models.RESERVE_GB)
                if os.environ.get("SHOW"):
                    print(f"\n{memory_gb:>3} GB, {free:>4} free: {' + '.join(sorted(loaded)) or '409':<30} stays free {stays:.2f} (reserve {models.RESERVE_GB:.1f}){' 2B on disk' * len(on_disk)}", end="")

    def test_the_refusal_says_what_is_missing_and_what_to_close(self):
        self.mac(24, 5)
        self.ask("teacher")
        self.assertEqual(self.detail, "Not enough free memory for the teacher: 2.8 GB are missing. Close Docker, which uses the most (5.2 GB), and try again.")
        with mock.patch.object(self.server.monitor, "apps", lambda *_: [{"name": "Google Chrome", "gb": 4}]):
            self.ask("teacher")
        self.assertIn("Close some tabs of Google Chrome, which", self.detail)  # the page of the tutor is there

    def test_the_9b_comes_back_only_after_a_sleep(self):
        for free, label in ((9, "4B"), (5.5, "2B")):
            self.mac(24, free, on_disk=True)
            self.ask(self.CALL)
            self.base = 14  # Docker was closed in the middle of the call
            self.assertEqual(self.ask("teacher", "transcriber", self.CALL), [None] * 3)
            self.assertIn(label, self.loaded())
            with mock.patch.object(self.server.monitor, "snapshot", lambda: {"memory": {"available": 5}}):
                self.assertIn(f"{label} teacher, a lighter", self.server.read_monitor()["size"]["teacher"])
            self.server._sleep()
            self.ask(self.CALL)
            self.assertEqual(self.loaded(), {"9B", "transcriber", "expressive"})

    def test_a_call_never_steps_down_to_another_teacher(self):
        self.mac(24, 12, on_disk=True)
        self.ask(self.CALL)
        self.base, self.swap = 8, 1  # another app took 4 GB, and the Mac swaps
        self.server.used["teacher"] = time.monotonic() - 170  # the student speaks for long
        self.server.last_use = time.monotonic() - 5
        self.step_down()
        self.assertEqual(self.ask(*["transcriber", "teacher", "voice"] * 3), [None] * 9)
        self.assertEqual((self.loaded(), self.loads), ({"9B", "transcriber", "light"}, ["teacher", "voice", "transcriber"]))

    def test_our_own_idle_models_leave_for_the_teacher(self):
        for free, teacher_, lost in ((14, "9B", []), (12, "9B", ["ear"]), (10.8, "9B", ["ear"]), (8.7, "4B", ["ear"])):
            with self.subTest(free=free):
                self.mac(24, free)
                self.assertEqual(self.ask("voice", "ear", "transcriber"), [None] * 3)
                self.lost.clear()
                self.assertEqual(self.ask("teacher"), [None])
                self.assertEqual((self.server.active.label, self.lost), (teacher_, lost))

    def test_the_voice_gets_light_for_the_teacher_when_another_app_grew(self):
        self.mac(24, 12)
        self.ask("voice")
        self.base = 10.8
        self.ask("teacher")
        self.assertEqual((self.loaded(), self.lost), ({"9B", "light"}, [("voice", "light")]))

    def test_the_teacher_alone_can_take_every_place(self):
        self.mac(24, 8)
        self.assertEqual(self.ask("voice", "transcriber", "teacher"), [None] * 3)
        self.assertEqual(self.loaded(), {"4B"})

    def test_typing_with_little_memory_does_not_take_turns_loading(self):
        self.mac(24, 7.9)
        self.assertEqual(self.ask(*["teacher", "voice"] * 3), [None, 409] * 3)
        self.assertEqual(self.loads, ["teacher"])

    def test_the_voice_keeps_the_place_of_the_transcriber(self):
        self.mac(24, 9)
        self.assertEqual(self.ask("teacher", "voice", self.CALL), [None] * 3)
        self.assertEqual((self.loaded(), self.lost), ({"4B", "transcriber", "light"}, []))

    def test_an_old_call_does_not_protect_its_models(self):
        self.mac(16, 8)
        self.ask(self.CALL)
        self.server.used.update(dict.fromkeys(self.server.used, time.monotonic() - self.server.CALL_SECONDS - 1))
        self.assertEqual(self.ask("ear"), [None])
        self.assertNotIn("4B", self.loaded())

    def test_on_a_small_mac_the_ear_is_alone(self):
        for free in (4, 20):
            self.mac(8, free)
            self.ask(self.CALL)
            self.assertEqual((self.ask("ear"), self.loaded()), ([None], {"ear"}))
            self.assertEqual((self.ask("teacher"), self.loaded()), ([None], {"2B"}))

    def test_requests_at_the_same_time_load_once(self):
        self.mac(24, 12)

        async def together():
            await asyncio.gather(*(self.server._wake(m) for m in ("teacher", "teacher", "transcriber")))

        with mock.patch.object(self.server, "_waking", asyncio.Lock()):
            asyncio.run(together())
        self.assertEqual(self.loads, ["teacher", "transcriber"])

    def step_down(self):
        with mock.patch.object(self.server, "_waking", asyncio.Lock()):
            asyncio.run(self.server._step_down())

    def test_new_swap_takes_the_expressive_voice_and_stops_new_loads(self):
        self.mac(24, 12)
        self.swap = 4  # from before: not our problem
        self.ask(self.CALL)
        self.assertIn("expressive", self.loaded())
        self.swap = 4.2
        self.step_down()
        self.assertEqual((self.lost, self.server._spare()), ([], True))
        self.swap = 4.4
        self.server.saying = 1
        self.step_down()
        self.assertEqual(self.lost, [])  # not in the middle of a message
        self.server.saying = 0
        self.step_down()
        self.assertEqual((self.loaded(), self.server._spare()), ({"9B", "transcriber", "light"}, False))
        self.assertEqual(self.ask("teacher", "voice", "transcriber"), [None] * 3)
        self.assertEqual(self.loads, ["teacher", "voice", "transcriber"])
        with mock.patch.object(self.server.monitor, "snapshot", lambda: {"memory": {"available": 5}}):
            self.assertIn("SSD", self.server.read_monitor()["size"]["warning"])
        self.server.swap_grew -= 121  # two minutes without new swap
        self.step_down()
        with mock.patch.object(self.server.monitor, "snapshot", lambda: {"memory": {"available": 5}}):
            self.assertEqual(self.server.read_monitor()["size"]["warning"], "")
        self.assertTrue(self.server._spare())
        self.ask("voice")
        self.assertIn("light", self.loaded())  # it does not bring the swap back
        self.server._sleep()
        self.ask(self.CALL)
        self.assertIn("expressive", self.loaded())  # everything left: a new start

    def announced(self):
        now = self.server.read_teacher()
        return now["teacher"], now["missing"]

    def test_the_real_runs_load_what_was_announced(self):
        """The numbers of a 24 GB Mac: a fresh start, after a call and after the ear, the transcriber and the voice of a test."""
        server = self.server
        with mock.patch.object(server.monitor, "available", lambda: self.now[0]), mock.patch.object(server.monitor, "footprint", lambda: self.now[1]), \
                mock.patch.object(self, "peak", lambda: -99):
            for self.now, ready, loud in (((9.9, 0.06), (), True), ((7.8, 1.8), ("transcriber", "voice"), False)):
                self.mac(24, 0, on_disk=True)
                server.status.update(dict.fromkeys(ready, "ready"))
                self.assertEqual((self.announced()[0], server._expressive_fits()), ("4B", loud))
                self.assertAlmostEqual(self.announced()[1], 0.9, delta=0.21)
                self.assertEqual(self.ask("teacher"), [None])
                self.assertEqual(server.active.label, "4B")
            # After the call, with the 4B still there: no promise, and no loading.
            self.now = 5.0, 4.96
            server.status.update(dict.fromkeys(server.status, "ready"), ear="asleep")
            now = server.read_teacher()
            self.assertEqual((now["teacher"], now["up"], now["missing"], server._better()), ("4B", "", 0.7, None))
            # A fresh start needs 10.7 GB for the 9B.
            for free, label in ((10.6, "4B"), (10.7, "9B")):
                self.mac(24, 0)
                self.now = free, 0.06
                self.assertEqual(self.announced()[0], label)
                self.ask("teacher")
                self.assertEqual(server.active.label, label)

    def test_what_is_announced_loads_at_every_amount_of_memory(self):
        for on_disk in (False, True):
            for tenths in range(30, 130):
                for before in ((), ("voice",), ("voice", "ear", "transcriber", "voice")):
                    self.mac(24, tenths / 10, on_disk)
                    self.ask(*before)
                    label = self.announced()[0]
                    self.ask("teacher")
                    self.assertEqual(self.server.active.label if self.server.status["teacher"] == "ready" else "", label, (tenths, before, on_disk))

    def test_the_teacher_is_more_important_than_the_expressive_voice(self):
        """The order of a level test."""
        self.mac(24, 10.8, on_disk=True)
        for job in ("voice", "ear", "transcriber", "voice", "ear", "voice"):
            self.assertEqual(self.announced(), ("9B", 0))
            self.assertEqual(self.ask(job), [None])
        self.assertEqual(self.loaded(), {"ear", "transcriber", "light"})
        self.assertEqual(self.ask("teacher", "voice"), [None] * 2)
        self.assertEqual((self.loaded(), self.lost, self.free()), ({"9B", "transcriber", "light"}, ["ear"], 3.69))

    def test_the_page_of_the_sounds_needs_only_the_ear_and_the_voice(self):
        for free, plain, sounds in ((6.8, "light", "light"), (7, "light", "expressive"), (9.7, "expressive", "expressive")):
            for what, wanted in ((None, plain), (["lesson"], plain), (["sounds"], sounds)):
                self.mac(24, free)
                self.server.doing.clear()
                if what:
                    self.server._now_doing("page", what)
                self.assertEqual(self.ask("voice", "ear"), [None] * 2, (free, what))
                self.assertIn(wanted, self.loaded(), (free, what))
        self.mac(24, 10.8)
        self.assertEqual(self.ask("voice", "ear"), [None] * 2)
        self.assertIn("expressive", self.loaded())
        self.server._now_doing("page", ["call"])
        self.assertEqual(self.ask(*self.CALL), [None] * 3)  # a call: the best teacher first
        self.assertEqual(self.loaded(), {"9B", "transcriber", "light"})

    def soon(self, *names):
        async def ask():
            return [(await self.server.ready_soon(self.server.Soon(model=n)))["ready"] for n in names]

        with mock.patch.object(self.server, "_waking", asyncio.Lock()):
            return asyncio.run(ask())

    def test_the_teacher_wakes_early_only_with_room_for_a_call(self):
        for free, writing, ready in ((10.8, False, "9B"), (8.7, False, "4B"), (4.4, False, ""), (10.8, True, "")):
            with self.subTest(free=free, writing=writing), mock.patch.dict(self.server.writing, on=writing):
                self.mac(24, free)
                self.assertEqual(self.soon("voice", "teacher")[1], bool(ready))
                self.assertEqual((self.server.active.label if self.server.active else "", "voice" in self.lost), (ready, False))

    def test_a_model_for_later_loads_only_beside_the_others(self):
        for free, label, ready in ((10.8, "9B", [True] * 3), (8.7, "4B", [True] * 3), (5.2, "2B", [True, False, True]), (4, "", [False] * 3)):
            with self.subTest(free=free):
                self.mac(24, free, on_disk=True)
                self.assertEqual(self.soon("voice", "ear", "transcriber"), ready)
                self.assertEqual((self.announced()[0], self.lost), (label, []))  # the teacher keeps its place
                self.assertEqual(self.ask("teacher"), [None if label else 409])
                self.assertEqual(self.server.active.label if label else "", label)

    def test_for_later_never_unloads_and_never_joins_the_ear_on_a_small_mac(self):
        self.mac(8, 20)
        self.assertEqual(self.soon("voice", "ear", "transcriber"), [True, False, True])
        self.ask("ear")
        self.assertEqual(self.soon("voice"), [False])
        self.assertEqual(self.loaded(), {"ear"})

    def test_even_an_expressive_voice_leaves_for_the_9b(self):
        self.mac(24, 10.8)
        self.ask("voice", "ear", "transcriber")
        self.server.expressive = True
        self.assertEqual(self.ask("teacher"), [None])
        self.assertEqual((self.loaded(), self.lost), ({"9B", "transcriber", "light"}, ["ear", ("voice", "light")]))

    def test_the_page_announces_memory_that_another_app_took(self):
        self.mac(24, 11)
        self.ask("voice", "ear")
        self.base = 9
        self.assertEqual(self.server.read_teacher()["teacher"], "4B")

    def test_the_warning_stays_while_swap_grows(self):
        self.mac(24, 12)
        self.ask(self.CALL)
        for self.swap in (0.4, 0.8, 1.2):
            self.server.swap_grew -= 121
            self.step_down()
            self.assertTrue(self.server._swapping())

    def test_old_swap_is_calm_and_new_swap_is_growing(self):
        now = [1000.0]

        def growing():
            self.step_down()
            with mock.patch.object(self.server.monitor, "snapshot", lambda: {"memory": {"available": 5}}):
                return self.server.read_monitor()["swap"]["growing"]

        self.mac(24, 12)
        self.server.swap_last = None  # the server just started
        with mock.patch.object(self.server.time, "monotonic", lambda: now[0]):
            self.swap = 9
            self.assertFalse(growing())
            for self.swap, seconds, expected in ((9.03, 15, False), (9.06, 15, True), (9.06, 110, True), (9.06, 15, False), (5, 15, False), (5.2, 15, True)):
                now[0] += seconds
                self.assertEqual(growing(), expected, self.swap)

    def test_the_level_test_starts_with_the_voice_that_fits_the_whole_session(self):
        for free, voice_, teacher_ in ((5.5, "light", "2B"), (8.8, "light", "4B"), (9.8, "expressive", "4B"), (10.8, "light", "9B"), (11.8, "expressive", "9B")):
            with self.subTest(free=free):
                self.mac(24, free, on_disk=True)
                self.assertEqual(self.ask("voice", "transcriber", "teacher", "voice"), [None] * 4)
                self.assertEqual((self.loaded(), self.lost), ({voice_, "transcriber", teacher_}, []))

    def test_nothing_loads_beside_a_call_that_swaps(self):
        self.mac(24, 12)
        self.ask(["teacher", "transcriber"])
        self.server.call.add("voice")
        self.server.used["voice"] = time.monotonic()
        self.swap = 1
        self.assertEqual(self.ask("voice"), [409])
        self.assertEqual(self.loaded(), {"9B", "transcriber"})

    def test_a_call_with_little_memory_stops_what_can_wait(self):
        self.mac(24, 9)
        self.ask(self.CALL)
        self.assertTrue(self.server._spare())
        self.base = 6  # another app took 3 GB
        self.assertFalse(self.server._spare())
        self.server.used["teacher"] -= self.server.CALL_SECONDS + 1
        self.assertTrue(self.server._spare())  # the call is over

    def test_the_9b_leaves_sooner_when_memory_is_short(self):
        for base, minutes, loaded in ((12, 4, True), (8, 2, True), (8, 4, False)):
            self.mac(24, 12)
            self.ask("teacher")
            self.base = base
            self.server.last_use = time.monotonic() - minutes * 60
            self.step_down()
            self.assertEqual("9B" in self.loaded(), loaded, (base, minutes))


class MovingUp(Room):
    """The memory over time, looking every 5 seconds: a small teacher gives its place to a better one."""

    def setUp(self):
        super().setUp()
        self.clock = 1000.0
        patch = mock.patch.object(self.server.time, "monotonic", lambda: self.clock)
        patch.start()
        self.addCleanup(patch.stop)

    def small(self, free=5.5, then=12):
        """A smaller teacher is loaded, nobody uses it, and then an app closes."""
        self.mac(24, free, on_disk=True)
        self.server.fits = None
        self.ask("teacher")
        self.clock += 30
        self.base = then

    def watch(self, seconds):
        async def look():
            for _ in range(0, seconds, 5):
                await self.server._look_up()
                self.clock += 5

        with mock.patch.object(self.server, "_waking", asyncio.Lock()):
            asyncio.run(look())
        return self.server.active.label if self.server.status["teacher"] == "ready" else None

    def press(self):
        with mock.patch.object(self.server, "_waking", asyncio.Lock()):
            return asyncio.run(self.server.best_teacher())

    def test_it_moves_up_when_the_memory_stays_free(self):
        for free, small in ((5.5, "2B"), (9, "4B")):
            self.server.moved = float("-inf")
            self.small(free)
            self.assertEqual(self.server.active.label, small)
            self.assertEqual(self.watch(20), small)  # 0, 5, 10 and 15 seconds
            self.assertEqual(self.watch(5), "9B")
            self.assertEqual((self.lost, self.loads), (["teacher"], ["teacher"] * 2))  # the small one left first

    def test_4b_and_expressive_voice_become_9b_and_light_voice(self):
        self.mac(24, 9.8)
        self.ask(self.CALL)
        self.assertEqual(self.loaded(), {"4B", "transcriber", "expressive"})
        self.server.call.clear()
        self.clock += 30
        self.base = 10.8
        self.assertEqual(self.watch(30), "9B")
        self.assertEqual(self.loaded(), {"9B", "transcriber", "light"})

    def test_close_but_not_enough_keeps_the_small_one(self):
        self.small(9, then=10.6)
        self.assertEqual(self.watch(60), "4B")
        self.assertEqual(self.lost, [])

    def test_one_good_reading_is_not_enough(self):
        self.small()
        for _ in range(4):
            self.base = 12
            self.watch(15)
            self.base = 6
            self.assertEqual(self.watch(5), "2B")

    def test_from_2b_to_4b_and_later_to_9b(self):
        self.small(then=9)
        self.assertEqual(self.watch(30), "4B")
        self.base = 12
        self.assertEqual(self.watch(260), "4B")  # not twice in five minutes
        self.assertEqual(self.watch(60), "9B")

    def test_never_in_the_middle_of_something(self):
        server = self.server
        for what in ("call", "lesson", "test"):
            self.small()
            server._now_doing("page", [what])
            self.assertEqual(self.watch(400), "2B", what)
            with self.assertRaises(server.HTTPException):
                self.press()
            server._now_doing("page", [])
            self.assertEqual(self.watch(30), "9B", what)
            server.moved = float("-inf")
        for name, busy in (("jobs", 1), ("saying", 1), ("writing", {"on": True})):
            self.small()
            with mock.patch.object(server, name, busy):
                self.assertEqual(self.watch(60), "2B", name)
        self.small()
        server.last_use = self.clock
        self.assertEqual(self.watch(20), "2B")  # an answer a moment ago

    def test_a_request_that_waits_is_served_before(self):
        self.small()

        async def both():
            await self.server._waking.acquire()
            asks = asyncio.create_task(self.server.on_models("teacher", lambda: self.server.active.label))
            up = asyncio.create_task(self.server._move_up())
            await asyncio.sleep(0)
            self.server._waking.release()
            return await asks, await up

        with mock.patch.object(self.server, "_waking", asyncio.Lock()), mock.patch.object(self.server.asyncio, "sleep", REAL_SLEEP):
            self.assertEqual(asyncio.run(both()), ("2B", False))

    def test_the_small_one_comes_back_if_the_big_one_does_not_load(self):
        self.small()
        self.broken = ("9B",)
        self.assertEqual(self.watch(30), "2B")
        self.assertEqual(self.lost, ["teacher", "teacher"])
        self.assertEqual(self.watch(2000), "2B")
        self.assertEqual(self.lost, ["teacher", "teacher"])  # it does not try again and again

    def test_the_small_one_comes_back_if_the_memory_goes_away_during_the_change(self):
        self.small()

        def lose(name, *more):
            self.unload(name, *more)
            self.base = 5.5

        with mock.patch.object(self.server, "_unload", lose):
            self.assertEqual(self.watch(30), "2B")
        self.base = 12  # the same memory as when it failed: do not read the SSD again
        self.assertEqual((self.watch(900), self.loads), ("2B", ["teacher"] * 2))
        self.base = 12.6
        self.assertEqual(self.watch(30), "9B")

    def test_nothing_loaded_or_nothing_better_does_nothing(self):
        self.mac(24, 12)
        self.assertEqual((self.watch(60), self.loads), (None, []))
        self.ask("teacher")
        self.assertEqual((self.watch(400), self.loads), ("9B", ["teacher"]))

    def test_a_closed_call_frees_the_teacher_at_once(self):
        self.mac(24, 5.5, on_disk=True)
        self.server._now_doing("page", ["call"])
        self.ask(self.CALL)
        self.base = 12
        self.server._now_doing("page", [])
        self.assertEqual(self.press()["teacher"], "9B")  # the button does not wait
        self.assertEqual(self.loaded(), {"9B", "transcriber", "light"})

    def test_the_test_page_knows_what_will_not_work(self):
        for free, teacher_, spoken in ((3, "", False), (4.5, "2B", False), (5.4, "2B", True)):
            self.mac(24, free, on_disk=True)
            now = self.server.read_teacher()
            self.assertEqual((now["teacher"], now["spoken"]), (teacher_, spoken), free)
            self.assertEqual(self.ask("ear"), [None if spoken else 409])

    def test_a_page_that_closes_is_not_in_the_middle_of_anything(self):
        gone = {"old": False, "new": False}

        def connection(name):
            async def is_disconnected():
                return gone[name]
            return mock.Mock(is_disconnected=is_disconnected)

        async def pages():
            old = (await self.server.events(connection("old"), "page")).body_iterator
            await anext(old)
            new = (await self.server.events(connection("new"), "page")).body_iterator
            await anext(new)
            await self.server.set_doing(self.server.Doing(page="page", what=["call"]))
            gone["old"] = True  # it only connected again
            self.assertIsNone(await anext(old, None))
            self.assertTrue(self.server._busy())
            gone["new"] = True
            self.assertIsNone(await anext(new, None))
            self.assertFalse(self.server._busy())

        with mock.patch.object(self.server.store, "fingerprint", lambda: 0):
            asyncio.run(pages())

    def test_what_the_page_says(self):
        def says(free, *jobs, then=None):
            self.mac(24, free, on_disk=True)
            self.ask(*jobs)
            self.base = then or free
            now = self.server.read_teacher()
            return now["teacher"], now["call"], now["up"], now["missing"], now["app"] and now["app"]["name"]

        self.assertEqual(says(12), ("9B", True, "", 0, None))
        self.assertEqual(says(9), ("4B", True, "", 1.7, "Docker"))
        self.assertEqual(says(9, "teacher"), ("4B", True, "", 1.7, "Docker"))
        self.assertEqual(says(5.5, self.CALL), ("2B", True, "", 5.2, "Docker"))
        self.assertEqual(says(5.5, self.CALL, then=12), ("2B", True, "9B", 0, "Docker"))
        self.assertEqual(says(4.5), ("2B", False, "", 6.2, "Docker"))
        self.assertEqual(says(4.5, "teacher"), ("2B", False, "", 6.2, "Docker"))
        self.assertEqual(says(3), ("", False, "", 7.7, "Docker"))


for _name in [n for n in dir(Room) if n.startswith("test_")]:  # MovingUp only borrows the mocked Mac
    setattr(MovingUp, _name, None)


class HonestMemory(unittest.TestCase):
    # A real reading: 8.6 "available" in psutil.
    TEXT = """Mach Virtual Memory Statistics: (page size of 16384 bytes)
Pages free:                                   203817.
Pages inactive:                               357171.
Pages speculative:                             28836.
Pages purgeable:                               13763.
"Translation faults":                     7547595143.
File-backed pages:                            148767.
Anonymous pages:                              621281.
"""

    def available(self, **run):
        import monitor

        with mock.patch.object(monitor, "_usable", (0.0, 0.0)), mock.patch.object(monitor.subprocess, "run", **run):
            return monitor.available()

    def test_memory_of_other_apps_is_not_free(self):
        self.assertAlmostEqual(self.available(return_value=mock.Mock(stdout=self.TEXT)), 5.59, 2)

    def test_psutil_when_the_reading_fails(self):
        import monitor

        with mock.patch.object(monitor.psutil, "virtual_memory", lambda: mock.Mock(available=8 * monitor.GB)):
            self.assertEqual(self.available(side_effect=OSError("no vm_stat")), 8)
            self.assertEqual(self.available(return_value=mock.Mock(stdout="")), 8)

    def test_a_program_inside_node_has_its_own_name(self):
        import monitor

        for path, command, name in (("/x/node", ["/Users/me/Library/Application Support/Cursor/bin/cursor-agent --use-ca"], "cursor-agent (node)"),
                                    ("/x/node", ["node", "/a/.bin/mongodb-mcp-server"], "mongodb-mcp-server (node)"),
                                    ("/x/node", ["/x/node"], "node"), ("/Applications/Docker.app/Contents/node", [], "Docker"), ("/x/zsh", ["/x/zsh", "/a/b"], "zsh")):
            process = mock.Mock(exe=lambda: path, cmdline=lambda: command)
            process.name.return_value = path.split("/")[-1]
            with mock.patch.object(monitor.psutil, "Process", return_value=process):
                self.assertEqual(monitor._app_name(1), name)

    def test_the_footprint_is_the_one_of_macos(self):
        import monitor

        before, block = monitor.footprint(), np.ones(25_000_000)  # 0.19 GB
        self.assertAlmostEqual(monitor.footprint() - before, block.nbytes / monitor.GB, delta=0.05)

    def test_the_page_shows_the_same_number(self):
        import monitor

        with mock.patch.object(monitor, "available", lambda: 5.5):
            memory = monitor.snapshot()["memory"]
        self.assertEqual((memory["available"], memory["used"]), (5.5, memory["total"] - 5.5))


class Sizes(unittest.TestCase):
    def test_the_memory_of_the_mac_or_the_user_decides(self):
        for memory_gb, asked, name in ((8, "", "small"), (15.9, "", "small"), (16, "", "full"), (18, "", "full"), (24, "", "large"),
                                       (36, "", "large"), (8, "full", "full"), (8, "large", "large"), (24, "small", "small")):
            with self.subTest(memory=memory_gb, asked=asked):
                self.assertEqual(models.choose(memory_gb, asked)[0].name, name)

    def test_an_invalid_size_says_what_is_valid(self):
        with self.assertRaises(SystemExit) as stopped:
            models.choose(8, "tiny")
        self.assertRegex(str(stopped.exception), 'tiny.*"large", "full" or "small"')

    def start(self, **env):
        """What a new process chooses."""
        import subprocess
        import sys

        clean = {k: v for k, v in os.environ.items() if not k.startswith("TUTOR_")}
        code = "import download, models, teacher; print(models.summary()); print(teacher.MODEL, *download.REPOS)"
        return subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).parent, env={**clean, **env}, capture_output=True, text=True)

    def test_each_size_downloads_only_what_it_uses(self):
        for size, total, extra in (("large", "12.1 GB", True), ("full", "6.1 GB", True), ("small", "3.9 GB", False)):
            out = self.start(TUTOR_SIZE=size).stdout
            self.assertIn(f"together: {total},", out)
            self.assertEqual([t.repo in out for t in (models.BIG, models.MIDDLE, models.LITTLE)],
                             [size == "large", size != "small", size == "small"])
            self.assertEqual("the lightest teacher" in out, size != "small")  # how to add the 2B
            self.assertEqual((models.EXPRESSIVE in out, models.TOKENIZER in out), (extra, extra))
        self.assertIn("Not tested on a real 8 GB Mac", out)

    def test_tutor_model_changes_only_the_teacher(self):
        for size, total in (("small", "2.1"), ("large", "3.0")):  # and there is no lighter one
            out = self.start(TUTOR_SIZE=size, TUTOR_MODEL="me/mine").stdout
            self.assertIn(f"{total} GB plus me/mine", out)
            self.assertIn(models.TRANSCRIBER, out)
            self.assertNotIn("Qwen", out)

    def test_the_teacher_that_loads_is_the_one_that_answers(self):
        """A lighter teacher replaces the other one completely: no model or tokenizer of the first one stays."""
        import sys

        fake = mock.Mock(load=lambda repo: (f"model {repo}", f"tokenizer {repo}"))
        with mock.patch.dict(sys.modules, {"mlx_lm": fake, "mlx": mock.Mock(), "mlx.core": mock.Mock()}), \
                mock.patch.object(teacher, "MODEL", "a"), mock.patch.object(teacher, "_loaded", None):
            self.assertEqual(teacher.load(), ("model a", "tokenizer a"))
            teacher.load("b")
            self.assertEqual(teacher.load(), ("model b", "tokenizer b"))

    def test_an_invalid_size_stops_the_start_without_a_traceback(self):
        run = self.start(TUTOR_SIZE="tiny")
        self.assertEqual(run.returncode, 1)
        self.assertNotIn("Traceback", run.stderr)


class Unloading(unittest.TestCase):
    def test_one_model_leaves_and_the_others_stay(self):
        import server

        ready = dict.fromkeys(server.status, "ready")
        with mock.patch.dict(server.status, ready), mock.patch.object(teacher, "_loaded", "model"), mock.patch.object(server, "expressive", True), \
                mock.patch.dict(voice._models, {"light": 1, "expressive": 1}, clear=True):
            server._unload("voice", True)
            self.assertEqual((voice._models, server.expressive, server.status), ({"light": 1}, False, ready))
            server._unload("teacher")
            self.assertEqual((teacher._loaded, server.status), (None, {**ready, "teacher": "asleep"}))
            server._sleep()
            self.assertEqual((voice._models, set(server.status.values())), ({}, {"asleep"}))


class ShortMemory(unittest.TestCase):
    """The voice gets simpler before it gets silent, and it never changes inside a message."""

    def setUp(self):
        import server

        self.server, self.free, self.used = server, 0, []
        self.addCleanup(voice._known.clear)
        voice._known.clear()

        self.late = threading.Event()  # clear: the voice waits for the late sentence of the message
        self.late.set()

        def sound(name):
            def make(*_, **__):
                self.used.append(name)
                if len(self.used) > 1:
                    self.late.wait(10)
                return np.full(voice.RATE, 0.1, np.float32)
            return make

        for patch in (mock.patch.dict(server.status, dict.fromkeys(server.status, "asleep")), mock.patch.object(server, "expressive", False),
                      mock.patch.object(server.monitor, "available", lambda: self.free), mock.patch.object(server.monitor, "apps", lambda *_: []),
                      mock.patch.object(models, "RESERVE_GB", 1.0), mock.patch.object(server.monitor, "footprint", lambda: 0), mock.patch.object(server.download, "complete", lambda repo: False), mock.patch.object(server.monitor, "swap", lambda: 0),
                      mock.patch.object(server.level, "current", lambda: None),
                      mock.patch.object(voice, "_expressive", sound("expressive")), mock.patch.object(voice, "_light", sound("light"))):
            patch.start()
            self.addCleanup(patch.stop)

    def say(self, *texts, then_free=None, **more):
        """One message: all its sentences are asked at once. Which voices said it, without the loading phrase."""
        async def message():
            jobs = [asyncio.create_task(self.server.say(self.server.Text(text=t, **more))) for t in texts]
            if then_free:
                await jobs[0]
                self.free = then_free
                jobs.append(asyncio.create_task(self.server.say(self.server.Text(text="A late sentence.", **more))))
                await asyncio.sleep(0)  # it is asked now, while the second sentence is still being made
                self.assertEqual(self.server.saying, len(texts))
                self.late.set()
            await asyncio.gather(*jobs)

        with mock.patch.object(voice, "load"), mock.patch.object(self.server, "_waking", asyncio.Lock()):
            self.used.clear()
            if then_free:
                self.late.clear()
            asyncio.run(message())
        self.assertEqual(self.server.saying, 0)
        return self.used

    def test_enough_memory_uses_the_expressive_voice(self):
        self.free = 8.3  # with the place of the teacher and the transcriber
        self.assertEqual(self.say("One two.", "Three four."), ["expressive"] * 2)

    def test_short_memory_uses_the_light_voice_and_upgrades_only_between_messages(self):
        self.free = 3
        self.assertEqual(self.say("One two.", "Three four.", "Five six.", then_free=8.3), ["light"] * 4)
        self.assertEqual(self.say("Listen first.", inside=True), ["light"])
        self.assertEqual(self.say("One two.", "Seven eight."), ["expressive"] * 2)
        self.free = 0.5  # already loaded: it stays
        self.assertEqual(self.say("Nine ten."), ["expressive"])

    def test_a_sound_for_later_waits_for_the_ones_of_now(self):
        self.free = 8.3
        order = []
        real = voice.speak
        with mock.patch.object(voice, "speak", lambda text, *more: (order.append(text), real(text, *more))[1]), mock.patch.object(voice, "load"), \
                mock.patch.object(self.server, "_waking", asyncio.Lock()):
            async def both():
                now = asyncio.create_task(self.server.say(self.server.Text(text="For now.")))
                await asyncio.sleep(0)
                later = asyncio.create_task(self.server.say(self.server.Text(text="For later.", ahead=True)))
                await asyncio.sleep(0)
                again = asyncio.create_task(self.server.say(self.server.Text(text="Also now.")))
                await asyncio.gather(now, later, again)

            asyncio.run(both())
        self.assertEqual(order, ["For now.", "Also now.", "For later."])

    def test_a_sound_for_later_is_not_made_without_memory(self):
        self.free = 2.9
        with self.assertRaises(self.server.HTTPException):
            self.say("One two.", ahead=True)
        self.assertEqual((self.used, self.server.status["voice"]), ([], "asleep"))

    def test_not_even_the_light_voice_fits(self):
        self.free = 2.9
        with self.assertRaises(self.server.HTTPException) as refused:
            self.say("One two.")
        self.assertEqual((refused.exception.status_code, self.server.saying), (409, 0))

    def test_only_the_light_model_is_loaded(self):
        self.free = 3
        with mock.patch.object(self.server, "_waking", asyncio.Lock()):
            asyncio.run(self.server._wake("voice"))
        self.assertEqual(self.used, ["light"])


class LocalOnly(unittest.TestCase):
    def call(self, host, origin=None):
        """Send one request straight to the app, as a browser would."""
        import server

        headers = [(b"host", host.encode())] + ([(b"origin", origin.encode())] if origin else [])
        scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET", "scheme": "http",
                 "path": "/api/state", "raw_path": b"/api/state", "query_string": b"", "headers": headers,
                 "client": ("127.0.0.1", 1), "server": ("127.0.0.1", 3000)}
        sent = []

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            sent.append(message)

        asyncio.run(server.app(scope, receive, send))
        return sent[0]["status"]

    def test_other_sites_are_refused(self):
        self.assertEqual(self.call("localhost:3000", "http://localhost:3000"), 200)
        self.assertEqual(self.call("localhost:3000"), 200)
        self.assertEqual(self.call("localhost:3000", "https://evil.example"), 403)
        self.assertEqual(self.call("localhost:3000", "http://localhost.evil.example"), 403)
        self.assertEqual(self.call("localhost:3000", "null"), 403)
        self.assertEqual(self.call("evil.example"), 403)


class Replies(unittest.TestCase):
    def talk(self, text, *replies, history=()):
        with mock.patch.object(teacher, "_generate", side_effect=replies) as model, mock.patch.object(teacher, "_facts", return_value=""):
            return teacher.talk(list(history), text, "B1", "Senior engineer"), model.call_count

    def test_portuguese_only_when_the_student_is_lost(self):
        for text in ("What does the word blocker mean?", "What means wiggle room?", "Sorry, I didn’t get it.", "Não entendi", "Pode repetir?",
                     "I don't know this word", "What do you mean by that?"):
            self.assertTrue(teacher.needs_portuguese(text), text)
        for text in ("I mean, it means we lose data", "I didn't understand the requirements, so I asked the client", "We did not catch the bug.",
                     "He didn't get it.", "What is the salary?", "Start the scene now with your first line, in character."):
            self.assertFalse(teacher.needs_portuguese(text), text)
        self.assertTrue(teacher.needs_portuguese("What is a rollback?", "Did you do a rollback?"))
        self.assertFalse(teacher.needs_portuguese("What is a rollback?", "How are you?"))

    def test_every_situation_of_the_page_has_a_partner(self):
        source = (Path(__file__).parent.parent / "src" / "topics.js").read_text()
        topics = [a or b for a, b in re.findall(r"""^    (?:'([^']+)'|"([^"]+)"),$""", source.split("};")[0], re.M)]
        self.assertGreater(len(topics), 20)
        for topic in topics:
            self.assertIn(topic, teacher.PARTNERS)
        self.assertNotIn("this situation", teacher._partner("daily standup: What I did, what is next, what blocks me")[0])
        self.assertIn("Buy a car", teacher._partner("Buy a car")[0])

    def test_invented_days_and_repeated_openings_are_asked_again(self):
        self.assertEqual(self.talk("I am done", "Can we meet on Wednesday?", "What is next?"), ("What is next?", 2))
        said = [{"role": "assistant", "content": "Got it. What now?"}]
        self.assertEqual(self.talk("I deploy now", *["Got it, you deploy. Why?"] * 3, history=said), ("You deploy. Why?", 3))

    def test_after_every_try_one_question_is_left(self):
        self.assertEqual(self.talk("I did it", *["Oh, nice. What did you do first? And then?"] * 3), ("Oh, nice. What did you do first?", 3))

    def test_no_technical_rules_without_a_question(self):
        self.assertEqual(self.talk("The table is small", "Small tables usually need no index.", "Why is that enough?"), ("Why is that enough?", 2))

    def test_a_better_phrase_comes_every_fourth_answer(self):
        said = [{"role": "assistant", "content": t} for t in ("One?", "Two?")]
        text, better = "I will wait for the other team now", "I'm blocked on the other team."
        whole = f'Oh no. You could also say, "{better}" Until when?'
        self.assertEqual(self.talk(text, "Oh no. Until when?", better, history=said), (whole, 2))
        self.assertEqual(self.talk(text, "Oh no. Until when?", "I'm blocked until 2030.", "I will wait for the other team.", history=said)[0], "Oh no. Until when?")
        self.assertEqual(self.talk(text, "Until when?", history=[*said, {"role": "assistant", "content": whole}])[1], 1)

    def test_the_teacher_keeps_its_own_name(self):
        role = "You are Dana, the team lead."
        self.assertTrue(teacher._wrong_name("That sounds hard, Dana.", role))
        self.assertFalse(teacher._wrong_name("Hi, it's Dana.", role))
        self.assertTrue(teacher._invented("That sounds hard, Alex.", role))
        with mock.patch.object(teacher, "_generate", return_value="I'm sorry, Dana. What now?"), mock.patch.object(teacher, "_facts", return_value=""):
            self.assertEqual(teacher.talk([], "It is late", "A2", "", "", role), "I'm sorry. What now?")

    def test_a_student_who_cuts_in_gets_the_floor_at_once(self):
        reply, calls = self.talk("before you continue please?")
        self.assertIn(reply, teacher.FLOOR)
        self.assertEqual(calls, 0)
        self.assertIn(self.talk("Sorry, one second")[0], teacher.WAIT)
        self.assertEqual(self.talk("I need a minute to deploy", "Why so long?"), ("Why so long?", 1))

    def test_spoken_corrections_and_double_questions_are_asked_again(self):
        self.assertEqual(self.talk("I finish it", 'You said "finish".', "Really? Why? When?", "So you **finished** it.\nWhat is next?"),
                         ("So you finished it. What is next?", 3))

    def test_help_always_ends_with_an_english_question(self):
        told = '"Blocker" é algo que impede o trabalho.'
        self.assertEqual(self.talk("What does blocker mean?", f"{told} Você tem algum hoje?", "Do you have a blocker today?"),
                         (f"{told} Do you have a blocker today?", 2))
        self.assertEqual(self.talk("What does blocker mean?", told, "Você tem?")[0], f"{told} {teacher.HELP_QUESTION}")


if __name__ == "__main__":
    unittest.main()
