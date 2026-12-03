"""Belege für alle kuratierten Fälle aus Wikipedia ziehen."""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, find_evidence

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
raw = json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))

cache = {}


def get(article, lang):
    key = (article, lang)
    if key not in cache:
        cache[key] = article_text(article, lang)
        time.sleep(0.7)
    return cache[key]


results, fails = [], []
for i, c in enumerate(raw, 1):
    art = get(c["article"], "de")
    qlang, qtitle = "de", c["article"]
    if not art.get("ok"):
        art = get(c["article"], "en")
        qlang, qtitle = "en", c["article"]
    if not art.get("ok"):
        fails.append((c["id"], "article missing", c["article"]))
        c["evidence"] = []
        c["src"] = None
        results.append(c)
        continue
    snips = find_evidence(art["text"], c["aliases"])
    if not snips:
        # zweiter Versuch: englischer Artikel
        if qlang == "de":
            art2 = get(c["article"], "en")
            if art2.get("ok"):
                snips = find_evidence(art2["text"], c["aliases"])
                if snips:
                    art, qlang = art2, "en"
    c["evidence"] = [s["sentence"] for s in snips]
    c["src"] = {"title": art["title"], "url": art["url"], "lang": art["lang"], "date": art.get("fetched")}
    if not snips:
        fails.append((c["id"], "no evidence", c["article"]))
    results.append(c)
    print(f"{i:3d}/{len(raw)} {c['id']:<16} {'OK ' if snips else 'FAIL'} {len(snips)} {c['figure']}")

json.dump(results, open(os.path.join(ROOT, "data", "cases_checked.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\n== FAILS ==")
for f in fails:
    print(f)
print(f"\n{len(results)-len(fails)}/{len(results)} mit Beleg")
