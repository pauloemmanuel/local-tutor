"""Quick checks without loading any model: ear/.venv/bin/python -m unittest discover -s ear"""

import asyncio
import json
import os
import random
import re
import tempfile
import threading
import time
import unittest
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

os.environ["ENGLISH_DIR"] = tempfile.mkdtemp()
os.environ["TUTOR_SIZE"] = "full"  # the same tests on every Mac
os.environ.pop("TUTOR_MODEL", None)

import numpy as np

import course
import download
import level
import memory
import models
import picture
import store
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
        for topic in teacher.SITUATIONS + ["", "a dinner", "my flight was cancelled", "xyz"]:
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
        with mock.patch.object(server, "on_models", here), mock.patch.object(teacher, "_json", side_effect=json_mock.get("fails") or answer), \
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


class Voices(unittest.TestCase):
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


class Waking(unittest.TestCase):
    """Models load one at a time, so the memory check always sees the memory that is really free."""

    SIZE = {"teacher": 3.0, "transcriber": 1.6, "voice": 1.2}

    def wake(self, *names, free):
        import server

        left, loads = [free], []

        def warm(name, *_):
            loads.append(name)
            time.sleep(0.02)
            left[0] -= self.SIZE[name]
            server.status[name] = "ready"

        async def together():
            return await asyncio.gather(*(server._wake(n) for n in names), return_exceptions=True)

        asleep = dict.fromkeys(server.status, "asleep")
        with mock.patch.dict(server.status, asleep), mock.patch.object(server, "_warm", warm), \
                mock.patch.object(server, "_waking", asyncio.Lock()), mock.patch.object(server.monitor, "available", lambda: left[0]):
            return [getattr(r, "status_code", r) for r in asyncio.run(together())], loads

    def test_the_second_model_is_measured_after_the_first_one_loaded(self):
        self.assertEqual(self.wake("teacher", "transcriber", "voice", free=5.5), ([None, None, 409], ["teacher", "transcriber"]))

    def test_a_request_waits_for_a_model_that_is_already_loading(self):
        self.assertEqual(self.wake("teacher", "teacher", free=5.2), ([None, None], ["teacher"]))


class Room(unittest.TestCase):
    """Our own idle models never cause a refusal, and the three models of a call do not push each other out."""

    def setUp(self):
        import server

        self.server, self.base, self.lost = server, 0, []
        for patch in (mock.patch.dict(server.status, dict.fromkeys(server.status, "asleep")), mock.patch.dict(server.used, clear=True),
                      mock.patch.object(server, "call", set()), mock.patch.object(server, "expressive", False),
                      mock.patch.object(server.monitor, "available", self.free), mock.patch.object(server, "_warm", self.warm),
                      mock.patch.object(server, "_unload", mock.Mock(side_effect=self.unload)),
                      mock.patch.object(server.asyncio, "sleep", mock.AsyncMock())):
            patch.start()
            self.addCleanup(patch.stop)

    SIZE = {"teacher": 3.0, "transcriber": 1.6, "ear": 1.3}

    def free(self):
        size = {**self.SIZE, "voice": 1.35 if self.server.expressive else 0.35}
        return self.base - sum(size[m] for m, s in self.server.status.items() if s == "ready")

    def warm(self, name, *_):
        self.server.status[name] = "ready"
        self.assertGreater(self.free(), 0, f"no memory left with the {name}")

    def unload(self, name, keep_light=False):
        self.lost.append((name, "light") if keep_light else name)
        if name == "voice":
            self.server.expressive = False
        if not keep_light:
            self.server.status[name] = "asleep"

    def ask(self, *jobs):
        """Each job is a model, or the list of models that the page wakes for a call. The error codes, in order."""
        async def one(job):
            try:
                await (self.server.wake(self.server.Wake(models=job)) if isinstance(job, list) else self.server.on_models(job, lambda: None))
            except self.server.HTTPException as error:
                return error.status_code

        async def everything():
            return [await one(job) for job in jobs]

        with mock.patch.object(self.server, "_waking", asyncio.Lock()):
            return asyncio.run(everything())

    def loaded(self):
        voices = "expressive" if self.server.expressive else "light"
        return {voices if m == "voice" else m for m, s in self.server.status.items() if s == "ready"}

    def test_a_call_with_5_6_and_7_and_a_half_gb(self):
        call = ["transcriber", "teacher", "voice"]
        turns = ["transcriber", "teacher", "voice"] * 3
        for free, models in ((5, {"teacher", "transcriber", "light"}), (6, {"teacher", "transcriber", "light"}),
                             (7.5, {"teacher", "transcriber", "expressive"})):
            with self.subTest(free=free):
                self.server.status.update(dict.fromkeys(self.server.status, "asleep"))
                self.server.expressive, self.base = False, free
                self.assertEqual(self.ask(call, *turns), [None] * 10)
                self.assertEqual((self.loaded(), self.lost), (models, []))

    def test_the_end_of_the_level_test_always_gets_the_teacher(self):
        for free, lost in ((9, []), (8.45, ["ear"]), (8, ["ear"]), (6, ["ear", "voice", "transcriber"]), (4.6, ["voice", "transcriber"])):
            with self.subTest(free=free):
                self.server.status.update(dict.fromkeys(self.server.status, "asleep"))
                self.server.expressive, self.base = False, free
                self.assertEqual(self.ask("voice", "ear", "transcriber"), [None] * 3)
                self.lost.clear()
                self.assertEqual(self.ask("teacher"), [None])
                self.assertEqual(self.lost, lost)

    def test_the_voice_gets_light_before_a_call_loses_a_model(self):
        self.base = 6
        self.ask("voice", ["teacher", "transcriber", "voice"])
        self.assertEqual((self.loaded(), self.lost), ({"teacher", "transcriber", "light"}, [("voice", "light")]))

    def test_a_call_right_after_the_test_gets_the_teacher_and_then_stays_still(self):
        self.base = 5
        self.ask("voice", "ear", "transcriber")
        self.ask(["teacher", "transcriber", "voice"])
        self.assertIn("teacher", self.loaded())
        self.lost.clear()
        self.assertEqual(self.ask(*["voice", "transcriber", "teacher"] * 3), [None] * 9)
        self.assertEqual((self.loaded(), self.lost), ({"teacher", "transcriber", "light"}, []))

    def test_an_old_call_does_not_protect_its_models(self):
        self.base = 6
        self.ask(["teacher", "transcriber", "voice"])
        self.server.used.update(dict.fromkeys(self.server.used, time.monotonic() - self.server.CALL_SECONDS - 1))
        self.server.status["teacher"], self.base = "asleep", 5
        self.assertEqual(self.ask("teacher"), [None])
        self.assertNotIn("transcriber", self.loaded())

    def test_outside_a_call_the_transcriber_keeps_its_margin(self):
        self.base = 5
        self.assertEqual(self.ask("teacher", "transcriber"), [None, None])
        self.assertEqual((self.loaded(), self.lost), ({"transcriber"}, ["teacher"]))

    def test_refused_only_with_everything_else_unloaded(self):
        self.base = 3.9
        self.assertEqual(self.ask("ear", "teacher"), [None, 409])
        self.assertEqual(self.loaded(), set())


class SmallRoom(Room):
    """The same behavior with the small models, on a Mac with 8 GB. The sizes are those of the files, not measured."""

    SIZE = {"teacher": 1.75, "transcriber": 0.46, "ear": 1.3}

    def setUp(self):
        super().setUp()
        small = models.SIZES["small"]
        for patch in (mock.patch.object(models, "current", small), mock.patch.object(self.server, "NEEDS_GB", small.needs),
                      mock.patch.object(self.server, "CALL_GB", small.call)):
            patch.start()
            self.addCleanup(patch.stop)

    def test_a_call_and_the_ear_never_share_the_memory(self):
        call = {"teacher", "transcriber", "light"}
        for free in (2.7, 3, 4, 20):  # with 20 there is room for all, and the rule is the same
            with self.subTest(free=free):
                self.server.status.update(dict.fromkeys(self.server.status, "asleep"))
                self.base = free
                self.assertEqual(self.ask(["transcriber", "teacher", "voice"], *["transcriber", "teacher", "voice"] * 3), [None] * 10)
                self.assertEqual((self.loaded(), self.lost), (call, []))
                self.assertEqual(self.ask("ear"), [None])
                self.assertEqual(self.loaded(), {"ear"})
                self.assertEqual(self.ask("teacher"), [None])
                self.assertEqual(self.loaded(), {"teacher"})
                self.lost.clear()

    def test_the_end_of_the_level_test_always_gets_the_teacher(self):
        self.base = 2.7
        self.assertEqual(self.ask("voice", "ear", "transcriber", "teacher"), [None] * 4)
        self.assertIn("teacher", self.loaded())

    def test_refused_only_with_everything_else_unloaded(self):
        self.base = 2.2
        self.assertEqual(self.ask("ear", "teacher"), [None, 409])
        self.assertEqual(self.loaded(), set())

    # These are about the expressive voice and the margins of the full size.
    test_a_call_with_5_6_and_7_and_a_half_gb = None
    test_the_voice_gets_light_before_a_call_loses_a_model = None
    test_a_call_right_after_the_test_gets_the_teacher_and_then_stays_still = None
    test_an_old_call_does_not_protect_its_models = None
    test_outside_a_call_the_transcriber_keeps_its_margin = None


class Sizes(unittest.TestCase):
    def test_the_memory_of_the_mac_or_the_user_decides(self):
        for memory_gb, asked, name in ((8, "", "small"), (15.9, "", "small"), (16, "", "full"), (24, "", "full"),
                                       (8, "full", "full"), (24, "small", "small")):
            with self.subTest(memory=memory_gb, asked=asked):
                self.assertEqual(models.choose(memory_gb, asked)[0].name, name)

    def test_an_invalid_size_says_what_is_valid(self):
        with self.assertRaises(SystemExit) as stopped:
            models.choose(8, "tiny")
        self.assertRegex(str(stopped.exception), 'tiny.*"full" or "small"')

    def start(self, **env):
        """What a new process chooses."""
        import subprocess
        import sys

        clean = {k: v for k, v in os.environ.items() if not k.startswith("TUTOR_")}
        code = "import download, models, teacher; print(models.summary()); print(teacher.MODEL, *download.REPOS)"
        return subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).parent, env={**clean, **env}, capture_output=True, text=True)

    def test_each_size_downloads_only_what_it_uses(self):
        for size, total, extra in (("full", "7.2 GB", True), ("small", "3.9 GB", False)):
            out = self.start(TUTOR_SIZE=size).stdout
            self.assertIn(f"{total}, downloaded", out)
            self.assertEqual((models.EXPRESSIVE in out, models.TOKENIZER in out), (extra, extra))
        self.assertIn("Not tested on a real 8 GB Mac", out)

    def test_tutor_model_changes_only_the_teacher(self):
        out = self.start(TUTOR_SIZE="small", TUTOR_MODEL="me/mine").stdout
        self.assertIn("2.1 GB plus me/mine", out)
        self.assertIn(models.SIZES["small"].transcriber, out)
        self.assertNotIn("Qwen", out)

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
                      mock.patch.object(server.monitor, "available", lambda: self.free),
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
        self.free = 2.2
        self.assertEqual(self.say("One two.", "Three four."), ["expressive"] * 2)

    def test_short_memory_uses_the_light_voice_and_upgrades_only_between_messages(self):
        self.free = 1.4
        self.assertEqual(self.say("One two.", "Three four.", "Five six.", then_free=4), ["light"] * 4)
        self.assertEqual(self.say("Listen first.", inside=True), ["light"])
        self.assertEqual(self.say("One two.", "Seven eight."), ["expressive"] * 2)
        self.free = 0.5  # already loaded: it stays
        self.assertEqual(self.say("Nine ten."), ["expressive"])

    def test_not_even_the_light_voice_fits(self):
        self.free = 0.9
        with self.assertRaises(self.server.HTTPException) as refused:
            self.say("One two.")
        self.assertEqual((refused.exception.status_code, self.server.saying), (409, 0))

    def test_only_the_light_model_is_loaded(self):
        self.free = 1.4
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
