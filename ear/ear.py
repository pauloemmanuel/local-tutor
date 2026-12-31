"""The ear: finds the pronunciation mistakes that are typical of Brazilian speakers.

OpenPronounce's own word flags miss most of them, because its recognizer picks the most
likely sound in context ("sink" is heard as "think"). So we ask a narrower question for
each sound at risk: is this audio better explained by the expected sound, or by the usual
mistake? Both versions of the whole sentence are scored with CTC on the same recording.

Everything runs on this Mac. OpenPronounce's text-to-speech is never called: its default
backend sends the sentence to Google.
"""

import os

os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

from dataclasses import dataclass

import numpy as np
import torch

import letters
import respell
from openpronounce import alignment, assess, phones

# Log-likelihood advantage of the mistake over the right sound (0 = equally likely). From this number on it is a mistake.
# From 0 to it we are not sure: the page asks for one more try, and nothing is counted.
# Measured with 8 synthetic American voices, clean and with noise, 37 sentences: right sounds over the limit, wrong sounds over it.
LIMITS = {
    "th": 3.0,         # 0.7%, 55%
    "dh": 1.0,         # 0.8%, 65%
    "short-i": 1.0,    # 1.4%, 98%
    "long-ee": 2.0,    # 2.1%, 100%
    "bad-bed": 1.0,    # 0.7%, 15%
    "bed-bad": 1.0,    # 2.2%, 57%
    "r-start": 1.0,    # 0.0%, 100%
    "h-start": 1.0,    # 0.0%, 60%
    "extra-i": 1.0,    # 0.1%, 100%
    "ed-ending": 1.0,  # 0.5%, 81%
}

HINTS = {
    "th": "Put your tongue between your teeth, and blow.",
    "dh": "Put your tongue between your teeth, and use your voice.",
    "short-i": "Short and relaxed, not the long 'ee' of 'sheep'.",
    "long-ee": "Long 'ee', with a smile: 'sheep', not 'ship'.",
    "bad-bed": "Open your mouth more: 'bad', not 'bed'.",
    "bed-bad": "Close your mouth a little: 'bed', not 'bad'.",
    "r-start": "Curl your tongue back without touching anything; no air like in 'head'.",
    "h-start": "Let some air out before the vowel, like a sigh.",
    "extra-i": "Stop at the last consonant. Do not add an 'ee' sound.",
    "ed-ending": "Do not drop the -ed ending.",
}


@dataclass
class Finding:
    word: str
    position: int
    sound: str
    expected: str
    heard: str
    margin: float
    letters: tuple | None = None  # (start, end) in the word, None when they are not certain
    told: str = ""  # what was heard, in one sentence
    said: str = ""  # how the word was said, and how to say it, in plain letters: "timz" and "teemz". "" when they look the same
    say: str = ""

    @property
    def hint(self):
        return HINTS[self.sound]

    @property
    def sure(self):
        return self.margin >= LIMITS[self.sound]


def _variants(word, segment):
    """Yield ``(sound, index, new_phone, new_segment)`` for each typical mistake that can happen in ``word``."""
    reduced = word in phones.ALTERNATE_PRONUNCIATIONS["en"]
    last = len(segment) - 1

    def swap(index, phone):
        return index, phone or "", segment[:index] + ([phone] if phone else []) + segment[index + 1:]

    for index, phone in enumerate(segment):
        if phone == "θ" and not letters.in_a_cluster(segment, index):
            for wrong in ("s", "t", "f"):
                yield "th", *swap(index, wrong)
        elif phone == "ð":
            for wrong in ("d", "z"):
                yield "dh", *swap(index, wrong)
        elif phone == "ɪ" and not reduced:
            yield "short-i", *swap(index, "i")
        elif phone == "i" and index != last and not reduced and not letters.weak_start(word, segment, index):
            yield "long-ee", *swap(index, "ɪ")
        elif phone == "æ" and not reduced and segment[index + 1:index + 2] not in (["n"], ["m"], ["ŋ"]):
            # Before m/n Americans raise this vowel ("man" is close to "men"): cannot be judged.
            yield "bad-bed", *swap(index, "ɛ")
        elif phone == "ɛ" and not reduced:
            yield "bed-bad", *swap(index, "æ")
        elif index == 0 and phone == "ɹ":
            yield "r-start", *swap(0, "h")
        elif index == 0 and phone == "h" and not reduced:
            yield "h-start", *swap(0, None)
            yield "h-start", *swap(0, "ɹ")

    if segment and segment[-1] in "ptkbdɡfvszmnl" and not reduced:
        yield "extra-i", last, "i", segment + ["i"]
    if letters.has_ending(word) and len(segment) > 2 and segment[-1] in "td":
        yield "ed-ending", last, "", segment[:-1]
        if segment[-2] in ("ɪ", "ə"):
            yield "ed-ending", last, "", segment[:-2]


class _Scorer:
    """CTC log-likelihood of phone sequences on one recording."""

    def __init__(self, waveform):
        log_posteriors = torch.from_numpy(phones.phone_log_posteriors(waveform))
        groups = phones._token_ids_by_phone(phones.phone_vocab(), "en")
        blank = phones._vocab_ids().get("<pad>", 0)
        self.index = {phone: i + 1 for i, phone in enumerate(groups)}
        columns = [log_posteriors[:, blank]]
        columns += [torch.logsumexp(log_posteriors[:, ids], dim=1) for ids in groups.values()]
        self.frames = torch.stack(columns, dim=1)

    def __call__(self, sequences):
        targets = [[self.index[p] for p in phones.normalize_phones(s)] for s in sequences]
        count = len(targets)
        return -torch.nn.functional.ctc_loss(
            self.frames.unsqueeze(1).expand(-1, count, -1),
            torch.tensor([i for t in targets for i in t]),
            torch.full((count,), len(self.frames)),
            torch.tensor([len(t) for t in targets]),
            reduction="none",
        ).numpy()


def _flat(segments):
    return [phone for segment in segments for phone in segment]


def hear(waveform, sentence):
    """``(words, sounds of each word, scorer)``: what ``margins`` and ``times`` need. The model runs only here."""
    words, segments = phones.get_expected_phones(sentence)
    segments = [list(s) for s in segments]
    score = _Scorer(waveform)

    # Words such as "the" or "and" have several correct forms: keep the one that was said.
    for position, word in enumerate(words):
        forms = phones._pronunciations(word.lower(), segments[position])
        if len(forms) > 1:
            options = [_flat(segments[:position] + [f] + segments[position + 1:]) for f in forms]
            segments[position] = list(forms[int(np.argmax(score(options)))])
    return words, segments, score


# To play one word of the recording. When it is not certain where the word is, there is no time for it.
# AFTER is long, because the model hears only the start of a last vowel: with 0.18, "three" and "you" lost up to 0.17 s.
SURE, SHORTEST, LONGEST, BEFORE, AFTER = 0.3, 0.06, 1.8, 0.10, 0.28


def times(heard, seconds):
    """``[start, end]`` in seconds for each word, or None when it is not reliable."""
    words, segments, score = heard
    frames = score.frames.numpy()
    labels = [[score.index[p] for p in phones.normalize_phones(s)] for s in segments]
    flat, found, at = [i for word in labels for i in word], [], 0
    if not flat or not alignment.fits(len(frames), flat):
        return [None] * len(words)
    spans, one = alignment.forced_align(frames, flat)[0], seconds / len(frames)
    for word in labels:
        mine, before, after = spans[at:at + len(word)], spans[at - 1:at], spans[at + len(word):at + len(word) + 1]
        # One wrong sound is normal here: most of the others must be clear.
        clear_ones = sum(end > start and np.exp(frames[start:end, label].max()) >= SURE for (start, end), label in zip(mine, word))
        at += len(word)
        if not word or 2 * clear_ones <= len(word) or not SHORTEST <= (mine[-1][1] - mine[0][0]) * one <= LONGEST:
            found.append(None)
            continue
        start, end = mine[0][0] * one, mine[-1][1] * one
        first = max(0, start - BEFORE, (before[0][1] * one + start) / 2 if before else 0)
        last = min(seconds, end + AFTER, (after[0][0] * one + end) / 2 if after else seconds)
        found.append([round(first, 2), round(last, 2)])
    return found


def margins(waveform, sentence, heard=None):
    """Every possible mistake in ``sentence`` with its margin, strongest first."""
    words, segments, score = heard or hear(waveform, sentence)
    expected = _flat(segments)
    candidates = [
        (position, sound, index, change, variant)
        for position, word in enumerate(words)
        for sound, index, change, variant in _variants(word.lower(), segments[position])
    ]
    sequences = [_flat(segments[:p] + [v] + segments[p + 1:]) for p, *_, v in candidates]
    # Two neighbours may merge into the same sequence ("worked today"): nothing to tell apart.
    base_sequence = phones.normalize_phones(expected)
    kept = [i for i, s in enumerate(sequences) if phones.normalize_phones(s) != base_sequence]
    if not kept:
        return []
    scores = score([expected] + [sequences[i] for i in kept])
    findings = []
    for value, i in zip(scores[1:], kept):
        position, sound, index, change, variant = candidates[i]
        where = letters.place(words[position], sound, segments[position], index)
        part = words[position][slice(*where)].lower() if where else ""
        if sound == "extra-i":
            both = respell.compare(words[position], len(segments[position]), len(segments[position]), change)
        else:
            both = respell.compare(words[position], len(segments[position]), index, change, len(segments[position]) - len(variant) if sound == "ed-ending" else 0)
        findings.append(Finding(words[position], position, sound, "".join(segments[position]),
                                "".join(variant), float(value - scores[0]), where, letters.tell(sound, part, change), *(both or ())))
    return sorted(findings, key=lambda f: -f.margin)


def problems(waveform, sentence):
    """Why the recording cannot be judged (silence, noise, another sentence), or an empty list."""
    result = assess(waveform, sentence, acoustic=False, transcription=False, prosody=False)
    return result["reasons"]


def clear(waveform, word):
    """Is this a good example of the word? For the voice of the teacher, before the student copies it."""
    return not any(f.margin >= LIMITS[f.sound] for f in margins(waveform, word))


def listen(waveform, sentence):
    """What may be wrong in the recording: at most one per word and sound, strongest first. Only the ``sure`` ones are mistakes."""
    return strongest(margins(waveform, sentence))


def strongest(findings):
    found, seen = [], set()
    for finding in findings:
        key = (finding.position, finding.sound)
        if finding.margin > 0 and key not in seen:
            seen.add(key)
            found.append(finding)
    return found
