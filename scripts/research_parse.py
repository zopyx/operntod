"""Parst die Wikitext-Caches, findet Handlungsabschnitte und Todesstellen.

Ausgabe:
  data/research/excerpts.jsonl   ein Datensatz je Oper mit Todesverdacht
  data/research/screen_stats.json
"""
import json, os, re, html
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEATH = re.compile(
    r"\b(stirbt|starb|sterben|gestorben|tod|tode|todes|tot|töten|tötet|getötet|tötete|"
    r"ermordet|ermorden|ermordete|mord|morde|mordes|umbringen|umgebracht|"
    r"suizid|selbstmord|freitod|erhängt|erhängte| erhängen|vergiftet|vergiftete|"
    r"ersticht|erstach|erstochen|erschossen|erschießt|erschoss|erschlagen|erschlägt|"
    r"erdolcht|erdrosselt|ertrinkt|ertrank|ertrunken|verbrennt|verbrannte|verbrannt|"
    r"hinrichten|hingerichtet|hinrichtung|verblutet|erliegt|erlitt|tödlich|leiche|"
    r"leblos|sterbend|ums leben|bringt sich um|geht in den tod|stürzt sich|"
    r"sinkt tot|bricht tot|fällt tot)\b", re.I)
PLOT = re.compile(r"(handlung|plot|synopsis|inhalt|story|dramma|azione|trama|"
                  r"zusammenfassung|beschreibung|libretto|vorgeschichte|"
                  r"intrigue|argument|argumento|sinopse|resumen|sipnosis|historia|storia|"
                  r"intreccio|soggetto|argomento|inhoud|verhaal|samenvatting|сюжет|фабула|"
                  r"fabuła|děj|obsah|handling|juoni|onella|עלילה|konu|özet|resumo|sinossi|"
                  r"storyline|synops|saram|peripezie)", re.I)


def load_wikitext(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)["text"]


def balanced_template(text, start):
    """Index hinter der schliessenden }} des Templates ab start."""
    depth = 0
    i = start
    while i < len(text) - 1:
        if text[i:i + 2] == "{{":
            depth += 1
            i += 2
            continue
        if text[i:i + 2] == "}}":
            depth -= 1
            i += 2
            if depth == 0:
                return i
            continue
        i += 1
    return -1


def infobox(raw):
    m = re.search(r"\{\{\s*Infobox\s+(?:Oper|Opera|Musikwerk)", raw, re.I)
    if not m:
        return {}
    end = balanced_template(raw, m.start())
    if end < 0:
        return {}
    block = raw[m.start():end]
    fields = {}
    for fm in re.finditer(r"\|\s*([^=\n|]{1,24}?)\s*=\s*(.*?)(?=\n\s*\||\n\}\})", block, re.S):
        k = fm.group(1).strip().lower()
        v = fm.group(2).strip()
        v = re.sub(r"<ref[^>]*>.*?</ref>", "", v, flags=re.S | re.I)
        v = re.sub(r"<ref[^>]*/>", "", v)
        v = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", v)
        v = re.sub(r"\{\{[^{}]*\}\}", "", v)
        v = re.sub(r"<[^>]+>", " ", v)
        fields[k] = re.sub(r"\s+", " ", v).strip(" |")
    return fields


def plain(raw):
    t = raw
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    t = re.sub(r"<ref[^>]*/>", " ", t, flags=re.I)
    t = re.sub(r"<ref[^>]*>.*?</ref>", " ", t, flags=re.S | re.I)
    # Datei-/Bildlinks stehen zeilenweise; greedy bis zum Zeilenende, damit
    # verschachtelte Links in Bildunterschriften nicht als "]]"-Muell uebrig bleiben
    t = re.sub(r"^\[\[(?:Datei|File|Bild|Image):[^\n]*\]\]", " ", t, flags=re.M | re.I)
    t = re.sub(r"\[\[(?:Datei|File|Bild|Image):[^\n]*\]\]", " ", t, flags=re.I)
    t = re.sub(r"\{\|.*?\|\}", " ", t, flags=re.S)
    for _ in range(25):
        new = re.sub(r"\{\{[^{}]*\}\}", " ", t)
        if new == t:
            break
        t = new
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"\[https?://[^\s\]]*\s*([^\]]*)\]", r"\1", t)
    # Ueberschriften mit Ebene markieren: == X == -> ##1 X, === X === -> ##2 X
    t = re.sub(r"^(={2,6})\s*(.*?)\s*\1\s*$",
               lambda m: "\n##%d %s\n" % (len(m.group(1)) - 1, m.group(2)), t, flags=re.M)
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("'''", "").replace("''", "")
    t = html.unescape(t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    t = re.sub(r"^\s*\]\]\s*$", "", t, flags=re.M)
    return t.strip()


def sections(text):
    """[(level, heading, body)]; body reicht bis zur naechsten Ueberschrift."""
    lines = text.split("\n")
    marks = []
    for i, ln in enumerate(lines):
        m = re.match(r"^##(\d)\s+(.*)$", ln)
        if m:
            marks.append((i, int(m.group(1)), m.group(2).strip()))
    out = [("", "", "\n".join(lines[:marks[0][0]]))] if marks and marks[0][0] else []
    if not marks:
        return [("", "", text)]
    for k, (i, lvl, title) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
        out.append((lvl, title, "\n".join(lines[i + 1:end])))
    return out


def plot_body(text):
    secs = sections(text)
    bodies, covered = [], set()
    for idx, (lvl, title, body) in enumerate(secs):
        if lvl == "" or not PLOT.search(title):
            continue
        if re.search(r"diskografie|film|aufnahme", title, re.I):
            continue
        if idx in covered:
            continue
        parts = [body]
        j = idx + 1
        while j < len(secs) and secs[j][0] != "" and secs[j][0] > lvl:
            parts.append(secs[j][2])
            covered.add(j)
            j += 1
        bodies.append("\n\n".join(parts))
    return "\n\n".join(bodies)


def windows(text, maxchars=2100, before=1, after=1, pattern=None):
    """Satzfenster um Todes-Stichworte, ueberlappend zusammengefasst."""
    pattern = pattern or DEATH
    # Satzgrenzen grob: ". " "! " "? " gefolgt von Grossbuchstaben
    sents = re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ„»(])", re.sub(r"\s+", " ", text))
    hits = [i for i, s in enumerate(sents) if pattern.search(s)]
    if not hits:
        return ""
    keep = set()
    for i in hits:
        for j in range(max(0, i - before), min(len(sents), i + after + 1)):
            keep.add(j)
    # in Bloecke zusammenfassen
    blocks, cur = [], []
    for i in sorted(keep):
        if cur and i > cur[-1] + 3:
            blocks.append(cur)
            cur = []
        cur.append(i)
    if cur:
        blocks.append(cur)
    excerpts = []
    for b in blocks:
        chunk = " ".join(sents[i] for i in b if i < len(sents))
        excerpts.append(chunk)
    text_out = "\n[…] ".join(excerpts)
    if len(text_out) > maxchars:
        text_out = text_out[:maxchars].rsplit(" ", 1)[0] + " […]"
    return text_out


def intro_of(text, n=400):
    para = re.split(r"\n##\d ", text)[0]
    para = re.sub(r"\s+", " ", para)
    return para[:n]


def main():
    operas = json.load(open(os.path.join(ROOT, "data", "research", "operas.json"), encoding="utf-8"))
    out, stats = [], Counter()
    for op in operas:
        try:
            raw = load_wikitext(os.path.join(ROOT, op["path"]))
        except Exception:
            stats["kein_cache"] += 1
            continue
        info = infobox(raw)
        txt = plain(raw)
        plot = plot_body(txt)
        stats["mit_handlungsabschnitt" if plot else "ohne_handlungsabschnitt"] += 1
        body = plot if plot else txt
        ex = windows(body)
        if not ex:
            stats["ohne_todesstelle"] += 1
            continue
        stats["mit_todesstelle"] += 1
        composer = op.get("composer") or ""
        year = op.get("premiere")
        ib_mus = info.get("mus") or info.get("musik") or info.get("komponist") or ""
        if not composer:
            composer = re.sub(r"\s*\(.*", "", ib_mus).strip()
        if not year:
            for src in (info.get("uraufführung", "") + " " + info.get("ua", ""), intro_of(txt, 1200), txt):
                m = re.search(r"(?:uraufgeführt|Uraufführung|UA)[\s\S]{0,120}?(1[5-9]\d\d|20[0-2]\d)", src)
                if m:
                    year = int(m.group(1))
                    break
        if not year:
            m = re.search(r"\b(1[5-9]\d\d|20[0-2]\d)\b", intro_of(txt, 600))
            if m:
                year = int(m.group(1))
        rec = {
            "id": op["slug"], "opera": op["title"], "composer": composer,
            "premiere": year, "source": op["url"],
            "text": (intro_of(txt, 320) + "\n\n" + ex).strip(),
        }
        plain_dir = os.path.join(ROOT, "cache", "research", "plain")
        os.makedirs(plain_dir, exist_ok=True)
        json.dump({"id": op["slug"], "text": txt},
                  open(os.path.join(plain_dir, op["slug"] + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False)
        out.append(rec)
    out.sort(key=lambda r: r["id"])
    with open(os.path.join(ROOT, "data", "research", "excerpts.jsonl"), "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    json.dump(dict(stats), open(os.path.join(ROOT, "data", "research", "screen_stats.json"), "w"),
              ensure_ascii=False, indent=1)
    print(dict(stats), "->", len(out), "Excerpts")
    print("ohne Jahr:", sum(1 for r in out if not r["premiere"]),
          "| ohne Komponist:", sum(1 for r in out if not r["composer"]))


if __name__ == "__main__":
    main()
