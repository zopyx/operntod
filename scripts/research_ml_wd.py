"""Holt für die ML-Roster-QIDs Uraufführungsjahr (P1191) und Komponist:in (P86) aus Wikidata.

Ausgabe: data/research/ml/wd_meta.json   {qid: {year, composer, composerQid}}
"""
import json, os, sys, time, collections
import concurrent.futures as cf
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML = os.path.join(ROOT, "data", "research", "ml")
OUT = os.path.join(ML, "wd_meta.json")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"
API = "https://www.wikidata.org/w/api.php"
LANGS = "de|en|it|fr|es|ru|pl|cs|nl|pt|sv|hu|ja|zh|ko|he|tr|ca|fi|da|no|uk|bg|sr|hr|sl|ro|sk|el|et|lt|lv|id|vi|ar|fa|is|gl|eu|af|sw"


def get(params):
    for attempt in range(4):
        try:
            r = S.get(API, params=params, timeout=60)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        time.sleep(1 + attempt)
    return {}


def year_of(claims):
    import re
    for prop, minprec in (("P1191", 9), ("P571", 9), ("P577", 9)):
        best = None
        for c in claims.get(prop, []):
            try:
                v = c["mainsnak"]["datavalue"]["value"]
                if int(v.get("precision", 11)) < minprec:
                    continue
                m = re.match(r"[+-](\d{4})", v["time"])
                if not m:
                    continue
                y = int(m.group(1))
                if 1500 <= y <= 2030 and (best is None or y < best):
                    best = y
            except Exception:
                continue
        if best:
            return best
    return None


def main():
    qids = set()
    for f in os.listdir(ML):
        if f.endswith("_roster.json"):
            for r in json.load(open(os.path.join(ML, f), encoding="utf-8")):
                qids.add(r["qid"])
    qids = sorted(qids)
    meta = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    todo = [q for q in qids if q not in meta or not meta[q].get("year")]
    print(f"{len(qids)} QIDs, {len(todo)} offen", flush=True)
    rows = {}
    for i in range(0, len(todo), 50):
        d = get({"action": "wbgetentities", "format": "json", "ids": "|".join(todo[i:i + 50]),
                 "props": "claims", "languages": "de"})
        for q, ent in d.get("entities", {}).items():
            cl = ent.get("claims", {})
            y = year_of(cl)
            cq = None
            for c in cl.get("P86", []):
                try:
                    cq = c["mainsnak"]["datavalue"]["value"]["id"]
                    break
                except Exception:
                    continue
            rows[q] = {"year": y, "composerQid": cq}
        if i % 500 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
    # Komponisten-Labels
    cqs = sorted({v["composerQid"] for v in rows.values() if v.get("composerQid")})
    labels = {}
    for i in range(0, len(cqs), 50):
        d = get({"action": "wbgetentities", "format": "json", "ids": "|".join(cqs[i:i + 50]),
                 "props": "labels", "languages": LANGS})
        for q, ent in d.get("entities", {}).items():
            lb = ent.get("labels", {})
            for lang in ("de", "en", "it", "fr", "es", "ru", "pl", "cs", "nl", "pt", "sv", "hu"):
                if lang in lb:
                    labels[q] = lb[lang]["value"]
                    break
    for q, v in rows.items():
        v["composer"] = labels.get(v.get("composerQid") or "", "")
    meta.update(rows)
    json.dump(meta, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    ok = sum(1 for v in meta.values() if v.get("year") and v.get("composer"))
    print(f"Metadaten: {len(meta)} Werke, {ok} mit Jahr+Komponist", flush=True)


if __name__ == "__main__":
    main()
