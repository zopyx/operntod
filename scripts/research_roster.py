"""Kandidaten-Roster: alle Artikel aus Kategorie:Operntitel, ohne den bestehenden Korpus.

Ausgabe: data/research/roster.json  [{title, url, slug}]
"""
import json, os, re, sys, time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "research", "roster.json")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"
API = "https://de.wikipedia.org/w/api.php"


def norm(s):
    s = s.lower().strip()
    s = re.sub(r"\s*\((oper|opera|opern)\)$", "", s)
    s = re.sub(r"^(die|der|das|il|la|le|les|l’|l'|i|gli|the|ein|eine)\s+", "", s)
    s = s.replace("’", "'").replace("ä", "a").replace("ö", "o").replace("ü", "u").replace("ß", "ss")
    s = re.sub(r"[^a-z0-9 ]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def crawl():
    titles, cont = [], {}
    for _ in range(60):
        p = {"action": "query", "format": "json", "list": "categorymembers",
             "cmtitle": "Kategorie:Operntitel", "cmlimit": "500", "cmnamespace": "0"}
        p.update(cont)
        d = S.get(API, params=p, timeout=60).json()
        titles += [m["title"] for m in d["query"]["categorymembers"]]
        if "continue" not in d:
            break
        cont = d["continue"]
    return sorted(set(titles))


def main():
    existing = set()
    raw = json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))
    man = json.load(open(os.path.join(ROOT, "data", "manual_resolved.json"), encoding="utf-8"))
    csv_rows = json.load(open(os.path.join(ROOT, "data", "cases_csv.json"), encoding="utf-8"))
    for c in raw:
        if c["id"] in man:
            existing.add(norm(c["opera"]))
    for c in csv_rows:
        existing.add(norm(c["opera"]))
    # Handlungsorte/Personen etc. ausschliessen, die keine Werke sind
    skip_words = ("liste", "operntitel", "kategorie:")

    roster, seen = [], set(existing)
    for t in crawl():
        if any(w in t.lower() for w in skip_words):
            continue
        key = norm(t)
        if not key or key in seen:
            continue
        seen.add(key)
        slug = re.sub(r"[^a-z0-9]+", "-", key)[:60].strip("-")
        roster.append({
            "title": t, "slug": slug,
            "url": "https://de.wikipedia.org/wiki/" + requests.utils.quote(t.replace(" ", "_"), safe="()_,'"),
        })
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(roster, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Roster: {len(roster)} Kandidaten (Korpus bereits: {len(existing)})")


if __name__ == "__main__":
    main()
