# 🌐 ARGUS GRID // OSINT-Datensammler & Dashboard

![Typ](https://img.shields.io/badge/Typ-OSINT--Datensammler%20%2B%20Dashboard-38bdf8?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active%20OSINT%20Pipeline-22c55e?style=for-the-badge)
![LLM](https://img.shields.io/badge/LLM-optional%2C%20lokal%20via%20Ollama-a855f7?style=for-the-badge)
![ADS-B](https://img.shields.io/badge/Tracking-OpenSky%20Live%20ADS--B-eab308?style=for-the-badge)

**ARGUS GRID** sammelt einmal täglich Meldungen aus internationalen Nachrichten-, Behörden- und OSINT-Quellen und stellt sie in einem statischen Dashboard (`index.html`) dar. Die Pipeline läuft kostenlos in GitHub Actions und schreibt das Ergebnis als `data.json` ins Repository.

## Was das Projekt heute tut

1. **Sammeln:** RSS-Feeds aus [`sources.py`](./sources.py) (derzeit 224 Einträge), die GDELT DOC 2.0 API, öffentliche Telegram-OSINT-Kanäle und OpenSky ADS-B (Militär- und Aufklärungsflüge).
2. **Auswerten, regelbasiert und ohne KI:** Aus den Überschriften wird ein **Top 5** gebildet: Meldungen, die sich über möglichst viele unabhängige Quellen häufen (Wortüberschneidung der Titel). Das ist deterministisch und nachvollziehbar.
3. **Speichern:** `data.json` enthält das Top 5, die Pipeline-Statistik (`pipeline_health`) und den Vergleich zum letzten Lauf (`delta`).
4. **Anzeigen:** Das Dashboard liest `data.json` und zeigt Lagebild, Top 5, Karte (Leaflet) und Flugsignale.

**Kein KI-Modell ist im Regelbetrieb aktiv.** Ampel, Geoscore, DEFCON und Prognosen werden deshalb nicht bewertet und im Dashboard als „GRAU“ bzw. „nicht bewertet“ angezeigt, statt Werte zu erfinden.

### Optionales lokales Open-Source-LLM (Ollama)

Wer lokal ein Open-Source-Modell laufen lassen möchte, kann mit `LLM_ENABLED=true` ein Lagebild von [Ollama](https://ollama.com) ergänzen lassen:

- Standardmodell: **Qwen2.5 3B Instruct** (`qwen2.5:3b`, Apache-2.0-Lizenz). Alternativen per Umgebungsvariable, z. B. `llama3.2:3b` oder `mistral`.
- Das Modell bekommt nur die gesammelten Überschriften (regelbasiertes Top 5 zuerst) und schreibt ein kurzes Lagebild plus bis zu fünf Kernpunkte. Es vergibt keine Ampel, keine Scores und keine Prognosen.
- Läuft Ollama nicht oder ist das Modell nicht geladen, bleibt das regelbasierte Briefing unverändert; der Grund steht in `pipeline_health.errors`.
- Es gibt **keine Cloud-LLM-Anbieter und keine bezahlten APIs** mehr im Code.

Im GitHub-Actions-Workflow ist `LLM_ENABLED` fest auf `"false"` gesetzt (Begründung siehe unten).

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
📡 Quellen: RSS (sources.py) • GDELT DOC 2.0 • Telegram-OSINT • OpenSky ADS-B
        │  (paralleles Abrufen per ThreadPool)
        ▼
🧮 Regelbasiert, ohne KI: Top 5 nach Häufung über unabhängige Quellen
        │
        ├── optional, nur lokal: Lagebild von Ollama (z. B. qwen2.5:3b)
        ▼
📄 data.json ➔ 🌐 Dashboard (index.html, Leaflet)
```

## 🗺️ Dashboard

* **Karte (Leaflet):** zeigt die OpenSky-ADS-B-Signale von Militär- und Aufklärungsflugzeugen. Konflikt-Hotspots erscheinen nur, wenn Daten dafür vorliegen.
* **Top 5 und Lagebild:** regelbasiert aus den Überschriften; mit lokalem Ollama zusätzlich ein kurzes Lagebild des Modells.
* **Pipeline-Status:** Anzahl erfolgreicher und fehlgeschlagener Feeds, GDELT- und Telegram-Treffer, LLM-Status und Fehlergründe.
* **Quellenvielfalt:** Der Quellenpool in [`sources.py`](./sources.py) ist über Regionen und politische Ausrichtungen verteilt; die Übersicht steht in [`SOURCES.md`](./SOURCES.md).

---

## 🔑 Umgebungsvariablen

| Variable | Pflicht? | Beschreibung |
| :--- | :--- | :--- |
| `OPENSKY_USER` / `OPENSKY_PASSWORD` | optional | OpenSky-Zugang für höhere ADS-B-Limits |
| `LLM_ENABLED` | optional | `true` schaltet das lokale Ollama-Modell zu. Standard: `false` |
| `OLLAMA_HOST` | optional | Adresse von Ollama, Standard `http://127.0.0.1:11434` |
| `OLLAMA_MODEL` | optional | Modellname, Standard `qwen2.5:3b` (Alternativen: `llama3.2:3b`, `mistral`) |
| `OLLAMA_TIMEOUT` | optional | Zeitlimit je Anfrage in Sekunden, Standard `300` |
| `OLLAMA_NUM_CTX` | optional | Kontextfenster in Tokens, Standard `8192` |
| `OLLAMA_MAX_ARTICLES` | optional | Anzahl Überschriften für das Modell, Standard `40` |

Für den Datensammler ist kein LLM-Schlüssel nötig.

---

## ⚙️ GitHub Actions (`.github/workflows/daily_update.yml`)

Der Workflow läuft zweimal am frühen Morgen (03:17 UTC und 04:47 UTC als zweiter Versuch, weil GitHub geplante Läufe zur vollen Stunde oft stark verzögert) sowie per Hand über „Run workflow“. Er installiert `requests` und `feedparser`, führt `python update_dashboard.py` aus und committet die geänderten JSON-Dateien.

**Warum `LLM_ENABLED: "false"` im Workflow:** Die Standard-Runner von GitHub Actions haben keine GPU. Ein lokales Modell müsste bei jedem Lauf installiert und heruntergeladen werden (mehrere GB) und würde auf der CPU für ein Lagebild mehrere Minuten brauchen. Kostenlose Cloud-Inferenz ohne Anmeldung oder Kontingentgrenzen gibt es nicht verlässlich. Deshalb bleibt der tägliche Lauf ein reiner, kostenloser Datensammler mit regelbasiertem Top 5. Das lokale Modell ist für den eigenen Rechner gedacht.

---

## 💻 Lokale Entwicklung & Start

```bash
git clone https://github.com/coolerfisch/argus-grid.git
cd argus-grid
pip install requests feedparser

# Regelbetrieb (ohne KI)
python update_dashboard.py

# Optional mit lokalem Open-Source-LLM
#   ollama serve
#   ollama pull qwen2.5:3b
LLM_ENABLED=true OLLAMA_MODEL=qwen2.5:3b python update_dashboard.py

# Dashboard ansehen (lokaler Webserver wegen CORS)
python -m http.server 8000
# → http://localhost:8000
```

---

## ⚠️ System- & Haftungsausschluss (Disclaimer)

Keine Finanz- oder Anlageberatung: Sämtliche auf ARGUS GRID dargestellten Inhalte dienen ausschließlich akademischen, strategischen und Forschungszwecken im Rahmen automatisierter OSINT-Auswertungen (Open Source Intelligence).

Automatisierte Verarbeitung: Die Auswertungen entstehen regelbasiert aus den Überschriften der Quellen (optional ergänzt um ein lokales Open-Source-Sprachmodell). Es wird keine Haftung für die Richtigkeit, Vollständigkeit oder Aktualität der Primärdaten übernommen.
