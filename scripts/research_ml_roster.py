"""Multilingualer Roster: Opern-Kategorien in it/fr/es/ru/pl/cs/sv/hu/pt/nl/ja/ca/fi/da/he/tr/ko/zh.

Dedupliziert über Wikidata-QID gegen den bestehenden Korpus (de/en).
Ausgabe: data/research/ml/<lang>_roster.json, data/research/known_qids.json
"""
import json, os, re, sys, time, collections
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data", "research")
ML = os.path.join(R, "ml")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"

SEEDS = {
    "it": ["Categoria:Opere liriche", "Categoria:Opere per compositore"],
    "fr": ["Catégorie:Opéra par compositeur"],
    "es": ["Categoría:Óperas por compositor"],
    "ru": ["Категория:Оперы по композиторам"],
    "pl": ["Kategoria:Opery"],
    "cs": ["Kategorie:Opery podle skladatelů"],
    "sv": ["Kategori:Operor efter kompositör"],
    "hu": ["Kategória:Operák"],
    "pt": ["Categoria:Óperas por compositor"],
    "nl": ["Categorie:Opera"],
    "ja": ["Category:作曲家別のオペラ"],
    "ca": ["Categoria:Òperes per compositor"],
    "fi": ["Luokka:Oopperat"],
    "da": ["Kategori:Operaer efter komponist"],
    "he": ["קטגוריה:אופרות"],
    "tr": ["Kategori:Bestecilerine göre operalar"],
    "ko": ["분류:작곡가별 오페라"],
    "zh": ["Category:歌剧"],
}
SKIP = re.compile(r"(liste|lista|list of|список|seznam|luettelo|lista över|részletek|daftar|목록|列表|一覧)", re.I)


def api(lang, **params):
    params.update({"action": "query", "format": "json", "formatversion": "2"})
    for attempt in range(4):
        try:
            r = S.get(f"https://{lang}.wikipedia.org/w/api.php", params=params, timeout=45)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        time.sleep(1 + attempt)
    return {}


def cat_members(lang, cat):
    out, cont = [], None
    for _ in range(30):
        p = {"list": "categorymembers", "cmtitle": cat, "cmlimit": "500", "cmnamespace": "0|14"}
        if cont:
            p["cmcontinue"] = cont
        d = api(lang, **p)
        for m in d.get("query", {}).get("categorymembers", []):
            out.append(m)
        cont = d.get("continue", {}).get("cmcontinue")
        if not cont:
            break
    return out


def crawl(lang, seeds, depth=3):
    import concurrent.futures as cf
    seen_cats, pages, queue = set(), {}, [(c, 0) for c in seeds]
    with cf.ThreadPoolExecutor(8) as ex:
        while queue:
            batch, queue = queue[:32], queue[32:]
            todo = [(c, d) for c, d in batch if c not in seen_cats and d <= depth and not SKIP.search(c)]
            for c, _ in todo:
                seen_cats.add(c)
            if not todo:
                continue
            futs = {ex.submit(cat_members, lang, c): (c, d) for c, d in todo}
            for f in cf.as_completed(futs):
                c, d = futs[f]
                try:
                    members = f.result()
                except Exception as e:
                    print(f"  ! {lang} {c}: {e}", flush=True)
                    continue
                for m in members:
                    if m["ns"] == 0:
                        pages.setdefault(m["title"], c)
                    elif m["ns"] == 14:
                        queue.append((m["title"], d + 1))
    return pages


def qids(lang, titles):
    import concurrent.futures as cf
    out = {}
    chunks = [titles[i:i + 50] for i in range(0, len(titles), 50)]

    def one(chunk):
        d = api(lang, prop="pageprops", ppprop="wikibase_item", titles="|".join(chunk))
        r = {}
        for p in d.get("query", {}).get("pages", []):
            q = p.get("pageprops", {}).get("wikibase_item")
            if q:
                r[p["title"]] = q
        return r

    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(one, chunks):
            out.update(r)
    return out


def build_known():
    path = os.path.join(R, "known_qids.json")
    if os.path.exists(path):
        return set(json.load(open(path, encoding="utf-8")))
    known = set()
    for lang, files in (("de", ["operas.json", "roster.json"]), ("en", ["operas_en.json", "en_roster.json"])):
        titles = set()
        for f in files:
            p = os.path.join(R, f)
            if not os.path.exists(p):
                continue
            for o in json.load(open(p, encoding="utf-8")):
                if o.get("title"):
                    titles.add(o["title"])
        got = qids(lang, sorted(titles))
        known |= set(got.values())
        print(f"  known {lang}: {len(got)} QIDs")
    json.dump(sorted(known), open(path, "w"), ensure_ascii=False)
    return known


def main():
    os.makedirs(ML, exist_ok=True)
    known = build_known()
    total_new = 0
    stats = {}
    for lang, seeds in SEEDS.items():
        path = os.path.join(ML, f"{lang}_roster.json")
        if os.path.exists(path):
            rows = json.load(open(path, encoding="utf-8"))
            known |= {r["qid"] for r in rows}
            stats[lang] = len(rows)
            total_new += len(rows)
            print(f"{lang}: vorhanden, {len(rows)} neu", flush=True)
            continue
        t0 = time.time()
        pages = crawl(lang, seeds)
        titles = sorted(pages)
        print(f"{lang}: {len(titles)} Artikel gesichtet ({time.time()-t0:.0f}s), hole QIDs …", flush=True)
        got = qids(lang, titles)
        rows = []
        for t in titles:
            q = got.get(t)
            if not q or q in known:
                continue
            known.add(q)  # auch Dubletten zwischen Zielsprachen vermeiden
            rows.append({"title": t, "qid": q,
                         "url": "https://%s.wikipedia.org/wiki/%s" % (lang, requests.utils.quote(t.replace(" ", "_"), safe="(),'_"))})
        json.dump(rows, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        stats[lang] = len(rows)
        total_new += len(rows)
        print(f"{lang}: {len(rows)} neu (mit QID), {time.time()-t0:.0f}s", flush=True)
    json.dump(stats, open(os.path.join(ML, "roster_stats.json"), "w"), ensure_ascii=False, indent=1)
    print("Neue Werke mit QID:", total_new, flush=True)


if __name__ == "__main__":
    main()
