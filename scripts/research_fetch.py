"""Holt Wikitext (Special:Export) und Metadaten (Wikidata) fuer den Roster.

Cache: cache/research/wikitext/<slug>.json, cache/research/meta.json
Ausgabe: data/research/operas.json  (Titel, Komponist, UA-Jahr, URL, qid, Pfad)
"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
import requests
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache", "research")
WIKI = os.path.join(CACHE, "wikitext")
META = os.path.join(CACHE, "meta.json")
UA = "operntod-research/1.0 (info@zopyx.com)"
S = requests.Session()
S.headers["User-Agent"] = UA

os.makedirs(WIKI, exist_ok=True)
NS = "{http://www.mediawiki.org/xml/export-0.11/}"


def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def save(path, data):
    tmp = path + ".tmp"
    json.dump(data, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(tmp, path)


def fetch_export(titles):
    """Special:Export fuer bis zu 40 Titel, Rueckgabe {title: wikitext}."""
    for attempt in range(4):
        try:
            r = S.post("https://de.wikipedia.org/wiki/Spezial:Export",
                       data={"pages": "\n".join(titles), "curonly": "1", "wpDownload": "1"},
                       timeout=120)
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code}")
            root = ET.fromstring(r.content)
            out = {}
            for page in root.iter(NS + "page"):
                t = page.findtext(NS + "title")
                rev = page.find(NS + "revision")
                txt = rev.findtext(NS + "text") if rev is not None else ""
                if t and txt:
                    out[t] = txt
            return out
        except Exception as e:
            if attempt == 3:
                print("EXPORT FAIL", titles[0], e, file=sys.stderr)
                return {}
            time.sleep(2 * (attempt + 1))


def pageprops(titles):
    p = {"action": "query", "format": "json", "prop": "pageprops",
         "ppprop": "wikibase_item", "titles": "|".join(titles), "redirects": "1"}
    for attempt in range(4):
        try:
            d = S.get("https://de.wikipedia.org/w/api.php", params=p, timeout=60).json()
            m = {}
            for pg in d.get("query", {}).get("pages", {}).values():
                qid = pg.get("pageprops", {}).get("wikibase_item")
                if pg.get("title") and qid:
                    m[pg["title"]] = qid
            return m
        except Exception:
            time.sleep(2 * (attempt + 1))
    return {}


def sparql_meta(qids):
    vals = " ".join("wd:" + q for q in qids)
    q = ("SELECT ?opera ?composerLabel ?date WHERE { VALUES ?opera { %s } "
         "OPTIONAL { ?opera wdt:P86 ?composer . ?composer rdfs:label ?composerLabel . "
         "FILTER(lang(?composerLabel) IN (\"de\",\"en\")) } "
         "OPTIONAL { ?opera wdt:P1191 ?date } }" % vals)
    for attempt in range(4):
        try:
            r = S.get("https://query.wikidata.org/sparql",
                      params={"query": q}, headers={"Accept": "application/sparql-results+json"},
                      timeout=120)
            b = r.json()["results"]["bindings"]
            out = {}
            for row in b:
                qid = row["opera"]["value"].rsplit("/", 1)[-1]
                e = out.setdefault(qid, {"composers": {}, "date": None})
                if "composerLabel" in row:
                    lbl = row["composerLabel"]
                    lang = lbl.get("xml:lang", "en")
                    e["composers"].setdefault(lang, lbl["value"])
                if "date" in row and not e["date"]:
                    e["date"] = row["date"]["value"][:4]
            return out
        except Exception as e:
            if attempt == 3:
                print("SPARQL FAIL", qids[:2], e, file=sys.stderr)
                return {}
            time.sleep(3 * (attempt + 1))


def main():
    roster = json.load(open(os.path.join(ROOT, "data", "research", "roster.json"), encoding="utf-8"))
    texts = {}
    todo = []
    for r in roster:
        p = os.path.join(WIKI, r["slug"] + ".json")
        if os.path.exists(p):
            d = load(p, {})
            if d.get("text"):
                texts[r["title"]] = d
                continue
        todo.append(r)
    print(f"Roster {len(roster)} | aus Cache {len(texts)} | zu holen {len(todo)}")

    def work(batch):
        got = fetch_export([b["title"] for b in batch])
        res = {}
        for b in batch:
            txt = got.get(b["title"])
            if txt:
                d = {"title": b["title"], "url": b["url"], "text": txt}
                save(os.path.join(WIKI, b["slug"] + ".json"), d)
                res[b["title"]] = d
        return res

    batches = [todo[i:i + 40] for i in range(0, len(todo), 40)]
    done = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(work, batches):
            texts.update(res)
            done += 1
            print(f"  export {done}/{len(batches)} -> {len(texts)} Seiten", end="\r")
    print(f"\nWikitext vorhanden: {len(texts)}")

    # Wikidata-IDs
    titles = [r["title"] for r in roster if r["title"] in texts]
    qmap = load(os.path.join(CACHE, "qids.json"), {})
    missing = [t for t in titles if t not in qmap]
    print(f"pageprops fehlen: {len(missing)}")
    for i in range(0, len(missing), 50):
        qmap.update(pageprops(missing[i:i + 50]))
        print(f"  pageprops {i + 50}/{len(missing)}", end="\r")
    save(os.path.join(CACHE, "qids.json"), qmap)

    qids = sorted({q for t, q in qmap.items() if t in set(titles)})
    meta = load(META, {})
    missing_q = [q for q in qids if q not in meta]
    print(f"\nWikidata-Metadaten fehlen: {len(missing_q)}")
    for i in range(0, len(missing_q), 150):
        meta.update(sparql_meta(missing_q[i:i + 150]))
        print(f"  sparql {i + 150}/{len(missing_q)}", end="\r")
    save(META, meta)

    operas = []
    for r in roster:
        d = texts.get(r["title"])
        if not d:
            continue
        qid = qmap.get(r["title"])
        m = meta.get(qid, {}) if qid else {}
        composers = m.get("composers") or {}
        composer = composers.get("de") or composers.get("en") or ""
        year = m.get("date")
        operas.append({"title": r["title"], "slug": r["slug"], "url": r["url"],
                       "qid": qid, "composer": composer,
                       "premiere": int(year) if year and year.isdigit() else None,
                       "path": os.path.join("cache", "research", "wikitext", r["slug"] + ".json")})
    save(os.path.join(ROOT, "data", "research", "operas.json"), operas)
    print(f"Opern mit Text: {len(operas)} | mit Komponist: {sum(1 for o in operas if o['composer'])}"
          f" | mit Jahr: {sum(1 for o in operas if o['premiere'])}")


if __name__ == "__main__":
    main()
