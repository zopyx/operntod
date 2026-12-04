# Operntod – interaktiver Explorer

Wer stirbt in der Oper, woran – und wie verschiebt sich das über die Epochen?
Dieser Explorer zählt namentliche Todesfälle aus 206 Opern, filtert und vergleicht
sie nach Epoche, Todesart, Geschlecht und Altersgruppe und belegt **jeden Fall
mit einem Quellensatz**.

**Live:** https://zopyx.github.io/operntod/

## Was drin ist

234 Todesfälle aus 206 Opern von 83 Komponisten (Uraufführungen 1607–2023).

| Todesart | Fälle |
|---|---|
| Mord / Tötung | 98 |
| Suizid | 48 |
| Natürlicher Tod | 36 |
| Hinrichtung | 19 |
| Übernatürlich | 11 |
| Unfall / Katastrophe | 11 |
| Unklar / strittig | 11 |

Der Datensatz hat **zwei Schichten**:

1. **104 Fälle aus 77 Werken** wurden einzeln aus Wikipedia-Artikeln
   herausgeschnitten und Satz für Satz geprüft (deutsch/englisch, teils
   italienisch/französisch). Hier ist der Beleg ein wörtliches Zitat aus dem
   Handlungsteil.
2. **130 weitere Werke** stammen aus einer kuratierten Operntod-Liste mit
   Programmheften und Werkseiten von Opernhäusern als Quelle. Die dort
   verwendeten 46 Todesarten wurden in `scripts/import_csv.py` auf dieselben
   sieben Klassen abgebildet; die Zuordnung ist dokumentiert und im Feld
   `rawCause` nachvollziehbar.

Von den 154 geprüften Wikipedia-Kandidaten der ersten Schicht wurden 50
verworfen, weil die Quelle den Tod der Figur nicht belegt. Diese Verwerfungen
sind Teil der Methode, nicht ein Schönheitsfehler: lieber weniger Fälle als
erfundene Belege.

Sechs Fälle sind als **vor der Handlung** markiert (Figur stirbt in der
Vorgeschichte, etwa Gianni Schicchis Buoso Donati oder Orfeos Euridice). Sie
sind in Tabelle und Filter sichtbar gekennzeichnet, weil sie für Fragen nach
Todesarten auf offener Bühne nicht dasselbe Gewicht haben.

## Belastbarkeit und Grenzen

- **Jeder Fall hat einen Belegsatz plus Quellen-URL.** In der Wikipedia-Schicht
  schneidet das Skript den Satz aus dem Artikeltext aus – ein Beleg kann dort
  nicht erfunden werden. In der CSV-Schicht ist der Satz die Inhaltsangabe der
  jeweiligen Opernhaus- oder Fachquelle.
- **Altersgruppen** werden nur gesetzt, wenn der Text sie hergibt (z. B.
  „fünfzehn Jahre“ bei Cio-Cio-San, die „alte Gräfin“ in *Pique Dame*).
  Bei 225 von 234 Fällen ist das Alter nicht bestimmbar – das steht so in der
  Auswertung, statt eine Zahl zu schätzen.
- **Vier Fälle ohne Geschlechtszuordnung** (Gruppenereignisse wie das Massaker
  der Sizilianischen Vesper oder ein Säugling) werden als „ohne Zuordnung“
  geführt und nicht in die Geschlechteranteile eingerechnet.
- **Der Korpus ist kuratiert, keine Zufallsstichprobe.** Die Epochen sind
  ungleich besetzt (Romantik 125, Klassik 6) – ein Artefakt der Quellenlage.
  Epochenvergleiche zeigen Tendenzen innerhalb dieses Korpus.
- **Nicht gezählt:** namenlose Massenopfer und bloß angedrohte Tode.
  Vorgeschichte-Fälle sind gezählt, aber markiert.

## Warum (noch) keine 250 Opern

Mit der CSV-Schicht steht der Korpus bei **206 Opern**; es fehlen 43. Die
Wikipedia-Schicht allein ist ausgeschöpft. Belastbare Zahlen:

- 90 weitere Opern/Figuren aus dem Repertoire geprüft (Barock bis Gegenwart),
  davon rund 15 % mit einem Satz, der den Tod der Figur wirklich belegt.
  Der Rest scheitert nicht an der Oper, sondern an der Quelle: Bei Nischenopern
  besteht der Artikel aus Werkdaten, Besetzung und Rezeption — ohne Handlung.
- Der Massenabruf über die MediaWiki-API (`prop=extracts` mit 20 Titeln pro
  Request) liefert leere Texte; ein Import tausender Artikel in einem Zug ist
  damit nicht möglich.
- Wikidata hat für Opernfiguren keine brauchbare Todesursache
  (`P1441` + `P509` ergab 0 Treffer); der Endpoint war zudem im Ausfallmodus
  auf 1 Request/Minute gedrosselt.

Für die letzten 43 Werke braucht es einen anderen Textkorpus: Libretti
(IMSLP, Wikisource) oder Opernführer-Synopsen. Das ist ein eigener
Arbeitsschritt — die Prüfregel bleibt dieselbe: kein Fall ohne Belegsatz.

## Aufbau

```
data/cases_raw.json         kuratierte Kandidaten (Oper, Figur, Todesart, ...)
data/cases_csv.json         zweite Schicht: 130 Werke, angereichert und gemappt
scripts/import_csv.py       CSV -> cases_csv.json (Jahr, Geschlecht, Klassen-Mapping)
data/manual_evidence.json   je Fall ein Textfragment, aus dem der Belegsatz stammt
data/manual_resolved.json   aufgelöste, verifizierte Belegsätze + Quellen-URLs
scripts/wikilib.py          Wikipedia-Abruf, Cache, Satzextraktion
scripts/resolve_manual.py   Fragmente -> vollständige Sätze (prüft Existenz im Artikel)
scripts/build_data.py       baut site/data.js + docs/ und gibt den Qualitätsreport aus
scripts/serve.py            lokaler Server (127.0.0.1:8787)
site/                       Quelle: index.html, style.css, app.js
docs/                       veröffentlichter Build (GitHub Pages)
```

## Bauen

```bash
python3 scripts/resolve_manual.py
python3 scripts/build_data.py
python3 scripts/serve.py        # http://127.0.0.1:8787/
```

## Lizenzen

- **Code** (`scripts/`, `site/app.js`, `site/style.css`, `site/index.html`): MIT,
  siehe `LICENSE`.
- **Zitierte Belegsätze und Inhaltsangaben** stammen aus Wikipedia und stehen
  unter [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Die
  Quell-URL jedes Zitats ist im Datensatz (`data/manual_resolved.json`) und in
  der Oberfläche verlinkt. Kurze Auszüge werden hier zur Belegdokumentation
  zitiert.
- **Kuratierte Metadaten** (Oper, Figur, Todesart, Geschlecht, Altersgruppe):
  eigene Zusammenstellung, ebenfalls CC BY-SA 4.0.
