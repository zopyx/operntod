# Recherche-Auftrag: Todesfälle in Opern

Du bekommst eine JSON-Datei mit 25 Einträgen. Jeder Eintrag:

- `id` — Kennung der Oper (unbedingt unverändert zurückgeben)
- `opera`, `composer`, `premiere` — Werkdaten
- `source` — die Wikipedia-URL, aus der der Text stammt
- `text` — Auszug aus dem Artikel: Intro plus Satzfenster rund um Todes-Stichworte.
  Der Auszug ist gegenüber dem Artikel gekürzt; `[…]` markiert Lücken.

## Aufgabe

Entscheide für jede Oper, ob der Auszug den Tod einer **namentlich genannten Figur**
belegt. Wenn ja: 1 Fall erfassen (maximal 2, wenn zwei Tode gleich zentral sind).
Wenn nein: keinen Fall, sondern einen Skip-Eintrag mit kurzem Grund.

## Felder je Fall

| Feld | Inhalt |
|---|---|
| `id` | exakt die `id` des Eintrags |
| `figure` | Figurenname wie im Text |
| `sex` | `m`, `w` oder `x` (x = Gruppe/unklar) |
| `cause` | `mord` \| `suizid` \| `hinrichtung` \| `natur` \| `unfall` \| `uebernatuerlich` \| `unklar` |
| `detail` | kurze deutsche Beschreibung, max. 120 Zeichen |
| `age` | `<25` \| `25-59` \| `60+` \| `?` — nur wenn der Text ein Alter nennt |
| `vorgeschichte` | `true`, wenn der Tod VOR der Handlung liegt oder nur berichtet wird (Geist, Vorgeschichte), sonst `false` |
| `quote` | 1–2 aufeinanderfolgende Sätze, **zeichengenau** aus `text` kopiert |
| `quote2` | optional ein zweiter wörtlicher Satz, sonst weglassen |

## Cause-Zuordnung

- `mord` — Tötung durch andere, auch Duell, Kriegseinwirkung, Gift durch andere
- `suizid` — Selbsttötung, auch freiwilliger Opfertod
- `hinrichtung` — staatlich/gerichtlich: Guillotine, Scheiterhaufen, Galgen, Erschießung
- `natur` — Krankheit, Alter, Schwindsucht, gebrochenes Herz, Erschöpfung
- `unfall` — Unfall, Katastrophe, Sturz, Feuer ohne Absicht, Schiffbruch
- `uebernatuerlich` — Fluch, Götter, Geist, Teufel, magischer Tod
- `unklar` — die Quelle lässt die Ursache offen

## Harte Regeln

1. **Kein Wissen von außen.** Nur was im gelieferten `text` steht. Nichts erfinden,
   nichts aus dem Gedächtnis ergänzen.
2. **`quote` muss eine exakte Teilzeichenkette von `text` sein.** Nicht umformulieren,
   keine Auslassungszeichen, keine eigenen Anführungszeichen ergänzen. Das wird
   maschinell geprüft; jede Abweichung fällt raus.
3. **Das Zitat muss die Figur nennen und den Tod belegen.** Wenn nur „er/sie stirbt“
   steht und kein Name fällt: keinen Fall erfassen.
4. **Kein Fall bei:** Scheintod, bloßer Morddrohung/Absicht, metaphorischem Tod,
   „wird für tot gehalten“, unklarem Ausgang.
5. `detail` ist eine eigene kurze Formulierung (kein Zitat).

## Ausgabe

Schreibe **nur** die Ergebnisdatei (Pfad steht im Auftrag) als JSON:

```json
{
  "batch": 4,
  "cases": [ { "id": "...", "figure": "...", "sex": "w", "cause": "mord",
               "detail": "...", "age": "?", "vorgeschichte": false,
               "quote": "..." } ],
  "skipped": [ { "id": "...", "reason": "kein Tod im Auszug" } ]
}
```

Jede `id` des Batches muss entweder in `cases` oder in `skipped` vorkommen.
Antworte am Ende mit genau einer Zeile: `batch 004: X Faelle, Y uebersprungen`.
