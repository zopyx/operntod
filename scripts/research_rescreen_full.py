"""Dritter Screening-Durchgang: Seiten ohne Excerpt, aber Todeswort im Volltext.

Viele Artikel nennen den Tod nicht im Handlungsteil, sondern in Rezeption oder
einer Einleitung. Ausgabe: data/research/excerpts_extra3.jsonl
"""
import json, os, re, sys, glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain, DEATH, windows, intro_of  # noqa: E402
from research_fetch_en import EN_DEATH  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data", "research")
CACHE = os.path.join(ROOT, "cache", "research")


def rows(path):
    if not os.path.exists(path):
        return []
    t = open(path, encoding="utf-8").read().strip()
    return json.loads(t) if t.startswith("[") else [json.loads(l) for l in t.splitlines() if l.strip()]


def main():
    have = set()
    for f in ("excerpts.jsonl", "excerpts_en.jsonl", "excerpts_en_extra.jsonl", "excerpts_extra2.jsonl"):
        have |= {r["id"] for r in rows(os.path.join(R, f))}
    meta = {}
    for o in json.load(open(os.path.join(R, "operas.json"), encoding="utf-8")):
        meta.setdefault(o["slug"], {"opera": o["title"], "composer": o["composer"],
                                    "premiere": o["premiere"], "source": o["url"], "lang": "de"})
    for o in json.load(open(os.path.join(R, "operas_en.json"), encoding="utf-8")):
        meta.setdefault(o["slug"], {"opera": o["title"], "composer": o["composer"],
                                    "premiere": o["premiere"], "source": o["url"], "lang": "en"})

    out, seen = [], set(have)
    for sub in ("wikitext", "wikitext_en", "wikitext_en_extra"):
        lang = "de" if sub == "wikitext" else "en"
        for p in glob.glob(os.path.join(CACHE, sub, "*.json")):
            slug = os.path.basename(p)[:-5]
            if slug in seen:
                continue
            try:
                d = json.load(open(p, encoding="utf-8"))
            except Exception:
                continue
            txt = plain(d["text"])
            ex = windows(txt, pattern=DEATH if lang == "de" else EN_DEATH)
            if not ex:
                continue
            m = meta.get(slug)
            if not m or not m.get("premiere") or not m.get("composer"):
                continue
            seen.add(slug)
            out.append({"id": slug, "opera": m["opera"], "composer": m["composer"],
                        "premiere": m["premiere"], "source": d.get("url", m["source"]),
                        "sourceLang": lang,
                        "text": (intro_of(txt, 320) + "\n\n" + ex).strip()})
            pd = os.path.join(CACHE, "plain_extra")
            os.makedirs(pd, exist_ok=True)
            json.dump({"id": slug, "text": txt},
                      open(os.path.join(pd, slug + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    out.sort(key=lambda r: (r["premiere"], r["id"]))
    with open(os.path.join(R, "excerpts_extra3.jsonl"), "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("Volltext-Kandidaten:", len(out))


if __name__ == "__main__":
    main()
