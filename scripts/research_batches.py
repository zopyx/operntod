"""Baut die Recherche-Batches: deutsche Excerpts zuerst, dann EN fuer DE-Opern,
dann EN-Ergaenzungen. Schreibt data/research/case_meta.json (id -> Metadaten).
"""
import json, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data", "research")
B = os.path.join(R, "batches")
os.makedirs(B, exist_ok=True)


def fold(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", "", s)


def rows(path):
    if not os.path.exists(path):
        return []
    txt = open(path, encoding="utf-8").read().strip()
    if txt.startswith("["):
        return json.loads(txt)
    return [json.loads(l) for l in txt.splitlines() if l.strip()]


de = rows(os.path.join(R, "excerpts.jsonl"))
en = rows(os.path.join(R, "excerpts_en.jsonl"))
extra = rows(os.path.join(R, "excerpts_en_extra.jsonl"))

de_titles = {fold(r["opera"]) for r in de}
links = json.load(open(os.path.join(ROOT, "cache", "research", "en_links_all.json"), encoding="utf-8"))
linked_en = {fold(v) for v in links.values() if v}

kept_extra = []
for r in extra:
    if not r.get("premiere") or not r.get("composer"):
        continue
    if fold(r["opera"]) in de_titles or fold(r["opera"]) in linked_en:
        continue
    kept_extra.append(r)
kept_extra.sort(key=lambda r: (r["premiere"], r["opera"]))

all_rows = de + en + kept_extra
meta = {}
for r in all_rows:
    meta[r["id"]] = {"opera": r["opera"], "composer": r["composer"], "premiere": r["premiere"],
                     "source": r["source"], "lang": r.get("sourceLang", "de")}
json.dump(meta, open(os.path.join(R, "case_meta.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=0)

per = 25
batches = [all_rows[i:i + per] for i in range(0, len(all_rows), per)]
manifest = []
for i, chunk in enumerate(batches, 1):
    path = os.path.join(B, f"batch_{i:03d}.json")
    json.dump({"batch": i, "items": [
        {"id": r["id"], "opera": r["opera"], "composer": r["composer"],
         "premiere": r["premiere"], "source": r["source"], "text": r["text"]}
        for r in chunk]}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    manifest.append({"batch": i, "file": os.path.relpath(path, ROOT),
                     "items": len(chunk), "first_id": chunk[0]["id"], "last_id": chunk[-1]["id"]})
json.dump(manifest, open(os.path.join(R, "batches.json"), "w", encoding="utf-8"), indent=1)
print(f"DE {len(de)} | EN(für DE-Opern) {len(en)} | EN-Extra {len(kept_extra)} von {len(extra)}")
print(f"{len(batches)} Batches x {per} -> {len(all_rows)} Opern")
