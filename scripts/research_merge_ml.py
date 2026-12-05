"""Prüft die mehrsprachigen Subagenten-Antworten und schreibt cases_ml.json."""
import glob, json, os, re, sys, collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_merge import norm, fold, opnorm  # noqa: E402
from research_ml_lang import DEATH as ML_DEATH, GENRE, is_opera, genre_of  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML = os.path.join(ROOT, "data", "research", "ml")
RESULTS = os.path.join(ML, "results")
PLAIN = os.path.join(ROOT, "cache", "research", "ml_plain")
CAUSES = {"mord", "suizid", "hinrichtung", "natur", "unfall", "uebernatuerlich", "unklar"}
AGES = {"<25", "25-59", "60+", "?"}


def clean_composer(c):
    """Wikitext-/Label-Reste aus Komponistennamen entfernen."""
    c = str(c or "")
    c = re.sub(r"<!--.*?-->", "", c, flags=re.S)
    if "plainlist" in c:
        parts = [p.strip(" *\t") for p in re.findall(r"\*\s*([^*}{]+)", c)]
        c = ", ".join(p for p in parts if p)
    c = re.sub(r"\{\{.*?\}\}", "", c, flags=re.S)
    c = re.sub(r"^Erste Vertonung von\s+", "", c)
    c = re.sub(r"\s+", " ", c).strip(" ,;·")
    return c

GD_DEED = re.compile(r"(?i)\b(died|dies|was killed|were killed|kills him|kills her|killed him|killed her|"
                     r"stabbed|stabs|poisoned|poisons|drowned|drowns|was slain|were slain|slew|slain|"
                     r"hanged|beheaded|shot himself|shot her|shot him|murdered|perished|put an end to|"
                     r"takes poison|took poison|throws herself|hurls herself|plunges|dies of)\b")
GD_INTENT = re.compile(r"(?i)\b(means to|intends? to|threatens? to|plans? to|would have|is about to|"
                       r"attempts? to|tries to|resolves? to)\b")
GD_RECAP = re.compile(r"(?i)\b(after|since|before|following) the death of\b|\bthe death of \w+ (had|has)\b")

TITLE_NEG = re.compile(r"\((film|movie|tv|television|video|aufnahme|recording|album|series|serie|miniseries|play|drama|komödie|komodie|comedy|tragödie|tragedy|musical|ballet)\b", re.I)


def main():
    items = {}
    for p in glob.glob(os.path.join(ML, "batches", "ml_batch_*.json")):
        for it in json.load(open(p, encoding="utf-8"))["items"]:
            items[it["id"]] = it
    plain = {}
    for p in glob.glob(os.path.join(PLAIN, "*.json")):
        d = json.load(open(p, encoding="utf-8"))
        plain[d["id"]] = norm(d["text"])

    old_names = set()
    old_figs = set()
    for f in ("cases_research.json", "cases_ml.json"):
        p2 = os.path.join(ROOT, "data", "research", f)
        if os.path.exists(p2):
            for c in json.load(open(p2, encoding="utf-8")):
                old_figs.add((opnorm(c["opera"]), norm(c["figure"])))
    for f in ("cases_research.json",):
        p = os.path.join(ROOT, "data", "research", f)
        if os.path.exists(p):
            for c in json.load(open(p, encoding="utf-8")):
                old_names.add((opnorm(c["opera"]), fold(c["composer"].split()[-1] if c["composer"] else "")))
    for c in json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8")):
        old_names.add((opnorm(c["opera"]), fold(c["composer"].split()[-1] if c["composer"] else "")))

    cases, rej = [], []
    seen_ids = collections.Counter()
    id_counts = collections.Counter()
    files = sorted(glob.glob(os.path.join(RESULTS, "ml_batch_*.json")))
    missing = {}
    for p in files:
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception as e:
            rej.append({"file": os.path.basename(p), "reason": f"JSON: {e}"})
            continue
        got = {c.get("id") for c in d.get("cases", [])} | {s.get("id") for s in d.get("skipped", [])}
        batch_file = os.path.join(ML, "batches", os.path.basename(p))
        if os.path.exists(batch_file):
            want = {i["id"] for i in json.load(open(batch_file, encoding="utf-8"))["items"]}
            if want - got:
                missing[os.path.basename(p)] = sorted(want - got)
        for c in d.get("cases", []):
            cid = c.get("id")
            it = items.get(cid)
            if not it:
                rej.append({"id": cid, "reason": "nicht im Batch"})
                continue
            if seen_ids[cid] >= 2:
                rej.append({"id": cid, "reason": "mehr als zwei Faelle"})
                continue
            figure = (c.get("figure") or "").strip()
            quote = (c.get("quote") or "").strip()
            quote2 = (c.get("quote2") or "").strip() or None
            if not figure or not quote:
                rej.append({"id": cid, "reason": "Figur oder Zitat fehlt"})
                continue
            if len(quote) > 500 or (quote2 and len(quote2) > 500):
                rej.append({"id": cid, "reason": "Zitat zu lang"})
                continue
            body = plain.get(cid, "")
            if not body:
                rej.append({"id": cid, "reason": "kein Artikeltext"})
                continue
            if norm(quote) not in body:
                # gleiche QID, andere Sprachversion: gegen den Auszugstext prüfen
                alt = norm(it.get("text", ""))
                if norm(quote) in alt:
                    body = alt
                else:
                    rej.append({"id": cid, "reason": "Zitat nicht woertlich"})
                    continue
            hay = fold(quote + " " + (quote2 or ""))
            hit = fold(figure) in hay
            if not hit:
                # Flektierte Formen (russisch/polnisch/tschechisch) über den Wortstamm
                for w in re.findall(r"\w{4,}", fold(figure)):
                    stem = w[:-2] if len(w) > 5 else w
                    if stem and stem in hay:
                        hit = True
                        break
            if not hit:
                rej.append({"id": cid, "reason": "Figur nicht im Zitat"})
                continue
            lang = it.get("lang", "")
            pat = ML_DEATH.get(lang)
            if not pat or not re.search(pat, quote + " " + (quote2 or ""), re.I):
                rej.append({"id": cid, "reason": "kein Todes-Stichwort im Zitat"})
                continue
            if not cid.startswith("gd-") and not (is_opera(body[:1200]) or genre_of(body[:1200])):
                rej.append({"id": cid, "reason": "kein Operngenre im Artikel"})
                continue
            y = it.get("premiere")
            if not isinstance(y, int) or not (1590 <= y <= 2026):
                rej.append({"id": cid, "reason": "UA-Jahr unplausibel"})
                continue
            composer = it.get("composer") or ""
            composer = clean_composer(composer)
            if not composer or len(composer) > 60 or any(ch in composer for ch in "{}|<>*"):
                rej.append({"id": cid, "reason": "Komponist fehlt/uneindeutig"})
                continue
            if TITLE_NEG.search(it["opera"]):
                rej.append({"id": cid, "reason": "kein Opernwerk (Film/Serie)"})
                continue
            key = (opnorm(it["opera"]), fold(composer.split()[-1]))
            if cid.startswith("gd-"):
                qt = (quote + " " + (quote2 or ""))
                if GD_INTENT.search(qt) or not GD_DEED.search(qt):
                    rej.append({"id": cid, "reason": "Opernführer: keine vollzogene Todeshandlung im Zitat"})
                    continue
                if GD_RECAP.search(qt):
                    rej.append({"id": cid, "reason": "Opernführer: Rückblick auf früheres Werk"})
                    continue
            if cid.startswith("gd-"):
                # Opernführer: mehrere Tote je Werk sind erlaubt, nur dieselbe
                # Figur im selben Werk gilt als Dublette.
                fkey = (opnorm(it["opera"]), norm(figure))
                if fkey in old_figs:
                    rej.append({"id": cid, "reason": "Dublette (Figur)"})
                    continue
                old_figs.add(fkey)
            elif key in old_names:
                rej.append({"id": cid, "reason": "Dublette zum Bestand"})
                continue
            cause = c.get("cause") if c.get("cause") in CAUSES else "unklar"
            age = c.get("age") if c.get("age") in AGES else "?"
            sex = c.get("sex") if c.get("sex") in ("m", "w", "x") else "x"
            old_names.add(key)
            seen_ids[cid] += 1
            id_counts[cid] += 1
            cases.append({
                "id": "ml-" + cid + ("" if id_counts[cid] == 1 else "-n%d" % id_counts[cid]), "opera": it["opera"], "composer": composer, "premiere": y,
                "figure": figure, "sex": sex, "cause": cause, "genre": it.get("genre") or genre_of(body[:1200]) or "oper",
                "detail": (c.get("detail") or "")[:160], "age": age,
                "vorgeschichte": bool(c.get("vorgeschichte")), "certainty": "belegt",
                "source": it["source"], "sourceTitle": it["opera"],
                "sourceKind": ("Opernführer (gemeinfrei)" if cid.startswith("gd-")
                               else f"Wikipedia {lang.upper()} (Recherche)"),
                "evidence": quote, "evidence2": quote2,
            })
    cases.sort(key=lambda c: (c["premiere"], c["opera"]))
    json.dump(cases, open(os.path.join(ROOT, "data", "research", "cases_ml.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    json.dump(rej, open(os.path.join(ROOT, "data", "research", "rejects_ml.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    print(f"ML-Faelle: {len(cases)} | Opern: {len({c['opera'] for c in cases})} | verworfen: {len(rej)}")
    print("Gruende:", collections.Counter(r["reason"].split(" (")[0] for r in rej).most_common(8))
    if missing:
        print("Unvollständige Batches:", {k: len(v) for k, v in missing.items()})


if __name__ == "__main__":
    main()
