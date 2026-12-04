"""Zweiter Durchgang: englische Wikipedia fuer Opern ohne deutschen Todesbeleg.

Die Interwikilinks kommen aus der deutschen Artikel-API (prop=langlinks).
Ausgabe: data/research/excerpts_en.jsonl
"""
import json, os, re, sys, time, html
from concurrent.futures import ThreadPoolExecutor
import requests
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_parse import plain, plot_body, windows, intro_of  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache", "research")
EN = os.path.join(CACHE, "wikitext_en")
os.makedirs(EN, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "operntod-research/1.0 (info@zopyx.com)"
NS = "{http://www.mediawiki.org/xml/export-0.11/}"

EN_DEATH = re.compile(
    r"\b(dies|died|dying|death|dead|deathbed|kills?|killed|killing|murders?|murdered|"
    r"assassinates?|assassinated|suicide|poisons?|poisoned|stabs?|stabbed|stabbing|"
    r"shoots?|shot|drowns?|drowned|executed|execution|hanged|hangs?|strangled|"
    r"beheaded|burns? to death|burned to death|burnt to death|perishes|perished|"
    r"corpse|lifeless|fatal|takes his life|takes her life|took his life|took her life|"
    r"sacrifices his life|sacrifices her life|sacrificed his life|sacrificed her life)\b", re.I)


def fetch_export(titles):
    for attempt in range(4):
        try:
            r = S.post("https://en.wikipedia.org/wiki/Special:Export",
                       data={"pages": "\n".join(titles), "curonly": "1", "wpDownload": "1"},
                       timeout=120)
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
            if attempt == 3:
                print("EN EXPORT FAIL", titles[0], e, file=sys.stderr)
                return {}
            time.sleep(2 * (attempt + 1))


def langlinks(titles):
    out = {}
    for i in range(0, len(titles), 50):
        p = {"action": "query", "format": "json", "prop": "langlinks", "lllang": "en",
             "titles": "|".join(titles[i:i + 50]), "redirects": "1"}
        for attempt in range(3):
            try:
                d = S.get("https://de.wikipedia.org/w/api.php", params=p, timeout=60).json()
                for pg in d.get("query", {}).get("pages", {}).values():
                    for ll in pg.get("langlinks", []):
                        if ll.get("*"):
                            out[pg["title"]] = ll["*"]
                break
            except Exception:
                time.sleep(2 * (attempt + 1))
        print(f"  langlinks {min(i + 50, len(titles))}/{len(titles)}", end="\r")
    return out


def main():
    ops = json.load(open(os.path.join(ROOT, "data", "research", "operas.json"), encoding="utf-8"))
    de_ids = {json.loads(l)["id"] for l in open(os.path.join(ROOT, "data", "research", "excerpts.jsonl"),
                                                encoding="utf-8")}
    todo = [o for o in ops if o["slug"] not in de_ids]
    print(f"Opern ohne deutschen Beleg: {len(todo)}")
    links = json.load(open(os.path.join(CACHE, "en_links.json"), encoding="utf-8")) if os.path.exists(
        os.path.join(CACHE, "en_links.json")) else {}
    missing = [o["title"] for o in todo if o["title"] not in links]
    if missing:
        links.update(langlinks(missing))
        json.dump(links, open(os.path.join(CACHE, "en_links.json"), "w"), ensure_ascii=False, indent=0)
    sel = [o for o in todo if links.get(o["title"])]
    print(f"mit englischem Artikel: {len(sel)}")

    def slug(t):
        return re.sub(r"[^a-z0-9]+", "-", t.lower())[:60].strip("-")

    todo2 = []
    for o in sel:
        p = os.path.join(EN, o["slug"] + ".json")
        if os.path.exists(p):
            continue
        todo2.append(o)
    batches = [todo2[i:i + 40] for i in range(0, len(todo2), 40)]
    print(f"zu holen: {len(todo2)} in {len(batches)} Batches")

    def work(batch):
        got = fetch_export([links[o["title"]] for o in batch])
        for o in batch:
            t = links[o["title"]]
            if t in got:
                json.dump({"title": t, "url": "https://en.wikipedia.org/wiki/" + requests.utils.quote(t.replace(" ", "_"), safe="()_,'"),
                           "text": got[t]}, open(os.path.join(EN, o["slug"] + ".json"), "w", encoding="utf-8"),
                          ensure_ascii=False)

    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, _ in enumerate(ex.map(work, batches), 1):
            print(f"  export {i}/{len(batches)}", end="\r")

    out = []
    for o in sel:
        p = os.path.join(EN, o["slug"] + ".json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        txt = plain(d["text"])
        plot = plot_body(txt)
        ex = windows(plot if plot else txt, pattern=EN_DEATH)
        if not ex:
            continue
        plain_dir = os.path.join(CACHE, "plain_en")
        os.makedirs(plain_dir, exist_ok=True)
        json.dump({"id": o["slug"], "text": txt},
                  open(os.path.join(plain_dir, o["slug"] + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False)
        out.append({
            "id": o["slug"], "opera": o["title"], "composer": o["composer"],
            "premiere": o["premiere"], "source": d["url"], "sourceLang": "en",
            "text": (intro_of(txt, 320) + "\n\n" + ex).strip(),
        })
    json.dump(out, open(os.path.join(ROOT, "data", "research", "excerpts_en.jsonl"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"\nenglische Excerpts: {len(out)}")


if __name__ == "__main__":
    main()
