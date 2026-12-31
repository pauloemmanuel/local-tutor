"""What the teacher remembers, as a small graph.

A local model has a short context, so it never gets the whole history. Like graphify, we turn the files
in ~/english into nodes and links (a mistake is linked to its type, its words and its lesson; a note to its
words), start from the words of the current sentence, follow the links, and stop at a fixed budget.
No model is needed to build or search it.
"""

import re
from collections import defaultdict

import store

BUDGET = 900  # characters, about 220 tokens
RECENT = 6  # messages sent word for word; older ones only come back as notes
_STOP = set("""a an the i you he she it we they me him her us them my your his its our their this that these those is
are was were be been am do does did have has had will would can could should may might must to of in on at for from with
by as and or but if so not no yes very just about what when where who how why which there here then than too also more
some any all one get got go going like want need make let lets okay ok really well think know say said""".split())
_graph = (None, None)


def words(text):
    found = set()
    for word in re.findall(r"[a-zà-ÿ][a-zà-ÿ0-9+#']+", text.lower()):
        word = word.split("'")[0]
        for ending in ("ing", "ed", "es", "s"):
            if word.endswith(ending) and len(word) - len(ending) >= 4:
                word = word[:-len(ending)]
                break
        if word not in _STOP and len(word) > 1:
            found.add(word)
    return found


def _build():
    """Return ``(texts, links)``: facts by node, and the neighbours of every node."""
    texts, links = {}, defaultdict(set)

    def link(a, b):
        links[a].add(b)
        links[b].add(a)

    for number, m in enumerate(store.mistakes()):
        node = ("mistake", number)
        texts[node] = f'Mistake: "{m["wrote"]}" should be "{m["correct"]}"'
        link(node, ("type", m["type"]))
        for word in words(m["wrote"] + " " + m["correct"]):
            link(node, ("word", word))
    for lesson in store.lessons():
        node = ("lesson", lesson["name"])
        texts[node] = f'Lesson done: {lesson["title"]}'
        link(node, ("type", lesson["type"]))
        for word in words(lesson["title"]):
            link(node, ("word", word))
    for number, note in enumerate(store.notes()):
        node = ("note", number)
        texts[node] = f'About the student: {note["note"]}'
        for word in words(note["note"] + " " + note["topic"]):
            link(node, ("word", word))
    return texts, links


def graph():
    global _graph
    key = store.fingerprint()
    if _graph[0] != key:
        _graph = (key, _build())
    return _graph[1]


def recall(text, budget=BUDGET):
    """The facts closest to ``text``, best first, within ``budget`` characters."""
    texts, links = graph()
    score = defaultdict(float)
    for start in (("word", word) for word in words(text)):
        near = links.get(start, ())
        for node in near:
            score[node] += 1 / len(near) ** 0.5  # a rare word says more than a common one
    # One more step: facts that share a mistake type or a rare word with the direct matches.
    for node, value in list(score.items()):
        for bridge in links[node]:
            for other in links[bridge]:
                if other != node:
                    score[other] += 0.3 * value / len(links[bridge])
    kept, used = [], 0
    for node in sorted((n for n in score if n in texts), key=lambda n: (-score[n], n[0], str(n[1]))):
        if used + len(texts[node]) > budget:
            continue
        kept.append(texts[node])
        used += len(texts[node])
        if len(kept) == 6:
            break
    return kept
