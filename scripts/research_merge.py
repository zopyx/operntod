"""Prueft die Subagenten-Ergebnisse maschinell und baut data/cases_research.json.

Regel: Jedes Zitat muss woertlich im geparsten Artikeltext stehen, die Figur
muss im Zitat genannt sein und das Zitat muss ein Todes-Stichwort enthalten.
Alles andere wird verworfen (data/research/rejects.json).
"""
import json, os, re, glob, unicodedata
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data", "research")

DEATH = re.compile(
    r"\b(stirbt|starb|sterben|gestorben|tod|tode|todes|tot|töten|tötet|getötet|tötete|"
    r"ermordet|ermorden|ermordete|mord|morde|mordes|umbringen|umgebracht|"
    r"suizid|selbstmord|freitod|erhängt|erhängte|vergiftet|vergiftete|"
    r"ersticht|erstach|erstochen|erschossen|erschießt|erschoss|erschlagen|erschlägt|"
    r"erdolcht|erdrosselt|ertrinkt|ertrank|ertrunken|verbrennt|verbrannte|verbrannt|"
    r"hinrichten|hingerichtet|hinrichtung|verblutet|erliegt|erlitt|tödlich|leiche|"
    r"leblos|sterbend|ums leben|bringt sich um|geht in den tod|stürzt sich|"
    r"sinkt tot|bricht tot|fällt tot|"
    r"dies|died|dying|death|dead|deathbed|kills?|killed|killing|murders?|murdered|"
    r"assassinates?|assassinated|suicide|poisons?|poisoned|stabs?|stabbed|stabbing|"
    r"shoots?|shot|drowns?|drowned|executed|execution|hanged|hangs?|strangled|"
    r"beheaded|burns? to death|burned to death|burnt to death|perishes|perished|"
    r"corpse|lifeless|fatal|takes his life|takes her life|took his life|took her life|"
    r"sacrifices his life|sacrifices her life|sacrificed his life|sacrificed her life)\b", re.I)

CAUSE_MAP = {
    "mord": "mord", "tötung": "mord", "toetung": "mord", "totschlag": "mord",
    "suizid": "suizid", "selbstmord": "suizid", "freitod": "suizid",
    "hinrichtung": "hinrichtung", "execution": "hinrichtung",
    "natur": "natur", "natürlich": "natur", "natuerlich": "natur", "krankheit": "natur",
    "unfall": "unfall", "katastrophe": "unfall",
    "uebernatuerlich": "uebernatuerlich", "übernatürlich": "uebernatuerlich",
    "fluch": "uebernatuerlich",
    "unklar": "unklar", "strittig": "unklar",
}
SEX_MAP = {"m": "m", "männlich": "m", "maennlich": "m", "male": "m",
           "w": "w", "f": "w", "weiblich": "w", "female": "w", "x": "x", "?": "x"}
AGES = {"<25", "25-59", "60+", "?"}

OPERA_POS = re.compile(
    r"\b(oper|opera|opern|operette|operetta|singspiel|musikdrama|bühnenwerk|buehnenwerk|"
    r"dramma|tragédie|tragedie|comédie-lyrique|comedie-lyrique|opéra-ballet|opera-ballet|"
    r"opéra-comique|opera-comique|masque|serenata|azione teatrale|festa teatrale|"
    r"zarzuela|tonadilla|ballad opera|opera buffa|opera seria|dramma giocoso|"
    r"tragédie en musique|tragedie en musique|comédie-ballet|comedie-ballet)\b", re.I)
HEAD_NOUN = re.compile(r"\b(?:is|ist|war)\s+(?:an?|eine?|der|die|das)\s+([^.;]{0,80})", re.I)
NEG_NOUNS = {"novel", "novella", "novelle", "play", "film", "book", "poem", "roman",
             "romance", "schauspiel", "lustspiel", "trauerspiel", "gedicht",
             "erzählung", "erzaehlung", "ballet", "ballett", "balletto", "short"}

OPERA_NEG = re.compile(
    r"\b(?:is|ist)\s+(?:an?|eine?|der|die|das)\s+[^.]{0,60}?\b"
    r"(novel|play|film|book|poem|short story|tragicomedy|comedy|roman|schauspiel|"
    r"lustspiel|trauerspiel|gedicht|erzählung|erzaehlung)\b", re.I)


def norm(s):
    s = unicodedata.normalize("NFC", s)
    s = (s.replace("’", "'").replace("‘", "'").replace("‚", "'")
         .replace("“", '"').replace("”", '"').replace("„", '"')
         .replace("–", "-").replace("—", "-").replace("−", "-")
         .replace("\u00a0", " "))
    return re.sub(r"\s+", " ", s).strip()


def fold(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def opnorm(s):
    s = fold(s)
    s = re.sub(r"\((?:oper|opera|opern|spiel|play|film)\)", "", s)
    s = re.sub(r"^(die|der|das|il|la|le|les|the|i|gli|un|une)\s+", "", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def old_corpus():
    raw = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))}
    man = json.load(open(os.path.join(ROOT, "data", "manual_resolved.json"), encoding="utf-8"))
    rows = [raw[i] for i in man if i in raw]
    rows += json.load(open(os.path.join(ROOT, "data", "cases_csv.json"), encoding="utf-8"))
    return rows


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

TITLE_NEG = re.compile(r"\((film|movie|tv|television|video|aufnahme|recording|album|series|serie|miniseries|play|drama|komödie|komodie|comedy|tragödie|tragedy|musical|ballet)\b", re.I)


def main():
    meta = json.load(open(os.path.join(R, "case_meta.json"), encoding="utf-8"))
    old = old_corpus()
    old_op_names = {}
    for c in old:
        old_op_names.setdefault(opnorm(c["opera"]), c["opera"])
    old_pairs = {(opnorm(c["opera"]), fold(c["figure"])) for c in old}
    plain = {}
    for sub in ("plain", "plain_en", "plain_extra"):
        for p in glob.glob(os.path.join(ROOT, "cache", "research", sub, "*.json")):
            d = json.load(open(p, encoding="utf-8"))
            plain[d["id"]] = norm(d["text"])

    cases, rejects = [], []
    seen = set()
    id_counts = {}
    for path in sorted(glob.glob(os.path.join(R, "results", "*.json"))):
        try:
            batch = json.load(open(path, encoding="utf-8"))
        except Exception as e:
            rejects.append({"file": os.path.basename(path), "reason": f"JSON kaputt: {e}"})
            continue
        m = re.search(r"batch_(\d+)", os.path.basename(path))
        batch_ids = None
        if m:
            bp = os.path.join(R, "batches", f"batch_{m.group(1)}.json")
            if os.path.exists(bp):
                batch_ids = {i["id"] for i in json.load(open(bp, encoding="utf-8"))["items"]}
        for c in batch.get("cases", []):
            cid = str(c.get("id", "")).strip()
            op = meta.get(cid)
            fig = norm(str(c.get("figure", "")))
            if batch_ids is not None and cid not in batch_ids:
                rejects.append({"id": cid, "reason": "id nicht im Batch (Fehlzuordnung)"})
                continue
            if not op:
                rejects.append({"id": cid, "reason": "id unbekannt"})
                continue
            text = plain.get(cid, "")
            quote = norm(str(c.get("quote", "")))
            quote2 = norm(str(c.get("quote2", ""))) if c.get("quote2") else ""
            intro = text[:700]
            first = re.split(r"(?<=[.!?])\s", text[:400])[0] if text else ""
            why = None
            if not text:
                why = "kein Artikeltext"
            elif (lambda words: (not any(w.startswith("oper") for w in words[:4]))
                  and any(w in NEG_NOUNS or w.startswith("ballet") for w in words[:4]))(
                    re.findall(r"[a-zà-ÿäöüß-]+", (HEAD_NOUN.search(first).group(1).lower()
                                                   if HEAD_NOUN.search(first) else ""))):
                why = "Artikel ist kein Opernwerk (Roman/Ballett/Schauspiel)"
            elif OPERA_POS.search(first):
                pass
            elif not OPERA_POS.search(intro):
                why = "Artikel nennt kein Operngenre"
            if why:
                rejects.append({"id": cid, "opera": op.get("opera"), "figure": c.get("figure"), "reason": why})
                continue
            if not quote or len(quote) < 25:
                why = "Zitat fehlt/zu kurz"
            elif quote not in text:
                why = "Zitat nicht woertlich im Artikel"
            elif quote2 and quote2 not in text:
                why = "Zweitztitat nicht woertlich im Artikel"
            elif not DEATH.search(quote):
                why = "kein Todes-Stichwort im Zitat"
            else:
                ftoks = [t for t in re.split(r"[\s,.]+", fold(fig)) if len(t) >= 3]
                if not fig:
                    why = "Figur fehlt"
                elif not any(t in fold(quote) for t in ftoks):
                    why = "Figur nicht im Zitat genannt"
            cause = CAUSE_MAP.get(str(c.get("cause", "")).strip().lower())
            sex = SEX_MAP.get(str(c.get("sex", "")).strip().lower())
            if not why and not cause:
                why = f"Todesart ungueltig: {c.get('cause')}"
            if not why and not sex:
                why = f"Geschlecht ungueltig: {c.get('sex')}"
            year = op.get("premiere")
            if not why and not (isinstance(year, int) and 1590 <= year <= 2025):
                why = "UA-Jahr fehlt/unglaubwuerdig"
            if why:
                rejects.append({"id": cid, "opera": op.get("opera"), "figure": c.get("figure"), "reason": why})
                continue
            on = opnorm(op["opera"])
            if on in old_op_names:
                op = dict(op, opera=old_op_names[on])
            if (on, fold(fig)) in old_pairs:
                rejects.append({"id": cid, "opera": op["opera"], "figure": fig,
                                "reason": "Duplikat (Altbestand)"})
                continue
            if TITLE_NEG.search(op["opera"]):
                rejects.append({"id": cid, "opera": op["opera"], "figure": fig,
                                "reason": "kein Opernwerk (Film/Serie)"})
                continue
            _cc = clean_composer(op.get("composer"))
            if not _cc or len(_cc) > 60 or any(ch in _cc for ch in "{}|<>*"):
                rejects.append({"id": cid, "opera": op["opera"], "figure": fig,
                                "reason": "Komponist unbrauchbar"})
                continue
            age = str(c.get("age", "?")).strip()
            id_counts[cid] = id_counts.get(cid, 0) + 1
            rec = {
                "id": "res-" + cid + ("" if id_counts[cid] == 1 else "-n%d" % id_counts[cid]),
                "opera": op["opera"], "composer": clean_composer(op["composer"]), "premiere": year,
                "figure": fig, "sex": sex, "cause": cause,
                "detail": re.sub(r"\s+", " ", str(c.get("detail", ""))).strip()[:180] or quote[:120],
                "age": age if age in AGES else "?",
                "certainty": "belegt",
                "vorgeschichte": bool(c.get("vorgeschichte")),
                "source": op["source"], "sourceTitle": op["opera"],
                "sourceKind": "Wikipedia (Recherche)" if op.get("lang") == "de" else "Wikipedia EN (Recherche)",
                "evidence": quote,
                "evidence2": quote2 or None,
            }
            key = (opnorm(op["opera"]), fold(fig))
            if key in seen:
                rejects.append({"id": cid, "reason": "Duplikat"})
                continue
            seen.add(key)
            cases.append(rec)

    cases.sort(key=lambda c: (c["premiere"], c["opera"], c["figure"]))
    json.dump(cases, open(os.path.join(R, "cases_research.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(rejects, open(os.path.join(R, "rejects.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    opn = {c["opera"] for c in cases}
    print(f"Faelle: {len(cases)} | Opern: {len(opn)} | verworfen: {len(rejects)}")
    print("Todesarten:", dict(Counter(c["cause"] for c in cases)))
    print("Geschlecht:", dict(Counter(c["sex"] for c in cases)))
    print("Vorgeschichte:", sum(1 for c in cases if c["vorgeschichte"]))
    print("Gruende:", dict(Counter(r["reason"].split(":")[0] for r in rejects)))


if __name__ == "__main__":
    main()
