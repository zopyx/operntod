"""Weitere sterbende Figuren aus bereits erschlossenen Opern extrahieren.

Sucht Sätze mit Todesverb, zieht den Eigennamen davor/dahinter und gibt
Oper + Figur + Satz aus. Kein Netz noetig (Cache).
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, clean, sentences

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
raw = json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))
resolved = json.load(open(os.path.join(ROOT, "data", "manual_resolved.json"), encoding="utf-8"))
done = {(c["opera"], c["figure"]) for c in raw if c["id"] in resolved}

STOP = set("""Der Die Das Den Dem Des Ein Eine Einer Eines Er Sie Es Man Nur Auch Doch Dann
Als Nach Vor In Im Am Auf Mit Sein Seine Seiner Ihrem Ihren Ihrer Ihre Beide Alle Dieser Diese
Dabei Darauf Daraufhin Schliesslich Endlich Nun Hier Dort So Um Zu Von Vom Beim Zur Zum Aus Bei
Sein Sterben Tod Todes Ende Letzte Erste Zwei Drei Vier Fuenf Alle Jeder Keiner Nichts Etwas
Während Waehrend Nachdem Bevor Weil Obwohl Aber Und Oder Wenn Dass Dieser Diesem Jenen""".split())

S = re.compile(
    r"(?P<a>[A-ZÄÖÜ][\wäöüßéèêáàâíìóòôúùç'’-]{2,})\s+"
    r"(?:stirbt|starb|erliegt|erlag|begeht Selbstmord|bringt sich um|"
    r"vergiftet sich|ertrinkt|ertrank|erhängt sich|ersticht sich|stürzt sich)\b", re.U)
O = re.compile(
    r"(?:tötet|ermordet|erschlägt|ersticht|erwürgt|erdolcht|erschießt|erschoss|"
    r"erschlug|tötete|ermordete|hängt|enthauptet)\s+"
    r"(?:den |die |das |seinen |ihren )?(?P<a>[A-ZÄÖÜ][\wäöüßéèêáàâíìóòôúùç'’-]{2,})", re.U)
P = re.compile(
    r"(?P<a>[A-ZÄÖÜ][\wäöüßéèêáàâíìóòôúùç'’-]{2,})\s+wird\s+"
    r"(?:von\s+\w+\s+)?(?:getötet|ermordet|erschlagen|erstochen|erschossen|"
    r"hingerichtet|enthauptet|gehenkt|vergiftet|erwürgt)", re.U)


def scan(text):
    out = []
    for s in sentences(clean(text)):
        if not (20 < len(s) < 330):
            continue
        for rx in (S, P, O):
            for m in rx.finditer(s):
                name = m.group("a")
                if name in STOP or len(name) < 3:
                    continue
                out.append((name, s))
    return out


arts = {}
for c in raw:
    if c["id"] not in resolved:
        continue
    key = c["opera"]
    if key in arts:
        continue
    for lang in ("de", "en"):
        a = article_text(c["article"], lang)
        if a.get("ok"):
            arts[key] = a
            break

targets = sys.argv[1:] or None
count = 0
for opera, a in arts.items():
    if targets and opera not in targets:
        continue
    seen = set()
    rows = []
    for name, s in scan(a["text"]):
        if (opera, name) in done or name in seen:
            continue
        seen.add(name)
        rows.append((name, s))
    if not rows:
        continue
    count += 1
    print(f"=== {opera} ({a['lang']})")
    for name, s in rows[:6]:
        print(f"  {name:<22} {s[:210]}")
print(f"\n{count} Opern mit Kandidaten")
