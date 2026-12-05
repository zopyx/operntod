"""Metadaten-Rettung, zweiter Versuch: Komponist aus dem Einleitungssatz,
gegen Wikidata verifiziert (Beruf Komponist:in), Jahr aus Kategorien/Text.
"""
import glob, json, os, re, sys, time
import concurrent.futures as cf
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain  # noqa: E402
from research_ml_lang import DEATH, is_opera  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML = os.path.join(ROOT, "data", "research", "ml")
META = os.path.join(ML, "wd_meta.json")
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"

NAME = r"([A-ZÀ-ÞĀ-ŽА-Я][\w'’.\-]+(?:\s+(?:de\s+|van\s+|von\s+)?[A-ZÀ-ÞĀ-ŽА-Я][\w'’.\-]+){1,3})"
COMP_PAT = re.compile(
    r"(?:skladatelj\w*|komponist\w*|composer|compositore|compositeur|compositor|kompozytor\w*|"
    r"skladatel\w*|композитор\w*|музык\w*|آهنگساز|作曲|작곡|מלחין|komponista|säveltäjä\w*)\s+"
    r"(?:je\s+|jest\s+|by\s+|di\s+|de\s+|von\s+|van\s+|den\s+)?([^.;]{3,60})", re.I)
YEAR = re.compile(r"\b(1[5-9]\d{2}|20[0-2]\d)\b")
YEAR_NEAR = re.compile(
    r"(?i)(premi[eè]r\w*|estren\w*|krstn\w*|prvi[čc]\w*|izvedb\w*|uraufführ\w*|création|"
    r"premiera|premjer\w*|премьер\w*|عرض|اجرا|初演|首演|초연|נבצר)\D{0,120}?(1[5-9]\d{2}|20[0-2]\d)")
COMP_DESC = re.compile(r"(composer|komponist|compositore|compositeur|compositor|skladatel|"
                       r"kompozytor|композитор|作曲家|작곡가|מלחין|آهنگساز|säveltäjä|komponist)", re.I)


def api(lang, **params):
    params.update({"action": "query", "format": "json", "formatversion": "2"})
    for attempt in range(3):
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


def wd_search(name):
    try:
        d = S.get("https://www.wikidata.org/w/api.php",
                  params={"action": "wbsearchentities", "format": "json", "language": "en",
                          "uselang": "en", "search": name, "limit": "4"}, timeout=30).json()
    except Exception:
        return None
    for hit in d.get("search", []):
        if COMP_DESC.search(hit.get("description", "") or ""):
            return hit.get("label") or hit.get("match", {}).get("text")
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
        if not pat or not re.search(pat, txt) or not is_opera(txt):
            continue
        todo.append((d, txt))
    print(f"{len(todo)} offen", flush=True)

    got = 0
    names = []
    for d, txt in todo:
        m = meta.setdefault(d["qid"], {})
        intro = txt[:400]
        cand = None
        mm = COMP_PAT.search(intro)
        if mm:
            cand = re.sub(r"^(the|der|die|das|le|la|el)\s+", "", mm.group(1), flags=re.I).strip(" ,")
            cand = re.split(r"\s+(?:in|und|and|et|y|i|a)\s+", cand)[0].strip()
        if cand and 4 <= len(cand) <= 40:
            names.append((d["qid"], d["lang"], cand))
        ym = YEAR_NEAR.search(d["text"]) or YEAR.search(intro)
        if ym and not m.get("year"):
            m["year"] = int(ym.group(2) if ym.lastindex == 2 else ym.group(1))

    print(f"{len(names)} Namenskandidaten, prüfe gegen Wikidata …", flush=True)
    uniq = sorted({n for _, _, n in names})

    def check(n):
        return n, wd_search(n)

    with cf.ThreadPoolExecutor(4) as ex:
        resolved = dict(ex.map(check, uniq))
    for qid, lang, cand in names:
        label = resolved.get(cand)
        if label:
            meta[qid]["composer"] = label
    json.dump(meta, open(META, "w", encoding="utf-8"), ensure_ascii=False)
    full = sum(1 for v in meta.values() if v.get("year") and v.get("composer"))
    print(f"jetzt vollständig: {full} von {len(meta)}")


if __name__ == "__main__":
    main()
