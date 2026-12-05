"""Baut das vollständige Werkverzeichnis (alle Opern-Artikel der 40 Sprachversionen).

Quellen: de/en-Roster, ML-Roster, Wikidata (Komponist, Uraufführungsjahr).
Ausgabe: data/research/catalog.json + docs/catalog.js
"""
import glob, json, os, re, sys, time
from urllib.parse import unquote
import concurrent.futures as cf
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data", "research")
ML = os.path.join(R, "ml")
CACHE = os.path.join(R, "catalog_wd.json")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"


def api(host, **params):
    params.update({"action": "query", "format": "json", "formatversion": "2"})
    for attempt in range(4):
        try:
            r = S.get(f"https://{host}/w/api.php", params=params, timeout=60)
            if r.status_code == 429:
                time.sleep(25)
                continue
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        time.sleep(1 + attempt)
    return {}


def qids_for(lang, titles):
    out = {}
    chunks = [titles[i:i + 50] for i in range(0, len(titles), 50)]

    def one(chunk):
        d = api(f"{lang}.wikipedia.org", prop="pageprops", ppprop="wikibase_item",
                titles="|".join(chunk), redirects="1")
        return {p["title"]: p.get("pageprops", {}).get("wikibase_item")
                for p in d.get("query", {}).get("pages", []) if p.get("pageprops")}

    with cf.ThreadPoolExecutor(5) as ex:
        for r in ex.map(one, chunks):
            out.update(r)
    return out


def wd_claims(qids):
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    todo = [q for q in qids if q not in cache]
    print(f"  Wikidata: {len(qids)} QIDs, {len(todo)} offen", flush=True)
    chunks = [todo[i:i + 50] for i in range(0, len(todo), 50)]

    def one(chunk):
        d = S.get("https://www.wikidata.org/w/api.php",
                  params={"action": "wbgetentities", "format": "json", "ids": "|".join(chunk),
                          "props": "claims", "languages": "de"}, timeout=90).json()
        out = {}
        for q, ent in d.get("entities", {}).items():
            cl = ent.get("claims", {})
            y = None
            for prop, minprec in (("P1191", 9), ("P571", 9), ("P577", 9)):
                for c in cl.get(prop, []):
                    try:
                        v = c["mainsnak"]["datavalue"]["value"]
                        if int(v.get("precision", 11)) < minprec:
                            continue
                        m = re.match(r"[+-](\d{4})", v["time"])
                        if m and 1500 <= int(m.group(1)) <= 2030:
                            yy = int(m.group(1))
                            y = yy if y is None or yy < y else y
                    except Exception:
                        continue
                if y:
                    break
            cq = None
            for c in cl.get("P86", []):
                try:
                    cq = c["mainsnak"]["datavalue"]["value"]["id"]
                    break
                except Exception:
                    continue
            out[q] = {"year": y, "composerQid": cq}
        return out

    with cf.ThreadPoolExecutor(5) as ex:
        for r in ex.map(one, chunks):
            cache.update(r)
    json.dump(cache, open(CACHE, "w", encoding="utf-8"))
    print(f"  Wikidata: {len(cache)} im Cache", flush=True)
    return cache


def composer_labels(cqs, claims):
    path = os.path.join(R, "catalog_composers.json")
    labels = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    todo = [q for q in cqs if q not in labels]
    print(f"  Komponisten-Labels: {len(todo)} offen", flush=True)
    chunks = [todo[i:i + 50] for i in range(0, len(todo), 50)]

    def one(chunk):
        d = S.get("https://www.wikidata.org/w/api.php",
                  params={"action": "wbgetentities", "format": "json", "ids": "|".join(chunk),
                          "props": "labels",
                          "languages": "de|en|it|fr|es|ru|pl|cs|nl|pt|sv|hu|ja|zh|ko|he|tr|ca|fi|da|no|uk|ro|sr|sl|bg|el"},
                  timeout=90).json()
        out = {}
        for q, ent in d.get("entities", {}).items():
            lb = ent.get("labels", {})
            for lang in ("de", "en", "it", "fr", "es", "ru", "pl", "cs", "nl", "pt", "sv", "hu"):
                if lang in lb:
                    out[q] = lb[lang]["value"]
                    break
        return out

    with cf.ThreadPoolExecutor(5) as ex:
        for r in ex.map(one, chunks):
            labels.update(r)
    json.dump(labels, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    return labels


TITLE_SUFFIX = re.compile(r"\s*\((oper|opera|opéra|ópera|opera lirica|lirica|opern)\)\s*$", re.I)


def clean_title(t):
    return TITLE_SUFFIX.sub("", str(t or "")).strip()


def norm(s):
    s = re.sub(r"\s*\((oper|opera|opern|opéra|opera lirica)\)\s*$", "", s or "", flags=re.I)
    s = s.replace("’", "'").replace("‘", "'").replace("´", "'")
    s = s.lower()
    for a, b in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss"), ("é", "e"), ("è", "e"), ("ê", "e"),
                 ("á", "a"), ("à", "a"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n"),
                 ("ç", "c"), ("’", "'"), ("ł", "l")):
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"^(die|der|das|il|la|le|les|the|i|gli|lo|el|los|las|l)\s+", "", s)
    return re.sub(r"\s+", " ", s).strip()


def main():
    works = {}
    de = json.load(open(os.path.join(R, "operas.json"), encoding="utf-8"))
    de_missing = [o for o in de if not o.get("qid")]
    if de_missing:
        got = qids_for("de", [o["title"] for o in de_missing])
        for o in de_missing:
            o["qid"] = got.get(o["title"])
        print("de: QIDs nachgeladen:", sum(1 for o in de_missing if o["qid"]), flush=True)
    for o in de:
        key = o.get("qid") or ("de:" + o.get("slug", o["title"]))
        works.setdefault(key, {"q": key, "t": o["title"], "l": "de", "u": o["url"],
                               "c": o.get("composer") or "", "y": o.get("premiere") or 0})
        continue
        works.setdefault(o.get("qid"), {"q": o.get("qid"), "t": o["title"], "l": "de", "u": o["url"],
                                        "c": o.get("composer") or "", "y": o.get("premiere") or 0})
    print("de:", len(works), flush=True)

    en_roster = json.load(open(os.path.join(R, "en_roster.json"), encoding="utf-8"))
    en_meta = {o["title"]: o for o in json.load(open(os.path.join(R, "operas_en.json"), encoding="utf-8"))}
    en_q = qids_for("en", [o["title"] for o in en_roster])
    n_en = 0
    for o in en_roster:
        q = en_q.get(o["title"])
        if not q or q in works:
            continue
        m = en_meta.get(o["title"], {})
        works[q] = {"q": q, "t": o["title"], "l": "en", "u": o["url"],
                    "c": m.get("composer") or "", "y": m.get("premiere") or 0}
        n_en += 1
    print("en:", n_en, "neu (gesamt", len(works), ")", flush=True)

    n_ml = 0
    for f in sorted(glob.glob(os.path.join(ML, "*_roster.json"))):
        lang = os.path.basename(f).replace("_roster.json", "")
        for o in json.load(open(f, encoding="utf-8")):
            if o["qid"] in works:
                continue
            works[o["qid"]] = {"q": o["qid"], "t": o["title"], "l": lang, "u": o["url"], "c": "", "y": 0}
            n_ml += 1
    print("ml:", n_ml, "neu (gesamt", len(works), ")", flush=True)

    # Wikidata für alles ohne vollständige Metadaten
    need = [q for q, w in works.items() if q and not str(q).startswith("de:") and (not w["c"] or not w["y"])]
    claims = wd_claims(need)
    cqs = sorted({v.get("composerQid") for v in claims.values() if v.get("composerQid")})
    labels = composer_labels(cqs, claims)
    filled = 0
    for q, w in works.items():
        if not q:
            continue
        cl = claims.get(q) or {}
        if not w["c"] and cl.get("composerQid"):
            w["c"] = labels.get(cl["composerQid"], "")
        if not w["y"] and cl.get("year"):
            w["y"] = int(cl["year"])
        if w["c"] and w["y"]:
            filled += 1
    print("vollständig:", filled, "von", len(works), flush=True)

    # Todesfälle zuordnen
    cases = json.load(open(os.path.join(ROOT, "data", "research", "cases_research.json"), encoding="utf-8"))
    cases += json.load(open(os.path.join(ROOT, "data", "research", "cases_ml.json"), encoding="utf-8"))
    cases += json.load(open(os.path.join(ROOT, "data", "cases_csv.json"), encoding="utf-8"))
    _raw = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))}
    _man = json.load(open(os.path.join(ROOT, "data", "manual_resolved.json"), encoding="utf-8"))
    for _id in _man:
        if _id in _raw:
            cases.append({"id": _id, "opera": _raw[_id]["opera"], "composer": _raw[_id]["composer"],
                          "source": _man[_id]["src"]["url"], "sourceKind": "Wikipedia"})
    by_title = {}
    for q, w in works.items():
        by_title.setdefault((w["l"], norm(w["t"])), q)
        by_title.setdefault((w["l"], norm(unquote(w["t"]))), q)
    by_norm = {}
    for q, w in works.items():
        by_norm.setdefault(norm(w["t"]), []).append(q)
    deaths = {}
    for c in cases:
        q = None
        if c["id"].startswith("ml-"):
            q = c["id"][3:].split("-n")[0] if "-n" in c["id"][3:] else c["id"][3:]
            if q not in works:
                q = None
        if not q:
            m = re.match(r"https://(de|en)\.wikipedia\.org/wiki/(.+)$", c.get("source", ""))
            if m:
                t = unquote(m.group(2)).replace("_", " ")
                base_t = re.sub(r"\s*\([^)]*\)$", "", t)
                for cand_t in (t, base_t, c.get("sourceTitle", "")):
                    q = by_title.get((m.group(1), norm(cand_t)))
                    if q:
                        break
        if not q:
            cands = by_norm.get(norm(c["opera"]), [])
            if len(cands) == 1:
                q = cands[0]
            elif cands:
                sur = norm(c["composer"].split()[-1]) if c.get("composer") else ""
                q = next((x for x in cands if sur and sur in norm(works[x]["c"])), cands[0])
        if q:
            deaths[q] = deaths.get(q, 0) + 1
        else:
            # Werk ohne Katalogeintrag: aus dem Fall selbst ergänzen
            key = "case:" + str(c.get("id"))
            if key not in works:
                works[key] = {"q": key, "t": c.get("opera", ""), "c": c.get("composer", ""),
                              "y": c.get("premiere") or c.get("year") or 0, "l": "",
                              "u": c.get("source", "")}
                deaths[key] = 1

    rows = []
    for q, w in works.items():
        rows.append({"q": q, "t": clean_title(w["t"]), "c": w["c"], "y": w["y"], "l": w["l"], "u": w["u"],
                     "d": deaths.get(q, 0)})
    rows.sort(key=lambda r: (r["t"].lower(), r["y"]))
    json.dump(rows, open(os.path.join(R, "catalog.json"), "w", encoding="utf-8"), ensure_ascii=False)
    with open(os.path.join(ROOT, "site", "catalog.js"), "w", encoding="utf-8") as f:
        f.write("window.OPERNTOD_CATALOG = ")
        json.dump({"works": rows}, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    with_d = sum(1 for r in rows if r["d"])
    print(f"Katalog: {len(rows)} Werke, {with_d} mit Todesfall, "
          f"{sum(1 for r in rows if r['c'] and r['y'])} mit Jahr+Komponist", flush=True)
    print("Datei:", os.path.join(ROOT, "site", "catalog.js"),
          os.path.getsize(os.path.join(ROOT, "site", "catalog.js")) // 1024, "KB", flush=True)


if __name__ == "__main__":
    main()
