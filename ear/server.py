"""Local Tutor server: the page, the teacher, the transcriber, the ear and the voice. Only on 127.0.0.1."""

import asyncio
import os
import random
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import course
import download
import last_practice
import level
import models
import monitor
import picture
import store
import study
import teacher
import voice
from sentences import SENTENCES

DIST = Path(__file__).parent.parent / "dist"
HOSTS = {"127.0.0.1", "localhost"}
QUIET_SECONDS = 20  # the student is not talking: a good moment for a missing picture
IDLE_MINUTES = float(os.environ.get("TUTOR_IDLE_MINUTES", "10"))
BIG_IDLE_SECONDS = 180  # the 9B leaves sooner when the Mac is short of memory
SWAP_GB = 0.3  # more swap than this since our models loaded: we are the cause, or we make it worse
SWAP_CALM_SECONDS = 120  # without new swap for this long, the warning ends
swap_before = None  # swap that was already used is not our problem
swap_last, swap_grew = None, float("-inf")  # the last reading, and when it was last growing
swapped = False  # it happened since our models loaded: only the light voice until they all leave
active = None  # the teacher chosen at the last load
borrowed = False  # it is loaded only to write: too big for a call, so it leaves before anything else loads
STEADY_SECONDS = 20  # a better teacher must fit for this long, one good reading is not enough
MOVE_SECONDS = 300  # and the teacher changes at most once in this time
fits, fits_since = None, 0  # the better teacher that fits, and since when
moved = float("-inf")  # the last change to a better teacher
failed = None  # GB that were there when a better teacher did not load: try again only with clearly more
jobs = 0  # requests that use a model or wait for one
streams = {}  # open page: its newest connection
doing = {}  # open page: what the student is in the middle of there ("call", "lesson", "test"), or "sounds": its Pronunciation page is open
expressive = False  # which voice is in use, decided in _wake
saying = 0  # sentences being prepared. The page asks for all the sentences of a message at once
status = dict.fromkeys(("teacher", "transcriber", "ear", "voice"), "asleep")  # asleep, loading, ready, error
last_use = time.monotonic()
used = {}  # model: when it was last asked for
call = set()  # models asked for together: a live call needs all of them, so they do not push each other out
CALL_SECONDS = 180  # a call that nobody closed: after this its models are idle like the others

# One thread for every model: MLX work stays on the thread that loaded it, and the GPU does one job at a time.
_models = ThreadPoolExecutor(1)
# One load at a time: the memory is measured again only after the model before is really there.
_waking = asyncio.Lock()


async def on_models(name, function, *args, wake=True):
    global last_use, jobs
    last_use = used[name] = time.monotonic()
    jobs += 1
    try:
        if wake:
            await _wake(name)
        return await asyncio.get_running_loop().run_in_executor(_models, lambda: function(*args))
    finally:
        jobs -= 1
        last_use = used[name] = time.monotonic()


async def _on_writer(function, *args):
    """For a plan or a lesson. It needs no voice and no transcriber, so a better teacher than the one of a call may fit."""
    global last_use, jobs
    jobs += 1
    try:
        await _wake_writer()
        return await on_models("teacher", function, *args, wake=False)
    finally:
        jobs -= 1
        last_use = time.monotonic()


def _ready():
    return {m for m in status if status[m] == "ready"}


def _teachers():
    """The best first. The lightest one only when it is already on the disk."""
    spare = models.SPARE
    return models.TEACHERS + ((spare,) if spare and download.complete(spare.repo) else ())


def _room(held, one=None, loud=None):
    """GB left over the reserve when this process holds these models and works at its peak. Under 0 they do not fit.

    The only calculation: what the page says, what loads and what moves up all ask here. What the process uses now counts
    as memory that it can use again, so it does not matter which models are loaded, or how much of Python is already there.
    """
    one = one or (active if status["teacher"] == "ready" else models.TEACHERS[0])
    loud = expressive and status["voice"] == "ready" if loud is None else loud
    work = one.work_gb if "teacher" in held else min(models.WORK_GB, one.work_gb)
    peak = one.base_gb + sum(one.keeps if m == "teacher" else models.KEEPS_GB[m] for m in held) \
        + (models.KEEPS_GB["expressive"] if loud else 0) + max(work, models.EXPRESSIVE_WORK_GB if loud else 0)
    return monitor.available() + monitor.footprint() - peak - models.RESERVE_GB


CALL = {"teacher", "transcriber", "voice"}


def _call_room(one, loud=False):
    return _room(CALL, one, loud)


def _planned():
    """The best teacher whose whole call fits. The ear and the expressive voice leave for it."""
    return next((t for t in _teachers() if _call_room(t) >= 0), None)


def _expressive_fits():
    """The whole session, not only this moment: a test or a lesson starts with the voice, and needs the others later.
    The best teacher with the light voice is more important than the expressive voice."""
    if not models.current.expressive or swapped or _swapping():
        return False
    if doing and all(set(w) == {"sounds"} for w in doing.values()):  # only the ear and the voice work there. For a call the voice leaves again
        return _room(_ready() | {"ear", "voice"}, loud=True) >= 0
    best = active if status["teacher"] == "ready" else _planned()
    return best is not None and _call_room(best, loud=True) >= 0 and _room(_ready() | {"voice"}, loud=True) >= 0


def _recent(name):
    return time.monotonic() - used.get(name, 0) < CALL_SECONDS


def _together(name, other):
    """Both belong to a call that is still going on."""
    return name in call and other in call and _recent(other)


def _swapping():
    """The Mac moved memory to the SSD while our models were loaded."""
    return swap_before is not None and "ready" in status.values() and monitor.swap() - swap_before > SWAP_GB


def _spare():
    """False when a call is running with little memory: nothing that can wait may start now."""
    calling = "teacher" in call and _recent("teacher")
    return not calling or (monitor.available() >= models.RESERVE_GB / 2 and not _swapping())


def _can_leave(name):
    """Our own models that can leave to make room for ``name``: the ear first, then the least recently used.

    In a call the voice gets light before anything else, and only the teacher can push the others out: there is no call
    without it, and one direction means they never take turns loading. For the same reason the voice does not push out a
    teacher that just answered: the student can read.
    On a small Mac the ear is always alone: the others leave for it, and it leaves for them, also when there is room.
    """
    idle = sorted((m for m in status if m != name and status[m] == "ready" and not _together(name, m)
                   and not (name == "voice" and m == "teacher" and _recent(m))), key=lambda m: (m != "ear", used.get(m, 0)))
    leave = [(m,) for m in idle]
    if name != "voice" and expressive and status["voice"] == "ready" and _together(name, "voice"):
        leave.append(("voice", True))
    if name == "teacher":
        leave += [(m,) for m in ("transcriber", "voice") if status[m] == "ready" and _together(name, m)]
    return leave


async def _make_room(name, leave, room):
    """Unload the models in ``leave``, one at a time, until there is ``room()`` for ``name``."""
    for what in leave:
        if room() >= 0 and not (models.current.ear_alone and (name == "ear" or "ear" in what)):
            break
        await asyncio.get_running_loop().run_in_executor(_models, _unload, *what)
        await _settle(room)
    return room()


async def _settle(room):
    for _ in range(15):  # macOS counts the memory as free a moment later
        if room() >= 0:
            break
        await asyncio.sleep(0.1)


async def _room_for_teacher():
    """``(teacher, room)``: the best one whose whole call fits, or the lightest one alone. The order is in models.py."""
    await asyncio.get_running_loop().run_in_executor(_models, _tidy)
    for best in _teachers():
        if _call_room(best) >= 0:  # do not unload anything for a teacher that will not fit
            extras = ([("ear",)] if status["ear"] == "ready" else []) + ([("voice", True)] if status["voice"] == "ready" and expressive else [])
            room = await _make_room("teacher", extras, lambda: _room(_ready() | CALL, best))
            if room >= 0:
                return best, room
    return best, await _make_room("teacher", _can_leave("teacher"), lambda: _room(_ready() | {"teacher"}, best))


async def _refuse(problem):
    app = await asyncio.to_thread(monitor.biggest)
    # The tutor's own page is in one of the browsers.
    close = f"Close {'some tabs of ' * _browser(app)}{app['name']}, which uses the most ({app['gb']:.1f} GB)," if app else "Close some apps"
    raise HTTPException(409, f"{problem} {close} and try again.")


def _browser(app):
    return bool(re.search(r"Chrome|Safari|Firefox|Edge|Arc\b|Brave|Opera", app["name"]))


async def _wake(name, fresh=None, gently=False):
    """Load a model, only if it leaves the reserve free: swap is slow, and it writes to the SSD.

    A light voice becomes expressive when there is memory, but only if this is ``fresh``: not in the middle of a message.
    ``gently`` is for a model that is needed soon: it loads only beside the others, and it is not an error when it does not fit.
    """
    global active, expressive, swap_before, swapped
    async with _waking:
        if borrowed:  # after what it is writing now
            await asyncio.get_running_loop().run_in_executor(_models, _unload, "teacher")
        better = name == "voice" and not expressive and (saying == 0 if fresh is None else fresh) and _expressive_fits()
        if status[name] == "ready" and not better:
            return
        if gently and (_swapping() or models.current.ear_alone and _ready() and "ear" in _ready() | {name}):
            return
        if _swapping():  # start again from zero, or do not add anything
            await _make_room(name, _can_leave(name), lambda: -1)
            if "ready" in status.values():
                await _refuse(f"Your Mac started to use the SSD as memory, so the {name} did not load.")
        if name == "teacher":
            chosen, room = await _room_for_teacher()
        else:
            # In a call, also the place of the ones that did not load yet: hearing without speaking is not a call.
            waiting = {name} | {m for m in call if _together(name, m)}
            one = active if status["teacher"] == "ready" else _teachers()[-1] if "teacher" in waiting else None
            room = await _make_room(name, [] if gently or better and status[name] == "ready" else _can_leave(name), lambda: _room(_ready() | waiting, one))
        if room < 0 and gently:
            return
        if room < 0:
            await _refuse(f"Not enough free memory for the {name}: {max(-room, 0.1):.1f} GB are missing.")
        if name == "teacher":
            active = chosen
        if name == "voice":
            expressive = _expressive_fits()
        if "ready" not in status.values():
            swap_before, swapped = monitor.swap(), False
        await _start(name)
        if status[name] == "error":
            raise HTTPException(503, f"The {name} could not load. See the terminal.")


def _writer():
    """The best teacher that fits alone, over the same reserve, or None."""
    return next((t for t in _teachers() if t not in unfit and _room({"teacher"}, t, loud=False) >= 0), None)


async def _wake_writer():
    """The best teacher for writing. The other models leave for it only when nobody uses them."""
    global active, borrowed, swap_before, swapped
    alone = jobs == 1 and not saying and not doing and not (call and _recent("teacher"))
    if alone and not _swapping():
        async with _waking:
            run = asyncio.get_running_loop().run_in_executor
            await run(_models, _tidy)
            best, options = _writer(), _teachers()
            here = active if status["teacher"] == "ready" else None
            if best and best != here and not (here in options and options.index(here) < options.index(best)) and _call_room(best) < 0:
                for name in _ready():
                    await run(_models, _unload, name)
                await _settle(lambda: _room({"teacher"}, best, loud=False))
                if _room({"teacher"}, best, loud=False) >= 0:
                    active, swap_before, swapped = best, monitor.swap(), False
                    await _start("teacher")
                    borrowed = status["teacher"] == "ready"
                    if not borrowed:
                        unfit.add(best)
                        await run(_models, _unload, "teacher")  # what it left in memory
    if not (borrowed and status["teacher"] == "ready"):
        await _wake("teacher")


def _better_writer():
    """Would a better teacher than the lightest one write now? Only a calculation: nothing loads for it."""
    ready = status["teacher"] == "ready"
    if ready and active.repo != models.LITTLE.repo:
        return True
    best = _writer()
    # When its whole call fits too, the teacher moves up first (_look_up).
    return bool(best) and best.repo != models.LITTLE.repo and not (ready and _call_room(best) >= 0)


async def _give_back():
    """A teacher that is too big for a call leaves when there is nothing more to write."""
    async with _waking:
        if borrowed and not jobs:
            await asyncio.get_running_loop().run_in_executor(_models, _unload, "teacher")


unfit = set()  # teachers that did not load for writing


async def _start(name):
    used[name] = time.monotonic()
    status[name] = "loading"
    silence = np.zeros(16000, dtype=np.float32)
    job = {"ear": (_judge, silence, "Hello"), "transcriber": (_transcribe, silence), "teacher": (teacher.load, active and active.repo, active and active.cache_mb),
           "voice": (voice.load, expressive)}[name]
    await asyncio.get_running_loop().run_in_executor(_models, lambda: _warm(name, *job))


def _better():
    """The best teacher that fits now in the place of the smaller one that is loaded, or None."""
    if status["teacher"] != "ready" or borrowed or _swapping():
        return None
    best = _planned()
    options = _teachers()
    return best if best in options and active in options and options.index(best) < options.index(active) else None


def _busy():
    """The teacher never changes now: a call, a lesson step, a test, an answer or a lesson being written."""
    return bool(jobs or saying or writing["on"] or doing or (call and _recent("teacher")))


async def _move_up():
    """Change to the best teacher that fits. The small one leaves first, and comes back if the big one does not load."""
    global active, moved, failed
    async with _waking:
        if _busy():  # something started while this waited
            return False
        run = asyncio.get_running_loop().run_in_executor
        await run(_models, _tidy)
        target = _better()
        if _busy() or not target:
            return False
        small, moved, there = active, time.monotonic(), monitor.available() + monitor.footprint()
        await run(_models, _unload, "teacher")
        await _settle(lambda: _call_room(target))
        active, room = await _room_for_teacher()
        if room >= 0:
            await _start("teacher")
        if status["teacher"] == "error":
            there = float("inf")  # more memory does not help
            await run(_models, _unload, "teacher")  # what it left in memory
            active = small
            if await _make_room("teacher", [], lambda: _room(_ready() | {"teacher"}, small)) >= 0:
                await _start("teacher")
        better = status["teacher"] == "ready" and active != small
        failed = None if better else there
        return better


async def _look_up():
    """Every few seconds: move up when a better teacher fits for some time and nobody is using this one."""
    global fits, fits_since
    now = time.monotonic()
    better = _better()
    if failed is not None and monitor.available() + monitor.footprint() < failed + 0.5:
        better = None  # each try reads gigabytes from the SSD
    if better != fits:
        fits, fits_since = better, now
    if fits and now - fits_since >= STEADY_SECONDS and now - moved >= MOVE_SECONDS \
            and now - last_use > QUIET_SECONDS and not _busy():
        await _move_up()


async def _watch_memory():
    while True:
        await asyncio.sleep(5)
        try:
            await _look_up()
        except Exception as error:  # the next look tries again
            print(f"The teacher did not change: {error!r}", flush=True)


def _tidy():
    """Give back the memory that no model uses any more. Start the process with MallocLargeCache=0: without
    it macOS keeps for the process most of what torch frees, and the ear is 1.3 GB."""
    import gc
    import sys

    gc.collect()
    if "mlx" in sys.modules:
        import mlx.core as mx

        mx.clear_cache()


def _unload(name, keep_light=False):
    """Give the memory of one model back. Loading again later only reads the SSD, it does not write."""
    global expressive, borrowed
    import sys

    if name == "teacher":
        teacher.unload()
        borrowed = False
    elif name == "voice":
        voice.unload(keep_light)
        expressive = False
    elif name == "transcriber" and "mlx_whisper" in sys.modules:
        from mlx_whisper.transcribe import ModelHolder

        ModelHolder.model = ModelHolder.model_path = None
    elif name == "ear" and "openpronounce" in sys.modules:
        from openpronounce import phones

        phones._load_model.cache_clear()
    _tidy()
    if not keep_light:
        status[name] = "asleep"


def _sleep():
    call.clear()
    for name in status:
        _unload(name)


def _draw_missing():
    """The picture of one lesson written before lessons had pictures. Only with the teacher already loaded."""
    if status["teacher"] != "ready":  # it went to sleep while this waited for its turn
        return
    lesson = next((l for l in store.personal_lessons() if not picture.valid(l.get("picture"))), None)
    if lesson:
        _draw(lesson["id"])


def _draw(id):
    """Make the picture of a lesson, once: it keeps the same one forever."""
    try:
        lessons = store.personal_lessons()
        lesson = next((l for l in lessons if l["id"] == id), None)
        if lesson and not picture.valid(lesson.get("picture")) and _spare():
            store.set_personal(id, picture=picture.create(lesson, [l.get("picture") for l in lessons if l["id"] != id]))
    except Exception as error:  # the lesson is good without it, and _draw_missing tries again
        print(f"No picture for {id}: {error!r}", flush=True)


async def _step_down():
    """Give memory back when the Mac needs it, between two messages."""
    global swap_before, swap_last, swap_grew, swapped
    async with _waking:
        swap, now = monitor.swap(), time.monotonic()
        if swap_last is None or swap < swap_last:
            swap_last = swap
        elif swap > swap_last + 0.05:
            swap_last, swap_grew = swap, now
        if _swapping():
            swapped = True
            if not expressive and now - swap_grew > SWAP_CALM_SECONDS:
                swap_before = swap
        run = asyncio.get_running_loop().run_in_executor
        if expressive and saying == 0 and status["voice"] == "ready" and _swapping():
            await run(_models, _unload, "voice", True)
        if status["teacher"] == "ready" and active == models.BIG and monitor.available() < models.RESERVE_GB \
                and time.monotonic() - last_use > BIG_IDLE_SECONDS and not writing["on"]:
            await run(_models, _unload, "teacher")


async def _sleep_when_idle():
    global jobs
    while True:
        await asyncio.sleep(15)
        await _step_down()
        if status["teacher"] == "ready" and time.monotonic() - last_use > QUIET_SECONDS and not writing["on"]:
            jobs += 1
            try:
                await asyncio.get_running_loop().run_in_executor(_models, _draw_missing)
            finally:
                jobs -= 1
        if "ready" in status.values() and time.monotonic() - last_use > IDLE_MINUTES * 60:
            await asyncio.get_running_loop().run_in_executor(_models, _sleep)


def _transcribe(waveform, portuguese=False):
    """English text. With ``portuguese``, a question asked in Portuguese stays in Portuguese instead of being translated."""
    import mlx_whisper

    def run(language):
        return mlx_whisper.transcribe(waveform, path_or_hf_repo=models.TRANSCRIBER, language=language, condition_on_previous_text=False)

    if portuguese:
        result = run(None)
        # A strong accent can look like Portuguese: believe it only when the words are Portuguese too.
        if result["language"] == "en" or (result["language"] == "pt" and teacher.is_portuguese(result["text"])):
            return result["text"].strip()
    return run("en")["text"].strip()


def _judge(waveform, sentence):
    """What the page shows, and in "margins" every sound, for the last practice."""
    import ear

    reasons = ear.problems(waveform, sentence)
    heard = None if reasons else ear.hear(waveform, sentence)
    every = ear.margins(waveform, sentence, heard) if heard else []
    found = ear.strongest(every)
    tell = lambda sure: [{"word": f.word, "position": f.position, "sound": f.sound, "expected": f.expected, "heard": f.heard,
                          "hint": f.hint, "letters": f.letters, "told": f.told, "said": f.said, "say": f.say} for f in found if f.sure == sure]
    return {"reasons": reasons, "findings": tell(True), "unsure": tell(False),  # only the findings count, everywhere
            "times": ear.times(heard, len(waveform) / 16000) if heard else [],
            "margins": [{"word": f.word, "position": f.position, "sound": f.sound, "expected": f.expected, "heard": f.heard, "margin": round(f.margin, 2)} for f in every]}


def _warm(name, function, *args):
    try:
        function(*args)
        status[name] = "ready"
    except Exception as error:
        print(f"{name} failed to load: {error!r}", flush=True)
        status[name] = "error"


@asynccontextmanager
async def lifespan(_):
    tasks = [asyncio.create_task(_sleep_when_idle()), asyncio.create_task(_watch_memory()), asyncio.create_task(_write_ahead())]
    yield
    for task in tasks:
        task.cancel()
    _models.shutdown(wait=False, cancel_futures=True)


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def only_this_mac(request: Request, call_next):
    """Refuse other websites: they could otherwise reach this server through the browser."""
    origin = request.headers.get("origin")
    if request.url.hostname not in HOSTS or (origin and origin.split("://")[-1].split(":")[0] not in HOSTS):
        return JSONResponse({"detail": "Local use only"}, 403)
    return await call_next(request)


def _decode(data):
    # Through a pipe: the voice never touches the disk.
    run = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "pipe:0", "-f", "f32le", "-ar", "16000", "-ac", "1", "-"],
                         input=data, capture_output=True)
    waveform = np.frombuffer(run.stdout, dtype=np.float32).copy()
    if run.returncode or len(waveform) < 4800:
        raise HTTPException(422, "The recording is empty or too short. Try again.")
    return waveform


async def _audio(file):
    return await asyncio.to_thread(_decode, await file.read())


@app.get("/api/state")
def state():
    return {"status": status, "mistakes": store.mistakes(), "pronunciation": store.pronunciation(),
            "notes": store.notes(),
            "lessons": store.lessons(), "sentences": SENTENCES, "level": level.summary(), "completed": store.completed(),
            "stops": (stops := _stops()), "plan": _plan(stops), "writing": writing["on"], "tests": _tests()}


def _tests():
    """How many level tests are saved. An old tab sees here that its test is old."""
    return sum(r["event"] == "test" for r in store.level_rows())


writing = {"on": False, "known": set(), "plan": False}  # known: the personal lessons from before this writing


def _all_lessons():
    """The starter lessons, and then what the teacher wrote, the oldest first."""
    # A new lesson is saved before its picture is ready.
    return course.LESSONS + [l for l in store.personal_lessons() if not writing["on"] or l["id"] in writing["known"]]


def _picture(lesson):
    return lesson["picture"] if picture.valid(lesson.get("picture")) else None


def _by_plan(lessons, now, best):
    """The open written lessons of the student's level, the most useful for the study plan first. The others stay in place."""
    plan = study.current() or {}
    places = [i for i, l in enumerate(lessons) if l["id"] in course.TRAINS and l["id"] not in best and now and l["level"] == now["level"]]
    fit = sorted((lessons[i] for i in places), key=lambda l: study.rank(course.TRAINS[l["id"]], plan.get("focus"), plan.get("second")))
    for i, lesson in zip(places, fit):
        lessons[i] = lesson
    return lessons


def _stops():
    """What the page offers: all that is done, all that the teacher wrote, and a starter lesson only when nothing written is ready."""
    now, plan = level.current(), study.saved()
    best = {}
    for row in store.completed():
        best[row["id"]] = max(best.get(row["id"], 0), int(row["total"]))
    lessons = _by_plan(_all_lessons(), now, best)
    todo = [l for l in lessons if l["id"] not in best]
    mine = level.LEVELS.index(now["level"]) if now else 1
    written = [l for l in todo if l["id"].startswith("personal")]
    # Next stop: the plan, then the other personal lessons, then the first starter at the student's level.
    following = next((l for l in written if plan and l.get("plan") == plan["test"]), None) or next(iter(written), None) \
        or next((l for l in todo if level.LEVELS.index(l["level"]) >= mine), None) or (todo[0] if todo else None) \
        or min((l for l in course.LESSONS if l["id"] in best), key=lambda l: best[l["id"]], default=None)  # all done and nothing written: the weakest one again
    return [{"id": l["id"], "title": l["title"], "situation": l["situation"], "level": l["level"], "minutes": l["minutes"],
             "personal": l["id"].startswith("personal"), "picture": _picture(l), "score": best.get(l["id"]),
             "status": "current" if l is following else "done" if l["id"] in best else "ready"}
            for l in lessons if l["id"] in best or l["id"].startswith("personal") or l is following]


def _plan(stops):
    """The plan of the teacher, with the lesson of each line when it is written. Before the first plan, only the measured focus."""
    rules, plan = study.current(), study.saved()
    if not rules:
        return None
    fresh = bool(plan) and plan["made"] == rules["made"]
    lessons = {s["id"]: s for s in stops}
    mine = [l for l in store.personal_lessons() if plan and l.get("plan") == plan["test"] and l["id"] in lessons]
    made = {l["topic"]: lessons[l["id"]] for l in mine}
    lines = plan["steps"] if plan else []
    # A lesson that was written ahead, before this plan, still comes first.
    before = [{"title": l["title"], "situation": l["topic"], "skill": l["focus"]} for l in mine
              if lessons[l["id"]]["status"] != "done" and l["topic"] not in {s["situation"] for s in lines}]
    steps = [{"title": s["title"], "situation": s["situation"], "skill": s["skill"], "id": (l := made.get(s["situation"], {})).get("id"),
              "status": l.get("status", "planned"), "score": l.get("score")} for s in [*before, *lines]]
    shown = plan or rules
    return {"focus": shown["focus"], "second": shown["second"], "why": shown["why"], "changed": rules["changed"] if fresh or not plan else "", "steps": steps,
            # now: the teacher is writing it. soon: it waits for a quiet moment. later: it did not work, the next lesson brings a new try.
            "writing": "now" if writing["plan"] else "" if fresh else "later" if ("plan", rules["made"], len(_finished())) in tried else "soon"}


def _write_and_draw(level, topic, focus, more=None, old=None):
    """One job, but separate prompts: the short memory of the teacher works better with one task at a time."""
    id = teacher.write_course_lesson(level, topic, focus, {**(more or {}), "teacher": active.label if active else ""}, old)
    _draw(id)
    return id


async def _write_lesson(topic, focus="", more=None, old=None):
    if writing["on"]:
        raise HTTPException(409, "The teacher is already writing a lesson. Wait a moment.")
    writing.update(on=True, known={l["id"] for l in store.personal_lessons()})
    try:
        now = level.current()
        return await _on_writer(_write_and_draw, now["level"] if now else "B1", topic, focus, more, old)
    except RuntimeError as error:
        raise HTTPException(502, str(error))
    finally:
        writing["on"] = False


def _finished():
    """The lessons that the student completed, each one once."""
    return {c["id"] for c in store.completed()}


tried = set()  # what the teacher already tried to write: it does not try the same thing again and again
AHEAD = 2  # the next lesson, and one more


def _to_write():
    """``(what, about, urgent)`` for the teacher, or None: the plan, then its lessons, then old lessons to check.
    Again: the plan of the lightest teacher is weak, so a better one writes once more the lines that have no lesson yet."""
    rules, plan = study.current(), study.saved()
    if not rules:
        return None
    done = _finished()
    lessons = store.personal_lessons()
    if (not plan or plan["made"] != rules["made"]) and ("plan", rules["made"], len(done)) not in tried:
        return "plan", rules, not plan
    if plan:
        mine = [l for l in lessons if l.get("plan") == plan["test"]]
        ready, written = sum(l["id"] not in done for l in mine), {l["topic"] for l in mine}
        weak = [s for s in plan["steps"] if s["situation"] not in written]
        if weak and plan["by"] == models.LITTLE.label and plan["made"] == rules["made"] and not doing \
                and ("again", rules["made"], len(done)) not in tried and _better_writer():
            return "again", {**rules, "trains": [s["skill"] for s in weak], "plan": plan, "weak": weak}, False
        step = next((s for s in weak if ("lesson", s["situation"], len(done)) not in tried), None)
        if step and ready < AHEAD:
            return "lesson", {**step, "test": plan["test"]}, not ready
    old = next((l for l in lessons if l["id"] not in done and "checked" not in l and ("old", l["id"]) not in tried), None)
    return ("old", old, False) if old else None


def _plan_facts(rules):
    """What the teacher needs to know to write the plan: the rules, and what the student already had."""
    done, lessons = store.completed(), store.personal_lessons()
    ids = {c["id"] for c in done}
    waiting = [l["title"] for l in lessons if l["id"] not in ids]
    seen = [(l["title"], l.get("topic") or l["situation"]) for l in lessons] + [(l["title"], l["situation"]) for l in course.LESSONS if l["id"] in ids]
    return {**rules, "done": list(dict.fromkeys([c["title"] for c in done] + waiting))[-14:], "seen": seen}


def _check_old(lesson):
    """The problems of a lesson from before the checks. A good one is not checked again."""
    found = teacher.review(lesson)
    for problem in found:
        print(f"{lesson['id']}, {problem}", flush=True)
    if not found:
        store.set_personal(lesson["id"], checked=True)
    return found


def _write_plan(about):
    if "weak" in about and active.repo == models.LITTLE.repo:
        raise HTTPException(409, "The better teacher did not load.")
    return teacher.write_plan(_plan_facts(about), lambda text: print(f"Study plan, {text}", flush=True)), active.label


def _save_plan(about, by, why, steps):
    names = [{**s, "skill": study.NAMES[s["skill"]]} for s in steps]
    store.save_study_plan(about["made"], by, why, names, study.focus_text(about["focus"], about["second"]))


async def _write_next(what, about):
    if what in ("plan", "again"):
        writing["plan"] = True
        try:
            plan, by = await _on_writer(_write_plan, about)
        except RuntimeError:
            if what == "again":  # it stays as it is, and this was the only try
                _save_plan(about, f"{about['plan']['by']}, tried again", about["plan"]["why"], about["plan"]["steps"])
            raise
        finally:
            writing["plan"] = False
        steps, new = plan["steps"], list(plan["steps"])
        if what == "again":  # each new line takes the place of a weak one of the same skill
            place = lambda s: next((new.pop(i) for i, n in enumerate(new) if s in about["weak"] and n["skill"] == s["skill"]), s)
            steps = [place(s) for s in about["plan"]["steps"]]
        _save_plan(about, by, plan["why"], steps)
    elif what == "lesson":
        await _write_lesson(about["situation"], about["skill"], {"title": about["title"], "plan": about["test"]})
    elif await _on_writer(_check_old, about):
        try:
            await _write_lesson(about["topic"], old=about)
        except HTTPException as error:
            if error.status_code == 502:  # it stays as it is, and this was the only try
                store.set_personal(about["id"], checked=False)
            raise


def _quiet(urgent):
    """May the teacher write now? Never in a call or a test. In a lesson only when the student has nothing else ready, and between two steps."""
    if jobs or saying or writing["on"] or not _spare() or _swapping() or call and _recent("teacher") or any({"call", "test"} & set(w) for w in doing.values()):
        return False
    if any(set(w) != {"sounds"} for w in doing.values()) and not (urgent and time.monotonic() - last_use > QUIET_SECONDS):
        return False
    return status["teacher"] == "ready" or _room({"teacher"}, _teachers()[-1], loud=False) >= 0


async def _write_ahead():
    """The plan and the next lessons are written before the student needs them."""
    pause = 0
    while True:
        await asyncio.sleep(5)
        try:
            while time.monotonic() >= pause and (todo := _to_write()) and _quiet(todo[2]):
                what, about, _ = todo
                key = (what, about["id"]) if what == "old" else (what, about["situation" if what == "lesson" else "made"], len(_finished()))
                tried.add(key)
                try:
                    await _write_next(what, about)
                except HTTPException as error:
                    print(f"Not written ({what}): {error.detail}", flush=True)
                    if error.status_code == 409:  # no memory now
                        tried.discard(key)
                        pause = time.monotonic() + 300
            await _give_back()
        except Exception as error:  # the next look goes on with something else
            print(f"Not written: {error!r}", flush=True)


@app.get("/api/course/{id}")
def course_lesson(id: str):
    lesson = next((l for l in _all_lessons() if l["id"] == id), None)
    if not lesson:
        raise HTTPException(404, "Lesson not found")
    # Three of the student's own mistakes open every lesson.
    own = {m["wrote"].lower(): m for m in store.mistakes()[-40:] if len(m["wrote"].split()) > 1}
    return {**lesson, "picture": _picture(lesson), "review": random.sample(list(own.values()), min(3, len(own)))}


Score = Annotated[int, Field(ge=0, le=100)] | None


class Scores(BaseModel):
    listen: Score = None
    words: Score = None
    grammar: Score = None
    speak: Score = None
    talk: Score = None


@app.post("/api/course/{id}/complete")
async def complete(id: str, scores: Scores):
    lesson = next((l for l in _all_lessons() if l["id"] == id), None)
    if not lesson:
        raise HTTPException(404, "Lesson not found")
    given = scores.model_dump()
    if all(v is None for v in given.values()):
        raise HTTPException(422, "Do at least one step before you finish the lesson.")
    before = level.current()
    first_time = id not in {c["id"] for c in store.completed()}
    total = store.add_completed(lesson, given)
    # Repeating a lesson is good practice, but it is not new evidence.
    if first_time:
        level.after_lesson(lesson, given)
    after = level.current()
    return {"total": total, "level": level.summary(), "before": before["level"] if before else None,
            "after": after["level"] if after else None}


class LevelTest(BaseModel):
    answers: dict[int, int]
    writing: str = Field("", max_length=3000)
    speaking: list[Annotated[str, Field(max_length=3000)]] = Field([], max_length=3)
    seconds: float = Field(0, ge=0, le=600)
    sounds: list[Annotated[int, Field(ge=0, le=20)]] = Field([], max_length=3)


@app.get("/api/test")
def draw_test():
    """A new level test. It can be taken again at any time, with other questions."""
    call.clear()
    return {**course.draw_test(), "tests": _tests()}


@app.post("/api/test")
async def finish_test(body: LevelTest):
    call.clear()  # the test needs one model at a time
    before = level.current()
    writing = await on_models("teacher", teacher.assess, [body.writing])
    speaking = await on_models("teacher", teacher.assess, body.speaking) if body.speaking else None
    pace = 60 * sum(len(t.split()) for t in body.speaking) / body.seconds if body.seconds else None
    level.place(body.answers, course.PLACEMENT, writing and writing[0], speaking and speaking[0], pace, body.sounds,
                active.label if active and (writing or speaking) else "")
    return {**level.summary(), "before": before["level"] if before else None, "pace": pace and round(pace),
            "writing": writing and writing[1], "speaking": speaking and speaking[1]}


class Check(BaseModel):
    question: str = Field(max_length=500)
    expected: str = Field(max_length=500)
    answer: str = Field(min_length=1, max_length=500)
    why: str = Field("", max_length=500)


@app.post("/api/check")
async def check(body: Check):
    asked = body.question, body.expected, body.answer, body.why
    quick = teacher.quick_check(*asked)
    if quick["right"] or writing["on"] or writing["plan"]:  # a lesson that it is writing takes a minute
        return quick
    try:
        return await on_models("teacher", lambda: teacher.check(*asked, reasons=active.repo != models.LITTLE.repo))
    except Exception as error:  # no memory for it now, or it failed
        print(f"Answer not checked by the teacher: {getattr(error, 'detail', None) or repr(error)}", flush=True)
        return quick


@app.get("/api/events")
async def events(request: Request, page: str = ""):
    """Tell the page when a file in ~/english or a model status changes, whoever changed it."""
    async def stream():
        last, streams[page] = None, request
        try:
            while not await request.is_disconnected():
                now = (store.fingerprint(), tuple(status.values()), writing["on"], writing["plan"], len(tried))
                if now != last:
                    last = now
                    yield "data: changed\n\n"
                await asyncio.sleep(1)
        finally:
            if streams.get(page) is request:  # closed, and not only connected again: nothing goes on there
                del streams[page]
                _now_doing(page, [])
    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/api/lessons/{name}")
def read_lesson(name: str):
    text = store.lesson(name)
    if text is None:
        raise HTTPException(404, "Lesson not found")
    return {"name": name, "text": text}


def _now_doing(page, what):
    before = doing.pop(page, [])
    if what:
        doing[page] = what
    if "call" in before and not any("call" in w for w in doing.values()):
        call.clear()  # it was closed: its models do not need to stay together


class Doing(BaseModel):
    page: str = Field(min_length=1, max_length=60)
    what: list[Literal["call", "lesson", "test", "sounds"]] = Field(max_length=4)


@app.post("/api/doing")
async def set_doing(body: Doing):
    _now_doing(body.page, body.what)
    return {}


@app.get("/api/teacher")
def read_teacher():
    """Which teacher answers now, and what is missing for the best one."""
    best = models.TEACHERS[0]
    if status["teacher"] == "ready" and not borrowed:
        one = active
        whole = CALL <= _ready() or _call_room(one) >= 0
    else:
        one = _planned()
        whole = one is not None
        if not whole and _room({"teacher"}, light := _teachers()[-1], loud=False) >= 0:
            one = light  # alone, only to type
    up = _better()
    app = monitor.biggest() if one != best or not whole else None
    return {"teacher": one.label if one else "", "best": best.label, "is_best": one == best, "call": whole,
            # The test uses one model at a time, and the ear is the biggest of the others.
            "spoken": status["ear"] == "ready" or _room({"ear"}, loud=False) >= 0, "up": up.label if up else "",
            "loading": status["teacher"] == "loading", "missing": round(max(0, -_call_room(best)), 1),
            "app": app and {**app, "browser": _browser(app)}}


@app.post("/api/teacher/best")
async def best_teacher():
    """The student asks for it: no waiting time, but still never in the middle of something."""
    if _busy():
        raise HTTPException(409, "The teacher is busy now. Finish what is open, or try again in a moment.")
    await _move_up()
    return await asyncio.to_thread(read_teacher)


@app.get("/api/monitor")
def read_monitor(apps: bool = False):
    now = monitor.snapshot()
    warning = ""
    if _swapping():
        warning = "Your Mac started to use the SSD as memory, so nothing more loads. Close an app you do not need."
    elif "ready" in status.values() and now["memory"]["available"] < models.RESERVE_GB:
        warning = "Memory is tight now. Close an app you do not need."
    now["swap"] = {"used": monitor.swap(), "growing": time.monotonic() - swap_grew < SWAP_CALM_SECONDS}
    lightest = _teachers()[-1]
    size = {"name": models.current.name, "why": models.why, "note": models.current.note, "warning": warning,
            "teacher_gb": now["memory"]["available"] - _room({"teacher"}, lightest, loud=False),
            "teacher": "" if status["teacher"] != "ready" or not active else f"{active.label} teacher" if active == models.TEACHERS[0]
            else f"{active.label} teacher, a lighter one: not enough free memory"}
    return {**now, "models": status, "size": size, **({"apps": monitor.apps()} if apps else {})}


class Wake(BaseModel):
    models: list[str]


@app.post("/api/wake")
async def wake(body: Wake):
    global last_use, swap_before
    last_use = time.monotonic()
    # The teacher first: the others fit around it. The transcriber last: the first sound of the call does not need it.
    names = [n for n in ("teacher", "voice", "transcriber", "ear") if n in body.models]
    if len(names) > 1 and not (call and _recent("teacher")):  # a new call, not the same one with the microphone opened again
        swap_before = monitor.swap()
    call.clear()
    call.update(names)
    used.update(dict.fromkeys(names, last_use))
    for name in names:
        await _wake(name)
    return status


class Soon(BaseModel):
    model: Literal["teacher", "voice", "ear", "transcriber"]


@app.post("/api/ready")
async def ready_soon(body: Soon):
    """The student will need this model in a moment. The teacher keeps its place: it is counted the same with and without it."""
    global last_use
    last_use = time.monotonic()
    # The teacher moves others when it loads: early only with room for a whole call, and never while it writes.
    if body.model != "teacher" or _planned() and not (writing["on"] or writing["plan"]):
        await _wake(body.model, gently=True)
    return {"ready": status[body.model] == "ready"}


@app.post("/api/sleep")
async def sleep():
    await asyncio.get_running_loop().run_in_executor(_models, _sleep)
    return status


class LessonRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=120)


@app.post("/api/lessons")
async def new_lesson(body: LessonRequest):
    return {"id": await _write_lesson(body.topic.strip(), (study.current() or {}).get("focus", ""))}


class Message(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=4000)


class Talk(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    history: list[Message] = []
    goal: str = teacher.GOAL
    topic: str = ""
    lesson: str = ""


@app.post("/api/talk")
async def talk(body: Talk):
    history = [m.model_dump() for m in body.history]
    now = level.current()
    lesson = next((l for l in _all_lessons() if l["id"] == body.lesson), None) if body.lesson else None
    return {"reply": await on_models(
        "teacher", teacher.talk, history, body.text, now["level"] if now else "B1", body.goal, body.topic,
        lesson["role"] if lesson else "", [p["en"] for p in lesson["phrases"]] if lesson else (),
        "" if lesson or body.topic else (study.current() or {}).get("focus", ""))}


class Remember(BaseModel):
    messages: list[str] = Field(min_length=1, max_length=12)
    topic: str = Field("", max_length=120)


@app.post("/api/remember")
async def remember(body: Remember):
    notes = await on_models("teacher", teacher.remember, body.messages, body.topic)
    # Real conversation is the best evidence of the level.
    estimate = await on_models("teacher", teacher.assess, body.messages)
    if estimate:
        level.after_talk(*estimate)
    return {"notes": notes}


class Text(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    who: str = Field("teacher", pattern="^(teacher|other)$")
    inside: bool = False  # said in the middle of a message: keep the voice it has
    ahead: bool = False  # for later: what the student waits for goes first, and no model leaves for it


class Correct(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    lesson: str = ""
    seen: list[str] = Field([], max_length=60)  # types of mistakes already made in this conversation
    seconds: float = 0  # how long the student has been speaking
    may_stop: bool = False


@app.post("/api/correct")
async def correct(body: Correct):
    found = await on_models("teacher", lambda: teacher.correct(body.text, reasons=active.repo != models.LITTLE.repo))
    store.add_mistakes(found)
    if not body.lesson and not teacher.is_portuguese(body.text):  # a lesson counts at the end
        level.after_message(len(body.text.split()), len(found))
    return {"mistakes": found, "stop": teacher.interruption(found, body.seen, body.seconds) if body.may_stop else ""}


@app.post("/api/explain")
async def explain(body: Text):
    """The same message, explained in Portuguese."""
    return {"text": await on_models("teacher", teacher.explain, body.text)}


@app.post("/api/transcribe")
async def transcribe(file: UploadFile = File(), portuguese: bool = Form(False)):
    waveform = await _audio(file)
    # Whisper invents words on silence.
    if float(np.sqrt(np.mean(waveform ** 2))) < 0.001:
        raise HTTPException(422, "I could not hear you. Check the microphone.")
    return {"text": await on_models("transcriber", _transcribe, waveform, portuguese), "seconds": round(len(waveform) / 16000, 1)}


@app.post("/api/pronounce")
async def pronounce(file: UploadFile = File(), text: str = Form(min_length=1, max_length=300), lesson: str = Form(""), practice: str = Form("", max_length=60)):
    waveform = await _audio(file)
    result = await on_models("ear", _judge, waveform, text)
    margins, result["kept"] = result.pop("margins"), ""
    if practice and not lesson:
        try:  # only when the student turned it on
            shown = {k: result[k] for k in ("reasons", "findings", "unsure")}
            result["kept"] = await asyncio.to_thread(last_practice.keep, practice, waveform, text, margins, shown)
        except OSError as error:
            print(f"The try was not kept: {error}", flush=True)
    if not result["reasons"] and not lesson:  # inside a lesson it counts at the end
        level.after_pronunciation(len(result["findings"]))
    return result


class Keep(BaseModel):
    on: bool


class SaidRight(BaseModel):
    id: str = Field(min_length=1, max_length=60)
    position: int = Field(ge=0, le=300)
    right: bool = True


@app.get("/api/practice")
def read_practice():
    """Are the recordings of the last practice kept on this Mac? Off by default."""
    return last_practice.info()


@app.post("/api/practice")
def keep_practice(body: Keep):
    try:
        last_practice.turn(body.on)
    except OSError as error:
        raise HTTPException(409, f"This did not work: {error}")
    return last_practice.info()


@app.post("/api/practice/clear")
def clear_practice():
    last_practice.clear()
    return last_practice.info()


@app.post("/api/practice/right")
def said_right(body: SaidRight):
    if not last_practice.mark(body.id, body.position, body.right):
        raise HTTPException(404, "This try is not kept any more.")
    return {}


class Practiced(BaseModel):
    sound: str
    word: str
    expected: str
    heard: str
    result: str = Field(pattern="^(still hard|fixed after retry)$")


@app.post("/api/pronunciation")
def log_pronunciation(items: list[Practiced]):
    store.add_pronunciation([i.model_dump() for i in items])
    return {"saved": len(items)}


@app.post("/api/say")
async def say(body: Text):
    global saying
    if body.ahead:
        for _ in range(100):
            if not (jobs or saying):
                break
            await asyncio.sleep(0.1)
        else:
            raise HTTPException(409, "The tutor is busy.")
        await _wake("voice", fresh=not body.inside, gently=True)
        if status["voice"] != "ready":
            raise HTTPException(409, "There is no memory to prepare the voice.")
    now = level.current()
    fresh = saying == 0 and not body.inside
    saying += 1
    try:
        await _wake("voice", fresh=fresh)
        return Response(await on_models("voice", _speak, body.text, body.who, now["level"] if now else "B1"),
                        media_type="audio/wav")
    finally:
        saying -= 1


def _good_word(waveform, word):
    """The student copies this sound: is it only the word, and with the right sounds? Only with models that are already loaded."""
    if status["transcriber"] == "ready" and len(_transcribe(waveform).split()) > 1:
        return False
    if status["ear"] == "ready":
        import ear

        return ear.clear(waveform, word)
    return True


def _speak(*what):
    return voice.speak(*what, expressive, _good_word)


if DIST.exists():
    app.mount("/", StaticFiles(directory=DIST, html=True))
