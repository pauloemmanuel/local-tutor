"""The picture of a personal lesson. The teacher (a text model) chooses what is in it, in one short prompt; this file
checks the answer and chooses the people's looks; src/components/picture.jsx draws it in the style of the other lessons."""

import random
import re

import memory
import teacher

# The same names are in src/components/picture.jsx. LAYOUTS: how many people fit, at least and at most.
LAYOUTS = {"talk": (2, 2), "group": (2, 4), "object": (1, 2), "call": (1, 3), "desk": (1, 2), "counter": (2, 3), "table": (2, 4)}
# Every thing we can draw, with words that call it. The teacher sees only the ones close to the lesson (see _choices).
PROPS = {
    "laptop": "computer website app online code program remote software work", "whiteboard": "design architecture plan idea workshop explain teach class",
    "calendar": "deadline date schedule day week month extension capacity appointment reschedule sprint",
    "server": "production infrastructure outage incident cloud system backend service", "database": "data migration sql table query records",
    "dashboard": "metrics report results chart sales demo presentation performance numbers", "code": "review pull request refactor codebase repository debt onboard engineer",
    "phone": "message app chat mobile screen text sms", "headset": "support customer call helpdesk hotline", "document": "report form paper resume letter feature requirement",
    "contract": "agreement sign client scope negotiate offer rent legal", "coffee": "break chat cafe small talk morning", "food": "restaurant dinner lunch meal eat menu cook waiter order salad",
    "bell": "hotel reception desk service check-in", "bed": "hotel room night sleep booking reservation airbnb hospital", "airplane": "flight airport airline trip travel cancelled boarding",
    "suitcase": "luggage bag trip travel baggage pack lost", "passport": "immigration customs visa border officer", "taxi": "car ride driver street uber drive rental mechanic",
    "clock": "time late hurry wait hour deadline delay", "warning": "error problem danger urgent break outage risk alarm", "bug": "defect error test debug fix",
    "lock": "security password access permission login privacy", "money": "salary raise price budget pay cost bank refund discount rent", "trophy": "goal career award win promotion achievement competition review",
    "map": "direction city route tourist lost place road visit", "building": "office company city apartment bank conference", "house": "home rent neighbor apartment family move landlord",
    "cart": "supermarket shop store buy grocery checkout", "package": "delivery post order box shipping return", "mail": "email letter inbox newsletter invitation",
    "gears": "process integration technical machine automation debt engine", "rocket": "launch release deploy startup product ship",
    "guitar": "music song band instrument concert piano", "camera": "photo picture photography video selfie", "ball": "soccer football game match sport team play basketball",
    "bicycle": "bike cycle ride exercise park", "umbrella": "rain weather storm forecast", "plant": "garden flower nature tree green", "stroller": "baby child kid newborn birth pregnant parent daughter son",
    "tooth": "dentist dental teeth pain", "grill": "barbecue bbq meat picnic churrasco backyard", "drone": "robot hardware fly aerial sensor", "cake": "birthday party celebrate anniversary dessert wedding",
    "gift": "present birthday christmas surprise wedding thank", "dog": "pet vet animal puppy cat walk", "book": "read study library course school learn novel language",
    "medicine": "doctor pharmacy sick health pill headache flu hospital prescription", "dumbbell": "gym workout fitness training exercise trainer", "beach": "vacation holiday sea sun summer island",
    "tent": "camp hike mountain outdoor nature trail", "television": "movie series film show watch netflix", "gamepad": "game console video player hobby", "tools": "repair fix plumber broken maintenance install leak mechanic",
    "key": "apartment rent car hotel landlord door open", "train": "subway station metro ticket platform", "shirt": "clothes size store wear fashion laundry fitting", "microphone": "podcast sing karaoke speech talk interview record",
    "washer": "laundry wash machine clothes appliance", "sofa": "living room furniture home relax neighbor guest",
}
# How the teacher reads some of them: a clear name helps a small model.
NAMES = {"bell": "front desk bell", "bed": "hotel bed", "ball": "soccer ball", "stroller": "baby stroller", "gamepad": "video game", "grill": "barbecue grill",
         "map": "city map", "dashboard": "sales chart", "beach": "beach vacation", "medicine": "medicine bottle", "washer": "washing machine", "tent": "camping tent"}
COMMON = ["laptop", "document", "whiteboard", "calendar", "coffee", "phone", "clock", "map", "building", "food"]  # they fit almost anywhere
ROLES = ["colleague", "engineer", "manager", "client", "support", "waiter", "receptionist", "officer", "doctor", "friend", "traveler"]
MOODS = ["smile", "talk", "flat", "worried"]
TONES = ["blue", "orange", "purple", "teal", "pink", "yellow", "green", "night"]
SYMBOLS = ["question", "alert", "check", "no", "text", "dots", "code", "idea", "time", "money", "heart"]

SKINS = ["deep", "brown", "tan", "light"]
HAIRS = ["black", "brown", "red", "gray"]
STYLES = ["short", "side", "bob", "long", "bun", "curly", "hijab"]
TOPS = ["listen", "words", "grammar", "speak", "talk"]
EXTRAS = ["", "beard", "glasses"]
LOOK = {"skin": SKINS, "hair": HAIRS, "style": STYLES, "top": TOPS, "extra": EXTRAS}
# Skin, hair, style, extra. Chosen by hand, so every person looks good.
PEOPLE = [
    ("deep", "black", "bun", ""), ("deep", "black", "short", "glasses"), ("deep", "gray", "short", "beard"),
    ("deep", "black", "curly", ""), ("deep", "black", "hijab", ""), ("deep", "black", "bob", "glasses"),
    ("brown", "black", "curly", "glasses"), ("brown", "black", "short", "beard"), ("brown", "black", "long", ""),
    ("brown", "gray", "bun", "glasses"), ("brown", "brown", "side", ""), ("brown", "black", "hijab", "glasses"),
    ("tan", "black", "side", ""), ("tan", "brown", "curly", ""), ("tan", "black", "long", "glasses"),
    ("tan", "gray", "short", "glasses"), ("tan", "brown", "short", "beard"), ("tan", "black", "bob", ""),
    ("light", "red", "short", "beard"), ("light", "brown", "bob", ""), ("light", "gray", "bun", ""),
    ("light", "red", "curly", "glasses"), ("light", "brown", "side", "glasses"), ("light", "red", "long", ""),
]
TONE_COLOR = {"blue": "listen", "orange": "words", "purple": "grammar", "teal": "speak", "pink": "talk"}

PROMPT = """You plan the picture for an English lesson: a simple flat drawing that shows its situation at a glance.
Choose only from these words:
- "layout": talk (two people face to face), group (someone presents, others watch), object (one or two people beside one big thing), call (video call), desk (working at a computer), counter (hotel, shop, airport, doctor's desk), table (people eating or meeting together)
- "people": 1 to 4, the student first. "role": {roles}. "mood": {moods}
- "props": 1 to 3 things from the situation. The first one is big: the thing that shows THIS lesson and no other. The list starts with the closest things: {props}
- "tone": {tones}. night only for a late or dark scene
- "bubble": what the talk is about, or "": {symbols}
Answer with JSON only."""
EXAMPLES = [
    ("Title: Ask for access to a system\nSituation: You need the production logs, and the security team is careful.",
     {"layout": "talk", "people": [{"role": "engineer", "mood": "talk"}, {"role": "manager", "mood": "flat"}],
      "props": ["lock", "server"], "tone": "purple", "bubble": "question"}),
    ("Title: Lost luggage\nSituation: Your bag did not arrive, and you talk to the airline desk.",
     {"layout": "counter", "people": [{"role": "traveler", "mood": "worried"}, {"role": "officer", "mood": "smile"}],
      "props": ["airplane", "suitcase"], "tone": "yellow", "bubble": "alert"}),
]

# For when the answer is not valid. The first match gives the scene, so what is most special comes first.
FALLBACK = [
    (r"\bbaby\b|newborn", ("call", ["colleague", "friend"], ["stroller"], "teal", "heart")),
    (r"dentist|tooth", ("counter", ["client", "doctor"], ["tooth"], "teal", "question")),
    (r"doctor|pharmac", ("counter", ["client", "doctor"], ["medicine"], "teal", "question")),
    (r"airport|flight|airline|plane|boarding", ("counter", ["traveler", "officer"], ["airplane", "suitcase"], "blue", "time")),
    (r"immigration|customs|passport|visa", ("counter", ["traveler", "officer"], ["passport", "suitcase"], "blue", "question")),
    (r"hotel|check-?in|booking|reception", ("counter", ["traveler", "receptionist"], ["bed", "bell"], "yellow", "question")),
    (r"restaurant|waiter|menu|order food", ("counter", ["client", "waiter"], ["food", "coffee"], "orange", "question")),
    (r"dinner|lunch|meal", ("table", ["colleague", "colleague", "manager"], ["food", "coffee"], "orange", "")),
    (r"taxi|directions|city|street", ("object", ["traveler"], ["map", "taxi"], "green", "question")),
    (r"shop|store|refund|purchase", ("counter", ["client", "receptionist"], ["cart", "package"], "teal", "")),
    (r"incident|outage|on-?call|crash|breaks|down\b", ("desk", ["engineer"], ["server", "warning"], "night", "alert")),
    (r"salary|raise|budget|price|invoice", ("talk", ["engineer", "manager"], ["money", "document"], "green", "money")),
    (r"contract|agreement|negotiat", ("talk", ["engineer", "client"], ["contract", "calendar"], "green", "no")),
    (r"deadline|extension|late\b|estimate|schedule|capacity|extra work", ("object", ["engineer", "client"], ["calendar", "clock"], "yellow", "time")),
    (r"security|password|access", ("talk", ["engineer", "manager"], ["lock", "server"], "purple", "question")),
    (r"\bbugs?\b|debug|error", ("object", ["engineer", "support"], ["bug", "laptop"], "pink", "question")),
    (r"code review|pull request|codebase|onboard|refactor|technical debt", ("object", ["engineer", "colleague"], ["code", "gears"], "teal", "idea")),
    (r"migration|infrastructure|database|cloud", ("group", ["engineer", "colleague", "colleague"], ["database", "server"], "blue", "")),
    (r"release|launch|deploy", ("group", ["engineer", "manager", "colleague"], ["rocket", "calendar"], "purple", "check")),
    (r"performance review|promotion|career|goals", ("talk", ["engineer", "manager"], ["trophy", "document"], "purple", "idea")),
    (r"small talk|weekend|coffee|networking|conference|break", ("table", ["colleague", "colleague"], ["coffee"], "orange", "heart")),
    (r"support|customer|complain", ("call", ["support", "client"], ["headset"], "pink", "question")),
    (r"demo|present|report|metrics|results", ("group", ["engineer", "client", "colleague", "manager"], ["dashboard"], "teal", "")),
    (r"interview|remote|video|call", ("call", ["engineer", "manager"], ["document"], "blue", "text")),
]
OTHERS = [
    ("talk", ["engineer", "colleague"], ["coffee", "laptop"], "teal", "dots"),
    ("desk", ["engineer", "colleague"], ["whiteboard"], "blue", "idea"),
    ("call", ["engineer", "colleague"], ["whiteboard"], "purple", "text"),
    ("table", ["colleague", "engineer", "manager"], ["laptop", "coffee"], "orange", "dots"),
]


def scene(answer):
    """What the teacher chose, without the looks. ValueError when the picture would not make sense."""
    if not isinstance(answer, dict) or not _in(answer.get("layout"), LAYOUTS):
        raise ValueError("layout")
    people, props = answer.get("people"), answer.get("props")
    if not isinstance(people, list) or not isinstance(props, list):
        raise ValueError("lists")
    # A small model invents a word sometimes: a person stays with a plain role, a thing we cannot draw leaves.
    people = [{"role": p["role"] if _in(p.get("role"), ROLES) else "colleague", "mood": p["mood"] if _in(p.get("mood"), MOODS) else "smile"}
              for p in people if isinstance(p, dict)]
    props = [p for p in dict.fromkeys(map(_thing, props)) if p][:3]
    if not people or not props:
        raise ValueError("nothing to draw")
    least, most = LAYOUTS[answer["layout"]]
    people += [{"role": "colleague", "mood": "smile"}] * (least - len(people))
    return {"layout": answer["layout"], "people": people[:most], "props": props,
            "tone": answer["tone"] if _in(answer.get("tone"), TONES) else "pink" if answer.get("tone") == "red" else "blue",
            "bubble": answer["bubble"] if _in(answer.get("bubble"), SYMBOLS) else ""}


def _thing(word):
    """The thing for a word of the teacher, which can be close to a name of ours: "baby" is the stroller."""
    if not isinstance(word, str) or word in PROPS:
        return word if isinstance(word, str) else None
    word = word.lower().strip()
    return next((n for n, name in NAMES.items() if name == word), None) \
        or next((n for n, more in PROPS.items() if word and memory.words(word) and memory.words(word) <= memory.words(f"{n} {more}")), None)


def _in(value, options):
    return isinstance(value, str) and value in options


def valid(picture):
    """Is this a complete picture? The files can be edited by hand, so the page gets only what it can draw."""
    try:
        plain = {**picture, "people": [{k: p[k] for k in ("role", "mood")} for p in picture["people"]]}
        return scene(picture) == plain and all(_in(p[k], options) for p in picture["people"] for k, options in LOOK.items())
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def fallback(lesson):
    text = _text(lesson).lower()
    found = next((s for words, s in FALLBACK if re.search(words, text)), None)
    layout, roles, props, tone, bubble = found or random.Random(text).choice(OTHERS)
    close = _choices(lesson)[1]
    if close and not found:
        layout, props = "object", close[:2]
    people = [{"role": role, "mood": "talk" if i == 0 else "smile"} for i, role in enumerate(roles)]
    return scene({"layout": layout, "people": people, "props": props, "tone": tone, "bubble": bubble})


def _closeness(lesson):
    """For every thing, how many words of the lesson call it."""
    words = memory.words(_text(lesson))
    return {name: len(words & memory.words(f"{name} {more}")) + 2 * (name in words) for name, more in PROPS.items()}


def _sharpen(plan, lesson):
    """The big thing is the one closest to the lesson. A clear match that the teacher forgot comes in."""
    score = _closeness(lesson)
    # A small model copies from the examples sometimes: those things stay only when the lesson calls them.
    copied = {n for _, answer in EXAMPLES for n in answer["props"] if not score[n]}
    props = sorted((n for n in plan["props"] if n not in copied), key=lambda n: -score[n]) or list(plan["props"])
    best = max(PROPS, key=lambda n: score[n])
    if score[best] >= 2 and score[best] > score[props[0]]:
        props.insert(0, best)
    return {**plan, "props": props[:3]}


def _choices(lesson, most=20):
    """The things closest to the words of the lesson, then the common ones: a short list is easier for a small model."""
    score = _closeness(lesson)
    close = sorted((n for n in PROPS if score[n]), key=lambda n: -score[n])
    return list(dict.fromkeys([*close[:most - 6], *COMMON, *PROPS]))[:most], close


def _text(lesson):
    return " ".join(str(lesson.get(k, "")) for k in ("topic", "title", "situation"))


# Notes that never reach a picture, and words that could be a name, a place or a number.
_PRIVATE = re.compile(r"health|sick|ill\b|disease|doctor|therap|depress|anxi|pregnan|divorc|religio|church|politic|salary|debt|money|bank|address|password|phone number|email|visa|legal|@", re.I)


def _interests(lesson):
    """At most two notes about the student that share a word with the lesson, without private details."""
    words = memory.words(_text(lesson))
    kept = []
    for fact in memory.recall(_text(lesson)):
        note = fact.removeprefix("About the student: ")
        if note == fact or _PRIVATE.search(note) or not words & memory.words(note):
            continue
        first, *rest = note.split()
        note = " ".join([first, *(w for w in rest if not re.search(r"[A-Z0-9]", w))])
        kept.append(note[:100])
    return kept[:2]


def dress(plan, seed, before=()):
    """Add the looks: different skins in one picture, and first the people that the last lessons did not show."""
    chance = random.Random(seed)
    recent = [(p["skin"], p["hair"], p["style"], p["extra"]) for old in before[-6:] for p in old["people"]]
    tones = [old["tone"] for old in before[-2:]]
    if plan["tone"] != "night" and plan["tone"] in tones:  # cards side by side need different colors
        plan = {**plan, "tone": chance.choice([t for t in TONES if t != "night" and t not in tones])}
    looks = sorted(chance.sample(PEOPLE, len(PEOPLE)), key=recent.count)
    tops = chance.sample([t for t in TOPS if t != TONE_COLOR.get(plan["tone"])], 4)
    people, styles = [], set()
    for person, top in zip(plan["people"], tops):
        # A cap or a headset does not fit on every hair.
        fits = [l for l in looks if person["role"] not in ("officer", "support") or l[2] in ("short", "side", "bob", "long")]
        skins = {p["skin"] for p in people}
        look = next((l for l in fits if l[0] not in skins and l[2] not in styles), None) or next(l for l in fits if l[0] not in skins)
        styles.add(look[2])
        people.append({**person, **dict(zip(("skin", "hair", "style", "extra"), look)), "top": top})
    return {**plan, "people": people}


def ask(lesson):
    """One short prompt, only for the picture. The teacher must be loaded."""
    system = PROMPT.format(roles=", ".join(ROLES), moods=", ".join(MOODS), props=", ".join(NAMES.get(n, n) for n in _choices(lesson)[0]), tones=", ".join(TONES),
                           symbols=", ".join(SYMBOLS))
    request = f"Title: {lesson['title']}\nSituation: {str(lesson.get('situation', ''))[:300]}"
    interests = _interests(lesson)
    if interests:
        request += "\nAbout the student, use it only if it fits: " + "; ".join(interests)
    return _sharpen(scene(teacher._json(system, request, 160, examples=EXAMPLES)), lesson)


def create(lesson, before=()):
    """A complete picture for a lesson, always: a lesson is never lost because of its picture."""
    try:
        plan = ask(lesson)
    except Exception as error:
        print(f"Picture by keywords for {lesson.get('id')}: {error!r}", flush=True)
        plan = fallback(lesson)
    return dress(plan, f"{lesson.get('id')} {lesson.get('title')}", [p for p in before if valid(p)])
