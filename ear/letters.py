"""Which letters of a word are the sound that the ear judged, and what to say about it.

No model here: only the spelling and the phones of the word. When the letters are not certain the answer is None, and the
page underlines the whole word: wrong letters would teach something false.
"""

import re

VOWELS = "aeiouæɑɔəɛɜɚɝɪʊʌ"
# How each vowel can be written. Another spelling means that the phones and the letters were not lined up.
SPELLED = {"ɪ": {"i", "y", "e", "ui", "o", "u", "ee", "a"}, "i": {"e", "ee", "ea", "ie", "ei", "eo", "i", "y", "ey"},
           "æ": {"a", "au", "ai"}, "ɛ": {"e", "ea", "a", "ai", "ie", "eo"}}
LAST = {"p": "p", "t": "t|d|te", "k": "k|ck|c|ke|que", "b": "b|be", "d": "d|de", "ɡ": "g|gg|gue", "f": "f|ff|ph|gh|fe", "v": "v|ve",
        "s": "s|ss|se|c|ce|x", "z": "s|z|zz|ze|se", "m": "m|mm|mb|me|mn", "n": "n|nn|ne|gn", "l": "l|ll|le"}
NAMES = {"th": "th", "dh": "th", "r-start": "r", "h-start": "h", "ed-ending": "ed"}
VOWEL_LIKE = {"short-i": 'the long "ee" of "sheep"', "long-ee": 'the short "i" of "ship"', "bad-bed": 'the "e" of "bed"', "bed-bad": 'the "a" of "bad"'}
VOWEL_NAMES = {"short-i": 'short "i"', "long-ee": 'long "ee"', "bad-bed": 'open "a"', "bed-bad": 'short "e"'}


def is_vowel(phone):
    return phone[0] in VOWELS


def _vowel_groups(word):
    """The places of the vowels that are heard: no silent e at the end, no silent "ed" or "es"."""
    end = len(word)
    if re.search(r"[^aeiouy]e$", word) and re.search(r"[aeiouy].*[^aeiouy]e$", word) and not re.search(r"[^aeiouy]le$", word):
        end -= 1
    elif re.search(r"[aeiouy].*[^td]ed$", word) or re.search(r"[aeiouy].*[^aeiouysxzcgh]es$", word):
        end -= 2
    # At the start "y" is a consonant, and "u" after "q" too.
    return [m.span() for m in re.finditer(r"(?<=qu)[aeiou]+|(?<!q)[aeiou]+(?:y(?![aeiou]))?|(?<!^)y", word[:end])]


def place(word, sound, phones, index):
    """``(start, end)`` of the letters of the phone at ``index``, or None."""
    word = word.lower()
    if sound in ("th", "dh"):
        written = [m.start() for m in re.finditer("th", word)]
        heard = [i for i, p in enumerate(phones) if p in ("θ", "ð")]
        if len(written) == len(heard) and index in heard:
            start = written[heard.index(index)]
            return start, start + 2
    elif sound in VOWEL_LIKE:
        groups, heard = _vowel_groups(word), [i for i, p in enumerate(phones) if is_vowel(p)]
        if len(groups) == len(heard) and index in heard:
            start, end = groups[heard.index(index)]
            if word[start:end] in SPELLED[phones[index]]:
                return start, end
    elif sound == "r-start":
        if m := re.match(r"w?(r)", word):
            return m.span(1)
    elif sound == "h-start":
        if word.startswith("h"):
            return 0, 1
    elif sound == "ed-ending":
        if word.endswith("ed"):
            return len(word) - 2, len(word)
    elif sound == "extra-i":
        if word.endswith("ed") and len(phones) > 1 and not is_vowel(phones[-2]):
            return len(word) - 2, len(word)
        if m := re.search(rf"(?:{'|'.join(sorted(LAST.get(phones[-1], '$^').split('|'), key=len, reverse=True))})$", word):
            return m.span()
    return None


def tell(sound, part, change=""):
    """One sentence about what was heard, in plain letters. ``part`` is the letters, or "" when they are not certain, and
    ``change`` is the phone in the place of the right one, "" when it was missing."""
    if sound in VOWEL_LIKE:
        name = f'The "{part}"' if part else f"The {VOWEL_NAMES[sound]}"
        return f"{name} sounded like {VOWEL_LIKE[sound]}."
    if sound == "extra-i":
        last = f'"{part}"' if part else "last sound"
        return f'There was an extra "ee" after the {last}.'
    name = f'The "{part or NAMES[sound]}"'
    return f'{name} sounded like "{change.replace("ɹ", "r")}".' if change and sound != "ed-ending" else f"{name} was missing."


def in_a_cluster(phones, index):
    """"months", "fifths", "sixth": a "th" with two more consonants at the end of a word. Native speakers drop it too."""
    start, end = index, index
    while start > 0 and not is_vowel(phones[start - 1]):
        start -= 1
    while end + 1 < len(phones) and not is_vowel(phones[end + 1]):
        end += 1
    return start > 0 and end + 1 == len(phones) and end - start >= 2


def weak_start(word, phones, index):
    """"report", "believe", "decide": the first vowel is weak, and both forms are right."""
    return bool(re.match(r"(?:re|be|de|pre|e)[^aeiou]", word)) and sum(map(is_vowel, phones)) > 1 and not any(map(is_vowel, phones[:index]))


def has_ending(word):
    """"worked", "played", "wanted", and not "need", "bed" or "red"."""
    return bool(re.search(r"[aeiouy].*[^aeiou]ed$|[aeiou]yed$", word.lower()))
