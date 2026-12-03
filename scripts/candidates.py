"""Kandidatensätze je Fall: Alias-Sätze + Todes-Sätze im Umfeld."""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, clean, sentences, STRONG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
raw = json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))
a, b = int(sys.argv[1]), int(sys.argv[2])

for c in raw[a:b]:
    arts = [x for x in (article_text(c["article"], "de"), article_text(c["article"], "en")) if x.get("ok")]
    if not arts:
        print(f"### {c['id']} KEIN ARTIKEL"); continue
    art = arts[0]
    print("=" * 88)
    print(f"### {c['id']} | {c['figure']} | {c['cause']} | {art['lang']}:{art['title']}")
    ss = sentences(clean(art["text"]))
    al = [x.lower() for x in c["aliases"]]
    alias_idx = [i for i, s in enumerate(ss) if any(x in s.lower() for x in al)]
    cand = set()
    for i in alias_idx:
        if len(ss[i]) < 400:
            cand.add(i)
        for j in range(max(0, i - 2), min(len(ss), i + 3)):
            if STRONG.search(ss[j]) and len(ss[j]) < 400:
                cand.add(j)
    for i in sorted(cand)[:7]:
        mark = "TOD " if STRONG.search(ss[i]) else "    "
        al_mark = "*" if any(x in ss[i].lower() for x in al) else " "
        print(f"  {mark}{al_mark}[{i}] {ss[i][:340]}")
