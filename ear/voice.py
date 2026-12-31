"""The teacher's voices. The teacher model only writes; these small models read it aloud, one specialist per language.

English: Chatterbox Turbo (0.9 GB), expressive, close to a person. It borrows its timbre from a synthetic American voice.
Portuguese, second speakers and single words: Kokoro (0.3 GB), clear and very fast.
There is no slow voice here: the page stretches the finished sound. A lower speed makes Kokoro say "a three".
"""

import io
import re

import numpy as np

import models
import teacher

RATE = 24000
PEOPLE = {"teacher": "af_heart", "other": "am_michael"}
# For one word alone, to copy its sound: the best of 11 voices in 49 words, 41 right each, and only 4 wrong in both ("mouth" is "mouse" in the first).
WORD = ("af_bella", "af_kore")
PORTUGUESE = "pf_dora"
SPEED = {"A1": 0.85, "A2": 0.88, "B1": 0.94, "B2": 1.0, "C1": 1.05}
TIMBRE = ("Hi, it's good to see you again. Take a seat, and tell me how your week went. "
          "I'd love to hear what you built, and what gave you trouble along the way.")
_models = {}
_known = {}  # the last sentences, so "Listen again" and the teacher's fixed phrases cost nothing


def _light(text, speaker, speed=1.0, language="a"):
    from mlx_audio.tts.utils import load_model

    if "light" not in _models:
        _models["light"] = load_model(models.LIGHT)
    parts = [np.array(r.audio).reshape(-1) for r in _models["light"].generate(text=text, voice=speaker, speed=speed, lang_code=language)]
    return np.concatenate(parts) if parts else np.zeros(0, np.float32)


def _expressive(text):
    from mlx_audio.tts.utils import load_model

    if "expressive" not in _models:
        model = load_model(models.EXPRESSIVE)
        model.prepare_conditionals(_light(TIMBRE, PEOPLE["teacher"]), sample_rate=RATE)
        _models["expressive"] = model
    audio = np.concatenate([np.array(r.audio).reshape(-1) for r in _models["expressive"].generate(text=text, temperature=0.7)])
    # It sometimes stops early or goes on after the end: a normal voice says 8 to 25 letters per second.
    pace = len(text) / max(0.1, len(audio) / RATE)
    if len(text) > 25 and not 7 < pace < 27:
        raise RuntimeError(f"strange length ({pace:.0f} letters per second)")
    return audio


def segments(text):
    """[(language, text)]: each sentence in its language, and quoted English inside a Portuguese sentence in English."""
    sentences = [s for s in re.split(r"(?<=[.!?…])\s+|\n+", re.sub(r"[*_#`]", "", text).strip()) if re.search(r"\w", s)]
    known = [teacher.language(s) for s in sentences]
    found, language = [], next((k for k in known if k), "en")
    for sentence, own in zip(sentences, known):
        language = own or language  # a sentence that says nothing about its language follows the one before
        if language == "en":
            found.append(("en", sentence))
            continue
        for i, part in enumerate(re.split(r'["“”]', sentence)):
            if re.search(r"\w", part):
                found.append(("en" if i % 2 and not teacher.is_portuguese(part) else "pt", part.strip()))
    return found


def _trim(audio):
    loud = np.flatnonzero(np.abs(audio) > 0.01)
    return audio[max(0, loud[0] - 480):loud[-1] + 1200] if len(loud) else audio


def _say(language, text, who, level, expressive=True):
    if language == "pt":
        return _light(text, PORTUGUESE, language="p")
    if expressive and who == "teacher" and len(text.split()) > 1:
        try:
            return _expressive(text)
        except Exception as error:
            print(f"Expressive voice: {error!r}. Using the light one.", flush=True)
    if len(text.split()) <= 2:  # like "Three.", at normal speed: with less, an extra sound comes before a word alone
        text = text.strip()
        return _light(text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else "."), PEOPLE[who])
    return _light(text, PEOPLE[who], SPEED.get(level, 1.0))


def _for_ear(audio):
    """The same sound at the 16 kHz of the ear and the transcriber, with a little silence around it."""
    from scipy.signal import resample_poly

    return np.pad(resample_poly(audio, 2, 3), 6000).astype(np.float32)


def _word(text, expressive, good):
    """One word, to copy, like "Three.": with less speed an extra sound comes before it. When ``good`` says no, another voice tries."""
    text, first = text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else "."), None
    for who in (*WORD, *["expressive"] * expressive):
        try:
            audio = _trim(_expressive(text) if who == "expressive" else _light(text, who))
        except Exception:
            if first is None:
                raise
            break
        first = audio if first is None else first
        if not good or good(_for_ear(audio), text.rstrip(".!?")):
            return audio
    return first


def speak(text, who="teacher", level="B1", expressive=True, good=None):
    """A WAV file, in memory. Without ``expressive`` the light voice says everything: the memory is short."""
    import soundfile

    key = (text, who, level, expressive)
    if key not in _known:
        rest, breath = np.zeros(int(RATE * 0.22), np.float32), np.zeros(int(RATE * 0.03), np.float32)
        parts = []
        for language, part in segments(text) or [("en", text)]:
            alone = language == "en" and who == "teacher" and len(text.split()) == 1
            audio = _word(part, expressive, good) if alone else _trim(_say(language, part, who, level, expressive))
            loud = float(np.sqrt(np.mean(audio ** 2))) if len(audio) else 0
            parts += [np.clip(audio * (0.08 / loud), -0.98, 0.98) if loud > 1e-4 else audio, rest if part[-1] in ".!?…" else breath]  # same volume for every voice
        file = io.BytesIO()
        soundfile.write(file, np.concatenate(parts), RATE, format="WAV", subtype="PCM_16")
        while len(_known) >= 40:
            _known.pop(next(iter(_known)))
        _known[key] = file.getvalue()
    return _known[key]


def load(expressive=True):
    _say("en", "Hello there, are you ready?", "teacher", "B1", expressive)  # not speak(): it can answer from _known without a model


def unload(keep_light=False):
    _models.pop("expressive", None)
    if not keep_light:
        _models.clear()
