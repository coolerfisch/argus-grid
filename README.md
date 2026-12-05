# 🌐 ARGUS GRID // OSINT-Datensammler & Dashboard

![Typ](https://img.shields.io/badge/Typ-OSINT--Datensammler%20%2B%20Dashboard-38bdf8?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active%20OSINT%20Pipeline-22c55e?style=for-the-badge)
![LLM](https://img.shields.io/badge/LLM-optional%2C%20lokal%20via%20Ollama-a855f7?style=for-the-badge)
![Lage](https://img.shields.io/badge/Lage-regelbasiert%20(GDELT%2C%20M%C3%A4rkte)-eab308?style=for-the-badge)

**ARGUS GRID** sammelt einmal täglich Meldungen aus internationalen Nachrichten-, Behörden- und OSINT-Quellen. Die Auswertung läuft auf der Box ([`scripts/box_lauf.sh`](./scripts/box_lauf.sh)) und schreibt das Ergebnis als `data.json` ins Repository. Das öffentliche GitHub-Pages-Dashboard (`index.html`) entfällt, sobald das Repository privat ist (Gratis-Konto ohne Pages); der Morgenbericht ersetzt es.

## Was das Projekt heute tut

1. **Sammeln:** RSS-Feeds aus [`sources.py`](./sources.py) (derzeit 161 aktive Einträge), GDELT-2.0-Event-Rohexporte, Marktdaten (Yahoo Finance, EZB), militärisch markierte Luftfahrzeuge (adsb.lol, ergänzend OpenSky) sowie öffentliche Telegram-OSINT-Kanäle.
2. **Lageanalyse, regelbasiert und ohne KI** ([`lage.py`](./lage.py)):
   - **GDELT:** je Land die Konfliktereignisse (CAMEO-Root-Codes 18–20) der letzten 24 Stunden gegenüber dem 7-Tage-Mittel (Faktor, z-Wert), mittlerer Ton und Goldstein-Wert. Stichprobe: 24 von 96 Viertelstunden-Exporten je Tag (jeweils zur vollen Stunde).
   - **Märkte:** Brent, Gold, VIX, EUR/USD, US-Renditen 10 Jahre und 3 Monate (Tages- und 5-Tage-Änderung), EZB-Referenzkurs, Zinskurve.
   - **Militärflüge:** Anzahl militärisch markierter Luftfahrzeuge je Beobachtungsregion (Momentaufnahme). Zivile Flüge gelten nicht als Brennpunkt.
   - **Eskalationssignale nach festen Regeln** (`lage.REGELN`), **Lage-Index 0–100** und **Ampel** nach dokumentierter Formel (`lage.INDEX_REGELN`). DEFCON wird nicht verwendet.
   - **Verlauf:** `history.json` wird täglich fortgeschrieben (ein Eintrag je Berliner Datum, idempotent).
3. **Top 5 der Schlagzeilen:** Meldungen, die sich über möglichst viele unabhängige Quellen häufen (Wortüberschneidung der Titel).
4. **Einordnung durch ein lokales Open-Source-Modell (optional, auf der Box aktiv):** Das Modell bekommt **nur die Kennzahlen** und schreibt 150–250 Wörter. Die Ausgabe ist als „Einordnung (Modell …, automatisch)“ gekennzeichnet und wird verworfen, wenn sie Zahlen oder Länder enthält, die nicht in den Kennzahlen stehen. Bei Fehler oder Zeitüberschreitung bleibt sie leer, der Rest läuft.
5. **Speichern und Anzeigen:** `data.json` (Block `lage`, Top 5, `pipeline_health`, `delta`) und das Dashboard `index.html`.

**Nichts wird erfunden:** Fehlen Daten, bleibt das Feld leer und der Status sagt es (z. B. „KEINE DATEN“). Ohne GDELT gibt es keinen Lage-Index, die Ampel bleibt GRAU.

### Frühwarnung: „Was sich anbahnt“ (Stufen 1–4, Konzept in [`docs/konzept-fruehwarnung.md`](./docs/konzept-fruehwarnung.md))

Ziel ist nicht der Mainstream-Überblick, sondern das, was sich in Nischenquellen anbahnt, bevor es breit berichtet wird.

1. **Quellen** ([`sources.py`](./sources.py)): Jeder Feed hat `klasse` (mainstream, offiziell, alternativ, investigativ, osint, fach, community, thinktank, staatsnah), `region` (Weltregion), `land` und `sprache`. Staatsnahe und alternative Quellen zählen als Frühsignal, werden aber als **einseitig** gekennzeichnet. Einzelne Telegram-Kanäle tragen `vertrauen: eingeschraenkt` (mit Grund, z. B. ukrainebezogen oder israelisch geprägt): sie bekommen einen Punktabzug wie bei „einseitig“, allein daraus entsteht kein Signal, und im Morgenbericht steht neben dem Beleg **„eingeschränkt vertrauenswürdig“**. Liveuamap trägt den Hinweis „ukrainischer Ursprung“, ohne diesen Abzug. Alle Einträge eines Feeds werden eingelesen (früher 8). Abruf zuerst mit ehrlichem RSS-Leser-User-Agent, bei Fehler einmal mit Browser-Kennung; gesperrte Feeds (403/429) werden nicht umgangen, sondern im Status gezählt.
2. **Archiv** ([`archiv.py`](./archiv.py)): `archiv/JJJJ-MM-TT.jsonl.gz`, nur Titel, Link, Quelle, Klasse, Region, Sprache und Zeit; 30 Tage rollierend.
3. **Frühsignale ohne KI** ([`signale.py`](./signale.py)): Meldungen werden über gemeinsame seltene Wörter zu Geschichten gebündelt (mindestens 2 unabhängige Quellen). Punkte gibt es für **Neuheit** (gegen die Vortage im Archiv, solange es kürzer als 3 Tage ist zusätzlich gegen den 7-Tage-Rückblick der Feeds), **steigende Tendenz**, **Nischenvorsprung** (≥ 2 Nischenquellen aus ≥ 2 Klassen, Mainstream ≤ 1), **Konvergenz** (≥ 3 Klassen oder ≥ 2 Weltregionen), **GDELT** (Konfliktereignisse im genannten Land z ≥ 2) und **Markt** (passendes Instrument |z| ≥ 2); Abzug für einseitige Quellen. Jede Punktvergabe steht als Grund im Ergebnis. `signale_verlauf.json` hält 90 Tage Verlauf und misst den **Vorlauf**: wann der Mainstream ein Nischensignal einholt, und welche Quellen dabei früh waren.
4. **Szenarien (lokales Modell)** ([`szenarien.py`](./szenarien.py)): 3–5 Szenarien mit Auslösern, Indikatoren, qualitativer Wahrscheinlichkeit (niedrig/mittel/hoch, **keine Prozentzahlen**), Zeithorizont und „widerlegt, wenn …“. Ein deterministischer Prüfer verwirft jedes Szenario mit weniger als 2 gültigen Signal-IDs, ohne Nischenquelle, nur mit eingeschränkt vertrauenswürdigen Quellen, mit unbelegten Ländern, Namen oder Zahlen oder mit Prozentangaben. Links stammen nur aus den Signalen, nie vom Modell.
5. **Szenario-Gedächtnis** ([`gedaechtnis.py`](./gedaechtnis.py), `szenarien.json`): Status `vorgeschlagen`, `stärker`, `schwächer` (7 Tage ohne Stütze), `verworfen` (21 Tage). **„Eingetreten“ setzt nur Martin** (`"eingetreten_bestaetigt": "JJJJ-MM-TT"` beim Szenario); die Maschine meldet nur „zur Bestätigung“.

Ergebnis in `data.json` unter `fruehwarnung` (Felder für die Seite: [`docs/seite-fruehwarnung.md`](./docs/seite-fruehwarnung.md)). Tests: `python -m unittest discover tests`.

### Lokales Open-Source-Modell (Ollama)

- Täglicher Lauf auf der Box: [`scripts/box_lauf.sh`](./scripts/box_lauf.sh) startet bei Bedarf das lokale Ollama (`qwen3:14b` unter `/workspace/bra18-ollama`), führt die Pipeline aus und committet die Ergebnisdateien. Ohne Cloud-API und ohne Kosten.
- Manuell: `ollama serve`, dann `LLM_ENABLED=true OLLAMA_MODEL=qwen3:14b python update_dashboard.py`.
- Es gibt **keine Cloud-LLM-Anbieter und keine bezahlten APIs** im Code.

**Modellwahl (05.12.2026):** Qwen3 14B (`qwen3:14b`, Apache-2.0, Q4_K_M, 9,3 GB). Gemessen auf 4 CPU-Kernen mit den echten Kennzahlen dieses Tages:

| Modell | Größe | RAM | Laufzeit Einordnung | Tokens/s | Prüfung |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Qwen3 14B (dicht), Denkmodus aus | 9,3 GB | 10,9 GB | 158–200 s | 2,8 | bestanden; Zahlen korrekt wiedergegeben |
| gpt-oss 20B (MoE, 3,6B aktiv), Denkmodus „low“ | 12,1 GB | 12,5 GB | 93 s | 8,9 | bestanden, aber Fehldeutungen (z. B. z = 1,26 als „deutlich über Normalniveau“, Zinskurve „steigt“) |

Größere offene Modelle (z. B. Mistral Small 3.2 24B, 14,3 GB, oder Qwen3 30B-A3B, ca. 18 GB) passen nicht verlässlich in die 16 GB des Runners. Qwen3 14B passt zudem in die 10-GB-Grenze des Actions-Caches.

## 📡 Quellenspektrum

ARGUS GRID aggregiert Quellen aus verschiedenen Regionen und politischen Ausrichtungen, dazu Behörden-, Zentralbank- und OSINT-Quellen.

| Kategorie | Enthaltene Akteure / Portale | Fokus & Nutzen |
| :--- | :--- | :--- |
| 🇺🇸 **USA Polit-Spektrum** | CNN, MSNBC, Fox News, WSJ, National Review, Reason | Gegenüberstellung von Left-Liberal, Conservative & Libertarian |
| 🇪🇺 **DACH & UK Presse** | taz, Der Spiegel, SZ, FAZ, Die Welt, NZZ, Handelsblatt, Guardian, Telegraph | Ausgewogene DACH/UK-Analysen (Progressiv, Konservativ, Business) |
| 🏛️ **Zentralbanken & Gov** | Fed, EZB, BoE, PBOC (China), BoJ, BIS, IMF, White House, EU-Kommission | Offizielle Geldpolitik, Makro-Daten & Regierungsentscheidungen |
| 🚶 **Migration & Humanitär** | UNHCR, IOM Displacement Matrix (DTM), ReliefWeb, Frontex | Frühwarnindikatoren für verdeckte Fluchtbewegungen & Krisen |
| 📊 **Energie & Logistik** | EIA, IEA, OPEC, Baker Hughes, AGSI+ Gas, Freightos, Baltic Dry | Rohstoff-Schocks, Frachtraten & physische Nadelöhre |
| 🛡️ **OSINT & Militär** | ISW, Oryx, Bellingcat, USNI, UKMTO, CISA Cyber, NASA FIRMS | Satellitenauswertung, Materialverluste, Cyber & EW-Alerts |
| 🌍 **BRICS & Diplomatisch** | Xinhua, Global Times, TASS, Kremlin, IRNA, SCMP, Al Jazeera | Erfassung der geopolitischen Perspektive von Nicht-NATO-Staaten |
| 🔍 **Investigativ & Konträr** | The Intercept, Scheerpost, UnHerd, Telepolis, ZeroHedge, Substack-Analysten | Falsifikations-Gegenmodelle & Erkennung alternativer Narrative |

> **Vollständige Transparenz:** Die exakte, tagesaktuelle Liste aller eingebundenen RSS-Endpoints befindet sich in [`sources.py`](./sources.py) und [`SOURCES.md`](./SOURCES.md).

---

## Ablauf der Pipeline

```
📡 Quellen: RSS (sources.py) • GDELT-Rohexporte • Yahoo/EZB • adsb.lol/OpenSky • Telegram
        │  (paralleles Abrufen per ThreadPool)
        ▼
🧮 Regelbasiert, ohne KI: Lageanalyse (lage.py) + Top 5 der Schlagzeilen
        │
        ├── Einordnung durch lokales Modell (Ollama, nur Kennzahlen als Eingabe)
        ▼
📄 data.json ➔ 🌐 Dashboard (index.html, Leaflet)
```

## 🗺️ Dashboard

* **Lage (Analyse-Ansicht):** Einordnung, Regel-Signale, Brennpunkte (GDELT) und Märkte; Lage-Index und Ampel oben.
* **Karte (Leaflet):** GDELT-Brennpunkte (💥, Farbe nach Signalstufe) und militärisch markierte Flüge (✈️, nur Information).
* **Top 5:** regelbasiert aus den Überschriften.
* **Pipeline-Status:** Anzahl erfolgreicher und fehlgeschlagener Feeds, GDELT- und Telegram-Treffer, LLM-Status und Fehlergründe.
* **Quellenvielfalt:** Der Quellenpool in [`sources.py`](./sources.py) ist über Regionen und politische Ausrichtungen verteilt; die Übersicht steht in [`SOURCES.md`](./SOURCES.md).

---

## 🔑 Umgebungsvariablen

| Variable | Pflicht? | Beschreibung |
| :--- | :--- | :--- |
| `OPENSKY_USER` / `OPENSKY_PASSWORD` | optional | OpenSky-Zugang für höhere ADS-B-Limits |
| `LLM_ENABLED` | optional | `true` schaltet das lokale Ollama-Modell zu. Standard: `false` |
| `OLLAMA_HOST` | optional | Adresse von Ollama, Standard `http://127.0.0.1:11434` |
| `OLLAMA_MODEL` | optional | Modellname (im Workflow gesetzt), Standard im Code `qwen2.5:3b` |
| `OLLAMA_THINK` | optional | Denkmodus: `false` (z. B. Qwen3), `low`/`medium`/`high` (gpt-oss), leer = nicht senden |
| `OLLAMA_NUM_PREDICT` | optional | höchstens so viele Tokens für die Einordnung, Standard `1500` |
| `OLLAMA_TIMEOUT` | optional | Zeitlimit je Anfrage in Sekunden, Standard `300` (Workflow: `900`) |
| `OLLAMA_NUM_CTX` | optional | Kontextfenster in Tokens, Standard `8192` |
| `SZENARIEN_ENABLED` | optional | Szenarien mit dem lokalen Modell (nur wenn auch `LLM_ENABLED`), Standard `true` |
| `SZENARIEN_TIMEOUT` | optional | Zeitlimit für die Szenarien in Sekunden, Standard `1200` (Workflow: `1500`) |
| `SZENARIEN_NUM_CTX` | optional | Kontextfenster für die Szenarien, Standard `12288` |
| `ARGUS_ARCHIV_DIR` | optional | Ordner des 30-Tage-Archivs, Standard `archiv` |

Für den Datensammler ist kein LLM-Schlüssel nötig.

---

## ⚙️ Täglicher Lauf auf der Box

Der Regelbetrieb ist [`scripts/box_lauf.sh`](./scripts/box_lauf.sh) (empfohlen gegen 5:30 Europe/Berlin, damit der Morgenbericht um 7:45 frische Szenarien hat). Das Skript sperrt gegen Doppelstart, überspringt den Tag, wenn `data.json` schon vom selben Berliner Datum stammt (`ARGUS_FORCE=1` erzwingt einen Lauf), startet bei Bedarf Ollama, führt Tests und `update_dashboard.py` aus, committet `data.json`, `history.json`, `archiv/`, `signale_verlauf.json` und `szenarien.json` und pusht per Fast-Forward.

Der GitHub-Workflow [`.github/workflows/daily_update.yml`](./.github/workflows/daily_update.yml) hat **keinen Zeitplan** mehr (private Repos haben im Gratis-Konto nur 2000 Actions-Minuten im Monat). `workflow_dispatch` bleibt als Notfall. GitHub Pages entfällt bei einem privaten Repository im Gratis-Konto; der Morgenbericht ersetzt das Dashboard.

---

## 💻 Lokale Entwicklung & Start

```bash
git clone https://github.com/coolerfisch/argus-grid.git
cd argus-grid
pip install requests feedparser

# Regelbetrieb (ohne KI)
python update_dashboard.py

# Tests der Regeln (offline)
python -m unittest discover tests

# Mit lokaler Einordnung
#   ollama serve
#   ollama pull <modell>
LLM_ENABLED=true OLLAMA_MODEL=<modell> python update_dashboard.py

# Dashboard ansehen (lokaler Webserver wegen CORS)
python -m http.server 8000
# → http://localhost:8000
```

---

## ⚠️ System- & Haftungsausschluss (Disclaimer)

Keine Finanz- oder Anlageberatung: Sämtliche auf ARGUS GRID dargestellten Inhalte dienen ausschließlich akademischen, strategischen und Forschungszwecken im Rahmen automatisierter OSINT-Auswertungen (Open Source Intelligence).

Automatisierte Verarbeitung: Die Auswertungen entstehen regelbasiert aus GDELT-, Markt- und Flugdaten sowie den Überschriften der Quellen, ergänzt um eine gekennzeichnete automatische Einordnung eines lokalen Open-Source-Sprachmodells. GDELT-Zählungen sind Medienereignisse, keine bestätigten Vorfälle. Es wird keine Haftung für die Richtigkeit, Vollständigkeit oder Aktualität der Primärdaten übernommen.
