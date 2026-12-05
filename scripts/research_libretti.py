"""Libretto-Korpus: Wikisource-Libretti als Belegquelle.

Roster -> Texte -> Todesstellen-Fenster. Jahr/Komponist kommen aus dem
Werkverzeichnis (Titelabgleich), damit jeder Fall im Register bestehen kann.
"""
import glob, hashlib, json, os, re, sys, time
import concurrent.futures as cf
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain  # noqa: E402
from research_ml_lang import DEATH  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = os.path.join(ROOT, "data", "research", "libretti")
CACHE = os.path.join(ROOT, "cache", "research", "libretti")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"

CATS = [
    ("de", "Kategorie:Operntext"), ("de", "Kategorie:Libretto"),
    ("fr", "Catégorie:Livrets d'opéra"), ("fr", "Catégorie:Livret d'opéra"),
    ("it", "Categoria:Libretti"), ("it", "Categoria:Libretti d'opera"),
    ("es", "Categoría:Libretos"), ("en", "Category:Librettos"),
    ("ru", "Категория:Либретто"),
]


def api(lang, **params):
    params.update({"action": "query", "format": "json", "formatversion": "2"})
    for attempt in range(4):
        try:
            r = S.get(f"https://{lang}.wikisource.org/w/api.php", params=params, timeout=45)
            if r.status_code == 429:
                time.sleep(20)
                continue
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        time.sleep(1 + attempt)
    return {}


def cat_members(lang, cat):
    pages, subs, cont = [], [], None
    while True:
        p = {"list": "categorymembers", "cmtitle": cat, "cmlimit": "max"}
        if cont:
            p["cmcontinue"] = cont
        d = api(lang, **p)
        for m in d.get("query", {}).get("categorymembers", []):
            (subs if m["ns"] == 14 else pages).append(m["title"])
        cont = d.get("continue", {}).get("cmcontinue")
        if not cont:
            break
    return pages, subs


def roster():
    os.makedirs(L, exist_ok=True)
    for lang, cat in CATS:
        pages, subs = cat_members(lang, cat)
        for s in subs[:30]:
            p2, _ = cat_members(lang, s)
            pages += p2
        pages = sorted({p for p in pages if not re.match(r"(Index|Seite|Page|Pagina|Auteur|Autor|Author):", p)})
        if not pages:
            print(f"  {lang} {cat}: 0", flush=True)
            continue
        json.dump([{"title": t, "url": f"https://{lang}.wikisource.org/wiki/{t.replace(' ', '_')}"}
                   for t in pages],
                  open(os.path.join(L, f"{lang}_roster.json"), "w", encoding="utf-8"), ensure_ascii=False)
        print(f"  {lang} {cat}: {len(pages)}", flush=True)


def fetch():
    os.makedirs(CACHE, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(L, "*_roster.json"))):
        lang = os.path.basename(f).split("_")[0]
        d = os.path.join(CACHE, lang)
        os.makedirs(d, exist_ok=True)
        items = json.load(open(f, encoding="utf-8"))
        todo = [i for i in items
                if not os.path.exists(os.path.join(d, hashlib.sha1(i["title"].encode()).hexdigest() + ".json"))]
        for i in range(0, len(todo), 10):
            chunk = todo[i:i + 10]
            r = S.get(f"https://{lang}.wikisource.org/wiki/Special:Export",
                      params={"pages": "\n".join(x["title"] for x in chunk), "curonly": "1"},
                      timeout=120)
            if r.status_code != 200:
                print("  FAIL", lang, r.status_code, flush=True)
                continue
            for b in re.findall(r"<page>(.*?)</page>", r.text, re.S):
                mt = re.search(r"<title>(.*?)</title>", b, re.S)
                tx = re.search(r"<text[^>]*>(.*?)</text>", b, re.S)
                if not mt or not tx:
                    continue
                title = mt.group(1).strip()
                text = (tx.group(1).replace("&lt;", "<").replace("&gt;", ">")
                        .replace("&amp;", "&").replace("&quot;", '"'))
                it = next((x for x in chunk if x["title"] == title), None)
                json.dump({"lang": lang, "title": title, "url": (it or {}).get("url"), "text": text},
                          open(os.path.join(d, hashlib.sha1(title.encode()).hexdigest() + ".json"),
                               "w", encoding="utf-8"), ensure_ascii=False)
            time.sleep(0.3)
        print(f"  {lang}: {len(todo)} geholt", flush=True)


def norm(s):
    s = (s or "").lower().replace("’", "'")
    s = re.sub(r"\s*\([^)]*\)\s*$", "", s)
    for a, b in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss"), ("é", "e"), ("è", "e"),
                 ("ê", "e"), ("á", "a"), ("à", "a"), ("í", "i"), ("ó", "o"), ("ú", "u"),
                 ("ñ", "n"), ("ç", "c")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()


def screen():
    cat = json.load(open(os.path.join(ROOT, "data", "research", "catalog.json"), encoding="utf-8"))
    by_title = {}
    for w in cat:
        if w["c"] and w["y"]:
            by_title.setdefault(norm(w["t"]), w)
    out = []
    for p in glob.glob(os.path.join(CACHE, "*", "*.json")):
        d = json.load(open(p, encoding="utf-8"))
        t = plain(d["text"])
        if len(t) < 800:
            continue
        w = by_title.get(norm(d["title"]))
        if not w:
            import difflib
            cand = difflib.get_close_matches(norm(d["title"]), by_title.keys(), n=1, cutoff=0.88)
            if cand:
                w = by_title[cand[0]]
        if not w:
            continue
        pat = DEATH.get(d["lang"]) or DEATH.get("en")
        if not pat:
            continue
        hits = list(re.finditer(pat, t, re.I))
        if not hits:
            continue
        marks = []
        for m in hits[:6]:
            a, b = max(0, m.start() - 450), min(len(t), m.end() + 450)
            if marks and a < marks[-1][1]:
                marks[-1] = (marks[-1][0], max(b, marks[-1][1]))
            else:
                marks.append((a, b))
        for i, (a, b) in enumerate(marks):
            out.append({"id": f"lib-{w['q']}-{i}", "opera": w["t"], "composer": w["c"],
                        "premiere": int(w["y"]), "genre": "oper", "lang": d["lang"],
                        "source": d["url"], "title": d["title"], "text": t[a:b]})
    print(f"{len(out)} Libretto-Fenster aus {len({o['source'] for o in out})} Libretti", flush=True)
    json.dump(out, open(os.path.join(L, "excerpts_libretti.json"), "w", encoding="utf-8"),
              ensure_ascii=False)


if __name__ == "__main__":
    {"roster": roster, "fetch": fetch, "screen": screen}[sys.argv[1] if len(sys.argv) > 1 else "roster"]()
