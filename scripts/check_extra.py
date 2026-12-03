"""Belegbarkeit neuer Kandidaten pruefen und Saetze ausgeben."""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, clean, sentences, STRONG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cases = json.load(open(os.path.join(ROOT, "data", "cases_extra.json"), encoding="utf-8"))

for c in cases:
    arts = []
    for lang in ("de", "en"):
        a = article_text(c["article"], lang)
        if a.get("ok"):
            arts.append(a)
    if not arts:
        print(f"### {c['id']} | {c['figure']} | KEIN ARTIKEL ({c['article']})")
        continue
    art = arts[0]
    ss = sentences(clean(art["text"]))
    al = [x.lower() for x in c["aliases"]]
    cands = []
    for s in ss:
        sl = s.lower()
        if any(x in sl for x in al) and STRONG.search(s) and 20 < len(s) < 300:
            cands.append(s)
    print(f"### {c['id']} | {c['figure']} | {c['cause']} | {art['lang']}:{art['title']}")
    if not cands:
        print("   (kein Kandidat)")
    for s in cands[:2]:
        print("   •", s[:260])
