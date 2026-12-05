"""cases_raw.json + manual_resolved.json -> site/data.js  (+ Qualitaetsreport)"""
import json, os, re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TITLE_SUFFIX = re.compile(r"\s*\((oper|opera|opéra|ópera|opera lirica|lirica|opern)\)\s*$", re.I)


def clean_title(t):
    return TITLE_SUFFIX.sub("", str(t or "")).strip()


CAUSES = {
    "mord": {"label": "Mord / Tötung", "short": "Mord", "color": "#c2503f"},
    "suizid": {"label": "Suizid", "short": "Suizid", "color": "#9a6fb0"},
    "hinrichtung": {"label": "Hinrichtung", "short": "Hinrichtung", "color": "#b8863b"},
    "natur": {"label": "Natürlicher Tod", "short": "Natürlich", "color": "#4e8c74"},
    "unfall": {"label": "Unfall / Katastrophe", "short": "Unfall", "color": "#3f7fa8"},
    "uebernatuerlich": {"label": "Übernatürlich", "short": "Übernatürlich", "color": "#8a7f6a"},
    "unklar": {"label": "Unklar / strittig", "short": "Unklar", "color": "#6b6b6b"},
}
EPOCHS = [
    ("barock", "Barock", "bis 1750", 0, 1750),
    ("klassik", "Klassik", "1750–1800", 1750, 1800),
    ("romantik", "Romantik", "1800–1900", 1800, 1900),
    ("moderne", "Moderne", "1900–1950", 1900, 1950),
    ("gegenwart", "Gegenwart", "ab 1950", 1950, 9999),
]
AGES = [("<25", "jugendlich (< 25)"), ("25-59", "erwachsen (25–59)"),
        ("60+", "alt (60+)"), ("?", "nicht bestimmbar")]


HEAD = re.compile(r"={2,}\s*[^=]{0,80}?\s*={2,}")


def clean_evidence(s):
    """Wiki-Abschnittsmarker (== Dritter Akt ==) aus dem Belegsatz entfernen."""
    if not s:
        return s
    s = HEAD.sub(" ", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    s = s.strip(" .,;:·—-")
    # Reste der Abschnittsgliederung ("I", "1", "2.") am Satzende entfernen
    s = re.sub(r"\s+(\d{1,2}|[IVX]{1,4})\.?$", "", s)
    return s.strip(" .,;:·—-")


def epoch_of(y):
    for k, _, _, lo, hi in EPOCHS:
        if lo <= y < hi:
            return k
    return "gegenwart"


raw = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))}
man = json.load(open(os.path.join(ROOT, "data", "manual_resolved.json"), encoding="utf-8"))

out = []
for cid, ev in man.items():
    c = raw[cid]
    sents = [s for s in ev["sentences"] if s]
    if not sents:
        continue
    y = int(c["premiere"])
    out.append({
        "id": cid, "opera": clean_title(c["opera"]), "composer": c["composer"], "year": y,
        "epoch": epoch_of(y), "figure": c["figure"], "sex": c["sex"],
        "cause": c["cause"] if c["cause"] in CAUSES else "unklar",
        "detail": c["detail"], "age": c["age"] if dict(AGES).get(c["age"]) else "?",
        "certainty": c.get("certainty", "belegt"), "vorgeschichte": False, "genre": "oper",
        "source": ev["src"]["url"], "sourceTitle": ev["src"]["title"],
        "sourceKind": "Wikipedia",
        "evidence": clean_evidence(sents[0]),
        "evidence2": clean_evidence(sents[1]) if len(sents) > 1 else None,
    })

# Zweite Schicht: kuratierte CSV (Operntode-200), eine Hauptfigur je Werk
csv_rows = json.load(open(os.path.join(ROOT, "data", "cases_csv.json"), encoding="utf-8"))
for c in csv_rows:
    y = int(c["premiere"])
    out.append({
        "id": c["id"], "opera": clean_title(c["opera"]), "composer": c["composer"], "year": y,
        "epoch": epoch_of(y), "figure": c["figure"], "sex": c["sex"],
        "cause": c["cause"] if c["cause"] in CAUSES else "unklar",
        "detail": c["detail"], "age": "?", "certainty": c["certainty"],
        "vorgeschichte": c.get("vorgeschichte", False), "genre": "oper",
        "source": c["source"], "sourceTitle": c["sourceTitle"],
        "sourceKind": "Opernhaus / Fachquelle",
        "evidence": c["evidence"], "evidence2": None,
    })

# Dritte Schicht: Volltext-Recherche (Subagenten + maschinelle Zitatpruefung)
research_path = os.path.join(ROOT, "data", "research", "cases_research.json")
research = json.load(open(research_path, encoding="utf-8")) if os.path.exists(research_path) else []
for c in research:
    y = int(c["premiere"])
    out.append({
        "id": c["id"], "opera": clean_title(c["opera"]), "composer": c["composer"], "year": y,
        "epoch": epoch_of(y), "figure": c["figure"], "sex": c["sex"],
        "cause": c["cause"] if c["cause"] in CAUSES else "unklar",
        "detail": c["detail"], "age": c["age"] if dict(AGES).get(c["age"]) else "?",
        "certainty": c["certainty"], "vorgeschichte": c.get("vorgeschichte", False),
        "genre": c.get("genre", "oper"),
        "source": c["source"], "sourceTitle": c["sourceTitle"],
        "sourceKind": c.get("sourceKind", "Wikipedia (Recherche)"),
        "evidence": c["evidence"], "evidence2": c.get("evidence2"),
    })

# Vierte Schicht: mehrsprachige Volltext-Recherche (it/fr/es/nl/ru/cs/…)
ml_path = os.path.join(ROOT, "data", "research", "cases_ml.json")
ml_cases = json.load(open(ml_path, encoding="utf-8")) if os.path.exists(ml_path) else []
for c in ml_cases:
    y = int(c["premiere"])
    out.append({
        "id": c["id"], "opera": clean_title(c["opera"]), "composer": c["composer"], "year": y,
        "epoch": epoch_of(y), "figure": c["figure"], "sex": c["sex"],
        "cause": c["cause"] if c["cause"] in CAUSES else "unklar",
        "detail": c["detail"], "age": c["age"] if dict(AGES).get(c["age"]) else "?",
        "certainty": c["certainty"], "vorgeschichte": c.get("vorgeschichte", False),
        "genre": c.get("genre", "oper"),
        "source": c["source"], "sourceTitle": c["sourceTitle"],
        "sourceKind": c.get("sourceKind", "Wikipedia (Recherche)"),
        "evidence": c["evidence"], "evidence2": c.get("evidence2"),
    })

# IDs eindeutig machen (gleiche Titel in verschiedenen Schichten)
_id_seen = {}
for c in out:
    i = c["id"]
    if i in _id_seen:
        _id_seen[i] += 1
        c["id"] = "%s-%d" % (i, _id_seen[i])
    else:
        _id_seen[i] = 1

out.sort(key=lambda c: (c["year"], c["opera"]))
research_rejects = 0
rej_path = os.path.join(ROOT, "data", "research", "rejects.json")
if os.path.exists(rej_path):
    research_rejects = len(json.load(open(rej_path, encoding="utf-8")))
payload = {
    "generated": __import__("datetime").date.today().isoformat(), "cases": out, "causes": CAUSES,
    "epochs": [{"key": k, "label": l, "span": s} for k, l, s, _, _ in EPOCHS],
    "ages": [{"key": k, "label": l} for k, l in AGES],
    "stats": {"cases": len(out), "operas": len({c["opera"] for c in out}),
              "composers": len({c["composer"] for c in out}),
              "first": min(c["year"] for c in out), "last": max(c["year"] for c in out),
              "screened": len(raw) + len(csv_rows) + len(research) + len(ml_cases),
              "articlesScreened": 2633 + 5655 + 5525,
              "dropped": (len(raw) - sum(1 for cid in man if cid in raw and man[cid]["sentences"])),
              "vorgeschichte": sum(1 for c in out if c["vorgeschichte"]),
              "csvCases": len(csv_rows),
              "researchCases": len(research),
              "researchOperas": len({c["opera"] for c in research}),
              "researchDropped": research_rejects,
              "mlCases": len(ml_cases),
              "mlOperas": len({c["opera"] for c in ml_cases}),
              "mlDropped": (len(json.load(open(os.path.join(ROOT, "data", "research", "rejects_ml.json"), encoding="utf-8")))
                            if os.path.exists(os.path.join(ROOT, "data", "research", "rejects_ml.json")) else 0),
              "ageUnknown": sum(1 for c in out if c["age"] == "?"),
              "certainty_flagged": sum(1 for c in out if c["certainty"] != "belegt"),
              "epochCounts": dict(Counter(c["epoch"] for c in out))},
}
with open(os.path.join(ROOT, "site", "data.js"), "w", encoding="utf-8") as f:
    f.write("// automatisch erzeugt aus data/manual_resolved.json\nwindow.OPERNTOD = ")
    json.dump(payload, f, ensure_ascii=False, indent=0)
    f.write(";\n")

# docs/ als Veroeffentlichungsordner spiegeln
import shutil
docs = os.path.join(ROOT, "docs")
os.makedirs(docs, exist_ok=True)
for f in ("index.html", "style.css", "app.js", "data.js", "catalog.js"):
    src = os.path.join(ROOT, "site", f)
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(docs, f))
print("docs/ aktualisiert")

print(f"Fälle: {len(out)} | Opern: {payload['stats']['operas']} | Komponisten: {payload['stats']['composers']}")
print("Todesarten:", dict(Counter(c["cause"] for c in out)))
print("Epochen:", dict(Counter(c["epoch"] for c in out)))
print("Geschlecht:", dict(Counter(c["sex"] for c in out)))
print("Alter:", dict(Counter(c["age"] for c in out)))
print("Strittig:", sum(1 for c in out if c["certainty"] != "belegt"))
print("Verworfen (nur Wikipedia-Schicht):", payload["stats"]["dropped"], "| CSV-Schicht:", payload["stats"]["csvCases"])
