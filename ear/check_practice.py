"""The last practice, to check the feedback with a real voice: every sound, its margin, the answer, and the mark of the student.

    ear/.venv/bin/python ear/check_practice.py

It only reads ~/english/last-practice/. No model is loaded, and nothing uses the network.
"""

import last_practice


def answer(margin, limit):
    return "red" if margin >= limit else "yellow" if margin > 0 else "ok"


def report(tries, limits):
    """The lines to print. The answers use the limits of today, not the ones of the day of the practice."""
    lines = []
    for n, one in enumerate(tries, 1):
        lines += ["", f"Try {n}, {one['time']}, {one['file']}: {one['sentence']}"]
        if one["shown"].get("reasons"):
            lines.append(f"  not judged: {'; '.join(one['shown']['reasons'])}")
        for m in sorted(one["margins"], key=lambda m: (m["position"], -m["margin"])):
            mark = "  the student: I said it right" if m["position"] in one.get("said_right", []) else ""
            now = answer(m["margin"], limits[m["sound"]]) if m["sound"] in limits else "?"
            lines.append(f"  {m['word']:<14} {m['sound']:<10} /{m['expected']}/ or /{m['heard']}/  margin {m['margin']:6.2f}  {now:<6}{mark}".rstrip())
    return lines


if __name__ == "__main__":
    if found := last_practice.tries():
        import ear

        print("\n".join(report(found, ear.LIMITS)))
    else:
        print(f"Nothing in {last_practice.folder()}. Turn on \"Keep my last practice\" on the Pronunciation page, and practice.")
