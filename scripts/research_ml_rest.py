"""Nachlese: gecachte Artikel, die eine Todesstelle nennen, aber nie gesichtet wurden.

Baut daraus Excerpts für die bestehende ML-Batch-Pipeline (nahtlos ab Batch 028).
"""
import glob, hashlib, json, os, re, sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain, plot_body  # noqa: E402
from research_ml_lang import DEATH, GENRE, is_opera  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML = os.path.join(ROOT, "data", "research", "ml")
EX = os.path.join(ML, "excerpts_ml.jsonl")
PLAIN2 = os.path.join(ROOT, "cache", "research", "ml_plain")


def norm(s):
    s = (s or "").lower().replace("’", "'")
    s = re.sub(r"\s*\([^)]*\)\s*$", "", s)
    for a, b in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss"), ("é", "e"), ("è", "e"),
                 ("ê", "e"), ("á", "a"), ("à", "a"), ("í", "i"), ("ó", "o"), ("ú", "u"),
                 ("ñ", "n"), ("ç", "c"), ("å", "a"), ("ø", "o"), ("æ", "ae")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()


def load(name):
    p = os.path.join(ROOT, "data", "research", name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def main():
    cases = load("cases_research.json") + load("cases_ml.json")
    rej = load("rejects.json") + load("rejects_ml.json")
    seen = set()
    for c in cases:
        seen.add(norm(c.get("opera")))
        seen.add(norm(c.get("sourceTitle")))
    for r in rej:
        seen.add(norm(r.get("title") or r.get("opera") or ""))

    cat = json.load(open(os.path.join(ROOT, "data", "research", "catalog.json"), encoding="utf-8"))
    meta = {}
    for w in cat:
        meta.setdefault(norm(w["t"]), w)

    texts = {}
    for p in glob.glob(os.path.join(ROOT, "cache", "research", "plain", "*.json")):
        d = json.load(open(p, encoding="utf-8"))
        texts.setdefault(d.get("title", ""), (d.get("lang", "en"), d.get("text", ""), d.get("url", "")))
    for p in glob.glob(os.path.join(ROOT, "cache", "research", "ml", "*", "*.json")):
        d = json.load(open(p, encoding="utf-8"))
        texts.setdefault(d["title"], (d["lang"], d["text"], d.get("url", "")))

    have = set()
    if os.path.exists(EX):
        for line in open(EX, encoding="utf-8"):
            if line.strip():
                have.add(json.loads(line)["id"])

    out, skipped_meta = [], 0
    for title, (lang, txt, url) in texts.items():
        k = norm(title)
        if not title or k in seen:
            continue
        body = plain(txt)
        if not is_opera(body):
            continue
        pat = DEATH.get(lang) or DEATH.get("en")
        if not pat or not re.search(pat, body):
            continue
        w = meta.get(k)
        if not w or not w["c"] or not w["y"]:
            skipped_meta += 1
            continue
        iid = w["q"] if str(w["q"]).startswith("Q") else (
            ("de-" if lang == "de" else "en-") + hashlib.sha1(title.encode()).hexdigest()[:10])
        if iid in have:
            continue
        src = url or f"https://{lang}.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"
        plot = plot_body(body) or body
        out.append({"id": iid, "opera": re.sub(r"\s*\((opera|Oper|opéra)\)\s*$", "", title),
                    "composer": w["c"], "premiere": int(w["y"]), "source": src,
                    "sourceLang": lang, "text": plot[:6000]})
        os.makedirs(PLAIN2, exist_ok=True)
        json.dump({"id": iid, "text": body}, open(os.path.join(PLAIN2, iid + ".json"), "w",
                                                  encoding="utf-8"), ensure_ascii=False)

    out.sort(key=lambda r: (r["premiere"], r["id"]))
    with open(EX, "a", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"neue Excerpts: {len(out)} | ohne Jahr/Komponist übersprungen: {skipped_meta}")


if __name__ == "__main__":
    main()
