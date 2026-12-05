"""Berufe der Katalog-Komponisten holen (P106), damit Opernführer-Titel nicht
auf Gemälde oder Schauspiele matchen (Iphigenie -> Feuerbach, Romeo -> Shakespeare).
"""
import json, os, sys, time
import concurrent.futures as cf
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data", "research")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"
OUT = os.path.join(R, "composer_occupations.json")
COMPOSER = "Q36834"


def main():
    claims = json.load(open(os.path.join(R, "catalog_wd.json"), encoding="utf-8"))
    qids = sorted({v.get("composerQid") for v in claims.values() if v.get("composerQid")})
    occ = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    todo = [q for q in qids if q not in occ]
    print(f"{len(qids)} Komponisten, {len(todo)} offen", flush=True)
    chunks = [todo[i:i + 50] for i in range(0, len(todo), 50)]

    def one(chunk):
        for attempt in range(3):
            try:
                d = S.get("https://www.wikidata.org/w/api.php",
                          params={"action": "wbgetentities", "format": "json",
                                  "ids": "|".join(chunk), "props": "claims"}, timeout=90).json()
                out = {}
                for q, ent in d.get("entities", {}).items():
                    roles = []
                    for c in ent.get("claims", {}).get("P106", []):
                        try:
                            roles.append(c["mainsnak"]["datavalue"]["value"]["id"])
                        except Exception:
                            pass
                    out[q] = roles
                return out
            except Exception:
                time.sleep(2 + attempt)
        return {}

    with cf.ThreadPoolExecutor(5) as ex:
        for r in ex.map(one, chunks):
            occ.update(r)
    json.dump(occ, open(OUT, "w", encoding="utf-8"))
    ok = sum(1 for v in occ.values() if COMPOSER in v)
    print(f"{len(occ)} Berufslisten, {ok} mit Beruf Komponist", flush=True)


if __name__ == "__main__":
    main()
