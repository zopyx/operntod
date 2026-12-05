"""Rettet Metadaten (Jahr, Komponist) für ML-Werke, die einen Tod nennen,
aber in Wikidata kein Uraufführungsjahr/Komponist haben.

Quelle: die Wikipedia-Kategorien der Seite ("Opere di X", "1786 operas", …).
Ergebnis wird in data/research/ml/wd_meta.json ergänzt.
"""
import glob, json, os, re, sys, time
import concurrent.futures as cf
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain, plot_body, windows, intro_of  # noqa: E402
from research_ml_lang import DEATH, is_opera  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML = os.path.join(ROOT, "data", "research", "ml")
META = os.path.join(ML, "wd_meta.json")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"

OPERA_W = re.compile(r"(oper(a|e|y|n|s|ă|ë|к|ы|а|у)|opéra|ópera|опер|オペラ|歌剧|歌劇|오페라|אופרה|اپرا)", re.I)
PREP = re.compile(r"^(.*?)\b(di|by|de|von|van|av|door|par|por|от|des|del|della|der)\s+(.+)$", re.I)
BADNAME = re.compile(r"(anno|year|jahre|jahr|secolo|century|siècle|siglo|século|eeuw|век|世紀|世纪|"
                     r"opere|opern|operas|óperas|opéras|оперы|オペラ|歌剧|italian|französ|french|"
                     r"deutsch|german|composit|komponist|композитор|作曲家|liriche|comiche|serie|"
                     r"buffa|semiseria|giocoso|tragica|drammatic|registrat|aufnahme|r|$)", re.I)
YEAR = re.compile(r"\b(1[5-9]\d{2}|20[0-2]\d)\b")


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


def cats_for(lang, titles):
    out = {}
    chunks = [titles[i:i + 50] for i in range(0, len(titles), 50)]

    def one(chunk):
        d = api(lang, prop="categories", cllimit="max", titles="|".join(chunk))
        res = {}
        for p in d.get("query", {}).get("pages", []):
            res[p["title"]] = [c["title"] for c in p.get("categories", [])]
        return res

    with cf.ThreadPoolExecutor(3) as ex:
        for r in ex.map(one, chunks):
            out.update(r)
    return out


def parse_composer(cats):
    for c in cats:
        base = re.sub(r"^(Kategorie|Category|Categoria|Catégorie|Kategori|Kategória|Категорија|"
                      r"Категорія|Категория|分[类類]|분류|קטגוריה|رده|تصنيف):", "", c).strip()
        if not OPERA_W.search(base):
            continue
        m = PREP.match(base)
        if not m:
            continue
        rest = m.group(3).strip()
        rest = re.sub(r"\s*\(.*?\)\s*$", "", rest).strip(" .")
        if not rest or len(rest) > 40 or BADNAME.search(rest):
            continue
        if not re.search(r"[A-ZÀ-ÞĀ-ŽА-Я]", rest):
            continue
        if re.search(r"\d", rest):
            continue
        return rest
    return None


def parse_year(cats, raw):
    for c in cats:
        if OPERA_W.search(c):
            m = YEAR.search(c)
            if m:
                return int(m.group(1))
    return None


def main():
    meta = json.load(open(META, encoding="utf-8"))
    todo = []
    for p in glob.glob(os.path.join(ROOT, "cache", "research", "ml", "*", "*.json")):
        d = json.load(open(p, encoding="utf-8"))
        m = meta.get(d["qid"]) or {}
        if m.get("year") and m.get("composer"):
            continue
        txt = plain(d["text"])
        pat = DEATH.get(d["lang"])
        if not pat or not re.search(pat, txt):
            continue
        if not is_opera(txt):
            continue
        todo.append(d)
    print(f"{len(todo)} Werke ohne vollständige Metadaten, mit Tod", flush=True)

    by_lang = {}
    for d in todo:
        by_lang.setdefault(d["lang"], []).append(d)
    got = 0
    for lang, items in by_lang.items():
        cats = cats_for(lang, [i["title"] for i in items])
        for d in items:
            cs = cats.get(d["title"], [])
            m = meta.setdefault(d["qid"], {})
            comp = m.get("composer") or parse_composer(cs)
            year = m.get("year") or parse_year(cs, d["text"])
            if comp:
                m["composer"] = comp
            if year:
                m["year"] = year
            if m.get("composer") and m.get("year"):
                got += 1
        print(f"  {lang}: {len(items)} geprüft", flush=True)
    json.dump(meta, open(META, "w", encoding="utf-8"), ensure_ascii=False)
    full = sum(1 for v in meta.values() if v.get("year") and v.get("composer"))
    print(f"neu vollständig: {got} | jetzt vollständig: {full} von {len(meta)}")


if __name__ == "__main__":
    main()
