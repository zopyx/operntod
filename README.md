# Operntod – interaktiver Explorer

Wer stirbt in der Oper, woran – und wie verschiebt sich das über die Epochen?
Dieser Explorer zählt namentliche Todesfälle aus 1.265 Opern, filtert und vergleicht
sie nach Epoche, Todesart, Gattung, Geschlecht und Altersgruppe und belegt **jeden Fall
mit einem Quellensatz**.

**Live:** https://zopyx.github.io/operntod/

## Was drin ist

1.456 Todesfälle aus 1.265 Opern von 718 Komponisten (Uraufführungen 1597–2025).

| Todesart | Fälle |
|---|---|
| Mord / Tötung | 686 |
| Suizid | 243 |
| Unklar / strittig | 195 |
| Natürlicher Tod | 124 |
| Hinrichtung | 91 |
| Unfall / Katastrophe | 68 |
| Übernatürlich | 40 |

Der Datensatz hat **drei Schichten**:

1. **104 Fälle aus 77 Werken** wurden einzeln aus Wikipedia-Artikeln
   herausgeschnitten und Satz für Satz geprüft (deutsch/englisch, teils
   italienisch/französisch). Hier ist der Beleg ein wörtliches Zitat aus dem
   Handlungsteil.
2. **130 weitere Werke** stammen aus einer kuratierten Operntod-Liste mit
   Programmheften und Werkseiten von Opernhäusern als Quelle. Die dort
   verwendeten 46 Todesarten wurden in `scripts/import_csv.py` auf dieselben
   sieben Klassen abgebildet; die Zuordnung ist dokumentiert und im Feld
   `rawCause` nachvollziehbar.
3. **987 Fälle aus 880 weiteren Werken** stammen aus einem Volltext-Durchgang
   über die deutsch- und englischsprachige Wikipedia. 2.633 deutsche und 5.655
   englische Opernartikel wurden nach Todesstellen durchsucht, die Fundstellen
   von Subagenten klassifiziert und jedes Zitat maschinell gegen den Artikeltext
   geprüft. 466 Fälle belegen deutschsprachige Artikel, 521 englischsprachige.
4. **243 Fälle aus 243 weiteren Werken** stammen aus 40 weiteren
   Sprachversionen (it, fr, es, pt, nl, ru, cs, sv, ro, sr, sl, vi, ar, fa …).
   5.525 Werke wurden dort gesichtet, 604 hatten eine belegbare Todesstelle,
   231 bestanden die Prüfung. Die Zitate stehen in der Originalsprache, die
   Beschreibung auf Deutsch.

Von den 154 geprüften Wikipedia-Kandidaten der ersten Schicht wurden 50
verworfen, weil die Quelle den Tod der Figur nicht belegt. In der dritten
Schicht wurden 581 der 1.568 eingereichten Fälle verworfen (darunter 311
Nicht-Opern, 106 Artikel ohne Operngenre, 58 Dubletten, 53 Zitate ohne
Todes-Stichwort), in der vierten 143 von 379 (63 Dubletten, 33 Zitate ohne
Todes-Stichwort). Diese Verwerfungen sind Teil der Methode, nicht ein
Schönheitsfehler: lieber weniger Fälle als erfundene Belege.

235 Fälle sind als **vor der Handlung** markiert (Figur stirbt in der
Vorgeschichte, etwa Gianni Schicchis Buoso Donati oder Orfeos Euridice). Sie
sind in Tabelle und Filter sichtbar gekennzeichnet, weil sie für Fragen nach
Todesarten auf offener Bühne nicht dasselbe Gewicht haben.

## Oberfläche

- **Hell/Dunkel** über den Schalter in der Kopfzeile. Die Wahl liegt in
  `localStorage`, ohne Wahl entscheidet `prefers-color-scheme`; die Farben sind
  CSS-Variablen, damit auch die Grafiken mitwechseln.
- **Suche nach Titel und Komponist** im Filterband: beide Felder filtern
  Register und Werke-Verzeichnis gleichzeitig, die Vorschlagslisten zeigen
  Fallzahlen bzw. Komponist und Uraufführungsjahr.
- **Opernführer als fünfte Schicht**: Project Gutenberg (Upton 1886, Annesley
  1910, Kobbé 1919, Uptons Light Operas 1902). 417 Werkabschnitte, 230
  Todesfenster, davon 168 mit eindeutiger Werkzuordnung. Ertrag: **7 Fälle** —
  die Führer beschreiben denselben Kanon (74 Vorschläge waren Dubletten zum
  Bestand), und viele Sätze nennen den Toten nur als „her"/„his daughter".
- **Gattungsfilter**: Oper, Operette, Zarzuela, Singspiel, Musical. Bislang
  ist genau ein Operettenfall belegt — Operetten und Musicals lassen selten
  namentliche Figuren sterben; die Gattungserweiterung (1.800 Artikel aus
  Operetten- und Musical-Kategorien) brachte nur zwei Fälle.
- **Werke-Verzeichnis** unterhalb der Statistik: jede Oper mit Jahr, Komponist,
  Zahl der Toten und farbigen Todesarten, sortierbar alphabetisch, nach
  Komponist oder Jahrzehnt; ein Klick öffnet den Fall.
- **Vollständiges Verzeichnis**: Umschalter „alle Werke“ lädt `catalog.js` nach
  und zeigt alle 12.742 Opern, die in den 40 Sprachversionen einen Artikel
  haben — auch die 11.491 ohne belegten Todesfall. Sie sind blass und nicht
  klickbar; die Zahl der Fälle bleibt an die Belegprüfung gebunden.

## Belastbarkeit und Grenzen

- **Jeder Fall hat einen Belegsatz plus Quellen-URL.** In der Wikipedia-Schicht
  schneidet das Skript den Satz aus dem Artikeltext aus – ein Beleg kann dort
  nicht erfunden werden. In der CSV-Schicht ist der Satz die Inhaltsangabe der
  jeweiligen Opernhaus- oder Fachquelle. In der dritten Schicht wird jedes
  Subagenten-Zitat maschinell als zeichengenaue Teilzeichenkette des
  Artikeltexts geprüft; Abweichungen fallen raus.
- **Altersgruppen** werden nur gesetzt, wenn der Text sie hergibt (z. B.
  „fünfzehn Jahre“ bei Cio-Cio-San, die „alte Gräfin“ in *Pique Dame*).
  Bei 1.434 von 1.456 Fällen ist das Alter nicht bestimmbar – das steht so in
  der Auswertung, statt eine Zahl zu schätzen.
- **20 Fälle ohne Geschlechtszuordnung** (Gruppenereignisse wie das Massaker
  der Sizilianischen Vesper oder ein Säugling) werden als „ohne Zuordnung“
  geführt und nicht in die Geschlechteranteile eingerechnet.
- **Der Korpus ist kuratiert, keine Zufallsstichprobe.** Die Epochen sind
  ungleich besetzt (Romantik 498, Gegenwart 451, Moderne 274, Barock 139, Klassik 85)
  – ein Artefakt der Quellenlage. Epochenvergleiche zeigen Tendenzen innerhalb
  dieses Korpus.
- **Ein Fall je Werk, höchstens zwei.** Die Volltext-Recherche erfasst pro Oper
  den zentralen Tod (bei zwei gleich gewichtigen Toden beide). Der Datensatz
  zählt damit Figuren, nicht jede Leiche einer Oper.
- **Nicht gezählt:** namenlose Massenopfer und bloß angedrohte Tode.
  Vorgeschichte-Fälle sind gezählt, aber markiert.

## Wie die dritte Schicht entstand

Die erste und zweite Schicht waren bei 206 Opern erschöpft. Für die dritte
wurde der Quellenbegriff ausgeweitet: nicht mehr einzelne Kandidaten, sondern
der gesamte Opernbestand der Wikipedia.

1. **Roster.** Alle Artikel aus `Kategorie:Operntitel` (2.796) und aus dem
   englischen Kategorienbaum `Category:Operas` (5.655). Der englische Baum
   enthält auch Streuung (Fernsehserien, Romane, Stummfilme); das wird erst
   bei der Prüfung aussortiert.
2. **Screening.** Die Artikel werden als Volltext geladen, Handlungsabschnitte
   extrahiert und mit einem Todesvokabular (stirbt, ermordet, Suizid,
   hingerichtet, dies, killed, suicide …) nach Fundstellen durchsucht. Übrig
   blieben 2.807 Artikel mit Todesstellen.
3. **Klassifikation.** 113 Batches zu je 25 Artikeln gingen an Subagenten. Sie
   bestimmten Figur, Geschlecht, Todesart, Altersgruppe und ob der Tod vor der
   Handlung liegt, und kopierten ein wörtliches Zitat. Kein Wissen von außen,
   kein Fall ohne Namen im Zitat.
4. **Maschinelle Prüfung.** `scripts/research_merge.py` prüft für jeden Fall:
   Das Zitat muss im geparsten Artikeltext vorkommen, die Figur im Zitat
   genannt sein, ein Todes-Stichwort enthalten sein, das Werk ein Operngenre
   nennen und ein plausibles Uraufführungsjahr haben. Außerdem werden Dubletten
   gegen den Altbestand entfernt (58 Fälle) und Opernnamen vereinheitlicht.

Die Rohdaten (Wikitext-Caches, Batches, Subagenten-Antworten) sind aus
Wikipedia reproduzierbar und werden nicht versioniert; im Repo liegen Roster,
Skripte, der geprüfte Datensatz (`data/research/cases_research.json`) und die
Verwurfsliste (`data/research/rejects.json`).

## Wie die vierte Schicht entstand

Nach 880 neuen Werken aus de/en war die dortige Wikipedia erschöpft. Die vierte
Schicht geht über 40 Sprachversionen:

1. **Roster je Sprache.** Kategorienbaum der Opern-Kategorien in it, fr, es, pt,
   nl, ru, cs, sv, ro, sr, sl, uk, bg, el, no, is, gl, eu, et, lt, lv, id, vi,
   ar, fa, ka, az, hy, nn, ca, fi, da, he, hu, ja, ko, tr, zh (BFS, Tiefe 3).
2. **QID-Abgleich.** Jede Seite wird über ihre Wikidata-ID gegen den bestehenden
   Korpus geprüft. Dadurch zählt jede Oper genau einmal, auch wenn sie in
   mehreren Sprachversionen steht.
3. **Metadaten aus Wikidata.** Uraufführungsjahr (P1191, ersatzweise P571/P577)
   und Komponist:in (P86). Fehlt das Jahr, wird es aus der Einleitung ergänzt.
4. **Screening mit sprachspezifischem Todesvokabular** — 30 Regexe von
   „muore/ucciso“ über „умирает/убит“ bis „یموت/قتل“ und „死ぬ/殺害“.
5. **Klassifikation und Prüfung** wie in der dritten Schicht: 25 Artikel je
   Batch, jedes Zitat zeichengenau gegen den Artikeltext, Figur im Zitat
   (inklusive flektierter Formen), Todes-Stichwort in der Zitatsprache.

Von 5.525 gesichteten Werken blieben 604 mit belegbarer Todesstelle; 348 wurden
eingereicht, 243 bestanden. Die übrigen scheiterten an fehlendem Operngenre,
fehlender Todesstelle oder fehlenden Metadaten — nicht an der Prüfung.

## Was weiter fehlt

Der Korpus steht bei 1.265 Opern mit belegtem Tod; das vollständige
Werkverzeichnis umfasst 12.742 Artikel-Werke, davon 5.550 mit Jahr und
Komponist. Das Ziel „noch 1.000“ ist aus Wikipedia nicht
erreichbar: Nach 2.633 deutschen, 5.655 englischen und 5.525 anderssprachigen
Artikeln ist der Bestand mit belegbaren Todesstellen ausgeschöpft. Die
verbleibenden Kandidaten scheitern an der Quelle, nicht an der Prüfung: 2.491
Artikel ohne Operngenre im Kopf, 1.775 ohne Todesstelle, rund 900 Opern mit
Todesstelle, aber ohne Uraufführungsjahr oder Komponist:in in Wikidata.

Der nächste Schritt ist ein anderer Textkorpus: Libretti (IMSLP, Wikisource)
oder Opernführer-Synopsen mit ausformulierten Inhaltsangaben. Die Prüfregel
bleibt dieselbe — kein Fall ohne Belegsatz.

## Aufbau

```
data/cases_raw.json             kuratierte Kandidaten (Oper, Figur, Todesart, ...)
data/cases_csv.json             zweite Schicht: 130 Werke, angereichert und gemappt
data/research/roster.json       Kandidaten aus Kategorie:Operntitel
data/research/en_roster.json    Kandidaten aus Category:Operas
data/research/cases_research.json  dritte Schicht: geprüfte Fälle mit Zitat
data/research/rejects.json      Verwurfsliste der dritten Schicht mit Gründen
data/research/cases_ml.json     vierte Schicht: mehrsprachige Fälle
data/research/rejects_ml.json   Verwurfsliste der vierten Schicht
data/research/ml/               Roster, Batches und Auftrag der Sprachschicht
data/research/INSTRUCTIONS.md   Auftrag an die Subagenten
scripts/import_csv.py           CSV -> cases_csv.json (Jahr, Geschlecht, Mapping)
data/manual_evidence.json       je Fall ein Textfragment, aus dem der Belegsatz stammt
data/manual_resolved.json       aufgelöste, verifizierte Belegsätze + Quellen-URLs
scripts/wikilib.py              Wikipedia-Abruf, Cache, Satzextraktion
scripts/resolve_manual.py       Fragmente -> vollständige Sätze (prüft Existenz im Artikel)
scripts/research_roster.py      Kategorie:Operntitel -> Roster
scripts/research_roster_en.py   Category:Operas -> Roster (BFS)
scripts/research_fetch.py       Wikitext + Wikidata-Metadaten (deutsch)
scripts/research_fetch_en.py    englische Fassungen deutscher Opern
scripts/research_en_extra.py    englische Opern ohne deutsches Pendant
scripts/research_wd_extra.py    Wikidata-Nachlese (Genre Oper)
scripts/research_parse.py       Wikitext -> Handlung + Todesstellen
scripts/research_batches.py     Excerpts -> Subagenten-Batches
scripts/research_batches2.py    Nachzügler-Batches
scripts/research_merge.py       Subagenten-Antworten prüfen -> cases_research.json
scripts/research_rescreen.py    zweiter Screening-Durchgang (breiteres Vokabular)
scripts/research_rescreen_full.py  Volltext-Screening ohne Handlungsabschnitt
scripts/research_ml_roster.py   Roster je Sprachversion (17 Sprachen)
scripts/research_ml_roster2.py  zweite Runde (weitere 23 Sprachen)
scripts/research_ml_fetch.py    Wikitext je Sprache (Special:Export)
scripts/research_ml_wd.py       Uraufführungsjahr + Komponist aus Wikidata
scripts/research_ml_lang.py     Todesvokabular und Genre-Muster je Sprache
scripts/research_ml_screen.py   Screening + Excerpts der Sprachschicht
scripts/research_ml_batches.py  Batches der Sprachschicht
scripts/research_merge_ml.py    Prüfung -> cases_ml.json
scripts/build_catalog.py        baut site/catalog.js (alle Werke, Wikidata-Metadaten)
scripts/build_data.py           baut site/data.js + docs/ und gibt den Qualitätsreport aus
scripts/serve.py                lokaler Server (127.0.0.1:8787)
site/                           Quelle: index.html, style.css, app.js
site/catalog.js                 vollständiges Werkverzeichnis (12.742 Werke, ~1,8 MB, lazy)
docs/                           veröffentlichter Build (GitHub Pages)
```

## Bauen

```bash
python3 scripts/resolve_manual.py
python3 scripts/research_merge.py
python3 scripts/research_merge_ml.py
python3 scripts/build_catalog.py
python3 scripts/build_data.py
python3 scripts/serve.py        # http://127.0.0.1:8787/
```

## Lizenzen

- **Code** (`scripts/`, `site/app.js`, `site/style.css`, `site/index.html`): MIT,
  siehe `LICENSE`.
- **Zitierte Belegsätze und Inhaltsangaben** stammen aus Wikipedia und stehen
  unter [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Die
  Quell-URL jedes Zitats ist im Datensatz (`data/manual_resolved.json`,
  `data/research/cases_research.json`) und in der Oberfläche verlinkt. Kurze
  Auszüge werden hier zur Belegdokumentation zitiert.
- **Kuratierte Metadaten** (Oper, Figur, Todesart, Geschlecht, Altersgruppe):
  eigene Zusammenstellung, ebenfalls CC BY-SA 4.0.
