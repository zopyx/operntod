# Auftrag: Todesfälle in Opern-Auszügen klassifizieren (mehrsprachig)

Du bekommst eine JSON-Datei mit bis zu 25 Artikeln. Jeder Eintrag hat:

- `id` — Wikidata-QID (unverändert übernehmen)
- `opera`, `composer`, `premiere` — Metadaten (nicht ändern)
- `source` — Artikel-URL
- `lang` — Sprache des Artikels (`it`, `fr`, `es`, `pt`, `nl`, `ru`, `pl`, `cs`, `sv`, `hu`, `ja`, `zh`, `ko`, `he`, `tr`, `ca`, `fi`, `da`)
- `text` — Auszug: Einleitung plus die Passagen mit Todesstellen

## Aufgabe

Finde **namentliche Todesfälle von Figuren des Werks** im Text. Pro Artikel
höchstens zwei Fälle — die beiden wichtigsten. Der zentrale Tod der Oper hat
Vorrang.

## Ausgabe

Schreibe **eine** JSON-Datei an den im Auftrag genannten Pfad:

```json
{
  "batch": 1,
  "cases": [
    {
      "id": "Q123",
      "figure": "Figurname",
      "sex": "m",
      "cause": "mord",
      "detail": "Kurzbeschreibung auf Deutsch, höchstens 120 Zeichen",
      "age": "?",
      "vorgeschichte": false,
      "quote": "wörtlicher Satz aus text, in der Originalsprache",
      "quote2": null
    }
  ],
  "skipped": [{"id": "Q456", "reason": "kein namentlicher Tod im Auszug"}]
}
```

Jede `id` aus der Eingabe muss entweder in `cases` oder in `skipped` stehen.

## Feldregeln

- `sex`: `m`, `w` oder `x` (x nur bei Gruppen/Wesen ohne Geschlecht).
- `cause`, genau einer von:
  - `mord` — Tötung durch eine andere Figur, Mord, Giftmord, Kriegshandlung
  - `suizid` — Selbsttötung
  - `hinrichtung` — staatliche/richterliche Hinrichtung, Exekution
  - `natur` — Krankheit, Alter, Siechtum, Tod in der Geburt
  - `unfall` — Unfall, Katastrophe, Schlangenbiss, Ertrinken ohne Absicht
  - `uebernatuerlich` — Tod durch Götter, Magie, Fluch, Höllenmächte
  - `unklar` — der Text nennt den Tod, aber keine Ursache
- `age`: `"<25"`, `"25-59"`, `"60+"` oder `"?"`. Nur setzen, wenn der Text das
  Alter ausdrücklich nennt oder klar ableitbar ist (z. B. „vierjährig“). Nie raten.
- `vorgeschichte`: `true`, wenn die Figur schon vor Beginn der Handlung tot ist
  oder der Tod nur berichtet wird, ohne auf der Bühne zu geschehen.
- `detail`: Deutsch, knapp, keine Interpretation. Beispiel:
  „Wird von ihrem Bruder mit dem Dolch erstochen“.
- `quote`: **zeichengenaue Kopie** aus `text` (Originalsprache, nicht übersetzen).
  Ein bis zwei Sätze, höchstens 400 Zeichen. Der Figurenname muss im Zitat
  vorkommen. Keine Auslassungen, keine Korrekturen, keine typografischen
  Ersatzzeichen. Wenn du zwei Belegsätze brauchst: `quote` und `quote2`.
- `quote2`: optional, gleiche Regeln, sonst `null`.

## Was nicht zählt

- Tod des Komponisten, des Librettisten, einer historischen Person außerhalb des
  Werks (Rezeptionsgeschichte, Produktionsnotizen).
- Angst vor dem Tod, Todesdrohung, Scheintod, „die Oper starb“ als Metapher.
- Namenlose Opfer („ein Soldat“, „das Volk“) — nur Figuren mit Eigennamen.
- Figuren, die nur verschwinden, ohne dass der Text den Tod nennt.

## Sprache

Das Zitat bleibt in der Sprache des Artikels. Alles andere (detail, reason)
auf Deutsch. Wenn der Auszug den Tod nur unklar andeutet, nimm `unklar` und
schreibe das in `detail`; wenn gar kein Tod belegt ist: `skipped`.

Arbeite zügig in einem Durchgang. Prüfe vor dem Schreiben: jede `quote` ist
eine exakte Teilzeichenkette von `text`.
