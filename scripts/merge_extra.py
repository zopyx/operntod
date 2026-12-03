"""Runde-2-Ergebnisse einpflegen – nur manuell geprüfte, tragfähige Belege."""
import glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# nur diese Treffer belegen den Tod der jeweiligen Figur wirklich
WHITELIST = {
    "giulio-tolomeo", "atys", "medee-creuse", "venus-adonis", "hoffmann-antonia",
    "thais", "giovanna-arco", "juive-rachel", "lakme", "zarenbraut-marfa",
    "claggart2", "todestadt-marietta",
}
# Sonderfaelle: abweichende Bewertung
CERTAINTY = {"todestadt-marietta": "strittig"}   # Tod nur im Traum
REPLACE = {"claggart2": ("claggart", "Claggart")}  # ersetzt den verworfenen Fall

raw = json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))
man = json.load(open(os.path.join(ROOT, "data", "manual_evidence.json"), encoding="utf-8"))
resolved = json.load(open(os.path.join(ROOT, "data", "manual_resolved.json"), encoding="utf-8"))
have_ids = {c["id"] for c in raw}
have_key = {(c["opera"].lower(), c["figure"].lower()) for c in raw}

added = []
for f in sorted(glob.glob(os.path.join(ROOT, "data", "extra_*.json"))):
    for o in json.load(open(f, encoding="utf-8")):
        if o.get("fail") or o["id"] not in WHITELIST:
            continue
        cid = o["id"]
        if cid in REPLACE:
            old, fig = REPLACE[cid]
            cid = old
            for c in raw:
                if c["id"] == old:
                    c["certainty"] = "belegt"
            o = dict(o, figure=fig)
        if cid in have_ids:
            continue
        key = (o["opera"].lower(), o["figure"].lower())
        if key in have_key:
            continue
        raw.append({
            "id": cid, "opera": o["opera"], "composer": o["composer"],
            "premiere": o["premiere"], "article": o["article"], "figure": o["figure"],
            "aliases": o["aliases"], "sex": o["sex"], "cause": o["cause"],
            "detail": o["detail"], "age": "?",
            "certainty": CERTAINTY.get(o["id"], "belegt"),
        })
        man[cid] = {"sentences": o["sentences"],
                    "src": {"title": o["title"], "url": o["url"], "lang": o["lang"]}}
        have_ids.add(cid); have_key.add(key)
        added.append(cid)

json.dump(raw, open(os.path.join(ROOT, "data", "cases_raw.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
json.dump(man, open(os.path.join(ROOT, "data", "manual_evidence.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"neu: {len(added)} -> {', '.join(added)} | raw: {len(raw)}")
