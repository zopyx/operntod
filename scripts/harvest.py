"""Roster abarbeiten: Artikel per Suche finden, Belegsatz ziehen."""
import json, os, re, sys, time, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wikilib import article_text, clean, sentences, STRONG, _fetch, CACHE
from roster import T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
start, end = int(sys.argv[1]), int(sys.argv[2])
LANGS = ("de", "en", "it", "fr")

raw = json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))
resolved = json.load(open(os.path.join(ROOT, "data", "manual_resolved.json"), encoding="utf-8"))
have_key = {(c["opera"].lower(), c["figure"].lower()) for c in raw if c["id"] in resolved}


def search_titles(q, lang):
    url = (f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "list": "search", "srsearch": q, "srlimit": 4,
        "format": "json", "formatversion": 2}))
    try:
        d = _fetch(url)
    except Exception:
        return []
    return [x["title"] for x in d.get("query", {}).get("search", [])]


NEG = re.compile(r"(fürchtet|rächt|rächen|Todesurteil|angedroht|bevorstehend|"
                 r"Tod entgegen|um den Tod|bittet .{0,20}um .{0,10}Tod|"
                 r"will .{0,15}Tod|erwartet .{0,15}Tod|Tod des|Todes von|"
                 r"nach ihrem Tod|nach seinem Tod|vor ihrem Tod|vor seinem Tod|"
                 r"Gedenken|trauert|beklagt|bedeutet .{0,20}Tod)", re.I)
# Figur ist Subjekt des Sterbens (Verb steht hinter der Figur)
SUBJ = re.compile(r"(stirbt|starb|gestorben|erliegt|erlag|begeht Selbstmord|"
                  r"bringt sich um|nimmt sich das Leben|vergiftet sich|ertrinkt|"
                  r"ertrank|ertrunken|verbrennt|erhängt sich|ersticht sich|"
                  r"stürzt sich|sinkt entseelt|bricht tot zusammen|"
                  r"wird .{0,25}(getötet|ermordet|erschlagen|erstochen|erschossen|"
                  r"hingerichtet|enthauptet|gehenkt|vergiftet|erwürgt))", re.I)
# Figur ist Opfer, Verb steht davor ("erschlägt Acis", "tötet Carmen")
OBJ = re.compile(r"(ermordet|tötet|erschlägt|ersticht|erwürgt|erdolcht|erschießt|"
                 r"vergiftet|enthauptet|hängt|erschoss|erschlug|tötete|ermordete)", re.I)
BAD_OBJ = re.compile(r"(sich|wird|wurde|worden|lässt|ließ)", re.I)


def pick(art_text, aliases):
    al = [a.lower() for a in aliases]
    best = []
    for s in sentences(clean(art_text)):
        sl = s.lower()
        if not any(a in sl for a in al) or not 25 < len(s) < 340:
            continue
        if NEG.search(s):
            continue
        pos = min(sl.find(a) for a in al if a in sl)
        score = None

        for m in SUBJ.finditer(sl):
            if m.start() >= pos and m.start() - pos <= 110:
                score = (0 if m.start() - pos < 55 else 1, len(s), s)
                break
        if score is None:
            for m in OBJ.finditer(sl):
                # Verb vor der Figur: "erschlägt Acis" -> Acis ist Opfer
                after = sl[m.end():m.end() + 40]
                if pos > m.start() and pos - m.end() <= 40 and not BAD_OBJ.search(m.group(0) + after):
                    score = (0 if pos - m.end() < 25 else 1, len(s), s)
                    break
        if score:
            best.append(score)
    best.sort()
    return [b[2] for b in best[:2]]


out = []
for row in T[start:end]:
    opera, composer, year, fig, sex, cause, detail, aliases = row
    if (opera.lower(), fig.lower()) in have_key:
        print(f"SKIP {opera} / {fig}"); continue
    hit = None
    q = f"{opera} {composer}"
    for lang in LANGS:
        for title in search_titles(q, lang):
            a = article_text(title, lang)
            if not a.get("ok") or len(a["text"]) < 800:
                continue
            s = pick(a["text"], aliases)
            if s:
                hit = (a, s, title)
                break
        if hit:
            break
    if hit:
        a, s, title = hit
        out.append({"id": f"r2-{len(out)}", "opera": opera, "composer": composer,
                    "premiere": year, "article": a["title"], "figure": fig, "aliases": aliases,
                    "sex": sex, "cause": cause, "detail": detail, "lang": a["lang"],
                    "title": a["title"], "url": a["url"], "sentences": s})
        print(f"OK   {opera[:38]:<38} {fig:<18} {a['lang']} {s[0][:110]}")
    else:
        out.append({"fail": True, "opera": opera, "figure": fig})
        print(f"FAIL {opera[:38]:<38} {fig}")

json.dump(out, open(os.path.join(ROOT, "data", f"roster_{start}_{end}.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"\n{sum(1 for o in out if not o.get('fail'))}/{len(out)}")
