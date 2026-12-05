"""Gattungserweiterung: Operette, Zarzuela, Singspiel, Musical.

Drei Schritte in einer Datei: Roster aus den Kategorien, Texte über
Special:Export holen, Excerpts für die Subagenten-Pipeline bauen.
"""
import glob, json, os, re, sys, time, hashlib
import concurrent.futures as cf
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain, plot_body  # noqa: E402
from research_ml_lang import DEATH, GENRE, is_opera, genre_of  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "data", "research", "genre")
CACHE = os.path.join(ROOT, "cache", "research", "genre")
EX = os.path.join(G, "excerpts_genre.jsonl")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"

CATS = [
    ("de", "Kategorie:Operette"), ("de", "Kategorie:Singspiel"), ("de", "Kategorie:Musical"),
    ("en", "Category:Operettas"), ("en", "Category:Zarzuelas"), ("en", "Category:Singspiele"),
    ("en", "Category:Musicals"),
    ("it", "Categoria:Operette"), ("fr", "Catégorie:Opérette"), ("es", "Categoría:Zarzuelas"),
    ("pt", "Categoria:Operetas"), ("nl", "Categorie:Operette"), ("ru", "Категория:Оперетты"),
    ("cs", "Kategorie:Operety"), ("pl", "Kategoria:Operetki"), ("hu", "Kategória:Operettek"),
    ("sv", "Kategori:Operetter"), ("da", "Kategori:Operetter"), ("fi", "Luokka:Operetit"),
]


def api(lang, **params):
    params.update({"action": "query", "format": "json", "formatversion": "2"})
    for attempt in range(4):
        try:
            r = S.get(f"https://{lang}.wikipedia.org/w/api.php", params=params, timeout=45)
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
    os.makedirs(G, exist_ok=True)
    for lang, cat in CATS:
        pages, level2 = [], []
        p1, s1 = cat_members(lang, cat)
        pages += p1
        for s in s1[:40]:
            p2, _ = cat_members(lang, s)
            pages += p2
            level2 += p2
        pages = sorted(set(pages))
        if not pages:
            print(f"  {lang} {cat}: 0", flush=True)
            continue
        qids = {}
        for i in range(0, len(pages), 50):
            d = api(lang, prop="pageprops", ppprop="wikibase_item",
                    titles="|".join(pages[i:i + 50]), redirects="1")
            for pg in d.get("query", {}).get("pages", []):
                q = pg.get("pageprops", {}).get("wikibase_item")
                if q:
                    qids[pg["title"]] = q
        out = [{"title": t, "qid": qids.get(t),
                "url": f"https://{lang}.wikipedia.org/wiki/{t.replace(' ', '_')}"}
               for t in pages]
        json.dump(out, open(os.path.join(G, f"{lang}_roster.json"), "w", encoding="utf-8"),
                  ensure_ascii=False)
        print(f"  {lang} {cat}: {len(pages)} Seiten, {len(qids)} QIDs", flush=True)


def fetch():
    os.makedirs(CACHE, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(G, "*_roster.json"))):
        lang = os.path.basename(f).split("_")[0]
        d = os.path.join(CACHE, lang)
        os.makedirs(d, exist_ok=True)
        items = json.load(open(f, encoding="utf-8"))
        todo = [i for i in items if not os.path.exists(os.path.join(d, hashlib.sha1(i["title"].encode()).hexdigest() + ".json"))]
        if not todo:
            continue
        for i in range(0, len(todo), 20):
            chunk = todo[i:i + 20]
            r = S.get(f"https://{lang}.wikipedia.org/wiki/Special:Export",
                      params={"pages": "\n".join(x["title"] for x in chunk), "curonly": "1"},
                      timeout=90)
            if r.status_code != 200:
                print("  EXPORT FAIL", lang, r.status_code, flush=True)
                continue
            blocks = re.findall(r"<page>(.*?)</page>", r.text, re.S)
            for b in blocks:
                mt = re.search(r"<title>(.*?)</title>", b, re.S)
                tx = re.search(r"<text[^>]*>(.*?)</text>", b, re.S)
                if not mt or not tx:
                    continue
                title = mt.group(1).strip()
                text = (tx.group(1).replace("&lt;", "<").replace("&gt;", ">")
                        .replace("&amp;", "&").replace("&quot;", '"'))
                item = next((x for x in chunk if x["title"] == title), None)
                json.dump({"lang": lang, "title": title, "qid": (item or {}).get("qid"),
                           "url": (item or {}).get("url"), "text": text},
                          open(os.path.join(d, hashlib.sha1(title.encode()).hexdigest() + ".json"),
                               "w", encoding="utf-8"), ensure_ascii=False)
            time.sleep(0.4)
        print(f"  {lang}: {len(todo)} geholt", flush=True)


def screen():
    have = set()
    if os.path.exists(EX):
        for line in open(EX, encoding="utf-8"):
            if line.strip():
                have.add(json.loads(line))
    out = []
    for p in glob.glob(os.path.join(CACHE, "*", "*.json")):
        d = json.load(open(p, encoding="utf-8"))
        t = plain(d["text"])
        g = genre_of(t)
        if not g:
            continue
        pat = DEATH.get(d["lang"]) or DEATH.get("en")
        if not pat or not re.search(pat, t):
            continue
        plot = plot_body(t) or t
        out.append({"id": d["qid"] or ("g-" + hashlib.sha1(d["title"].encode()).hexdigest()[:10]),
                    "opera": d["title"], "genre": g, "lang": d["lang"], "source": d["url"],
                    "title": d["title"], "text": plot[:6000]})
    print(f"{len(out)} Gattungs-Excerpts", flush=True)
    json.dump(out, open(os.path.join(G, "excerpts_screen.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    from collections import Counter
    print(Counter(o["genre"] for o in out).most_common())


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "roster"
    {"roster": roster, "fetch": fetch, "screen": screen}[mode]()
