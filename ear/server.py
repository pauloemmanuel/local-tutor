"""Local Tutor server: the page, the teacher, the transcriber, the ear and the voice. Only on 127.0.0.1."""

import asyncio
import os
import random
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import course
import level
import monitor
import picture
import store
import teacher
import voice
from sentences import SENTENCES

WHISPER = "mlx-community/whisper-large-v3-turbo"
DIST = Path(__file__).parent.parent / "dist"
HOSTS = {"127.0.0.1", "localhost"}
QUIET_SECONDS = 20  # the student is not talking: a good moment for a missing picture
IDLE_MINUTES = float(os.environ.get("TUTOR_IDLE_MINUTES", "10"))
# Free memory asked before loading: more than the real size on purpose. With less than this, macOS makes room by writing
# other apps to the SSD (measured: 2 GB of swap for the teacher with 5 GB free and a build running). Measured sizes in GB:
# teacher 3 (+1.5: with 4.2 free and the other models loaded, swap still grew by 1 GB), transcriber 1.6 (+0.9 for its work), light voice
# 0.33 with a peak well under 1. Our own idle models leave before a new one is refused, so the margins can be small.
NEEDS_GB = {"teacher": 4.5, "transcriber": 2.5, "ear": 2.5, "voice": 1.0}
# In a call with the teacher already loaded, these only need their real size: a call that cannot hear or speak is worse.
# The risk: with about 5 GB free almost nothing is left, so macOS can write around 1 GB of other apps to the SSD.
CALL_GB = {"transcriber": 1.6, "voice": 0.35}
# The expressive voice is 0.95 with a peak of 1.7, plus 0.5 of margin. With less, the light voice says everything.
EXPRESSIVE_GB = 2.2
BOTH_VOICES_GB = 1.4  # what they keep once loaded
expressive = False  # which voice is in use, decided in _wake
saying = 0  # sentences being prepared. The page asks for all the sentences of a message at once
status = dict.fromkeys(NEEDS_GB, "asleep")  # asleep, loading, ready, error
last_use = time.monotonic()
used = {}  # model: when it was last asked for
call = set()  # models asked for together: a live call needs all of them, so they do not push each other out
CALL_SECONDS = 180  # a call that nobody closed: after this its models are idle like the others

# One thread for every model: MLX work stays on the thread that loaded it, and the GPU does one job at a time.
_models = ThreadPoolExecutor(1)
# One load at a time: the memory is measured again only after the model before is really there.
_waking = asyncio.Lock()


async def on_models(name, function, *args):
    global last_use
    last_use = used[name] = time.monotonic()
    await _wake(name)
    try:
        return await asyncio.get_running_loop().run_in_executor(_models, lambda: function(*args))
    finally:
        last_use = used[name] = time.monotonic()


def _expressive_fits(free):
    if status["teacher"] == "ready" and status["transcriber"] != "ready":  # a call: keep the place of the transcriber
        return free >= BOTH_VOICES_GB + NEEDS_GB["transcriber"]
    return free >= EXPRESSIVE_GB


def _together(name, other):
    """Both belong to a call that is still going on."""
    return name in call and other in call and time.monotonic() - used.get(other, 0) < CALL_SECONDS


async def _make_room(name, needed):
    """Unload our own idle models, one at a time, until ``needed`` fits: the ear first, then the least recently used.

    In a call the voice gets light before anything else, and only the teacher can push the others out: there is no call
    without it, and one direction means they never take turns loading.
    """
    free = monitor.available()
    idle = sorted((m for m in status if m != name and status[m] == "ready" and not _together(name, m)), key=lambda m: (m != "ear", used.get(m, 0)))
    leave = [(m,) for m in idle]
    if name != "voice" and expressive and status["voice"] == "ready" and _together(name, "voice"):
        leave.append(("voice", True))
    if name == "teacher":
        leave += [(m,) for m in ("transcriber", "voice") if status[m] == "ready" and _together(name, m)]
    for what in leave:
        if free >= needed:
            break
        await asyncio.get_running_loop().run_in_executor(_models, _unload, *what)
        for _ in range(15):  # macOS counts the memory as free a moment later
            free = monitor.available()
            if free >= needed:
                break
            await asyncio.sleep(0.1)
    return free


async def _wake(name, force=False, fresh=None):
    """Load a model, unless that would push the Mac into swap (slow, and it writes to the SSD).

    A light voice becomes expressive when there is memory, but only if this is ``fresh``: not in the middle of a message.
    """
    global expressive
    async with _waking:
        free = monitor.available()
        better = name == "voice" and not expressive and _expressive_fits(free) and (saying == 0 if fresh is None else fresh)
        if status[name] == "ready" and not better:
            return
        if status[name] != "ready":
            free = await _make_room(name, NEEDS_GB[name])
        in_call = status["teacher"] == "ready" and _together(name, "teacher")
        needed = CALL_GB.get(name, NEEDS_GB[name]) if in_call else NEEDS_GB[name]
        if free < needed and not force:
            raise HTTPException(409, f"Low memory: the {name} needs {needed:g} GB free to start without using your SSD, and you have {free:.1f} GB. "
                                     "Close some apps (see the bar below) and try again.")
        if name == "voice":
            expressive = _expressive_fits(free)
        used[name] = time.monotonic()
        status[name] = "loading"
        silence = np.zeros(16000, dtype=np.float32)
        job = {"ear": (_judge, silence, "Hello"), "transcriber": (_transcribe, silence), "teacher": (teacher.load,), "voice": (voice.load, expressive)}[name]
        await asyncio.get_running_loop().run_in_executor(_models, lambda: _warm(name, *job))
        if status[name] == "error":
            raise HTTPException(503, f"The {name} could not load. See the terminal.")


def _unload(name, keep_light=False):
    """Give the memory of one model back. Loading again later only reads the SSD, it does not write."""
    global expressive
    import gc
    import sys

    if name == "teacher":
        teacher.unload()
    elif name == "voice":
        voice.unload(keep_light)
        expressive = False
    elif name == "transcriber" and "mlx_whisper" in sys.modules:
        from mlx_whisper.transcribe import ModelHolder

        ModelHolder.model = ModelHolder.model_path = None
    elif name == "ear" and "openpronounce" in sys.modules:
        from openpronounce import phones

        phones._load_model.cache_clear()
    gc.collect()
    if "mlx" in sys.modules:
        import mlx.core as mx

        mx.clear_cache()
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
        if lesson and not picture.valid(lesson.get("picture")):
            store.set_picture(id, picture.create(lesson, [l.get("picture") for l in lessons if l["id"] != id]))
    except Exception as error:  # the lesson is good without it, and _draw_missing tries again
        print(f"No picture for {id}: {error!r}", flush=True)


async def _sleep_when_idle():
    while True:
        await asyncio.sleep(15)
        if status["teacher"] == "ready" and time.monotonic() - last_use > QUIET_SECONDS and not writing["on"]:
            await asyncio.get_running_loop().run_in_executor(_models, _draw_missing)
        if "ready" in status.values() and time.monotonic() - last_use > IDLE_MINUTES * 60:
            await asyncio.get_running_loop().run_in_executor(_models, _sleep)


def _transcribe(waveform, portuguese=False):
    """English text. With ``portuguese``, a question asked in Portuguese stays in Portuguese instead of being translated."""
    import mlx_whisper

    def run(language):
        return mlx_whisper.transcribe(waveform, path_or_hf_repo=WHISPER, language=language, condition_on_previous_text=False)

    if portuguese:
        result = run(None)
        # A strong accent can look like Portuguese: believe it only when the words are Portuguese too.
        if result["language"] == "en" or (result["language"] == "pt" and teacher.is_portuguese(result["text"])):
            return result["text"].strip()
    return run("en")["text"].strip()


def _judge(waveform, sentence):
    import ear

    reasons = ear.problems(waveform, sentence)
    found = [] if reasons else ear.listen(waveform, sentence)
    return {"reasons": reasons, "findings": [
        {"word": f.word, "position": f.position, "sound": f.sound, "expected": f.expected, "heard": f.heard,
         "hint": f.hint} for f in found]}


def _warm(name, function, *args):
    try:
        function(*args)
        status[name] = "ready"
    except Exception as error:
        print(f"{name} failed to load: {error!r}", flush=True)
        status[name] = "error"


@asynccontextmanager
async def lifespan(_):
    idle = asyncio.create_task(_sleep_when_idle())
    yield
    idle.cancel()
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
            "stops": _stops(), "writing": writing["on"]}


writing = {"on": False, "known": set()}  # known: the personal lessons from before this writing


def _all_lessons():
    """The written course, with every personal lesson after the one that led to it."""
    ordered = list(course.LESSONS)
    for lesson in store.personal_lessons():
        if writing["on"] and lesson["id"] not in writing["known"]:
            continue  # it is saved, but its picture is not ready
        place = next((i for i, l in enumerate(ordered) if l["id"] == lesson.get("after")), len(ordered) - 1)
        ordered.insert(place + 1, lesson)
    return ordered


def _picture(lesson):
    return lesson["picture"] if picture.valid(lesson.get("picture")) else None


def _stops():
    now = level.current()
    best = {}
    for row in store.completed():
        best[row["id"]] = max(best.get(row["id"], 0), int(row["total"]))
    lessons = _all_lessons()
    todo = [l for l in lessons if l["id"] not in best]
    mine = level.LEVELS.index(now["level"]) if now else 1
    # Next stop: a personal lesson first, then the first one at the student's level; easier ones stay open.
    following = next((l for l in todo if l["id"].startswith("personal")), None) \
        or next((l for l in todo if level.LEVELS.index(l["level"]) >= mine), None) or (todo[0] if todo else None)
    return [{"id": l["id"], "title": l["title"], "situation": l["situation"], "level": l["level"], "minutes": l["minutes"],
             "personal": l["id"].startswith("personal"), "picture": _picture(l), "score": best.get(l["id"]),
             "status": "done" if l["id"] in best else "current" if l is following else "ready"} for l in lessons]


def _write_and_draw(*what):
    """One job, but separate prompts: the short memory of the teacher works better with one task at a time."""
    id = teacher.write_course_lesson(*what)
    _draw(id)
    return id


async def _write_lesson(topic="", after=""):
    if writing["on"]:
        raise HTTPException(409, "The teacher is already writing a lesson. Wait a moment.")
    writing.update(on=True, known={l["id"] for l in store.personal_lessons()})
    try:
        now = level.current()
        return await on_models("teacher", _write_and_draw, now["level"] if now else "B1", topic, after)
    except RuntimeError as error:
        raise HTTPException(502, str(error))
    finally:
        writing["on"] = False


async def _write_quietly(after):
    try:
        await _write_lesson(after=after)
    except HTTPException as error:
        print(f"Automatic lesson not written: {error.detail}", flush=True)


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
    stops = _stops()
    done = sum(s["status"] == "done" for s in stops)
    waiting = any(s["personal"] and s["status"] != "done" for s in stops)
    if first_time and not waiting and (done % 3 == 0 or not any(s["status"] == "current" for s in stops)):
        task = asyncio.create_task(_write_quietly(id))
        _tasks.add(task)
        task.add_done_callback(_tasks.discard)
    after = level.current()
    return {"total": total, "level": level.summary(), "before": before["level"] if before else None,
            "after": after["level"] if after else None}


_tasks = set()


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
    return course.draw_test()


@app.post("/api/test")
async def finish_test(body: LevelTest):
    call.clear()  # the test needs one model at a time
    before = level.current()
    writing = await on_models("teacher", teacher.assess, [body.writing])
    speaking = await on_models("teacher", teacher.assess, body.speaking) if body.speaking else None
    pace = 60 * sum(len(t.split()) for t in body.speaking) / body.seconds if body.seconds else None
    level.place(body.answers, course.PLACEMENT, writing and writing[0], speaking and speaking[0], pace, body.sounds)
    return {**level.summary(), "before": before["level"] if before else None, "pace": pace and round(pace),
            "writing": writing and writing[1], "speaking": speaking and speaking[1]}


class Check(BaseModel):
    question: str = Field(max_length=500)
    expected: str = Field(max_length=500)
    answer: str = Field(min_length=1, max_length=500)


@app.post("/api/check")
async def check(body: Check):
    if teacher._same(body.answer) == teacher._same(body.expected):
        return {"right": True, "note": ""}
    return await on_models("teacher", teacher.check, body.question, body.expected, body.answer)


@app.get("/api/events")
async def events(request: Request):
    """Tell the page when a file in ~/english or a model status changes, whoever changed it."""
    async def stream():
        last = None
        while not await request.is_disconnected():
            now = (store.fingerprint(), tuple(status.values()), writing["on"])
            if now != last:
                last = now
                yield "data: changed\n\n"
            await asyncio.sleep(1)
    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/api/lessons/{name}")
def read_lesson(name: str):
    text = store.lesson(name)
    if text is None:
        raise HTTPException(404, "Lesson not found")
    return {"name": name, "text": text}


@app.get("/api/monitor")
def read_monitor(apps: bool = False):
    return {**monitor.snapshot(), "models": status, **({"apps": monitor.apps()} if apps else {})}


class Wake(BaseModel):
    models: list[str]
    force: bool = False


@app.post("/api/wake")
async def wake(body: Wake):
    global last_use
    last_use = time.monotonic()
    names = sorted({n for n in body.models if n in status}, key=NEEDS_GB.get, reverse=True)  # the biggest first
    call.clear()
    call.update(names)
    used.update(dict.fromkeys(names, last_use))
    for name in names:
        await _wake(name, body.force)
    return status


@app.post("/api/sleep")
async def sleep():
    await asyncio.get_running_loop().run_in_executor(_models, _sleep)
    return status


class LessonRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=120)


@app.post("/api/lessons")
async def new_lesson(body: LessonRequest):
    done = store.completed()
    return {"id": await _write_lesson(body.topic.strip(), done[-1]["id"] if done else "")}


class Message(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=4000)


class Talk(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    history: list[Message] = []
    goal: str = "Senior engineer"
    topic: str = ""
    lesson: str = ""


@app.post("/api/talk")
async def talk(body: Talk):
    history = [m.model_dump() for m in body.history]
    now = level.current()
    lesson = next((l for l in _all_lessons() if l["id"] == body.lesson), None) if body.lesson else None
    return {"reply": await on_models(
        "teacher", teacher.talk, history, body.text, now["level"] if now else "B1", body.goal, body.topic,
        lesson["role"] if lesson else "", [p["en"] for p in lesson["phrases"]] if lesson else ())}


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
    slow: bool = False
    who: str = Field("teacher", pattern="^(teacher|other)$")
    inside: bool = False  # said in the middle of a message: keep the voice it has


class Correct(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    lesson: str = ""
    seen: list[str] = Field([], max_length=60)  # types of mistakes already made in this conversation
    seconds: float = 0  # how long the student has been speaking
    may_stop: bool = False


@app.post("/api/correct")
async def correct(body: Correct):
    found = await on_models("teacher", teacher.correct, body.text)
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
async def pronounce(file: UploadFile = File(), text: str = Form(min_length=1, max_length=300), lesson: str = Form("")):
    result = await on_models("ear", _judge, await _audio(file), text)
    if not result["reasons"] and not lesson:  # inside a lesson it counts at the end
        level.after_pronunciation(len(result["findings"]))
    return result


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
    now = level.current()
    fresh = saying == 0 and not body.inside
    saying += 1
    try:
        await _wake("voice", fresh=fresh)
        return Response(await on_models("voice", _speak, body.text, body.who, body.slow, now["level"] if now else "B1"),
                        media_type="audio/wav")
    finally:
        saying -= 1


def _speak(*what):
    return voice.speak(*what, expressive)


if DIST.exists():
    app.mount("/", StaticFiles(directory=DIST, html=True))
