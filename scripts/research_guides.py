"""Gemeinfreie Opernführer (Project Gutenberg) als Belegquelle.

Die Texte sind nach Komponist -> Werk -> Handlung gegliedert. Wir schneiden
je Werk einen Abschnitt heraus, suchen Todesstellen und legen Textfenster
für die Subagenten an. Zitate sind englisch (Originalsprache der Quelle).
"""
import glob, hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDES = os.path.join(ROOT, "cache", "research", "guides")
OUT = os.path.join(ROOT, "data", "research", "guides")
DEATH = re.compile(
    r"\b(dies?|died|death|dead|kill(s|ed)?|murder(s|ed)?|stab(s|bed|s)?|poison(s|ed)?|"
    r"drown(s|ed)?|suicide|hang(s|ed)?|slay|slain|slays|corpse|body of|funeral|"
    r"takes his own life|puts an end to)\b", re.I)

STYLE = {"pg14968.txt": "upton", "pg42918.txt": "upton",
         "pg24647.txt": "annesley", "pg40540.txt": "annesley"}

META = [
    ("pg14968.txt", "The Standard Operas (Upton, 1886)", "https://www.gutenberg.org/ebooks/14968"),
    ("pg24647.txt", "The Standard Operaglass (Annesley, 1910)", "https://www.gutenberg.org/ebooks/24647"),
    ("pg40540.txt", "The Complete Opera Book (Kobbé, 1919)", "https://www.gutenberg.org/ebooks/40540"),
    ("pg42918.txt", "The Standard Light Operas (Upton, 1902)", "https://www.gutenberg.org/ebooks/42918"),
]

def body_of(path):
    t = open(path, encoding="utf-8", errors="ignore").read().replace("\r", "")
    i = t.find("*** START OF")
    if i > 0:
        t = t[t.find("\n", i) + 1:]
    j = t.find("*** END OF")
    return t[:j] if j > 0 else t


def is_heading(line):
    """Grossbuchstaben-Zeile (auch mit Umlauten/Akzenten), optional mit Punkt."""
    raw = line.rstrip()
    if not raw.strip() or raw != raw.lstrip():
        return None            # eingerückte Zeile: nur Komponistenliste im Inhaltsverzeichnis
    core = raw.strip().rstrip(".").strip()
    if not (3 <= len(core) <= 70) or "  " in core:
        return None
    letters = [c for c in core if c.isalpha()]
    if len(letters) < 2:
        return None
    if sum(1 for c in letters if c.isupper()) / len(letters) < 0.85:
        return None
    if core[0].isdigit():
        return None
    return core


def split_entries(text, style, composer_names=frozenset()):
    lines = text.split("\n")
    marks = []
    for i, line in enumerate(lines):
        title = is_heading(line)
        if not title:
            continue
        nxt_raw = next((l for l in lines[i + 1:] if l.strip()), "")
        nxt = nxt_raw.strip()
        indented_caps = bool(re.match(r"^\s{2,}\S", nxt_raw)) and bool(is_heading(nxt_raw))
        marks.append((i, title, indented_caps or norm(title) in composer_names))
    entries, composer = [], None
    for k, (i, title, is_comp) in enumerate(marks):
        if is_comp:
            composer = title.title()
            continue
        end_i = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
        body = re.sub(r"\s+", " ", " ".join(lines[i + 1:end_i])).strip()
        if len(body) > 300:
            entries.append({"opera": title, "composer": composer, "body": body})
    if style == "annesley":
        for e in entries:
            cm = re.search(r"\bby ([A-Z][A-Z .\-'’]{3,40}?)\.", e["body"][:400])
            if cm:
                e["composer"] = cm.group(1).strip().title()
    return [e for e in entries if len(e["body"]) > 400]


def norm(s):
    s = (s or "").lower().replace("’", "'")
    s = re.sub(r"\s*\([^)]*\)\s*$", "", s)
    for a, b in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss"), ("æ", "ae"), ("œ", "oe"),
                 ("é", "e"), ("è", "e"), ("ê", "e"), ("á", "a"), ("à", "a"), ("í", "i"),
                 ("ó", "o"), ("ú", "u"), ("ñ", "n"), ("ç", "c")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()


def main():
    os.makedirs(OUT, exist_ok=True)
    cat = json.load(open(os.path.join(ROOT, "data", "research", "catalog.json"), encoding="utf-8"))
    lab_path = os.path.join(ROOT, "data", "research", "catalog_labels.json")
    labels = json.load(open(lab_path, encoding="utf-8")) if os.path.exists(lab_path) else {}
    by_title = {}
    for w in cat:
        if w["c"] and w["y"]:
            by_title.setdefault(norm(w["t"]), []).append(w)
            for l in (labels.get(str(w["q"])) or {}).values():
                if l:
                    by_title.setdefault(norm(l), []).append(w)

    def pick(key, guide_composer):
        cands = by_title.get(key) or []
        if not cands:
            return None
        if len(cands) == 1:
            return cands[0]
        gc = norm((guide_composer or "").split()[-1]) if guide_composer else ""
        for w in cands:
            if gc and gc == norm(w["c"].split()[-1]):
                return w
        # sonst: Werk mit den meisten Fällen im Register bevorzugen (bekanntere Oper)
        return max(cands, key=lambda w: (w["y"], len(w["c"])))
    composer_names = frozenset(norm(w["c"].split()[-1]) for w in cat if w.get("c"))
    have = set()
    for f in ("cases_research.json", "cases_ml.json", "cases_guides.json"):
        p = os.path.join(ROOT, "data", "research", f)
        if os.path.exists(p):
            for c in json.load(open(p, encoding="utf-8")):
                have.add((norm(c["opera"]), norm(c["composer"].split()[-1])))
    out, stats = [], {}
    for fname, label, url in META:
        p = os.path.join(GUIDES, fname)
        if not os.path.exists(p):
            continue
        entries = split_entries(body_of(p), STYLE.get(fname, "upton"), composer_names)
        kept = 0
        for e in entries:
            k = norm(e["opera"])
            w = pick(k, e.get("composer"))
            if not w:
                import difflib
                cand = difflib.get_close_matches(k, by_title.keys(), n=1, cutoff=0.9)
                w = pick(cand[0], e.get("composer")) if cand else None
            if not w:
                continue
            if re.search(r"\((film|movie|tv|television|series|album|musical)\b", w["t"], re.I):
                continue
            if (norm(w["t"]), norm(w["c"].split()[-1])) in have:
                continue
            wins = []
            for m in DEATH.finditer(e["body"]):
                a, b = max(0, m.start() - 400), min(len(e["body"]), m.end() + 400)
                if wins and a < wins[-1][1]:
                    wins[-1] = (wins[-1][0], max(b, wins[-1][1]))
                else:
                    wins.append((a, b))
            if not wins:
                continue
            kept += 1
            for i, (a, b) in enumerate(wins[:5]):
                key = hashlib.sha1((fname + w["q"] + str(i)).encode()).hexdigest()[:10]
                out.append({"id": f"gd-{key}",
                            "opera": w["t"], "composer": w["c"], "premiere": int(w["y"]),
                            "genre": "oper", "lang": "en", "source": url,
                            "title": e["opera"], "text": e["body"][a:b], "guide": label})
        stats[label] = (len(entries), kept)
        print(f"  {label}: {len(entries)} Werke erkannt, {kept} mit Tod und ohne Fall", flush=True)
    json.dump(out, open(os.path.join(OUT, "excerpts_guides.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    print(f"{len(out)} Fenster aus {len({o['opera'] for o in out})} Opern", flush=True)


if __name__ == "__main__":
    main()
