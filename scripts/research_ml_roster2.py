"""Zweite Runde: weitere Sprachversionen für den ML-Roster."""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import research_ml_roster as base  # noqa: E402

SEEDS2 = {
    "uk": ["Категорія:Опери"],
    "bg": ["Категория:Опери"],
    "sr": ["Категорија:Опере"],
    "sl": ["Kategorija:Opere"],
    "ro": ["Categorie:Opere"],
    "sk": ["Kategória:Opery"],
    "el": ["Κατηγορία:Όπερες"],
    "no": ["Kategori:Operaer"],
    "is": ["Flokkur:Óperur"],
    "gl": ["Categoría:Óperas"],
    "eu": ["Kategoria:Operak"],
    "et": ["Kategooria:Ooperid"],
    "lt": ["Kategorija:Operos"],
    "lv": ["Kategorija:Operas"],
    "id": ["Kategori:Opera"],
    "vi": ["Thể loại:Opera"],
    "ar": ["تصنيف:أوبرا"],
    "fa": ["رده:اپرا"],
    "ka": ["კატეგორია:ოპერები"],
    "az": ["Kateqoriya:Operalar"],
    "hy": ["Կատեգորիա:Օպերաներ"],
    "th": ["หมวดหมู่:อุปรากร"],
    "nn": ["Kategori:Operaer"],
}


def main():
    known = set(json.load(open(os.path.join(base.R, "known_qids.json"), encoding="utf-8")))
    for f in os.listdir(base.ML):
        if f.endswith("_roster.json"):
            known |= {r["qid"] for r in json.load(open(os.path.join(base.ML, f), encoding="utf-8"))}
    total = 0
    for lang, seeds in SEEDS2.items():
        path = os.path.join(base.ML, f"{lang}_roster.json")
        if os.path.exists(path):
            print(f"{lang}: vorhanden", flush=True)
            continue
        t0 = time.time()
        pages = base.crawl(lang, seeds)
        titles = sorted(pages)
        print(f"{lang}: {len(titles)} Artikel ({time.time()-t0:.0f}s), hole QIDs …", flush=True)
        got = base.qids(lang, titles)
        rows = []
        for t in titles:
            q = got.get(t)
            if not q or q in known:
                continue
            known.add(q)
            rows.append({"title": t, "qid": q,
                         "url": "https://%s.wikipedia.org/wiki/%s" % (lang, t.replace(" ", "_"))})
        json.dump(rows, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        total += len(rows)
        print(f"{lang}: {len(rows)} neu", flush=True)
    print("gesamt neu:", total, flush=True)


if __name__ == "__main__":
    main()
