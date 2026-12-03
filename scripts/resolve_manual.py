"""Belegauswahl aufloesen: Fragment -> Satz, oder fertigen Satz verifizieren.

data/manual_evidence.json erlaubt zwei Formen je Fall:
  "id": ["fragment", ...]                     -> Satz wird aus dem Artikel geschnitten
  "id": {"sentences": [...], "src": {...}}    -> Satz muss woertlich im Artikel stehen

In beiden Faellen gilt: kein Beleg ohne Nachweis im Quelltext.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, clean

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def norm(s):
    s = clean(s or "")
    s = re.sub(r"\s+", " ", s)
    for a, b in (("„", '"'), ("“", '"'), ("”", '"'), ("’", "'"), ("‘", "'")):
        s = s.replace(a, b)
    return s.strip().lower()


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
    for cid, spec in man.items():
        c = raw.get(cid)
        if not c:
            bad.append((cid, "unbekannte id")); continue
        art = None
        for lang in ("de", "en", "it", "fr"):
            a = article_text(c["article"], lang)
            if a.get("ok"):
                art = a
                break
        if not art:
            bad.append((cid, "kein Artikel")); continue
        hay = norm(art["text"])

        # fertige Saetze: muessen woertlich im Artikel stehen
        if isinstance(spec, dict) and spec.get("sentences"):
            sents = []
            for s in spec["sentences"]:
                if norm(s) and norm(s) in hay:
                    sents.append(s)
                else:
                    bad.append((cid, "Satz nicht im Artikel: " + s[:60]))
            if sents:
                out[cid] = {"sentences": sents,
                            "src": {"title": art["title"], "url": art["url"], "lang": art["lang"]}}
            continue

        sents = []
        for f in (spec if isinstance(spec, list) else [spec]):
            s = sentence_around(art["text"], f)
            if not s:
                bad.append((cid, f"Fragment nicht gefunden: {f[:60]}")); continue
            sents.append(s)
        if sents:
            out[cid] = {"sentences": sents, "src": {"title": art["title"], "url": art["url"], "lang": art["lang"]}}
    return out, bad


if __name__ == "__main__":
    ok, bad = resolve()
    print(f"{len(ok)} aufgeloest, {len(bad)} Probleme")
    for b in bad:
        print("  !!", b)
    json.dump(ok, open(os.path.join(ROOT, "data", "manual_resolved.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
