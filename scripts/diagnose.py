"""Für Fälle ohne automatischen Beleg: Kandidatenabsätze ausgeben."""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, find_evidence, clean

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cases = json.load(open(os.path.join(ROOT, "data", "cases_checked.json"), encoding="utf-8"))
raw = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))}

only = sys.argv[1:] or None
for c in cases:
    if c.get("evidence"):
        continue
    if only and c["id"] not in only:
        continue
    print("=" * 100)
    print(f"### {c['id']} | {c['figure']} | {c['opera']} ({c['composer']}) | {c['detail']}")
    print(f"    aliases={c['aliases']}  article={c['article']}")
    arts = []
    for lang in ("de", "en"):
        a = article_text(raw[c["id"]]["article"], lang)
        if a.get("ok"):
            arts.append(a)
    if not arts:
        print("  !! kein Artikel")
        continue
    for a in arts[:1]:
        print(f"  --- {a['lang']}:{a['title']} {a['url']} len={len(a['text'])}")
        t = clean(a["text"])
        paras = [p.strip() for p in re.split(r"\n{1,}", t) if p.strip()]
        al = [x.lower() for x in c["aliases"]]
        hits = [p for p in paras if any(x in p.lower() for x in al) and len(p) > 40]
        for p in hits[:4]:
            print("   •", p[:700].replace("\n", " "))
