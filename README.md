# Operntod – interaktiver Explorer

Wer stirbt in der Oper, woran – und wie verschiebt sich das über die Epochen?
Dieser Explorer zählt namentliche Todesfälle aus 58 Opern, filtert und vergleicht
sie nach Epoche, Todesart, Geschlecht und Altersgruppe und belegt **jeden Fall
mit einem wörtlichen Satz aus der Quelle**.

**Live:** https://ajung.github.io/operntod/

## Was drin ist

89 belegte Todesfälle aus 66 Opern von 35 Komponisten (Uraufführungen 1643–2000).

| Todesart | Fälle |
|---|---|
| Mord / Tötung | 36 |
| Suizid | 20 |
| Natürlicher Tod | 18 |
| Hinrichtung | 9 |
| Übernatürlich | 3 |
| Unfall / Katastrophe | 2 |
| Unklar / strittig | 1 |

140 Fälle wurden geprüft, 51 verworfen, weil die herangezogene Quelle den Tod
der Figur nicht belegt. Diese Verwerfungen sind Teil der Methode, nicht ein
Schönheitsfehler: lieber weniger Fälle als erfundene Belege.

## Belastbarkeit und Grenzen

- **Jeder Fall hat einen wörtlichen Belegsatz** aus dem verlinkten
  Wikipedia-Artikel (deutsch oder englisch). Das Skript schneidet den Satz aus
  dem Artikeltext aus; ein Beleg kann also nicht erfunden werden.
- **Altersgruppen** werden nur gesetzt, wenn der Text sie hergibt (z. B.
  „fünfzehn Jahre“ bei Cio-Cio-San, die „alte Gräfin“ in *Pique Dame*).
  Bei 80 von 89 Fällen ist das Alter nicht bestimmbar – das steht so in der
  Auswertung, statt eine Zahl zu schätzen.
- **Der Korpus ist kuratiert, keine Zufallsstichprobe.** Die Epochen sind
  ungleich besetzt (Romantik 57, Barock 3) – ein Artefakt der Quellenlage.
  Epochenvergleiche zeigen Tendenzen innerhalb dieses Korpus.
- **Nicht gezählt:** Tode vor Handlungsbeginn, namenlose Massenopfer,
  bloß angedrohte Tode.

## Warum (noch) keine 250 Opern

Der Korpus ist mit Wikipedia als alleiniger Quelle weitgehend ausgeschöpft.
Belastbare Zahlen aus dem Erweiterungsversuch:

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

Für 250 Werke braucht es daher einen anderen Textkorpus: Libretti
(IMSLP, Wikisource) oder Opernführer-Synopsen. Das ist ein eigener
Arbeitsschritt — die Prüfregel bleibt dieselbe: kein Fall ohne wörtlichen Beleg.

## Aufbau

```
data/cases_raw.json         kuratierte Kandidaten (Oper, Figur, Todesart, ...)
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
