"""Englische/deutsche Wikidata-Labels für alle Katalogwerke (Titelabgleich
für Opernführer, die englische Werktitel benutzen)."""
import json, os, sys, time
import concurrent.futures as cf
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = os.path.join(ROOT, "data", "research", "catalog.json")
OUT = os.path.join(ROOT, "data", "research", "catalog_labels.json")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"


def main():
    cat = json.load(open(CAT, encoding="utf-8"))
    qids = [w["q"] for w in cat if str(w["q"]).startswith("Q")]
    labels = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    todo = [q for q in qids if q not in labels]
    print(f"{len(qids)} QIDs, {len(todo)} offen", flush=True)
    chunks = [todo[i:i + 50] for i in range(0, len(todo), 50)]

    def one(chunk):
        for attempt in range(3):
            try:
                d = S.get("https://www.wikidata.org/w/api.php",
                          params={"action": "wbgetentities", "format": "json",
                                  "ids": "|".join(chunk), "props": "labels",
                                  "languages": "en|de|it|fr|es"}, timeout=90).json()
                out = {}
                for q, ent in d.get("entities", {}).items():
                    lb = ent.get("labels", {})
                    out[q] = {k: v["value"] for k, v in lb.items()}
                return out
            except Exception:
                time.sleep(2 + attempt)
        return {}

    with cf.ThreadPoolExecutor(5) as ex:
        for r in ex.map(one, chunks):
            labels.update(r)
    json.dump(labels, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{len(labels)} Labels gespeichert", flush=True)


if __name__ == "__main__":
    main()
