# Operntod – interaktiver Explorer

Wer stirbt in der Oper, woran – und wie verschiebt sich das über die Epochen?
Dieser Explorer zählt namentliche Todesfälle aus 1.030 Opern, filtert und vergleicht
sie nach Epoche, Todesart, Geschlecht und Altersgruppe und belegt **jeden Fall
mit einem Quellensatz**.

**Live:** https://zopyx.github.io/operntod/

## Was drin ist

1.217 Todesfälle aus 1.030 Opern von 584 Komponisten (Uraufführungen 1607–2023).

| Todesart | Fälle |
|---|---|
| Mord / Tötung | 564 |
| Suizid | 213 |
| Unklar / strittig | 154 |
| Natürlicher Tod | 113 |
| Hinrichtung | 75 |
| Unfall / Katastrophe | 60 |
| Übernatürlich | 38 |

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
3. **983 Fälle aus 876 weiteren Werken** stammen aus einem Volltext-Durchgang
   über die deutsch- und englischsprachige Wikipedia. 2.633 deutsche und 5.655
   englische Opernartikel wurden nach Todesstellen durchsucht, die Fundstellen
   von Subagenten klassifiziert und jedes Zitat maschinell gegen den Artikeltext
   geprüft. 464 Fälle belegen deutschsprachige Artikel, 519 englischsprachige.

Von den 154 geprüften Wikipedia-Kandidaten der ersten Schicht wurden 50
verworfen, weil die Quelle den Tod der Figur nicht belegt. In der dritten
Schicht wurden 585 der 1.568 eingereichten Fälle verworfen (darunter 311
Nicht-Opern, 106 Artikel ohne Operngenre, 58 Dubletten, 53 Zitate ohne
Todes-Stichwort). Diese Verwerfungen sind Teil der Methode, nicht ein
Schönheitsfehler: lieber weniger Fälle als erfundene Belege.

167 Fälle sind als **vor der Handlung** markiert (Figur stirbt in der
Vorgeschichte, etwa Gianni Schicchis Buoso Donati oder Orfeos Euridice). Sie
sind in Tabelle und Filter sichtbar gekennzeichnet, weil sie für Fragen nach
Todesarten auf offener Bühne nicht dasselbe Gewicht haben.

## Belastbarkeit und Grenzen

- **Jeder Fall hat einen Belegsatz plus Quellen-URL.** In der Wikipedia-Schicht
  schneidet das Skript den Satz aus dem Artikeltext aus – ein Beleg kann dort
  nicht erfunden werden. In der CSV-Schicht ist der Satz die Inhaltsangabe der
  jeweiligen Opernhaus- oder Fachquelle. In der dritten Schicht wird jedes
  Subagenten-Zitat maschinell als zeichengenaue Teilzeichenkette des
  Artikeltexts geprüft; Abweichungen fallen raus.
- **Altersgruppen** werden nur gesetzt, wenn der Text sie hergibt (z. B.
  „fünfzehn Jahre“ bei Cio-Cio-San, die „alte Gräfin“ in *Pique Dame*).
  Bei 1.198 von 1.217 Fällen ist das Alter nicht bestimmbar – das steht so in
  der Auswertung, statt eine Zahl zu schätzen.
- **20 Fälle ohne Geschlechtszuordnung** (Gruppenereignisse wie das Massaker
  der Sizilianischen Vesper oder ein Säugling) werden als „ohne Zuordnung“
  geführt und nicht in die Geschlechteranteile eingerechnet.
- **Der Korpus ist kuratiert, keine Zufallsstichprobe.** Die Epochen sind
  ungleich besetzt (Romantik 388, Gegenwart 400, Barock 128, Klassik 70)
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

## Was weiter fehlt

Die Wikipedia-Schicht ist mit 876 neuen Werken ausgeschöpft. Für die volle
Tausend fehlen rund 120 Opern, für die es in de/en Wikipedia keinen Artikel mit
belegbarer Todesstelle gibt. Der nächste Schritt ist ein anderer Textkorpus:
Libretti (IMSLP, Wikisource) oder Opernführer-Synopsen. Die Prüfregel bleibt
dieselbe — kein Fall ohne Belegsatz.

## Aufbau

```
data/cases_raw.json             kuratierte Kandidaten (Oper, Figur, Todesart, ...)
data/cases_csv.json             zweite Schicht: 130 Werke, angereichert und gemappt
data/research/roster.json       Kandidaten aus Kategorie:Operntitel
data/research/en_roster.json    Kandidaten aus Category:Operas
data/research/cases_research.json  dritte Schicht: geprüfte Fälle mit Zitat
data/research/rejects.json      Verwurfsliste der dritten Schicht mit Gründen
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
scripts/build_data.py           baut site/data.js + docs/ und gibt den Qualitätsreport aus
scripts/serve.py                lokaler Server (127.0.0.1:8787)
site/                           Quelle: index.html, style.css, app.js
docs/                           veröffentlichter Build (GitHub Pages)
```

## Bauen

```bash
python3 scripts/resolve_manual.py
python3 scripts/research_merge.py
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
