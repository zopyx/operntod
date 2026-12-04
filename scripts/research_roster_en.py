"""Sammelt englische Opernartikel aus der Kategorie:Operas (BFS, max. Tiefe 4).

Cache: cache/research/en_cats.json (Kategorien), cache/research/en_cat_pages.json
Ausgabe: data/research/en_roster.json
"""
import json, os, re, time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache", "research")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"
API = "https://en.wikipedia.org/w/api.php"


def members(cat):
    out, cont = [], {}
    for _ in range(30):
        p = {"action": "query", "format": "json", "list": "categorymembers",
             "cmtitle": cat, "cmlimit": "500"}
        p.update(cont)
        for attempt in range(5):
            try:
                r = S.get(API, params=p, timeout=60)
                r.raise_for_status()
                d = r.json()
                break
            except Exception:
                time.sleep(2 * (attempt + 1))
        else:
            return out
        out += [(m["ns"], m["title"]) for m in d["query"]["categorymembers"]]
        if "continue" not in d:
            break
        cont = d["continue"]
    return out


def main():
    cats = {k: v for k, v in json.load(open(os.path.join(CACHE, "en_cats.json"), encoding="utf-8")).items()} \
        if os.path.exists(os.path.join(CACHE, "en_cats.json")) else {}
    pages = set(json.load(open(os.path.join(CACHE, "en_cat_pages.json"), encoding="utf-8"))) \
        if os.path.exists(os.path.join(CACHE, "en_cat_pages.json")) else set()
    queue = [c for c, d in cats.items() if d < 4 and c not in cats]
    queue = ["Category:Operas"] + [c for c in cats if cats[c] < 4]
    queue = [c for c in dict.fromkeys(queue)]
    n = 0
    while queue:
        cat = queue.pop(0)
        depth = cats.get(cat, 0)
        ms = members(cat)
        cats[cat] = depth
        for ns, t in ms:
            if ns == 14:
                if depth < 4 and t not in cats:
                    cats[t] = depth + 1
                    queue.append(t)
            elif ns == 0:
                pages.add(t)
        n += 1
        if n % 25 == 0:
            json.dump(cats, open(os.path.join(CACHE, "en_cats.json"), "w"), ensure_ascii=False)
            json.dump(sorted(pages), open(os.path.join(CACHE, "en_cat_pages.json"), "w"), ensure_ascii=False)
            print(f"  {n} Kats, {len(pages)} Seiten, Queue {len(queue)}", flush=True)
    json.dump(cats, open(os.path.join(CACHE, "en_cats.json"), "w"), ensure_ascii=False)
    json.dump(sorted(pages), open(os.path.join(CACHE, "en_cat_pages.json"), "w"), ensure_ascii=False)
    roster = []
    for t in sorted(pages):
        if re.search(r"^List|discography|film|video|recording", t, re.I):
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", t.lower())[:60].strip("-")
        roster.append({"title": t, "slug": "en-" + slug,
                       "url": "https://en.wikipedia.org/wiki/" + requests.utils.quote(t.replace(" ", "_"), safe="()_,'")})
    json.dump(roster, open(os.path.join(ROOT, "data", "research", "en_roster.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    print(f"Kategorien: {len(cats)} | Artikel: {len(roster)}")


if __name__ == "__main__":
    main()
