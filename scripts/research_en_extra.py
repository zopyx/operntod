"""Englische Wikipedia als Ergaenzung: nur Opern, die im deutschen Roster fehlen.

Schritte: pageprops -> QIDs, QID-Abgleich mit dem deutschen Roster,
Wikitext holen, Handlung screenen (EN_DEATH), Metadaten aus Wikidata/Infobox.
Ausgabe: data/research/excerpts_en_extra.jsonl, data/research/operas_en.json
"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
import requests
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain, plot_body, windows, intro_of, infobox  # noqa: E402
from research_fetch_en import EN_DEATH, fetch_export as _unused  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache", "research")
WIKI = os.path.join(CACHE, "wikitext_en_extra")
PLAIN = os.path.join(CACHE, "plain_en")
os.makedirs(WIKI, exist_ok=True)
os.makedirs(PLAIN, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"
NS = "{http://www.mediawiki.org/xml/export-0.11/}"


def load(path, d):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return d


def save(path, data):
    tmp = path + ".tmp"
    json.dump(data, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(tmp, path)


def pageprops(titles):
    out = {}
    for i in range(0, len(titles), 50):
        p = {"action": "query", "format": "json", "prop": "pageprops",
             "ppprop": "wikibase_item", "titles": "|".join(titles[i:i + 50])}
        for attempt in range(4):
            try:
                d = S.get("https://en.wikipedia.org/w/api.php", params=p, timeout=60).json()
                for pg in d.get("query", {}).get("pages", {}).values():
                    q = pg.get("pageprops", {}).get("wikibase_item")
                    if pg.get("title") and q:
                        out[pg["title"]] = q
                break
            except Exception:
                time.sleep(2 * (attempt + 1))
        print(f"  pageprops {min(i + 50, len(titles))}/{len(titles)}", end="\r")
    return out


def export(titles):
    for attempt in range(4):
        try:
            r = S.post("https://en.wikipedia.org/wiki/Special:Export",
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
                print("FAIL", titles[0], e, file=sys.stderr)
                return {}
            time.sleep(2 * (attempt + 1))


def sparql_meta(qids):
    vals = " ".join("wd:" + q for q in qids)
    q = ("SELECT ?opera ?composerLabel ?date WHERE { VALUES ?opera { %s } "
         "OPTIONAL { ?opera wdt:P86 ?composer . ?composer rdfs:label ?composerLabel . "
         "FILTER(lang(?composerLabel) IN (\"de\",\"en\")) } "
         "OPTIONAL { ?opera wdt:P1191 ?date } }" % vals)
    for attempt in range(4):
        try:
            r = S.get("https://query.wikidata.org/sparql", params={"query": q},
                      headers={"Accept": "application/sparql-results+json"}, timeout=150)
            out = {}
            for row in r.json()["results"]["bindings"]:
                qid = row["opera"]["value"].rsplit("/", 1)[-1]
                e = out.setdefault(qid, {"composers": {}, "date": None})
                if "composerLabel" in row:
                    e["composers"].setdefault(row["composerLabel"].get("xml:lang", "en"),
                                              row["composerLabel"]["value"])
                if "date" in row and not e["date"]:
                    e["date"] = row["date"]["value"][:4]
            return out
        except Exception as e:
            if attempt == 3:
                print("SPARQL FAIL", e, file=sys.stderr)
                return {}
            time.sleep(3 * (attempt + 1))


def year_from_categories(titles):
    """UA-Jahr aus en:Kategorie:18xx operas."""
    out = {}
    for i in range(0, len(titles), 50):
        p = {"action": "query", "format": "json", "prop": "categories", "cllimit": "max",
             "titles": "|".join(titles[i:i + 50])}
        for attempt in range(3):
            try:
                d = S.get("https://en.wikipedia.org/w/api.php", params=p, timeout=60).json()
                for pg in d.get("query", {}).get("pages", {}).values():
                    years = []
                    for c in pg.get("categories", []):
                        m = re.search(r"Category:(\d{4}) operas\b", c["title"])
                        if m:
                            years.append(int(m.group(1)))
                    if years and pg.get("title"):
                        out[pg["title"]] = min(years)
                break
            except Exception:
                time.sleep(2 * (attempt + 1))
    return out


def main():
    roster = json.load(open(os.path.join(ROOT, "data", "research", "en_roster.json"), encoding="utf-8"))
    de_ops = json.load(open(os.path.join(ROOT, "data", "research", "operas.json"), encoding="utf-8"))
    de_qids = {o["qid"] for o in de_ops if o.get("qid")}
    print(f"EN-Roster {len(roster)} | DE-QIDs {len(de_qids)}")

    qmap = load(os.path.join(CACHE, "qids_en.json"), {})
    missing = [r["title"] for r in roster if r["title"] not in qmap]
    if missing:
        qmap.update(pageprops(missing))
        save(os.path.join(CACHE, "qids_en.json"), qmap)
    extra = [r for r in roster if qmap.get(r["title"]) and qmap[r["title"]] not in de_qids]
    print(f"EN-Artikel ohne DE-Pendant: {len(extra)}")

    todo = [r for r in extra if not os.path.exists(os.path.join(WIKI, r["slug"] + ".json"))]
    print(f"zu holen: {len(todo)}")
    batches = [todo[i:i + 40] for i in range(0, len(todo), 40)]

    def work(batch):
        got = export([b["title"] for b in batch])
        for b in batch:
            if b["title"] in got:
                save(os.path.join(WIKI, b["slug"] + ".json"),
                     {"title": b["title"], "url": b["url"], "text": got[b["title"]]})

    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, _ in enumerate(ex.map(work, batches), 1):
            print(f"  export {i}/{len(batches)}", end="\r")
    print()

    out, ops = [], []
    for r in extra:
        p = os.path.join(WIKI, r["slug"] + ".json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        txt = plain(d["text"])
        plot = plot_body(txt)
        ex = windows(plot if plot else txt, pattern=EN_DEATH)
        if not ex:
            continue
        save(os.path.join(PLAIN, r["slug"] + ".json"), {"id": r["slug"], "text": txt})
        info = infobox(d["text"])
        comp = info.get("composer") or info.get("composer1") or ""
        comp = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", comp)
        comp = re.sub(r"<[^>]+>", "", comp).strip()
        if not comp:
            raw_intro = d["text"][:6000]
            for m in re.finditer(r"(libretto|text|words|book)?\s*by\s+\[\[([^\]|]+)(?:\|([^\]]+))?\]\]",
                                 raw_intro, re.I):
                head = (m.group(1) or "").lower()
                if head:
                    continue
                comp = (m.group(3) or m.group(2)).strip()
                break
        m = re.search(r"(1[5-9]\d\d|20[0-2]\d)", info.get("premiere_date", "") + " " + info.get("premiere", ""))
        year = int(m.group(1)) if m else None
        if not year:
            for pat in (r"(?:premiered|premiere|first performed|first staged)[\s\S]{0,120}?(1[5-9]\d\d|20[0-2]\d)",
                        r"(?:composed|completed)[\s\S]{0,80}?(1[5-9]\d\d|20[0-2]\d)"):
                m = re.search(pat, txt[:2500], re.I)
                if m:
                    year = int(m.group(1))
                    break
        if not year:
            m = re.search(r"\b(1[5-9]\d\d|20[0-2]\d)\b", txt[:900])
            if m:
                year = int(m.group(1))
        out.append({"id": r["slug"], "opera": r["title"], "composer": comp,
                    "premiere": year, "source": d["url"], "sourceLang": "en",
                    "text": (intro_of(txt, 320) + "\n\n" + ex).strip()})
        ops.append({"title": r["title"], "slug": r["slug"], "url": d["url"],
                    "qid": qmap.get(r["title"]), "composer": comp, "premiere": year,
                    "path": os.path.join("cache", "research", "wikitext_en_extra", r["slug"] + ".json")})
    # Fehlende UA-Jahre aus den en:Kategorie:JJJJ operas ziehen
    miss = [o for o in ops if not o["premiere"]]
    if miss:
        ym = year_from_categories([o["title"] for o in miss])
        filled = 0
        for o in miss:
            if o["title"] in ym:
                o["premiere"] = ym[o["title"]]
                filled += 1
        print(f"  Jahre aus Kategorien: {filled}/{len(miss)}")

    # Metadaten nachziehen
    qids = [o["qid"] for o in ops if o["qid"]]
    meta = {}
    for i in range(0, len(qids), 150):
        meta.update(sparql_meta(qids[i:i + 150]))
    for o in ops:
        m = meta.get(o["qid"] or "", {})
        if m:
            cs = m.get("composers") or {}
            o["composer"] = o["composer"] or cs.get("de") or cs.get("en") or ""
            if not o["premiere"] and m.get("date"):
                o["premiere"] = int(m["date"])
    by_id = {o["slug"]: o for o in ops}
    for r in out:
        o = by_id[r["id"]]
        r["composer"], r["premiere"] = o["composer"], o["premiere"]
    out.sort(key=lambda r: r["id"])
    json.dump(out, open(os.path.join(ROOT, "data", "research", "excerpts_en_extra.jsonl"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(ops, open(os.path.join(ROOT, "data", "research", "operas_en.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"EN-Extra-Excerpts: {len(out)} | mit Jahr: {sum(1 for r in out if r['premiere'])}"
          f" | mit Komponist: {sum(1 for r in out if r['composer'])}")


if __name__ == "__main__":
    main()
