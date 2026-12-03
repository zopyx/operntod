"""Wikipedia-Volltext holen (mit Cache) und Belegsaetze extrahieren."""
import json, os, re, ssl, time, urllib.error, urllib.parse, urllib.request

try:
    import certifi
    SSL_CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    SSL_CTX = ssl.create_default_context()

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache")
UA = "OperntodExplorer/1.0 (private research; contact: local)"


def _cache_path(lang, title):
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", f"{lang}_{title}")[:180]
    return os.path.join(CACHE, safe + ".json")


def _fetch(url, tries=5):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < tries - 1:
                wait = int(e.headers.get("Retry-After") or 0) or (4 * (attempt + 1))
                time.sleep(wait)
                continue
            raise
    raise RuntimeError("unreachable")


def article_text(title, lang="de"):
    p = _cache_path(lang, title)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    q = urllib.parse.urlencode({
        "action": "query", "prop": "extracts|info", "inprop": "url",
        "explaintext": 1, "redirects": 1, "format": "json", "formatversion": 2,
        "titles": title,
    })
    url = f"https://{lang}.wikipedia.org/w/api.php?{q}"
    d = _fetch(url)
    pages = d.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing"):
        out = {"ok": False, "title": title, "lang": lang, "error": "missing"}
    else:
        pg = pages[0]
        out = {
            "ok": True,
            "title": pg.get("title"),
            "lang": lang,
            "url": pg.get("fullurl"),
            "text": pg.get("extract", ""),
            "fetched": time.strftime("%Y-%m-%d"),
        }
    if out.get("ok"):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False)
    return out


STRONG = re.compile(
    r"(stirbt|starb|gestorben|Tod\b|Todes|tötet|getötet|tötete|ermordet|ermorden|"
    r"umbringt|bringt .{0,40}um\b|Selbstmord|Freitod|das Leben|"
    r"vergiftet|erhängt|erhängte|erstickt|ertrinkt|ertrunken|ertränkt|"
    r"verbrennt|verbrannt|verbrennen|erschossen|erschoss|"
    r"hinrichten|hingerichtet|enthauptet|guillotiniert|"
    r"erstochen|ersticht|erstach|erdolcht|erwürgt|erdrosselt|erschlägt|erschlagen|"
    r"erliegt|erlag|verblutet|tödlich verwundet|Leiche|tot zusammen|sinkt tot|"
    r"entseelt|Scheiterhaufen|Todesstoß|Guillotine|tödlich|Flammentod)",
    re.I,
)
WEAK = re.compile(
    r"(Gift|Dolch|Pistole|Kugel|Flammen|Feuer|Wunde|Krankheit|Schwindsucht|"
    r"Auszehrung|ertrink|ertrank|stürzt|stürzen|fällt|fiel|erlöst|Erlösung|"
    r"Opfer|Blut|Mord\b|Selbsttötung|Sterben|Toten|tödlich)",
    re.I,
)


def clean(text):
    t = text.replace("\u00ad", "")
    t = re.sub(r"[ \t]+", " ", t)
    return t


def sentences(text):
    t = clean(text)
    t = re.sub(r"\n+", " ", t)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ„»(\[])", t)
    return [p.strip() for p in parts if p.strip()]


def _score(s, aliases):
    sl = s.lower()
    hit = None
    for a in aliases:
        if a and a.lower() in sl:
            hit = a
            break
    if not hit:
        return 0, None
    sc = 0
    if STRONG.search(s):
        sc += 10
    if WEAK.search(s):
        sc += 3
    # Alias nahe am Todeswort ist besser
    if sc and len(s) < 400:
        sc += 2
    if 40 <= len(s) <= 600:
        sc += 1
    return sc, hit


def paragraphs(text):
    t = clean(text).replace("\u00a0", " ")
    parts = re.split(r"\n+", t)
    out = []
    for p in parts:
        p = p.strip()
        if len(p) > 40 and not p.startswith("=="):
            out.append(p)
    return out


def _death_sentences(para):
    return [s for s in sentences(para) if STRONG.search(s) and len(s) < 700]


def find_evidence(text, aliases, max_snips=2, min_score=10):
    """Beste Saetze mit Alias + Todesindikator, nach Signalstaerke sortiert.

    Stufe 2: Steht der Alias in einem Absatz, in dem auch ein Todes-Satz vorkommt,
    werden Alias-Satz und Todes-Satz als Belegpaar zurueckgegeben (Pronomen-
    Aufloesung ueber den Absatzkontext). Beide Saetze bleiben woertlich.
    """
    scored = []
    for s in sentences(text):
        sc, hit = _score(s, aliases)
        if sc >= min_score:
            scored.append((sc, len(s), s, hit))
    scored.sort(key=lambda x: (-x[0], x[1]))
    out, seen = [], set()
    for sc, ln, s, hit in scored:
        key = s[:80]
        if key in seen:
            continue
        seen.add(key)
        out.append({"sentence": s, "alias": hit, "score": sc, "mode": "direct"})
        if len(out) >= max_snips:
            return out

    # Stufe 2: Absatzkontext
    al = [a.lower() for a in aliases if a]
    for p in paragraphs(text):
        pl = p.lower()
        if not any(a in pl for a in al):
            continue
        ss = sentences(p)
        idx_alias = next((i for i, s in enumerate(ss) if any(a in s.lower() for a in al)), None)
        deaths = [(i, s) for i, s in enumerate(ss) if STRONG.search(s) and len(s) < 600]
        if idx_alias is None or not deaths:
            continue
        # naechstgelegener Tod-Satz
        di, ds = min(deaths, key=lambda x: abs(x[0] - idx_alias))
        if abs(di - idx_alias) > 6:
            continue
        pair = []
        if not any(a in ss[idx_alias].lower() and STRONG.search(ss[idx_alias]) for a in al):
            pair.append({"sentence": ss[idx_alias], "alias": aliases[0], "score": 5, "mode": "context"})
        pair.append({"sentence": ds, "alias": aliases[0], "score": 9, "mode": "context"})
        return pair[:max_snips]
    return out
