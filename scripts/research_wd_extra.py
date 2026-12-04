"""Zusatzquelle: Wikidata-Werke mit Genre Oper (P136=Q1344), die noch nicht im Korpus sind.

Ausgabe: data/research/excerpts_wd.jsonl, data/research/wd_operas.json
"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
import requests
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain, plot_body, windows, intro_of, infobox  # noqa: E402
from research_fetch_en import EN_DEATH  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data", "research")
CACHE = os.path.join(ROOT, "cache", "research")
WIKI = os.path.join(CACHE, "wikitext_wd")
os.makedirs(WIKI, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"
NS = "{http://www.mediawiki.org/xml/export-0.11/}"

QUERY = """
PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX schema: <http://schema.org/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?w ?l ?cl ?date ?dewiki ?enwiki WHERE {
  ?w wdt:P136 wd:Q1344 ; wdt:P1191 ?date .
  OPTIONAL { ?w rdfs:label ?l . FILTER(lang(?l) IN ("de","en")) }
  OPTIONAL { ?w wdt:P86 ?c . ?c rdfs:label ?cl . FILTER(lang(?cl) IN ("de","en")) }
  OPTIONAL { ?dewiki schema:about ?w ; schema:isPartOf <https://de.wikipedia.org/> }
  OPTIONAL { ?enwiki schema:about ?w ; schema:isPartOf <https://en.wikipedia.org/> }
}
"""


def fold(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def sparql():
    p = os.path.join(CACHE, "wd_genre_operas.json")
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    for attempt in range(4):
        try:
            r = S.get("https://qlever.dev/api/wikidata", params={"query": QUERY},
                      headers={"Accept": "application/sparql-results+json"}, timeout=240)
            r.raise_for_status()
            rows = r.json()["results"]["bindings"]
            json.dump(rows, open(p, "w"), ensure_ascii=False)
            return rows
        except Exception as e:
            print("SPARQL retry", e)
            time.sleep(5)
    return []


def export(host, titles):
    for attempt in range(4):
        try:
            r = S.post(f"https://{host}/wiki/Special:Export" if host.startswith("en") else f"https://{host}/wiki/Spezial:Export",
                       data={"pages": "\n".join(titles), "curonly": "1", "wpDownload": "1"}, timeout=150)
            r.raise_for_status()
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
                print("FAIL", host, titles[0], e)
                return {}
            time.sleep(2)


def main():
    rows = sparql()
    print("Wikidata-Zeilen:", len(rows))
    used = set()
    for p in (os.path.join(CACHE, "qids.json"), os.path.join(CACHE, "qids_en.json")):
        try:
            used |= set(json.load(open(p, encoding="utf-8")).values())
        except Exception:
            pass
    known = set()
    for f in ("operas.json", "operas_en.json"):
        try:
            for o in json.load(open(os.path.join(R, f), encoding="utf-8")):
                known.add(fold(o["title"]))
        except Exception:
            pass
    cases = json.load(open(os.path.join(R, "cases_research.json"), encoding="utf-8"))
    known |= {fold(c["opera"]) for c in cases}

    works = {}
    for row in rows:
        qid = row["w"]["value"].rsplit("/", 1)[-1]
        if qid in used:
            continue
        e = works.setdefault(qid, {"qid": qid, "label": None, "labelLang": {},
                                   "composer": {}, "date": None, "de": None, "en": None})
        if row.get("l"):
            e["labelLang"].setdefault(row["l"].get("xml:lang", "en"), row["l"]["value"])
        if row.get("cl"):
            e["composer"].setdefault(row["cl"].get("xml:lang", "en"), row["cl"]["value"])
        if "date" in row and not e["date"]:
            e["date"] = row["date"]["value"][:4]
        if row.get("dewiki"):
            e["de"] = row["dewiki"]["value"]
        if row.get("enwiki"):
            e["en"] = row["enwiki"]["value"]

    for e in works.values():
        e["label"] = e["labelLang"].get("de") or e["labelLang"].get("en") or e["qid"]

    cand = []
    for e in works.values():
        comp = e["composer"].get("de") or e["composer"].get("en") or ""
        year = int(e["date"]) if e["date"] and e["date"].isdigit() else None
        if not (e["de"] or e["en"]) or not comp or not year:
            continue
        if fold(e["label"]) in known:
            continue
        e["composerName"] = comp
        e["premiere"] = year
        cand.append(e)
    print("Kandidaten (qid neu, mit Artikel, Komponist, Jahr):", len(cand))
    cand.sort(key=lambda e: (0 if e["de"] else 1, e["premiere"]))
    cand = cand[:900]

    # Wikitext in Batches holen
    todo = []
    for e in cand:
        p = os.path.join(WIKI, e["qid"] + ".json")
        if not os.path.exists(p):
            todo.append(e)
    print("zu holen:", len(todo))
    for host, key, exp in (("de.wikipedia.org", "de", "Spezial:Export"), ("en.wikipedia.org", "en", "Special:Export")):
        group = [e for e in todo if e[key] and not os.path.exists(os.path.join(WIKI, e["qid"] + ".json"))]
        batches = [group[i:i + 40] for i in range(0, len(group), 40)]

        def work(batch):
            from urllib.parse import unquote
            bytitle = {}
            for e in batch:
                t = unquote(e[key].rsplit("/wiki/", 1)[-1]).replace("_", " ")
                bytitle[t[:1].upper() + t[1:]] = e
            got = export(host, list(bytitle))
            for t, txt in got.items():
                e = bytitle.get(t) or bytitle.get(t[:1].upper() + t[1:])
                if e:
                    json.dump({"qid": e["qid"], "title": t, "lang": host[:2],
                               "url": f"https://{host}/wiki/{t.replace(' ', '_')}", "text": txt},
                              open(os.path.join(WIKI, e["qid"] + ".json"), "w", encoding="utf-8"),
                              ensure_ascii=False)

        with ThreadPoolExecutor(max_workers=6) as ex:
            for i, _ in enumerate(ex.map(work, batches), 1):
                print(f"  {host[:2]} export {i}/{len(batches)}", end="\r")
        print()

    out = []
    for e in cand:
        p = os.path.join(WIKI, e["qid"] + ".json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        txt = plain(d["text"])
        plot = plot_body(txt)
        ex = windows(plot if plot else txt, pattern=EN_DEATH if d["lang"] == "en" else None)
        if not ex:
            continue
        plain_dir = os.path.join(CACHE, "plain_wd")
        os.makedirs(plain_dir, exist_ok=True)
        json.dump({"id": "wd-" + e["qid"], "text": txt},
                  open(os.path.join(plain_dir, "wd-" + e["qid"] + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False)
        out.append({"id": "wd-" + e["qid"], "opera": e["label"], "composer": e["composerName"],
                    "premiere": e["premiere"], "source": d["url"], "sourceLang": d["lang"],
                    "text": (intro_of(txt, 320) + "\n\n" + ex).strip()})
    json.dump(out, open(os.path.join(R, "excerpts_wd.jsonl"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    print("WD-Excerpts:", len(out))


if __name__ == "__main__":
    main()
