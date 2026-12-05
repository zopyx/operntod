"""Screenet die mehrsprachig geladenen Artikel nach Todesstellen.

Ausgabe: data/research/ml/excerpts_ml.jsonl (id = Wikidata-QID)
         cache/research/ml_plain/<qid>.json  (Volltext für die Belegprüfung)
"""
import glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain, plot_body, windows, intro_of  # noqa: E402
from research_ml_lang import DEATH, GENRE, is_opera  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML = os.path.join(ROOT, "data", "research", "ml")
CACHE = os.path.join(ROOT, "cache", "research", "ml")
PLAIN = os.path.join(ROOT, "cache", "research", "ml_plain")
OUT = os.path.join(ML, "excerpts_ml.jsonl")

YEAR_NEAR = re.compile(r"(?i)(premi[eè]r\w*|estren\w*|creaci[óo]n|création|uraufführ\w*|"
                       r"kantaesit\w*|premiera|praizvedb\w*|prapremier\w*|premjeer\w*|premijer\w*|"
                       r"krstn\w*|prvi[čc]\w*|izvedb\w*|công diễn|ra mắt|\bعرض\b|اجرا|"
                       r"πρεμι[εέ]ρ\w*|премиер\w*|初演|首演|초연|נבצר|dramaturg\w*|"
                       r"aufgeführt|opgeführ|creación)\D{0,120}?(1[5-9]\d{2}|20[0-2]\d)")


def year_from_raw(raw):
    m = YEAR_NEAR.search(raw)
    if m:
        return int(m.group(2))
    return None


def main():
    os.makedirs(PLAIN, exist_ok=True)
    wd = json.load(open(os.path.join(ML, "wd_meta.json"), encoding="utf-8")) if os.path.exists(os.path.join(ML, "wd_meta.json")) else {}
    out, seen = [], set()
    stats = {"pages": 0, "no_text": 0, "no_genre": 0, "no_hit": 0, "no_meta": 0, "ok": 0}
    for path in sorted(glob.glob(os.path.join(CACHE, "*", "*.json"))):
        stats["pages"] += 1
        try:
            d = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        lang, qid, raw = d.get("lang"), d.get("qid"), d.get("text") or ""
        if not raw:
            stats["no_text"] += 1
            continue
        if not lang or not qid or qid in seen:
            continue
        txt = plain(raw)
        intro = intro_of(txt, 700)
        if not is_opera(txt):
            stats["no_genre"] += 1
            continue
        pat = DEATH.get(lang)
        if not pat:
            continue
        rx = re.compile(pat, re.I)
        body = plot_body(txt)
        ex = windows(body, pattern=rx) if body else ""
        if not ex:
            ex = windows(txt, maxchars=1400, pattern=rx)
        if not ex:
            stats["no_hit"] += 1
            continue
        m = wd.get(qid) or {}
        year = m.get("year") or year_from_raw(raw)
        if not year or not m.get("composer"):
            stats["no_meta"] += 1
            continue
        seen.add(qid)
        txt_entry = {
            "id": qid, "opera": d["title"], "composer": m["composer"], "premiere": year,
            "source": d.get("url") or f"https://{lang}.wikipedia.org/wiki/{d['title'].replace(' ', '_')}",
            "sourceLang": lang,
            "text": (intro_of(txt, 400) + "\n\n" + ex).strip(),
        }
        out.append(txt_entry)
        with open(os.path.join(PLAIN, qid + ".json"), "w", encoding="utf-8") as f:
            json.dump({"id": qid, "lang": lang, "text": txt}, f, ensure_ascii=False)
        stats["ok"] += 1
    out.sort(key=lambda r: (r["premiere"], r["id"]))
    with open(OUT, "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps(stats), "->", len(out), "Excerpts", flush=True)


if __name__ == "__main__":
    main()
