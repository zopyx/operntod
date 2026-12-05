"""Metadaten der Opernführer-Fenster korrigieren.

Die Titel der Führer sind englisch und kollidieren mit Gemälden/Schauspielen
(Iphigenie -> Feuerbach, Romeo -> Shakespeare). Wir lösen jedes Fenster über
seinen Text erneut auf: Abschnitt im Führer finden, Titel + Komponist des
Abschnitts nehmen und nur Katalogwerke zulassen, deren Komponist:in laut
Wikidata den Beruf Komponist:in hat.
"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import research_guides as RG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data", "research")
COMPOSER = "Q36834"


def main():
    claims = json.load(open(os.path.join(R, "catalog_wd.json"), encoding="utf-8"))
    occ = json.load(open(os.path.join(R, "composer_occupations.json"), encoding="utf-8"))
    cat = json.load(open(os.path.join(R, "catalog.json"), encoding="utf-8"))
    labels = json.load(open(os.path.join(R, "catalog_labels.json"), encoding="utf-8"))

    def is_composer(qid):
        """True, wenn der Beruf Komponist:in ist oder unbekannt (keine Claims)."""
        cq = (claims.get(qid) or {}).get("composerQid")
        if not cq:
            return True
        return COMPOSER in (occ.get(cq) or [])

    # Abschnitte aller Führer einlesen
    entries = []
    for fname, label, url in RG.META:
        p = os.path.join(ROOT, "cache", "research", "guides", fname)
        if not os.path.exists(p):
            continue
        for e in RG.split_entries(RG.body_of(p), RG.STYLE.get(fname, "upton")):
            entries.append({"fname": fname, "title": e["opera"], "composer": e["composer"],
                            "body": e["body"], "url": url})
    print(f"{len(entries)} Abschnitte", flush=True)

    def find_entry(text):
        head = re.sub(r"\s+", " ", text[:70]).strip()
        for e in entries:
            if head and head in e["body"]:
                return e
        return None

    by_title = {}
    for w in cat:
        if not (w["c"] and w["y"]) or not is_composer(w["q"]):
            continue
        by_title.setdefault(RG.norm(w["t"]), []).append(w)
        for l in (labels.get(str(w["q"])) or {}).values():
            if l:
                by_title.setdefault(RG.norm(l), []).append(w)

    stats = {"ok": 0, "ambiguous": 0, "unmatched": 0, "fixed": 0}
    fix = {}
    for path in sorted(glob.glob(os.path.join(R, "ml", "batches", "ml_batch_0*.json"))):
        d = json.load(open(path, encoding="utf-8"))
        keep = []
        for it in d["items"]:
            if not it["id"].startswith("gd-"):
                keep.append(it)
                continue
            e = find_entry(it["text"])
            if not e:
                stats["unmatched"] += 1
                continue                       # ohne Abschnitt: kein Fall
            cands = by_title.get(RG.norm(e["title"]), [])
            gc = RG.norm((e["composer"] or "").split()[-1]) if e.get("composer") else ""
            chosen = None
            if gc:
                for w in cands:
                    if RG.norm(w["c"].split()[-1]) == gc:
                        chosen = w
                        break
            if not chosen and len(cands) == 1:
                chosen = cands[0]
            if not chosen and cands and len({w["c"] for w in cands}) == 1:
                chosen = sorted(cands, key=lambda w: w["y"])[0]
            if not chosen:
                stats["ambiguous"] += 1
                continue                       # lieber weglassen als falsch zuordnen
            if (it["opera"], it["composer"]) != (chosen["t"], chosen["c"]):
                stats["fixed"] += 1
            it["opera"] = chosen["t"]
            it["composer"] = chosen["c"]
            it["premiere"] = int(chosen["y"])
            fix[it["id"]] = {"opera": it["opera"], "composer": it["composer"], "premiere": it["premiere"]}
            stats["ok"] += 1
            keep.append(it)
        d["items"] = keep
        json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # Excerpts angleichen
    ex_path = os.path.join(R, "ml", "excerpts_ml.jsonl")
    rows = [json.loads(l) for l in open(ex_path, encoding="utf-8") if l.strip()]
    for r in rows:
        f = fix.get(r["id"])
        if f:
            r.update(f)
    with open(ex_path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    json.dump(fix, open(os.path.join(R, "guides", "meta_fix.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    print(stats, flush=True)


if __name__ == "__main__":
    main()
