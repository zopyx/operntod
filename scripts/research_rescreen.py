"""Zweiter Screening-Durchgang mit breiterem Todesvokabular.

Nimmt alle bereits geladenen Artikel, die noch keinen Excerpt haben, und sucht
mit erweiterten Stichworten nach Todesstellen (erdolcht, slain, meets his end ...).
Ausgabe: data/research/excerpts_extra2.jsonl, data/research/extra2_meta.json
"""
import json, os, re, sys, glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain, plot_body, windows, intro_of  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "data", "research")
CACHE = os.path.join(ROOT, "cache", "research")

DE2 = re.compile(
    r"\b(kommt ums leben|kam ums leben|umgekommen|verliert (?:sein|ihr) leben|"
    r"verlor (?:sein|ihr) leben|erlitt den tod|findet den tod|fand den tod|"
    r"nimmt sich das leben|nahm sich das leben|tötet sich|tötete sich|"
    r"springt in den tod|sprung in den tod|erhängen|erhängte sich|"
    r"erschlägt|erschlug|erschlagen|erschoss sich|erschießt sich|"
    r"schneidet sich die pulsadern|aufschlitzt|verblutete|verdurstet|verhungerte|"
    r"verbrennt|verbrannte|ertrinkt|ertrank|ertrunken|gift|dolch|mordanschlag|"
    r"attentat|hinrichtet|hingerichtete|guillotine|scheiterhaufen|galgen)\b", re.I)
EN2 = re.compile(
    r"\b(slain|slays|slay|slaughtered|massacred|perishes|perished|"
    r"meets (?:his|her) (?:death|end|fate)|met (?:his|her) (?:death|end|fate)|"
    r"loses (?:his|her) life|lost (?:his|her) life|takes poison|took poison|"
    r"hangs (?:himself|herself)|hanged (?:himself|herself)|"
    r"cuts (?:his|her) throat|cut (?:his|her) throat|bleeds to death|"
    r"bled to death|dies of|died of|death of|shot dead|stabbed to death|"
    r"suicidal|suicides|self-immolation|assassination|murder|murderous|"
    r"executed|beheaded|fatal|corpse|lifeless|burns to death|drowned)\b", re.I)


def main():
    have = set()
    for f in ("excerpts.jsonl", "excerpts_en.jsonl", "excerpts_en_extra.jsonl"):
        txt = open(os.path.join(R, f), encoding="utf-8").read().strip()
        rows = json.loads(txt) if txt.startswith("[") else [json.loads(l) for l in txt.splitlines() if l.strip()]
        have |= {r["id"] for r in rows}

    # Metadaten je id
    meta = {}
    for f, strip in (("case_meta.json", None),):
        pass
    ops = json.load(open(os.path.join(R, "operas.json"), encoding="utf-8"))
    for o in ops:
        meta.setdefault(o["slug"], {"opera": o["title"], "composer": o["composer"],
                                    "premiere": o["premiere"], "source": o["url"], "lang": "de"})
    for o in json.load(open(os.path.join(R, "operas_en.json"), encoding="utf-8")):
        meta.setdefault(o["slug"], {"opera": o["title"], "composer": o["composer"],
                                    "premiere": o["premiere"], "source": o["url"], "lang": "en"})
    # EN-Fassungen deutscher Opern (research_fetch_en)
    for p in glob.glob(os.path.join(CACHE, "wikitext_en", "*.json")):
        slug = os.path.basename(p)[:-5]
        if slug in meta and meta[slug]["lang"] == "de":
            d = json.load(open(p, encoding="utf-8"))
            meta[slug + "-en"] = dict(meta[slug], source=d["url"], lang="en")

    dirs = [("wikitext", "de"), ("wikitext_en", "en"), ("wikitext_en_extra", "en")]
    out = []
    for sub, lang in dirs:
        for p in glob.glob(os.path.join(CACHE, sub, "*.json")):
            slug = os.path.basename(p)[:-5]
            if slug in have:
                continue
            try:
                d = json.load(open(p, encoding="utf-8"))
            except Exception:
                continue
            txt = plain(d["text"])
            plot = plot_body(txt)
            body = plot if plot else txt
            pat = DE2 if lang == "de" else EN2
            ex = windows(body, pattern=pat)
            if not ex:
                continue
            m = meta.get(slug)
            if not m or not m.get("premiere") or not m.get("composer"):
                continue
            out.append({"id": slug, "opera": m["opera"], "composer": m["composer"],
                        "premiere": m["premiere"], "source": d.get("url", m["source"]),
                        "sourceLang": lang,
                        "text": (intro_of(txt, 320) + "\n\n" + ex).strip()})
            pd = os.path.join(CACHE, "plain_extra")
            os.makedirs(pd, exist_ok=True)
            json.dump({"id": slug, "text": txt},
                      open(os.path.join(pd, slug + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    out.sort(key=lambda r: (r["premiere"], r["id"]))
    txt = "\n".join(json.dumps(r, ensure_ascii=False) for r in out)
    open(os.path.join(R, "excerpts_extra2.jsonl"), "w", encoding="utf-8").write(txt + "\n")
    json.dump({r["id"]: {"opera": r["opera"], "composer": r["composer"], "premiere": r["premiere"],
                         "source": r["source"], "lang": r["sourceLang"]} for r in out},
              open(os.path.join(R, "extra2_meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("neue Kandidaten:", len(out))


if __name__ == "__main__":
    main()
