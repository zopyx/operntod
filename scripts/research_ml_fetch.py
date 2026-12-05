"""Lädt Wikitext für den mehrsprachigen Roster via Special:Export.

Cache: cache/research/ml/<lang>/<sha1(title)>.json  {title, qid, url, text}
"""
import hashlib, json, os, sys, time
import xml.etree.ElementTree as ET
import concurrent.futures as cf
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML = os.path.join(ROOT, "data", "research", "ml")
CACHE = os.path.join(ROOT, "cache", "research", "ml")
NS = "{http://www.mediawiki.org/xml/export-0.11/}"
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"


def key(lang, title):
    return hashlib.sha1(f"{lang}:{title}".encode("utf-8")).hexdigest()[:16]


def fetch_export(lang, titles):
    for attempt in range(6):
        try:
            r = S.post(f"https://{lang}.wikipedia.org/wiki/Special:Export",
                       data={"pages": "\n".join(titles), "curonly": "1", "wpDownload": "1"},
                       timeout=180)
            if r.status_code == 429:
                print(f"  429 {lang} – warte 60s", flush=True)
                time.sleep(60)
                continue
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code}")
            root = ET.fromstring(r.content)
            out = {}
            for page in root.iter(NS + "page"):
                t = page.findtext(NS + "title")
                rev = page.find(NS + "revision")
                txt = rev.findtext(NS + "text") if rev is not None else ""
                if t and txt:
                    out[t] = txt
            return out
        except Exception as e:
            if attempt == 5:
                print(f"  EXPORT FAIL {lang} {titles[0]}: {e}", file=sys.stderr, flush=True)
                return {}
            time.sleep(3 * (attempt + 1))
    return {}


def one_lang(lang):
    roster = json.load(open(os.path.join(ML, f"{lang}_roster.json"), encoding="utf-8"))
    outdir = os.path.join(CACHE, lang)
    os.makedirs(outdir, exist_ok=True)
    todo = [r for r in roster if not os.path.exists(os.path.join(outdir, key(lang, r["title"]) + ".json"))]
    print(f"{lang}: {len(roster)} im Roster, {len(todo)} zu laden", flush=True)
    chunks = [todo[i:i + 40] for i in range(0, len(todo), 40)]

    def work(chunk):
        got = fetch_export(lang, [r["title"] for r in chunk])
        for r in chunk:
            txt = got.get(r["title"])
            if not txt:
                continue
            meta = {"title": r["title"], "qid": r["qid"], "url": r["url"], "lang": lang, "text": txt}
            p = os.path.join(outdir, key(lang, r["title"]) + ".json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(meta, f, ensure_ascii=False)

    done = 0
    import threading
    lock = threading.Lock()

    def paced(chunk):
        with lock:
            time.sleep(0.6)  # sanft drosseln
        return work(chunk)

    with cf.ThreadPoolExecutor(2) as ex:
        for _ in ex.map(paced, chunks):
            done += 1
            if done % 5 == 0:
                print(f"  {lang}: {done}/{len(chunks)} Exporte", flush=True)
    print(f"{lang}: fertig", flush=True)


def main():
    suffix = "_roster.json"
    langs = sys.argv[1:] or sorted({f[:-len(suffix)] for f in os.listdir(ML) if f.endswith(suffix)})
    for lang in langs:
        if os.path.exists(os.path.join(ML, f"{lang}_roster.json")):
            one_lang(lang)


if __name__ == "__main__":
    main()
