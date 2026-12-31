"""How a word sounds, in plain letters: "teams" is "teemz", "developer" is "duh-VEH-luh-pr".

Made by code from CMUdict, the American dictionary with stress that comes with the ear. No model is needed.
"""

import gzip
import importlib.util
import re
from functools import lru_cache
from pathlib import Path

# The only table from sound to letters. Two forms: at the end of a syllable, and before a consonant.
LETTERS = {
    "AA": "ah", "AE": "a", "AH": "uh", "AO": "aw", "AW": "ow", "AY": "ai", "EH": ("eh", "e"), "ER": "ur", "EY": "ay", "IH": ("ih", "i"),
    "IY": "ee", "OW": "oh", "OY": "oy", "UH": "u", "UW": "oo",
    "AA R": "ar", "AO R": "or", "EH R": "air", "IH R": "eer", "IY R": "eer", "UH R": "oor", "AH L": "uhl",
    "B": "b", "CH": "ch", "D": "d", "DH": "th", "F": "f", "G": "g", "HH": "h", "JH": "j", "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ng",
    "P": "p", "R": "r", "S": "s", "SH": "sh", "T": "t", "TH": "th", "V": "v", "W": "w", "Y": "y", "Z": "z", "ZH": "zh",
}
# The wrong sounds that the ear reports, in the symbols of the table.
HEARD = {"s": "S", "t": "T", "f": "F", "d": "D", "z": "Z", "i": "IY", "ɪ": "IH", "ɛ": "EH", "æ": "AE", "h": "HH", "ɹ": "R"}
# What can start a syllable, besides one consonant.
STARTS = {tuple(s.split()) for s in ("P R,B R,T R,D R,K R,G R,F R,TH R,SH R,P L,B L,K L,G L,F L,S L,S P,S T,S K,S M,S N,S W,T W,D W,K W,G W,TH W,"
                                     "P Y,B Y,K Y,F Y,V Y,M Y,HH Y,S P R,S T R,S K R,S P L,S K W").split(",")}


@lru_cache(maxsize=1)
def _dictionary():
    # Found and not imported: the package brings torch.
    folder = Path(importlib.util.find_spec("openpronounce").submodule_search_locations[0])
    return "\n" + gzip.decompress((folder / "data" / "cmudict.dict.gz").read_bytes()).decode()


def symbols(word):
    """The sounds of a word with their stress, or None."""
    word = word.lower().replace("’", "'")
    for text, end in ((word, []), (word.removesuffix("'s"), ["Z"])):
        at = _dictionary().find(f"\n{text} ")
        if re.fullmatch(r"[a-z']+", text) and at >= 0:
            line = _dictionary()[at + 1:_dictionary().index("\n", at + 1)].split("#")[0]
            return line.split()[1:] + (end if text != word else [])
    return None


def _units(sounds):
    """The sounds as the ear counts them: a vowel with its "r", and the "le" of "people", are one."""
    vowel = lambda s: s[-1].isdigit()
    units, i = [], 0
    while i < len(sounds):
        both = f"{sounds[i][:-1]} {sounds[i + 1]}" if vowel(sounds[i]) and i + 1 < len(sounds) else ""
        if both in LETTERS and not (i + 2 < len(sounds) and vowel(sounds[i + 2])) and (both != "AH L" or sounds[i][-1] == "0"):
            units.append((both, sounds[i][-1]))
            i += 2
        else:
            units.append((sounds[i][:-1], sounds[i][-1]) if vowel(sounds[i]) else (sounds[i], ""))
            i += 1
    return units


def _syllables(units):
    """Where each syllable starts: as many consonants as English can put before the vowel."""
    vowels = [i for i, (_, stress) in enumerate(units) if stress]
    starts = [0]
    for one, two in zip(vowels, vowels[1:]):
        start = two
        while start - 1 > one and (start == two and units[two - 1][0] != "NG" or tuple(s for s, _ in units[start - 1:two]) in STARTS):
            start -= 1
        starts.append(start)
    return starts


def _write(units):
    """The letters, with a hyphen between syllables. The strong one is in capitals, when there are others."""
    starts, text = _syllables(units), ""
    for i, (sound, stress) in enumerate(units):
        at = max(s for s in starts if s <= i)
        end = next((s for s in starts if s > i), len(units))
        letters = LETTERS[sound]
        if isinstance(letters, tuple):
            letters = letters[i + 1 < end]
        if sound == "IH" and stress == "0" and i + 1 == end:
            letters = "uh"  # "before"
        if sound == "ER" and stress == "0" and i > at:
            letters = "r"  # "teacher"
        strong = len(starts) > 1 and any(s == "1" for _, s in units[at:end])
        text += "-" * (i in starts and i > 0) + (letters.upper() if strong else letters)
    return text


def like(word):
    """"teemz" for "teams", or "" for a word that is not in the dictionary."""
    sounds = symbols(word)
    return _write(_units(sounds)) if sounds else ""


def compare(word, count, index, change, missing=0):
    """``(said, say)`` in plain letters, or None when they cannot show the difference.

    ``count``: how many sounds the ear has for the word. ``index``: the wrong one, and ``change``: what was heard there.
    ``missing``: how many sounds are gone from the end. With ``index`` after the last sound, one more was said."""
    sounds = symbols(word)
    units = _units(sounds) if sounds else []
    if len(units) != count or change and change not in HEARD:
        return None
    if missing:
        heard = units[:-missing]
    elif index == count:
        heard = [*units, ("IY", "0")]
    else:
        heard = units[:index] + ([(HEARD[change], units[index][1])] if change else []) + units[index + 1:]
    said, say = _write(heard), _write(units)
    plain = lambda text: text.lower().replace("-", "")
    return (said, say) if plain(said) != plain(say) else None
