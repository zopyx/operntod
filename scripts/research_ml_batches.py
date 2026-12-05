"""Baut Subagenten-Batches für die mehrsprachige Schicht (25 Artikel je Batch).

Batch-Nummern bleiben stabil: assignments bildet QID -> Batch ab, neue QIDs
bekommen neue Nummern. Ein Neuaufbau entwertet keine vorhandenen results/.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML = os.path.join(ROOT, "data", "research", "ml")
B = os.path.join(ML, "batches")
EX = os.path.join(ML, "excerpts_ml.jsonl")
MAN = os.path.join(ML, "batches.json")


def main():
    os.makedirs(B, exist_ok=True)
    rows = [json.loads(l) for l in open(EX, encoding="utf-8") if l.strip()]
    man = json.load(open(MAN, encoding="utf-8")) if os.path.exists(MAN) else {"assignments": {}, "batches": []}
    assign = {k: int(v) for k, v in man.get("assignments", {}).items()}
    nums = {b["batch"] for b in man.get("batches", [])}
    nxt = max(nums) + 1 if nums else 1

    new = [r for r in rows if r["id"] not in assign]
    new.sort(key=lambda r: (r["premiere"], r["id"]))
    for r in new:
        assign[r["id"]] = nxt
        if sum(1 for v in assign.values() if v == nxt) == 25:
            nxt += 1
    # Batches schreiben (nur die, die noch keine Datei haben)
    by_batch = {}
    for r in rows:
        by_batch.setdefault(assign[r["id"]], []).append(r)
    for n, items in sorted(by_batch.items()):
        path = os.path.join(B, f"ml_batch_{n:03d}.json")
        if os.path.exists(path):
            continue
        items.sort(key=lambda r: (r["premiere"], r["id"]))
        json.dump({"batch": n, "items": [
            {"id": r["id"], "opera": r["opera"], "composer": r["composer"], "premiere": r["premiere"],
             "source": r["source"], "lang": r["sourceLang"], "text": r["text"],
             "genre": r.get("genre", "oper")} for r in items]},
            open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    man = {"assignments": assign,
           "batches": [{"batch": n, "items": len(v), "first": min(x["id"] for x in v)} for n, v in sorted(by_batch.items())]}
    json.dump(man, open(MAN, "w", encoding="utf-8"), indent=0)
    print(f"{len(rows)} Excerpts -> {len(by_batch)} Batches, {len(new)} neu")


if __name__ == "__main__":
    main()
