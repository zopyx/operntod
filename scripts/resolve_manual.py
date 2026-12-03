"""Manuelle Belegauswahl: Fragment -> vollstaendiger Satz aus dem Artikel.

data/manual_evidence.json: {"case_id": ["fragment1", "fragment2"]}
Fragment muss woertlich im Artikeltext vorkommen; das Skript schneidet den
umschliessenden Satz aus. So kann kein Beleg erfunden werden.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, clean

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sentences_full(text):
    t = clean(text).replace("\u00a0", " ")
    t = re.sub(r"\n+", " ", t)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ„»(\[])", t)
    return [p.strip() for p in parts if p.strip()]


def sentence_around(text, fragment):
    for s in sentences_full(text):
        if fragment in s:
            return s
    return None


def resolve():
    man = json.load(open(os.path.join(ROOT, "data", "manual_evidence.json"), encoding="utf-8"))
    raw = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))}
    out = {}
    bad = []
    for cid, frags in man.items():
        c = raw[cid]
        art = None
        for lang in ("de", "en"):
            a = article_text(c["article"], lang)
            if a.get("ok"):
                art = a
                break
        if not art:
            bad.append((cid, "kein Artikel")); continue
        sents = []
        for f in (frags if isinstance(frags, list) else [frags]):
            s = sentence_around(art["text"], f)
            if not s:
                bad.append((cid, f"Fragment nicht gefunden: {f[:60]}")); continue
            sents.append(s)
        out[cid] = {"sentences": sents, "src": {"title": art["title"], "url": art["url"], "lang": art["lang"]}}
    return out, bad


if __name__ == "__main__":
    ok, bad = resolve()
    print(f"{len(ok)} aufgeloest, {len(bad)} Probleme")
    for b in bad:
        print("  !!", b)
    json.dump(ok, open(os.path.join(ROOT, "data", "manual_resolved.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
