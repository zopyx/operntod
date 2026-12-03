"""Runde 2: mehrsprachige Belegsuche fuer die erweiterte Kandidatenliste."""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, clean, sentences, STRONG
from candidates2 import C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ("de", "en", "it", "fr")
start, end = int(sys.argv[1]), int(sys.argv[2])
out = []


def best_sentences(art, aliases):
    ss = sentences(clean(art["text"]))
    al = [a.lower() for a in aliases]
    cands = []
    for s in ss:
        sl = s.lower()
        if any(a in sl for a in al) and STRONG.search(s) and 25 < len(s) < 320:
            # Figur sollte Subjektnähe haben: Alias früh im Satz bevorzugen
            pos = min(sl.find(a) for a in al if a in sl)
            cands.append((0 if pos < 60 else 1, len(s), s))
    cands.sort()
    return [c[2] for c in cands[:2]]


for row in C[start:end]:
    cid, opera, composer, year, art_title, fig, aliases, sex, cause, detail = row
    found = None
    tried = []
    for lang in LANGS:
        a = article_text(art_title, lang)
        tried.append(f"{lang}:{'ok' if a.get('ok') else '-'}")
        if not a.get("ok"):
            continue
        s = best_sentences(a, aliases)
        if s:
            found = (a, s)
            break
    if found:
        a, s = found
        out.append({"id": cid, "opera": opera, "composer": composer, "premiere": year,
                    "article": art_title, "figure": fig, "aliases": aliases, "sex": sex,
                    "cause": cause, "detail": detail, "lang": a["lang"], "title": a["title"],
                    "url": a["url"], "sentences": s, "tried": tried})
        print(f"OK   {cid:<22} {a['lang']} {s[0][:150]}")
    else:
        out.append({"id": cid, "fail": True, "tried": tried})
        print(f"FAIL {cid:<22} {' '.join(tried)}")

json.dump(out, open(os.path.join(ROOT, "data", f"extra_{start}_{end}.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"\n{sum(1 for o in out if not o.get('fail'))}/{len(out)} mit Beleg")
