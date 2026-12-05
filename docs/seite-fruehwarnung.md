# Seitenfeld `argus.fruehwarnung` (Morgenbericht)

Stand: 05.12.2026. Design und Layout der Seite bleiben. Neu ist ein Abschnitt **„Was sich anbahnt“ ganz oben**. Er nutzt nur die vorhandenen Bausteine (Abschnitt, Tabelle, Status).
Quelle der Daten: `data.json` → `fruehwarnung`. Der Mainstream-Abgleich steht **nur als ja/nein je Szenario** auf der Seite, ohne eigenen Block.

```ts
type Fruehwarnung = {
  stand: string;                       // "05.12.2026, 14:00 Uhr"
  methode: string;                     // "regelbasiert, ohne KI (signale.py)"
  modelle: string[];                   // z. B. ["qwen3:14b"]; leer = keine Szenarien vom Modell heute
  szenarien_status: string;            // z. B. "OK (3 geprüft, 1 verworfen, 812 s)" oder "DEAKTIVIERT …"
  szenarien: {
    id: string; titel: string; kurz: string;
    status: "vorgeschlagen" | "stärker" | "schwächer";
    wahrscheinlichkeit: "niedrig" | "mittel" | "hoch";
    horizont: "Tage" | "Wochen" | "Monate";
    ausloeser: string[];
    indikatoren: { text: string; stand: string }[];   // "offen" | "eingetroffen (Vorschlag)"
    widerlegtWenn: string;
    mainstream: "ja" | "nein";                         // steht schon im Mainstream?
    belege: { titel: string; quelle: string; klasse: string; url: string }[];
    seit: string; eingetretenVorschlag: boolean;
  }[];
  fruehsignale: {                      // Top 10 ohne KI; auf der Seite die ersten 5 als Tabelle
    id: string; titel: string; score: number; grund: string;
    mainstream: "ja" | "teilweise" | "nein"; einseitig: boolean;
    klassen_name: string[]; regionen: string[];
    belege: { titel: string; quelle: string; klasse: string; url: string; zeit?: string }[];
  }[];
  gedaechtnis: { id: string; titel: string; vorher: string; jetzt: string; grund: string }[];
  zurBestaetigung: { id: string; titel: string; grund: string }[];  // "eingetreten?" – nur Martin bestätigt
  eingeholt: { id: string; titel: string; erstmals: string; vorlauf_tage: number }[];
  quellenlage: { feedsOk: number; feedsGesamt: number; nischeFeedsMitMeldungen: number;
                 meldungen24h: number; verlaufTage: number; basis: string; telegramBeitraege: number };
};
```

**Reihenfolge auf der Seite:**
1. **Was sich anbahnt:** Szenarien als Abschnitte. Je Szenario: Titel, Status, Wahrscheinlichkeit, Horizont, „Steht schon im Mainstream: ja/nein“, Kurztext, Auslöser, Indikatoren mit Stand, „Widerlegt, wenn …“, Belege als Links. Gibt es keine Szenarien, folgt direkt der nächste Punkt mit dem Hinweis aus `szenarien_status`.
2. **Frühsignale:** Tabelle mit Titel (Link), Grund, Klassen, Mainstream (ja/teilweise/nein) und „einseitig“.
3. **Gedächtnis:** nur Änderungen seit gestern, dazu `zurBestaetigung` als Frage an Martin.
4. **Lage, Brennpunkte, Märkte:** wie bisher.

**„Eingetreten“ bestätigen:** in `szenarien.json` beim Szenario `"eingetreten_bestaetigt": "JJJJ-MM-TT"` eintragen (oder `"verworfen_bestaetigt"`); der nächste Lauf übernimmt es.

Die Seite wird erst nach dem Merge umgestellt. Vorher fehlt das Feld in `data.json` auf `main`, die Seite bliebe also ohnehin unverändert.
