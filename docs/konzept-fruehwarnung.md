# Konzept: ARGUS als Frühwarnsystem („Was sich anbahnt“)

Stand: 05.12.2026, 13:45 Uhr MEZ · Ticket BRA-18 · **Nur Konzept, noch nichts gebaut.**
Grundlage: Code auf `main` (95c3551), ein eigener Feed-Abruf aller 161 Feeds von der Box (05.12., ca. 13:40 Uhr MEZ), das OpenCode-Log der Box (11.11.–05.12.), Modellmessungen vom 05.12. und die Actions-Historie des Repos.
Gekennzeichnet sind **Messung** (selbst nachgeprüft), **Schätzung** (noch nicht gemessen) und **Annahme**.

---

## 0. Kurzfassung

- **Warum der Bericht wie Tagesschau klingt:** Das liegt nicht an den Quellen, sondern an der Rangfolge.
  - `build_rule_based_top5()` sortiert Themen danach, **wie viele Quellen darüber berichten** (`source_count`).
  - Damit gewinnt immer, worüber alle schreiben, also der Mainstream.
  - Was nur drei Fachquellen melden, kann so nie nach oben kommen.
- **Die Quellenbasis wäre gut genug:**
  - Nur 55 der 161 Feeds sind Mainstream-Presse.
  - Sie liefern aber 67 % aller Einträge der letzten 24 Stunden.
  - Viele Nischenquellen liefern dagegen kaum oder gar nicht: Telegram 0, Reddit 429, Behörden 403 (siehe Abschnitt 1).
- **Der Umbau in drei Schichten:**
  1. **Deterministische Frühsignale:**
     - Neuheit über 24–72 Stunden;
     - „Nische vor Mainstream“-Lücke;
     - Konvergenz über Quellenklassen und Regionen;
     - Abgleich mit GDELT und Märkten.
  2. **KI-Synthese von 3–5 Szenarien:** Sie arbeitet nur auf diesen Signalen, mit Belegzwang und einem Prüfer, der Erfundenes verwirft.
  3. **Szenario-Gedächtnis**, das von Tag zu Tag fortgeschrieben wird.
- **Empfehlung KI:**
  - **Rückgrat:** Weg (b), qwen3:14b im GitHub-Runner.
  - **Weg (a), OpenCode nach dem Reset, ist durch die Logs derzeit nicht gedeckt.** Seit 02.12. ist kein einziger Aufruf durchgegangen, auch nicht um 07:46 Uhr, also Stunden nach dem angekündigten Reset um 01:00 Uhr.
  - Erst eine Probewoche entscheidet, ob (a) als optionaler Verstärker dazukommt (Weg (c)).
- **Aufwand:** 5 Stufen, zusammen etwa 5–7 Arbeitstage (Schätzung). Schon nach Stufe 2 bringt der Bericht ohne jede KI echte Frühsignale.

---

## 1. Quellenanalyse (161 Feeds aus `sources.py`)

### 1.1 Wer liefert was (Messung, Abruf von der Box am 05.12., ca. 13:40 Uhr MEZ)

Klassen nach `cat`/`bias` aus `sources.py`. „Debatte DE“ (Apollo, Ansage, Tichys) und Telepolis zählen hier zu „Alternativ“, AllAfrica (Google-News-Aggregator) zu Mainstream.

| Quellenklasse | Feeds | liefern | frisch (< 24 h) | Einträge < 24 h | Anteil |
|---|---:|---:|---:|---:|---:|
| Mainstream (Presse, Agenturen, Sender) | 55 | 47 | 45 | 1113 | 67 % |
| Offiziell (Behörden, Zentralbanken, IO) | 26 | 14 | 6 | 26 | 2 % |
| Alternativ / Gegenöffentlichkeit / Debatte | 16 | 11 | 10 | 52 | 3 % |
| Investigativ | 14 | 11 | 6 | 29 | 2 % |
| OSINT / Militär / Cyber / Nuklear | 13 | 11 | 7 | 28 | 2 % |
| Fach: Rohstoffe, Logistik, Makro, Gesundheit | 12 | 8 | 7 | 40 | 2 % |
| Community / Reddit / X / Prognosemärkte | 9 | 3 | 3 | 166 | 10 % |
| Thinktanks / Geopolitik / Frühwarnung | 8 | 5 | 3 | 7 | 0 % |
| BRICS / staatsnahe Medien | 8 | 5 | 5 | 208 | 12 % |
| **Summe** | **161** | **115** | **92** | **1669** | |

Zusätzlich:
- **Telegram (5 Kanäle über t.me/s):** 0 Beiträge (pipeline_health 05.12.).
- **GDELT DOC API:** 0 Artikel (429).
- **GDELT-Rohdaten (Events, lage.py):** funktionieren, 24 789 Events in 24 h.

**Ausfälle nach Klasse (Messung):**
- **Offiziell (12):**
  - 403: CTBTO, FATF, Bank of Canada, RBA, OECD, Europäischer Rat, Schweizer Bundesrat, UNHCR, IOM, OPEC;
  - 500: Bank of Korea;
  - Timeout: Baker Hughes.
- **Mainstream (8, alle 403 außer Telegraph):** Guardian World, eKathimerini, Guardian Nigeria, Daily Nation, Ahram, Addis Standard, AFP; Telegraph mit 402.
- **Community (6):**
  - 429: r/CredibleDefense, r/LessCredibleDefence, r/Economics, r/Macroeconomics, r/Commodities;
  - 404: r/OSINT.
- **Alternativ (5):**
  - 403: Global Research, Caitlin Johnstone;
  - 500: ZeroHedge, Telepolis;
  - 406: Manova.
- **Fach (4):**
  - 403: AgWeb;
  - 500: Lloyd's List;
  - 429: Offshore Energy;
  - HTTP 200 ohne Einträge: Freightos.
- **Investigativ (3, alle 403):** Transparency International, Scheerpost, Grayzone.
- **Thinktank (3):**
  - 403: The Duran, Asia Times;
  - SSL-Fehler: Hintergrund.
- **BRICS (3):**
  - 500: Kremlin;
  - 403: CGTN;
  - HTTP 200 ohne Einträge: Economic Times.
- **OSINT (2, beide 403):** InSight Crime, Critical Threats.

### 1.2 Befund

1. **Rangfolge statt Quellen.**
   - Nach der Kappung auf 8 Einträge je Feed (`parsed.entries[:8]`) liegt Mainstream bei 42 % des Materials.
   - `select_balanced_articles()` verteilt danach noch nach Kategorie.
   - Am Ende zählt aber `source_count`. Eine Meldung, die 20 Zeitungen bringen, schlägt immer ein OSINT-Signal aus 2 Fachquellen.
   - **Diese Logik misst Mainstream-Konsens.**
2. **Die Nischenklassen sind dünn und brüchig.**
   - Offiziell, Thinktank, OSINT, Fach und Investigativ zusammen: 73 Feeds, aber nur 130 Einträge in 24 h (8 %).
   - Gerade dort fallen viele Feeds aus (24 von 73 liefern nicht).
   - Die meisten Ausfälle sind 403, also Bot-Sperren (Cloudflare, User-Agent), nicht tote Feeds.
3. **Wenige Massenfeeds dominieren:**

| Feed | Einträge in 24 h |
|---|---:|
| AP (Google-Suche) | 100 |
| Reuters (Google-Suche) | 100 |
| TASS | 100 |
| X-OSINT-Live | 100 |
| FAZ Politik | 73 |
| AllAfrica | 61 |
| Kalshi | 55 |
| NRC | 53 |
| SCMP | 50 |

   Ohne Kappung würden sie alles überdecken; mit der Kappung verliert man aber deren Breite.
4. **Sprachen:**
   - Von 115 liefernden Feeds sind 79 englisch und 16 deutsch; Französisch, Spanisch und andere sind nur vereinzelt vertreten.
   - „Konvergenz über Sprachen“ ist mit dieser Basis kaum messbar. **Konvergenz über Regionen und Quellenklassen** ist dagegen gut messbar: 110 verschiedene `cat`-Werte, viele mit Länderpräfix.
5. **Telegram liefert 0.** Gerade das ist im Konfliktfall die schnellste Quelle.

### 1.3 Folgerung für die Quellen (Teil von Stufe 1)

- **Neue Felder in `sources.py` je Feed:**
  - `klasse` (die 9 Klassen oben);
  - `region` (Ländercode bzw. „global“);
  - `sprache`;
  - `nische` (ja/nein, abgeleitet aus der Klasse).
  Diese Felder ersetzen das grobe `bias` für die Rechnung. `bias` bleibt als Anzeige.
- **Ausfälle angehen:**
  - 403-Fälle über RSSHub-Routen oder alternative Feed-URLs ersetzen (je Feed prüfen, nichts raten);
  - Reddit über `old.reddit.com/.../.rss` mit eigenem User-Agent und seltener abrufen;
  - Telegram-Abruf reparieren oder ehrlich als „aus“ führen.
- **Kein globales `[:8]` mehr.** Alles einlesen und erst bei der Signalbildung **je Quelle gewichten**: eine Quelle zählt pro Thema einmal, egal wie viele Einträge sie hat.

---

## 2. Deterministische Signal-Pipeline (neu: `signale.py`)

Läuft ohne KI. Sie liefert allein schon „Frühsignale“ für den Bericht und ist das einzige Material, das die KI später sehen darf.

### 2.1 Ablauf

```
Feeds (alle Einträge) ──► Archiv (30 Tage, je Tag eine Datei)
                         │
                         ▼
             Entitäten + Schlüsselbegriffe
                         │
     ┌──────────┬────────┼───────────┬──────────────┐
     ▼          ▼        ▼           ▼              ▼
  Neuheit   Nische vs. Konvergenz  GDELT-Abgleich  Markt-Abgleich
 (24–72 h)  Mainstream (Klassen/  (Land: Events,  (passendes
            (Lücke)    Regionen)  Goldstein, Ton) Instrument z)
     └──────────┴────────┴───────────┴──────────────┘
                         ▼
          Frühsignal-Score + Begründung
                         ▼
       data.json.fruehwarnung.fruehsignale
       signale_verlauf (History)
```

### 2.2 Bausteine

1. **Archiv:**
   - Je Lauf Titel, Teaser, Link, Quelle, Klasse, Region, Sprache und Zeit als `archiv/JJJJ-MM-TT.jsonl.gz`.
   - Etwa 1 700 Einträge pro Tag; komprimiert grob 0,3 MB pro Tag (Schätzung).
   - Aufbewahrung 30 Tage rollierend, danach nur die Begriffsstatistik.
   - **Offene Frage 4:** Das Repo ist öffentlich.
2. **Entitäten:**
   - spaCy (`de_core_news_sm`, `en_core_web_sm`) ist frei und deterministisch: Personen, Organisationen, Orte.
   - Dazu ein fester Länder- und Ortskatalog mit Zuordnung zum GDELT-FIPS-Code (z. B. „Pakistan“ → PK) und eine Aliasliste (z. B. „Kreml“ = „Kremlin“ = Russland).
   - Zusätzlich Schlüsselbegriffe als 1- bis 3-Gramme nach Stoppwortfilter.
   - Themen-Cluster wie bisher über Token-Überlappung, aber **je Quelle nur ein Treffer pro Cluster**.
3. **Neuheit (24–72 h):**
   - Je Entität und Begriff: Zahl der **unabhängigen Quellen** in 24 h im Verhältnis zum Mittel der letzten 7 bzw. 30 Tage, Formel `(n24 + 1) / (mittel + 1)`.
   - Kennzeichen „neu“: in den vorherigen 30 Tagen nie oder höchstens einmal genannt.
   - Kennzeichen „steigt seit 72 h“: an 3 Tagen nacheinander zunehmend.
4. **„Nische vor Mainstream“-Lücke:**
   - Je Cluster wird gezählt: `n_nische` (unabhängige Quellen aus Nischenklassen) und `n_main` (Mainstream-Feeds).
   - **Lücke**, wenn `n_nische ≥ 2` aus mindestens 2 verschiedenen Nischenklassen kommt und `n_main ≤ 1`.
   - Zweiter Mainstream-Prüfstein: **GDELT-Rohdaten**. GDELT erfasst vor allem Web-Nachrichten. Zeigt GDELT für Land und Thema keine Häufung, gilt das als „noch nicht im Mainstream“.
   - Spätere **Vorlaufzeit:** Holt der Mainstream das Thema später ein (`n_main ≥ 3`), wird gespeichert, wie viele Stunden die Nische vorn lag.
   - Daraus entsteht mit der Zeit eine **Trefferquote je Quelle** („welche Nischenquelle war oft früh und richtig“). Diese Quote ersetzt die heutigen festen Gewichte.
5. **Konvergenz:**
   - Zahl verschiedener Quellenklassen, Regionen (Länderpräfix der `cat`) und Sprachen im Cluster.
   - Ein Signal gilt als stark, wenn es aus mindestens 3 Klassen **oder** mindestens 2 Weltregionen kommt.
   - Ein Signal nur aus staatsnahen Medien (BRICS) oder nur aus der Klasse „Alternativ“ wird als „**Behauptung, einseitig**“ markiert und zählt nicht als Konvergenz (siehe Frage 1).
6. **GDELT-Abgleich:**
   - Die bereits vorhandenen Rohdaten werden je Land und Tag ausgewertet: Events, Konfliktanteil (Root-Codes 14–20), Goldstein, Ton, z-Wert gegen 7 Tage.
   - Neu: CAMEO-Root-Code je Cluster-Land und die Spalte `SOURCEURL` (Spalte 60), damit man sieht, welche Medien GDELT schon erfasst.
7. **Markt-Abgleich:**
   - Eine feste Themen→Instrument-Tabelle, zum Beispiel:
     - Öl/Golf/Rotes Meer → Brent;
     - Taiwan → TWD und SOX;
     - Getreide/Schwarzes Meer → Weizen ZW=F;
     - Zinsen/Anleihenstress → US10Y und VIX;
     - Gold.
   - Quelle wie heute Yahoo; dazu EZB-Kurse.
   - „**Markt preist ein: ja/nein**“, wenn die Tagesänderung des Instruments |z| ≥ 2 gegen 30 Tage beträgt.
   - Ein Frühsignal ohne Marktreaktion ist ein Kandidat für „noch nicht eingepreist“.
8. **Frühsignal-Score:** ein transparentes Punkteschema, jede Regel mit ausgegebenem Grund, kein Blackbox-Wert.

| Bedingung | Punkte |
|---|---:|
| Neuheit ≥ 3× oder „neu“ | +3 |
| „Steigt seit 72 h“ | +2 |
| Lücke Nische vor Mainstream | +3 |
| Konvergenz stark | +2 |
| GDELT-z ≥ 2 im selben Land | +2 |
| Markt \|z\| ≥ 2 | +1 |
| nur einseitige Quellen | −3 |
| nur eine Quelle | Ausschluss |

   Ausgabe: die Top 10 mit Score, Begründung, Quellen und Klassen, Links, `mainstream: ja/nein/teilweise`.
9. **History:**
   - `signale_verlauf.json` (je Tag die Top 20 kompakt) ergänzt die vorhandene `history.json`, die Lage-Index, Länder und Märkte schon enthält.
   - Grundlage für Neuheit, Vorlaufzeit und Szenario-Gedächtnis.

**Voraussetzung:** Für Neuheit gegen 30 Tage braucht es 30 Tage Archiv. In den ersten 7 Tagen läuft der Vergleich gegen den verfügbaren Zeitraum und ist im Bericht als „Verlauf noch kurz (n Tage)“ gekennzeichnet.

---

## 3. KI-Synthese: 3–5 Szenarien

### 3.1 Auftrag an das Modell

- **Eingabe:** nur das Signalpaket, also die Top 10–15 Frühsignale mit ID (`S-1205-03`), Titeln, Kurztexten, Quellen und Klassen, GDELT- und Marktwerten. Dazu die offenen Szenarien aus dem Gedächtnis mit ID.
- **Umfang:** etwa 4 000–8 000 Token (Schätzung).
- **Ausgabe als festes JSON**, je Szenario:
  - Titel;
  - Kurzbeschreibung (2 Sätze);
  - **Auslöser**;
  - **Indikatoren** (3–5 beobachtbare Dinge);
  - **Wahrscheinlichkeit qualitativ** (niedrig/mittel/hoch, **keine Prozentzahlen**; die erfundene 60-%-Plakette wurde ja entfernt);
  - **Zeithorizont** (Tage / Wochen / Monate);
  - **Was es widerlegen würde**;
  - **Belege** als Liste von Signal-IDs;
  - Bezug zu einem bestehenden Szenario (ID) oder „neu“.

### 3.2 Halluzinationsschutz (deterministischer Prüfer `szenario_pruefer.py`)

Ein Szenario wird **verworfen**, wenn eine der folgenden Bedingungen zutrifft:
1. weniger als 2 gültige Signal-IDs, oder die IDs stehen nicht im Paket;
2. die Belege stammen insgesamt aus weniger als 2 unabhängigen Quellen, oder keine davon ist eine Nischenquelle;
3. Länder, Orte, Organisationen oder Personen im Text kommen nicht in den zitierten Signalen vor (Entitätenabgleich wie heute bei der Einordnung);
4. eine Zahl im Text steht nicht im Paket;
5. ein Pflichtfeld fehlt, eine Prozentangabe steht drin, oder das Feld „widerlegt wenn“ ist leer.

Links im Bericht kommen **nur aus dem Paket**, nie vom Modell. Ein verworfenes Szenario wird mit Grund protokolliert (`pipeline_health.szenarien_verworfen`). Wenn alles verworfen wird, steht im Bericht „keine belastbaren Szenarien“ statt Füllstoff.

### 3.3 Drei Wege im Vergleich

| | (a) OpenCode-Gratismodelle, 01:15–02:00 als Box-Routine | (b) qwen3:14b im GitHub-Runner | (c) beides |
|---|---|---|---|
| Modelle | Kette lt. `pruefe_ueberblick.sh`: deepseek-v4.1-flash, mimo-v2.6-flash, hy4-flash, flint-40b, iceman, nemotron-3.5-lightning, seaglass-alpha, nemotron-3.5-super-vl, big-pickle, tidepool-alpha; neu gelistet: subq-savant-1.4, tinsel-alpha | Qwen3 14B, Q4_K_M, ca. 9,3 GB | (b) als Pflicht, (a) als Zusatz |
| Größe | Parameterzahl nicht veröffentlicht, außer Flint (40B laut Name) | 14 Mrd. Parameter | – |
| Kontext (models.dev, 05.12.) | 200 k (deepseek-v4.1-flash, mimo-v2.6-flash, big-pickle); 262 k (flint-40b, iceman, nemotron-3.5-lightning); 1 M (hy4-flash, seaglass, nemotron-3.5-super-vl, tidepool, tinsel); 4 M (subq-savant) | nativ 32 k; nutzbar praktisch 8–16 k wegen RAM (Schätzung: KV-Cache ca. 2,5 GB bei 16 k zusätzlich zu 10,9 GB) | – |
| Qualität | große Modelle, deutlich stärker in Synthese (Annahme, ungetestet, weil kein Aufruf durchging) | Box-Messung 05.12.: Text passte zu den Zahlen; 2,8 Token/s; 158–200 s für die kurze Einordnung. gpt-oss-20b war schneller (8,9 tok/s), las aber Zahlen falsch | – |
| Zuverlässigkeit (Belege) | **Log 11.11.–05.12.:** <ul><li>78 Aufrufe mit Modellangabe, **keiner mit belegtem Erfolg** (einzige Ausnahme ohne Fehlereintrag: ein Test am 11.11. mit dem ungültigen Modellnamen „free“);</li><li>02.–05.12.: 60 Versuche, davon 51× „Free usage limit reached“, sonst „Model is unavailable“ oder „no route“;</li><li>der jeweils erste Versuch des Tages (03.12. 07:46, 04.12. 07:50, 05.12. 07:46) war **schon gesperrt**, obwohl der Reset für „frühestens 01:00“ angekündigt war;</li><li>im Log steht zwischen 01:00 und 07:46 kein anderer Aufruf. Der Reset um 01:00 ist damit **nicht belegt**;</li><li>möglich ist ein Kontingent pro IP, das mit anderen Nutzern des Ausgangs geteilt wird (Annahme, nicht prüfbar).</li></ul> | <ul><li>läuft ohne Fremddienst;</li><li>Risiko ist der GitHub-Scheduler: der Lauf für 10:37 Uhr startete am 05.12. erst um 13:14 Uhr;</li><li>der Box-Nachlauf 6:15 Uhr fängt das ab, die Box selbst kann aber kein Ollama-Pull (nur GGUF von HuggingFace);</li><li>im Runner ist qwen3 **noch nie produktiv gelaufen**; der einzige geplante Lauf seit dem Merge (05.12., 13:14 Uhr) wurde vom Tageswächter übersprungen, weil die Box die Tagesdaten schon geliefert hatte.</li></ul> | Ausfall von (a) ist folgenlos |
| Laufzeit | Sekunden bis wenige Minuten (Annahme) | Schätzung für 6 k Eingabe + 1 k Ausgabe auf 4 vCPU: Eingabe 4–8 min, Ausgabe ca. 6 min. Passt in das Step-Limit von 25 min; Messung im Runner steht aus | – |
| Daten nach außen | öffentliche Nachrichtentitel gehen an OpenCode (wie beim Zweitprüfer) | nichts verlässt den Runner | wie (a) |
| Kosten | 0 € | 0 € (öffentliches Repo) | 0 € |

**Bewertung:**
- (a) allein ist mit der heutigen Beweislage **nicht tragfähig**.
- (b) ist schwächer im Denken, aber verlässlich, prüfbar und schon eingerichtet.
- **Empfehlung (c) in dieser Form:**
  - (b) erzeugt jeden Morgen die Szenarien, mit Prüfer.
  - Parallel läuft **eine Probewoche für (a)**: Eine Box-Routine schickt um 01:05, 01:30, 03:00 und 06:00 nur ein „ok“ an das erste Modell der Kette und protokolliert, ob es durchgeht. Es werden keine Inhalte übertragen.
  - Erst wenn (a) an mindestens 5 von 7 Nächten durchgeht, kommt eine Box-Routine um 01:15 dazu. Sie erzeugt aus dem Signalpaket des Vorabends (Lauf 16:37 bzw. Box) eine zweite Szenariofassung mit großem Kontext.
  - Beide Fassungen laufen durch denselben Prüfer. Im Bericht steht nur, was der Prüfer durchlässt.
  - Szenarien, die **beide** Modelle unabhängig bilden, werden als „von zwei Modellen gestützt“ markiert.

---

## 4. Szenario-Gedächtnis (`szenarien.json`)

Jedes Szenario hat: ID, Titel, angelegt am, Status, Wahrscheinlichkeit (Verlauf), Indikatoren mit Stand (offen / eingetroffen / widerlegt), Belegverlauf und letzte Änderung mit Grund.

**Statusregeln (deterministisch, die KI schlägt nur vor):**

| Status | Regel |
|---|---|
| **stärker** | Ein Indikator ist eingetroffen, d. h. ein neues Signal trifft die Indikator-Entitäten bzw. -Begriffe, oder der Score der verknüpften Signale steigt 2 Tage nacheinander. |
| **schwächer** | 7 Tage ohne stützendes Signal, oder ein Widerlegungskriterium ist teilweise erfüllt. |
| **eingetreten** | Der Mainstream berichtet breit (n_main ≥ 3) **und** GDELT bestätigt im Land (z ≥ 2), oder Martin markiert es. Die Vorlaufzeit wird gespeichert. |
| **verworfen** | 21 Tage ohne Stütze, ein Widerlegungskriterium ist erfüllt, oder Martin verwirft es. |

**Bilanz:**
- Monatlich: Wie viele „hoch“-Szenarien sind eingetreten und wie viele verworfen? Das ist die Kalibrierung der qualitativen Wahrscheinlichkeit.
- Dazu die mittlere Vorlaufzeit.
- So wird nach einigen Wochen sichtbar, ob Argus wirklich früher ist als der Mainstream.

---

## 5. Der neue Morgenbericht

Seiten-Design und Layout bleiben. Es werden nur vorhandene Bausteine (Abschnitt, Tabelle, Status) mit neuen Feldern belegt.

**Reihenfolge:**
1. **„Was sich anbahnt“** (ganz oben), 3–5 Szenarien. Je Szenario:
   - Titel;
   - 2 Sätze;
   - Status bzw. Trend gegenüber gestern (neu / stärker / schwächer);
   - Wahrscheinlichkeit, Zeithorizont, Auslöser, Indikatoren mit Stand, „widerlegt, wenn …“;
   - Belege (Quelle, Klasse, Link);
   - **„Steht schon im Mainstream: ja / teilweise / nein“**.
2. **„Frühsignale ohne Szenario“:** die Top 5 der Signalliste in je einer Zeile, mit Grund (z. B. „neu, 3 Nischenklassen, kein Mainstream, Markt ruhig“).
3. **„Szenario-Gedächtnis“:** nur Änderungen seit gestern, z. B. „S-07 eingetreten nach 4 Tagen Vorlauf“.
4. **Lage kompakt:** Index, Ampel, Brennpunkte, Märkte wie heute, aber kürzer.
5. **„Abgleich Mainstream“:** höchstens 3 Zeilen, nur die Top-Themen der Presse als Prüfstein. Dazu der Hinweis, welche Szenarien dort schon auftauchen.

**Neue Seitenfelder** (zusätzlich zu `argus.lage`, `argus.top5` bleibt für Abschnitt 5):

```ts
argus.fruehwarnung?: {
  stand: string; methode: string; modelle: string[];            // z. B. ["qwen3:14b"], leer = ohne KI
  szenarien: { id: string; titel: string; kurz: string;
    status: "neu"|"stärker"|"schwächer"|"unverändert";
    wahrscheinlichkeit: "niedrig"|"mittel"|"hoch"; horizont: string;
    ausloeser: string[]; indikatoren: { text: string; stand: "offen"|"eingetroffen"|"widerlegt" }[];
    widerlegtWenn: string; mainstream: "ja"|"teilweise"|"nein";
    zweiModelle?: boolean;
    belege: { titel: string; quelle: string; klasse: string; url: string }[] }[];
  fruehsignale: { text: string; score: number; grund: string; klassen: string[]; mainstream: "ja"|"teilweise"|"nein"; url?: string }[];
  gedaechtnis: { id: string; titel: string; vorher: string; jetzt: string; grund: string }[];
  quellenlage: { feedsOk: number; feedsGesamt: number; nischeOk: number; verlaufTage: number };
}
```

ANLEITUNG (sollwert) und Skill `argus-abendueberblick` müssen auf `data.json.fruehwarnung` umgestellt werden. Das passiert erst in Stufe 4, nach Freigabe.

---

## 6. Aufwand, Risiken, Empfehlung, offene Fragen

### 6.1 Stufen (Schätzung, Arbeitstage Agent)

| Stufe | Inhalt | Aufwand | Ergebnis ohne Folgestufen |
|---|---|---|---|
| 0 | Probewoche: OpenCode-Nachtprobe („ok“, 4×/Nacht, Protokoll); Messung qwen3 im Runner (ein manueller Lauf; braucht einen Token mit Actions-Schreibrecht oder einen Klick von Martin, siehe Frage 8) | 0,5 + 7 Tage Laufzeit | Belege für die Wahl (a)/(b)/(c) |
| 1 | Quellen: neue Felder `klasse/region/sprache/nische`, 403-, Reddit- und Telegram-Reparatur je Feed, Kappung `[:8]` ersetzen, Archiv | 1–1,5 | breitere, gezählte Nischenbasis |
| 2 | `signale.py`: Entitäten, Neuheit, Lücke, Konvergenz, GDELT- und Markt-Abgleich, Score, History, Tests | 1,5–2 | **Frühsignale im Bericht ohne KI** |
| 3 | Szenarien: Prompt, JSON-Schema, `szenario_pruefer.py`, Einbau Runner (b), optional Box-Routine (a), Tests mit absichtlich falschen Szenarien | 1–1,5 | 3–5 geprüfte Szenarien |
| 4 | Gedächtnis `szenarien.json`, Seitenfelder, ANLEITUNG/Skill anpassen | 1 | fortgeschriebene Szenarien |
| 5 | nach 4 Wochen: Kalibrierung, Quellengewichte aus der Vorlaufstatistik | 0,5 | Trefferbilanz |

### 6.2 Risiken

- **KI erfindet Zusammenhänge.** Gegenmittel: Belegzwang, Entitäten- und Zahlenprüfer, Links nur aus dem Paket, lieber nichts als Füllstoff.
- **Propaganda als „Frühsignal“.** Staatsnahe und alternative Quellen sind oft früh, aber auch oft falsch. Gegenmittel: Kennzeichnung „einseitig“, keine Konvergenz nur aus einer Klasse, Trefferquote je Quelle.
- **Fehlalarme ermüden.** Gegenmittel: höchstens 5 Szenarien, harte Schwellen, Status „schwächer/verworfen“ sichtbar machen.
- **Englisch-Lastigkeit** (79 von 115 Feeds): Regionen und Sprachen außerhalb von EN/DE bleiben unterbelichtet.
- **Scheduler-Verzug** bei GitHub (bis zu Stunden) und Runner-Laufzeit mit qwen3 (noch ungemessen).
- **Öffentliches Repo:** Das Archiv und die Szenarien wären öffentlich sichtbar.
- **Bot-Sperren (403)** können sich jederzeit ändern. Jeder Ausfall wird gezählt und im Bericht unter „Quellenlage“ ehrlich angezeigt.

### 6.3 Empfehlung

1. Mit **Stufe 0 und 1** beginnen.
2. **Stufe 2 zuerst ohne KI** in den Bericht nehmen. Das ist allein schon der größte Schritt weg vom „Google-News“-Eindruck, weil die Rangfolge dann auf Neuheit und Lücke statt auf Mainstream-Häufung beruht.
3. In Stufe 3 Weg **(b) qwen3:14b als Rückgrat**.
4. Weg (a) nur dazunehmen, wenn die Probewoche den Reset belegt. Das ergibt Weg (c).

### 6.4 Offene Fragen an Martin

1. **Staatsnahe und alternative Quellen:** Sollen sie als Frühsignal zählen (mit Kennzeichnung „einseitig“) oder nur als „Behauptung“ ohne Einfluss auf den Score?
2. **Schwerpunkte:** Geopolitik und Militär, Märkte und Rohstoffe, Deutschland-Innenpolitik, Technik und Cyber, alles gleich? Gibt es Regionen, die besonders wichtig sind?
3. **OpenCode-Probewoche:** Ist sie in Ordnung (nur „ok“, keine Inhalte)? Und dürften später öffentliche Nachrichtentitel nachts an OpenCode gehen?
4. **Archiv:** Das Repo ist öffentlich. Dürfen 30 Tage Titel und Links im Repo liegen, oder nur auf der Box (dann rechnet nur der Box-Lauf die Neuheit)?
5. **Weitere Quellen:** Mehr Telegram- oder X-Kanäle? Welche Sprachen sollen dazukommen (Französisch, Spanisch, Arabisch, Russisch, Chinesisch)?
6. **„Eingetreten“:** Darf das die Maschine nach Regel entscheiden, oder willst du das bestätigen?
7. **Mainstream-Abgleich:** Wie kurz: 3 Zeilen oder nur ja/nein je Szenario?
8. **Runner-Messung:** Ein manueller Lauf braucht Actions-Schreibrecht. Neuer Token, oder startest du den Lauf einmal selbst per Klick?
