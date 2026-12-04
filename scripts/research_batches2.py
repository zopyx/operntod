"""Baut Nachzügler-Batches (ab 112) aus excerpts_extra2/3 und ergänzt case_meta.json."""
import json, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data", "research")
B = os.path.join(R, "batches")


def fold(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def opnorm(s):
    return re.sub(r"^(die|der|das|il|la|le|les|the|i|gli|un|une)\s+", "", fold(s)).strip()


def rows(name):
    p = os.path.join(R, name)
    if not os.path.exists(p):
        return []
    t = open(p, encoding="utf-8").read().strip()
    return json.loads(t) if t.startswith("[") else [json.loads(l) for l in t.splitlines() if l.strip()]


raw = {r["id"]: r for r in rows("excerpts.jsonl")}
raw.update({r["id"]: r for r in rows("excerpts_en.jsonl")})
raw.update({r["id"]: r for r in rows("excerpts_en_extra.jsonl")})
meta = json.load(open(os.path.join(R, "case_meta.json"), encoding="utf-8"))

known = {opnorm(m["opera"]) for m in meta.values()}
for c in json.load(open(os.path.join(R, "cases_research.json"), encoding="utf-8")):
    known.add(opnorm(c["opera"]))

new = []
for name in ("excerpts_extra2.jsonl", "excerpts_extra3.jsonl"):
    for r in rows(name):
        if r["id"] in raw or r["id"] in meta:
            continue
        if not r.get("premiere") or not r.get("composer"):
            continue
        if opnorm(r["opera"]) in known:
            continue
        known.add(opnorm(r["opera"]))
        new.append(r)

new.sort(key=lambda r: (r["premiere"], r["id"]))
start = 112
manifest = json.load(open(os.path.join(R, "batches.json"), encoding="utf-8"))
done = {m["batch"] for m in manifest}
for i, chunk in enumerate([new[j:j + 25] for j in range(0, len(new), 25)], start):
    if i in done:
        continue
    path = os.path.join(B, f"batch_{i:03d}.json")
    json.dump({"batch": i, "items": [
        {"id": r["id"], "opera": r["opera"], "composer": r["composer"],
         "premiere": r["premiere"], "source": r["source"], "text": r["text"]}
        for r in chunk]}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    manifest.append({"batch": i, "file": os.path.relpath(path, ROOT), "items": len(chunk),
                     "first_id": chunk[0]["id"], "last_id": chunk[-1]["id"]})
    for r in chunk:
        meta[r["id"]] = {"opera": r["opera"], "composer": r["composer"], "premiere": r["premiere"],
                         "source": r["source"], "lang": r.get("sourceLang", "de")}
json.dump(manifest, open(os.path.join(R, "batches.json"), "w", encoding="utf-8"), indent=1)
json.dump(meta, open(os.path.join(R, "case_meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"Nachzügler: {len(new)} -> {max(0, (len(new) + 24) // 25)} Batches ab {start}")
