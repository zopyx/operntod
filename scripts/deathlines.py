"""Alle Todes-Sätze im Handlungsteil eines Artikels, mit Index."""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, clean, sentences, STRONG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
raw = json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))
a, b = int(sys.argv[1]), int(sys.argv[2])
MAXLEN = int(os.environ.get("MAXLEN", "300"))

HAND = re.compile(r"(handlung|inhalt|synopsis|plot|story)", re.I)


def handlung(text):
    t = clean(text)
    # Bereich vom Handlungsabschnitt bis zum nächsten grossen Abschnitt
    m = re.search(r"==+\s*(Handlung|Inhalt|Synopsis|Plot|Story)[^=]*==+", t, re.I)
    if not m:
        return t
    rest = t[m.end():]
    n = re.search(r"\n==+\s*(Musik|Aufnahmen|Rezeption|Werkgeschichte|Entstehung|Besetzung|Diskografie|Literatur|Quellen|Weblinks|Einzelnachweise)[^=]*==+", rest, re.I)
    return rest[: n.start()] if n else rest


for c in raw[a:b]:
    arts = [x for x in (article_text(c["article"], "de"), article_text(c["article"], "en")) if x.get("ok")]
    if not arts:
        print(f"### {c['id']} KEIN ARTIKEL"); continue
    art = arts[0]
    ss = sentences(handlung(art["text"]))
    print("=" * 80)
    print(f"### {c['id']} | {c['figure']} | {c['cause']} | {c['detail']}")
    k = 0
    for i, s in enumerate(ss):
        if STRONG.search(s) and 20 < len(s) < 500:
            print(f"  [{i}] {s[:MAXLEN]}")
            k += 1
            if k >= 9:
                break
    if k == 0:
        print("  (keine Todes-Sätze im Handlungsteil)")
