"""Verworfene Fälle gegen it/fr/en-Artikel pruefen (Beleg nachreichen)."""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, clean, sentences, STRONG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
raw = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))}
man = json.load(open(os.path.join(ROOT, "data", "manual_evidence.json"), encoding="utf-8"))
resolved = json.load(open(os.path.join(ROOT, "data", "manual_resolved.json"), encoding="utf-8"))

for cid, c in raw.items():
    if cid in resolved:
        continue
    hit = None
    for lang in ("it", "fr", "en"):
        a = article_text(c["article"], lang)
        if not a.get("ok"):
            continue
        ss = sentences(clean(a["text"]))
        al = [x.lower() for x in c["aliases"]]
        best = []
        for s in ss:
            sl = s.lower()
            if any(x in sl for x in al) and STRONG.search(s) and 25 < len(s) < 320:
                best.append(s)
        if best:
            hit = (a, best[:2])
            break
    print(f"### {cid} | {c['figure']} | {c['cause']}")
    if hit:
        a, b = hit
        for s in b:
            print(f"   [{a['lang']}] {s[:250]}")
    else:
        print("   (nichts in it/fr/en)")
