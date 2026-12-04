"""Operntode-200.csv -> data/cases_csv.json (angereichert, auf 7 Klassen gemappt).

Zuordnung: Jahr = UA-Jahr, Geschlecht = der sterbenden Figur (x = nicht bestimmbar),
Todesart = auf die Klassen der Seite gemappt. Gruppen- und Paareintraege werden
auf die Hauptfigur reduziert; die uebrigen Toten stehen im Feld "note".
"""
import csv, json, os, re, difflib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = "/Users/ajung/Downloads/Operntode-200.csv"

# (Jahr, Geschlecht, Todesart, Hauptfigur oder None, Vorgeschichte?, Notiz)
E = {
"Lulu": (1937,"w","mord",None,0,""),
"Eine florentinische Tragödie": (1916,"m","mord",None,0,""),
"La Wally": (1892,"m","unfall",None,0,"Lawine"),
"La Gioconda": (1876,"w","suizid",None,0,""),
"Dimitrij": (1882,"w","mord",None,0,""),
"Mefistofele": (1868,"w","natur",None,0,"Tod im Kerker"),
"Dalibor": (1868,"w","mord",None,0,"tödlich verwundet im Kampf"),
"Death in Venice": (1973,"m","natur",None,0,"Cholera"),
"Owen Wingrave": (1971,"m","unklar",None,0,"Todesumstand bleibt offen"),
"Peter Grimes": (1945,"m","suizid",None,0,"Suizid nur impliziert"),
"Die griechische Passion": (1961,"m","mord",None,0,""),
"Henry VIII": (1883,"w","natur",None,0,""),
"Samson et Dalila": (1877,"m","suizid",None,0,"reißt den Tempel über sich und den Philistern ein"),
"Euryanthe": (1823,"w","mord",None,0,""),
"Of Mice and Men": (1970,"m","mord",None,0,"George erschießt Lennie"),
"Susannah": (1955,"m","mord",None,0,""),
"Faust": (1859,"m","mord",None,0,"Duell"),
"Mireille": (1864,"w","natur",None,0,"Erschöpfung in der Crau"),
"Sapho": (1851,"w","suizid",None,0,""),
"Iphigénie en Tauride": (1779,"m","mord",None,0,""),
"L’Orfeo": (1607,"w","uebernatuerlich","Euridice",1,"Schlangenbiss, vor der Handlung berichtet"),
"La muette de Portici": (1828,"w","suizid",None,0,""),
"Lady Macbeth von Mzensk": (1934,"m","mord",None,0,""),
"The Ballad of Baby Doe": (1956,"m","natur",None,0,""),
"Hänsel und Gretel": (1893,"w","mord",None,0,"Hexe"),
"Königskinder": (1910,"w","suizid","Gänsemagd",0,"vergiftetes Brot, gemeinsam mit dem Königssohn"),
"Das Wunder der Heliane": (1927,"m","uebernatuerlich",None,0,"Wiedererweckung"),
"Jonny spielt auf": (1927,"m","unfall",None,0,"Bahnunfall"),
"The Wreckers": (1906,"w","hinrichtung","Thirza",0,"mit Mark in der Fluthöhle"),
"Adriana Lecouvreur": (1902,"w","mord",None,0,"vergiftete Veilchen"),
"L’arlesiana": (1897,"m","suizid",None,0,""),
"Der ferne Klang": (1912,"m","unklar",None,0,"Todesursache offen"),
"Die Gezeichneten": (1918,"m","mord",None,0,""),
"Dom Sébastien": (1843,"m","mord","Sébastien",0,"mit Zayda"),
"Gemma di Vergy": (1834,"m","suizid",None,0,""),
"La favorite": (1840,"w","natur",None,0,""),
"Parisina": (1833,"m","hinrichtung",None,0,""),
"Pia de’ Tolomei": (1837,"w","mord",None,0,""),
"Torquato Tasso": (1833,"w","natur",None,0,""),
"Rodelinda": (1725,"m","mord",None,0,""),
"Tamerlano": (1724,"m","suizid",None,0,"Gift"),
"Lessons in Love and Violence": (2018,"m","hinrichtung",None,0,""),
"Picture a day like this": (2023,"x","unklar","Das Kind der Frau",1,"Tod vor der Handlung"),
"Written on Skin": (2012,"m","mord",None,0,""),
"L’Africaine": (1865,"w","suizid",None,0,"Manzanillobaum"),
"Edgar": (1889,"w","mord",None,0,""),
"Gianni Schicchi": (1918,"m","unklar",None,1,"stirbt vor Beginn der Handlung"),
"Il tabarro": (1918,"m","mord",None,0,""),
"Le villi": (1884,"m","uebernatuerlich",None,0,"Todestanz"),
"Suor Angelica": (1918,"w","suizid",None,0,""),
"Turandot": (1926,"w","suizid",None,0,""),
"Ermione": (1819,"m","mord",None,0,""),
"Guillaume Tell": (1829,"m","mord",None,0,""),
"Maometto II": (1820,"w","suizid",None,0,""),
"Mosè in Egitto": (1818,"m","unfall","Faraone",0,"mit seinem Heer im Meer"),
"Semiramide": (1823,"w","unfall",None,0,"versehentlich von Arsace getroffen"),
"Tancredi": (1813,"m","mord",None,0,"Kriegsverletzung"),
"Alzira": (1845,"m","mord",None,0,""),
"Don Carlos": (1867,"m","mord",None,0,""),
"Ernani": (1844,"m","suizid",None,0,"erzwungen durch den Eid"),
"I due Foscari": (1844,"m","unklar",None,0,"Tod gemeldet"),
"I masnadieri": (1847,"w","mord",None,0,""),
"Il trovatore": (1853,"m","hinrichtung",None,0,""),
"La battaglia di Legnano": (1849,"m","mord",None,0,"Kriegsverletzung"),
"Les vêpres siciliennes": (1855,"x","mord","Die französischen Besatzer",0,"Massaker, Gruppe"),
"Luisa Miller": (1849,"w","mord",None,0,""),
"Oberto": (1839,"m","mord",None,0,"Duell"),
"Rigoletto": (1851,"w","mord",None,0,""),
"Simon Boccanegra": (1857,"m","mord",None,0,"Gift"),
"Stiffelio": (1850,"m","mord",None,0,""),
"Palestrina": (1917,"w","unklar",None,1,"bereits verstorben, erscheint als Geist"),
"The Rake’s Progress": (1951,"m","unklar",None,0,"Todesursache offen"),
"L’amore dei tre re": (1913,"w","mord",None,0,""),
"Moby-Dick": (2010,"m","unfall",None,0,"Tod auf See"),
"Three Decembers": (2008,"m","natur",None,0,"AIDS"),
"Persée": (1682,"w","mord",None,0,"enthauptet"),
"Phaëton": (1683,"m","uebernatuerlich",None,0,"Jupiters Blitz"),
"Castor et Pollux": (1737,"m","uebernatuerlich",None,0,"Tod und Wiedererweckung"),
"Hippolyte et Aricie": (1733,"w","suizid",None,0,""),
"Girls of the Golden West": (2017,"w","mord",None,0,"Lynchjustiz"),
"Cléopâtre": (1914,"w","suizid",None,0,""),
"Don Quichotte": (1910,"m","natur",None,0,""),
"Hérodiade": (1881,"w","suizid",None,0,""),
"La Navarraise": (1894,"m","mord",None,0,"tödlich verwundet"),
"Le jongleur de Notre-Dame": (1902,"m","natur",None,0,""),
"Manon": (1884,"w","natur",None,0,"Erschöpfung"),
"Innocence": (2021,"x","mord","Opfer des Schulattentats",1,"Attentat vor der Handlung"),
"L’amour de loin": (2000,"m","natur",None,0,""),
"Silent Night": (2011,"m","mord",None,0,"Kriegstod"),
"Die Teufel von Loudun": (1969,"m","hinrichtung",None,0,"Scheiterhaufen"),
"Aufstieg und Fall der Stadt Mahagonny": (1930,"m","hinrichtung",None,0,""),
"Aus einem Totenhaus": (1930,"w","mord",None,0,"berichteter Mord"),
"Die Sache Makropulos": (1926,"w","natur",None,0,"Ende der künstlichen Lebensverlängerung"),
"Jenůfa": (1904,"x","mord","Jenůfas Säugling",0,"Säugling, keine Gesangsrolle"),
"Káťa Kabanová": (1921,"w","suizid",None,0,""),
"David et Jonathas": (1688,"m","mord",None,0,"Kriegsverletzung"),
"Eurydice": (2020,"w","unfall",None,0,"Sturz"),
"Boris Godunow": (1874,"m","natur",None,0,""),
"Chowanschtschina": (1886,"m","mord",None,0,"Anschlag"),
"Der goldene Hahn": (1909,"m","uebernatuerlich",None,0,""),
"Die Legende von der unsichtbaren Stadt Kitesch": (1907,"m","mord",None,0,"Kriegstod"),
"Schneeflöckchen": (1882,"w","uebernatuerlich",None,0,"schmilzt"),
"Saint François d’Assise": (1983,"m","natur",None,0,""),
"La fiamma": (1934,"m","uebernatuerlich",None,0,"Tod nach Verwünschung"),
"Mathis der Maler": (1938,"m","mord",None,0,""),
"Akhnaten": (1984,"m","unklar",None,0,"Tod nicht dargestellt"),
"Cavalleria rusticana": (1890,"m","mord",None,0,"Duell"),
"Iris": (1898,"w","unfall",None,0,"Sturz"),
"Die Jungfrau von Orléans": (1881,"w","hinrichtung",None,0,"Scheiterhaufen"),
"Die Zauberin": (1887,"w","mord",None,0,"Gift"),
"Mazeppa": (1884,"m","hinrichtung",None,0,""),
"Francesca da Rimini": (1914,"w","mord","Francesca",0,"mit Paolo, Zandonai"),
"Daphne": (1938,"m","mord",None,0,""),
"Guntram": (1894,"m","mord",None,0,""),
"Das Rheingold": (1869,"m","mord",None,0,""),
"Antony and Cleopatra": (1966,"w","suizid",None,0,""),
"Krieg und Frieden": (1946,"m","mord",None,0,"Kriegsverletzung"),
"Aleko": (1893,"w","mord","Semfira",0,"mit ihrem Geliebten"),
"Der geizige Ritter": (1906,"m","natur",None,0,""),
"Francesca da Rimini ": (1906,"w","mord","Francesca",0,"mit Paolo, Rachmaninow"),
"The First Emperor": (2006,"w","suizid",None,0,""),
"Champion": (2013,"m","unfall",None,0,"Sportverletzung"),
"The Exterminating Angel": (2016,"w","suizid","Beatriz",0,"gemeinsam mit Eduardo"),
"Fedora": (1898,"w","suizid",None,0,""),
"Siberia": (1903,"w","mord",None,0,""),
"Der Kaiser von Atlantis": (1944,"m","suizid",None,0,"freiwilliger Opfertod"),
"I Capuleti e i Montecchi": (1830,"m","suizid",None,0,""),
"Il pirata": (1827,"m","mord",None,0,"Duell"),
"La straniera": (1829,"m","suizid",None,0,""),
"Lucio Silla": (1772,"m","unklar",None,1,"vor der Handlung"),
}


def n(s):
    s = s.lower().strip()
    s = re.sub(r"\s*\((oper|opera)\)$", "", s)
    s = re.sub(r"^(die|der|das|il|la|le|les|l’|l'|i|gli|the)\s+", "", s)
    return re.sub(r"[^a-z0-9 ]", "", s.replace("’", "'").replace("é", "e").replace("è", "e"))


rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig"), delimiter=";"))
mine = json.load(open(os.path.join(ROOT, "data", "cases_raw.json"), encoding="utf-8"))
resolved = set(json.load(open(os.path.join(ROOT, "data", "manual_resolved.json"), encoding="utf-8")))
mineN = {n(c["opera"]) for c in mine if c["id"] in resolved}

out, skipped, missing = [], [], []
for r in rows:
    opera = r["Oper"].strip()
    if n(opera) in mineN or difflib.get_close_matches(n(opera), list(mineN), n=1, cutoff=0.88):
        skipped.append(opera)
        continue
    e = E.get(opera) or E.get(opera + " ")
    if not e:
        missing.append(opera)
        continue
    year, sex, cause, fig, pre, note = e
    detail = r["Handlung"].strip()
    if note and note not in detail:
        detail = f"{detail} ({note})"
    cid = "csv-" + re.sub(r"[^a-z0-9]+", "-", opera.lower())[:40].strip("-")
    out.append({
        "id": cid, "opera": opera, "composer": r["Komposition"].strip(),
        "premiere": year, "figure": fig or r["Figur(en)"].strip(),
        "sex": sex, "cause": cause, "detail": detail, "age": "?",
        "certainty": "strittig" if (pre or cause == "unklar") else "belegt",
        "vorgeschichte": bool(pre),
        "source": r["Quelle"].strip(), "sourceTitle": opera,
        "evidence": r["Handlung"].strip(), "rawCause": r["Todesart"].strip(),
    })

json.dump(out, open(os.path.join(ROOT, "data", "cases_csv.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"uebernommen {len(out)} | bereits im Korpus {len(skipped)} | ohne Zuordnung {len(missing)}")
if missing:
    print("FEHLT:", missing)
from collections import Counter
print("Todesarten:", dict(Counter(c["cause"] for c in out)))
print("Geschlecht:", dict(Counter(c["sex"] for c in out)))
print("Epochen-Jahre:", min(c["premiere"] for c in out), "-", max(c["premiere"] for c in out))
