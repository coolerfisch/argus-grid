#!/usr/bin/env python3
"""
ARGUS GRID v3.0 - Intelligence Engine Backend
Multi-Source Data Ingestion Engine:
1. RSS & Primary Source Feeds (mit RSSHub Support)
2. GDELT Project DOC 2.0 Real-Time Event Stream
3. Telegram Public OSINT Channel Stream (t.me/s/ Scraping)
4. OpenSky Network Live ADS-B Military Tracking
5. Optional: ein lokales Open-Source-LLM über Ollama (OLLAMA_MODEL, Standard qwen2.5:3b) –
   standardmäßig deaktiviert (LLM_ENABLED=false), keine Cloud- oder Bezahl-API
6. Regelbasiertes Top 5 aus Feed-Titeln (Häufung über Quellen), ohne KI
7. Robust Deep Object Normalization & Delta Snapshot Tracking
"""

import os
import sys
import json
import re
import html
import logging
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import feedparser

import lage
import archiv
import signale
import szenarien
import gedaechtnis

try:
    from sources import SOURCES
except ImportError:
    logging.warning("sources.py nicht gefunden. Verwende leere Quellenliste.")
    SOURCES = []

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

# ============================================================
# KONSTANTEN & SCHLÜSSEL
# ============================================================
MAX_FEED_WORKERS = 20
FEED_TIMEOUT = 12
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
FEED_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,de;q=0.8",
    "Cache-Control": "no-cache",
}

# Zuerst ein ehrlicher RSS-Leser-User-Agent (viele Seiten sperren getarnte Browser-Kennungen ohne Browser);
# nur wenn das nicht klappt, ein zweiter Versuch mit der Browser-Kennung. Keine Umgehung von Sperren.
RSS_HEADERS = {
    "User-Agent": "ARGUS-GRID/3.0 RSS reader (+https://github.com/coolerfisch/argus-grid)",
    "Accept": "application/rss+xml, application/atom+xml, application/xml;q=0.9, text/xml;q=0.8, */*;q=0.5",
    "Accept-Language": "en-US,en;q=0.9,de;q=0.8",
}

CURRENT_DATE_STR = datetime.now(timezone.utc).strftime("%d.%m.%Y")

# Optionales lokales Open-Source-LLM über Ollama (kostenlos, läuft lokal, kein API-Schlüssel).
# Es gibt bewusst keine Cloud-LLM-Anbieter und keine API-Schlüssel mehr.
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")


def _env_int(name: str, default: int) -> int:
    try:
        return int(str(os.environ.get(name, "")).strip() or default)
    except ValueError:
        logging.warning(f"{name} ist keine ganze Zahl, verwende {default}.")
        return default


OLLAMA_TIMEOUT = _env_int("OLLAMA_TIMEOUT", 300)          # Sekunden je Anfrage (CPU-Inferenz ist langsam)
OLLAMA_NUM_CTX = _env_int("OLLAMA_NUM_CTX", 8192)         # Kontextfenster in Tokens
OLLAMA_NUM_PREDICT = _env_int("OLLAMA_NUM_PREDICT", 1500)  # höchstens so viele Tokens für die Einordnung
OLLAMA_NUM_THREAD = _env_int("OLLAMA_NUM_THREAD", 0)     # 0 = Ollama entscheidet; im Runner 4
# Denkmodus für Modelle, die ihn kennen: "false" (z. B. Qwen3), "low"/"medium"/"high" (gpt-oss), leer = nicht senden.
_think = os.environ.get("OLLAMA_THINK", "").strip().lower()
OLLAMA_THINK_WERT = None if not _think else (False if _think in ("false", "0", "nein") else (True if _think in ("true", "1") else _think))


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or not str(raw).strip():
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on", "ja"}


# Standard: keine LLM-Aufrufe. Nur mit LLM_ENABLED=true und laufendem Ollama (lokal).
LLM_ENABLED = _env_flag("LLM_ENABLED", default=False)

OPENSKY_USER = os.environ.get("OPENSKY_USER")
OPENSKY_PASSWORD = os.environ.get("OPENSKY_PASSWORD")

RSSHUB_BASE_URL = os.environ.get("RSSHUB_BASE_URL", "https://rsshub.app")

pipeline_health = {
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "feeds_total": 0,
    "feeds_successful": 0,
    "feeds_failed": 0,
    "gdelt_articles": 0,
    "telegram_posts": 0,
    "bakers_active": [],
    "swarm_debate_status": "PENDING",
    "synthesizer_status": "PENDING",
    "llm_backend": None,
    "opensky_status": "PENDING",
    "graph_merge_status": "PENDING",
    "llm_enabled": LLM_ENABLED,
    "llm_status": "AKTIV" if LLM_ENABLED else "DEAKTIVIERT",
    "errors": []
}


def mark_llm_disabled() -> None:
    """Setzt die LLM-Felder ehrlich auf DEAKTIVIERT, ohne Fehler zu fingieren."""
    pipeline_health["llm_enabled"] = False
    pipeline_health["llm_status"] = "DEAKTIVIERT"
    pipeline_health["bakers_active"] = []
    pipeline_health["swarm_debate_status"] = "DEAKTIVIERT"
    pipeline_health["synthesizer_status"] = "DEAKTIVIERT"


TITLE_STOPWORDS = {
    "der", "die", "das", "und", "oder", "ein", "eine", "einer", "einem", "einen",
    "im", "in", "am", "an", "auf", "aus", "von", "mit", "für", "fur", "des", "dem",
    "den", "ist", "sind", "war", "wird", "werden", "bei", "nach", "vor", "über",
    "uber", "unter", "als", "auch", "nur", "noch", "nicht", "kein", "keine", "zum",
    "zur", "ins", "ums", "the", "a", "an", "and", "or", "of", "to", "for", "on",
    "at", "by", "from", "with", "as", "is", "are", "was", "were", "be", "been",
    "its", "it", "this", "that", "these", "those", "new", "after", "over", "into",
    "vs", "amid", "says", "say", "said", "report", "reports", "update", "live",
    "breaking", "eilmeldung", "news", "video", "watch", "why", "how", "what",
    "about", "their", "they", "have", "has", "had", "will", "would", "could",
    "should", "more", "than", "then", "also", "just",
}


def normalize_title_tokens(title: str) -> list:
    text = to_str(title).lower()
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^a-z0-9äöüßàáâéèêëíìîóòôúùûçñ\- ]+", " ", text)
    tokens = []
    for raw in text.split():
        tok = raw.strip("-")
        if len(tok) < 4 or tok in TITLE_STOPWORDS:
            continue
        tokens.append(tok)
    return tokens


def _jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    union = len(a | b)
    return (len(a & b) / union) if union else 0.0


def _canonical_title(titles: list) -> str:
    if not titles:
        return ""
    counts = {}
    for t in titles:
        counts[t] = counts.get(t, 0) + 1
    # Häufigste genaue Überschrift, bei Gleichstand die längere (informativer),
    # abgeschnittene Telegram-Titel ("...") verlieren den Stichentscheid.
    def key(item):
        title, n = item
        truncated = 1 if title.endswith("...") else 0
        return (n, -truncated, len(title))
    return max(counts.items(), key=key)[0]


def build_rule_based_top5(articles: list, limit: int = 5) -> list:
    """Deterministisches Top 5 nach Häufung über unabhängige Quellen, ohne KI."""
    prepared = []
    for art in articles or []:
        title = to_str(art.get("title"))
        if not title:
            continue
        tokens = set(normalize_title_tokens(title))
        prepared.append({
            "title": title,
            "tokens": tokens,
            "source": to_str(art.get("source"), "unbekannt"),
            "category": to_str(art.get("category"), "General"),
            "link": to_str(art.get("link")),
            "weight": float(art.get("weight") or 1.0),
        })

    clusters = []
    for item in prepared:
        assigned = None
        if item["tokens"]:
            for cluster in clusters:
                score = _jaccard(item["tokens"], cluster["tokens"])
                overlap = len(item["tokens"] & cluster["tokens"])
                if score >= 0.40 or overlap >= 3:
                    assigned = cluster
                    break
        if assigned is None:
            clusters.append({
                "tokens": set(item["tokens"]),
                "items": [item],
            })
        else:
            assigned["items"].append(item)
            assigned["tokens"].update(item["tokens"])

    ranked = []
    for cluster in clusters:
        items = cluster["items"]
        sources = []
        seen = set()
        categories = []
        cat_seen = set()
        total_weight = 0.0
        link = ""
        for it in items:
            src = it["source"]
            if src not in seen:
                seen.add(src)
                sources.append(src)
            cat = it["category"]
            if cat and cat not in cat_seen:
                cat_seen.add(cat)
                categories.append(cat)
            total_weight += it["weight"]
            if not link and it["link"]:
                link = it["link"]
        ranked.append({
            "title": _canonical_title([it["title"] for it in items]),
            "source_count": len(sources),
            "article_count": len(items),
            "sources": sources,
            "categories": categories,
            "link": link,
            "weight_sum": total_weight,
            "methode": "regelbasiert, ohne KI",
        })

    ranked.sort(
        key=lambda c: (c["source_count"], c["article_count"], c["weight_sum"]),
        reverse=True,
    )

    top = []
    for i, cluster in enumerate(ranked[:limit], start=1):
        entry = dict(cluster)
        entry.pop("weight_sum", None)
        entry["rank"] = i
        top.append(entry)
    return top


def build_rule_based_briefing(articles: list) -> dict:
    """Erzeugt den Überblick aus Feed-Titeln, klar als regelbasiert gekennzeichnet."""
    top5 = build_rule_based_top5(articles, limit=5)
    takeaways = []
    for item in top5:
        srcs = ", ".join(item["sources"][:6])
        if len(item["sources"]) > 6:
            srcs += ", …"
        takeaways.append(
            f"{item['title']} ({item['source_count']} Quellen: {srcs})"
        )

    if top5:
        lines = [
            f"Regelbasierter Überblick (ohne KI) vom {CURRENT_DATE_STR}.",
            "Auswahl: die fünf Meldungen mit der höchsten Häufung über unabhängige Quellen.",
        ]
        for item in top5:
            lines.append(
                f"{item['rank']}. {item['title']} – {item['source_count']} Quellen."
            )
        summary = " ".join(lines[:2]) + "\n" + "\n".join(lines[2:])
    else:
        summary = (
            f"Regelbasierter Überblick (ohne KI) vom {CURRENT_DATE_STR}: "
            "keine verwertbaren Feed-Titel in diesem Lauf."
        )

    return {
        "ampel_status": "GRAU",
        "ampel_reason_simple": "regelbasiert, ohne KI – keine LLM-Ampelbewertung.",
        "daily_executive_summary": summary,
        "daily_executive_summary_simple": summary,
        "key_takeaways": takeaways,
        "simple_key_takeaways": takeaways,
        "top5": top5,
        "synthesis_method": "regelbasiert, ohne KI",
        "market_regime": "keine KI-Bewertung",
        "top_risk": "keine KI-Bewertung",
        "game_theory_analysis": (
            "Keine Spieltheorie-Debatte: Der Überblick ist regelbasiert, ohne KI."
        ),
        "predictive_horizon": {
            "base_case_probability_pct": None,
            "base_case_summary": "keine KI-Prognose (regelbasiert, ohne KI).",
            "leading_indicators_to_watch": [],
        },
        "conflict_hotspots": [],
        "historical_precedents": [],
        "domestic_policy_matrix": [],
        "equity_rotation": {"top5_buys": [], "flop5_sells": []},
        "graph_network": {"nodes": [], "edges": []},
    }

TELEGRAM_OSINT_CHANNELS = [
    {"name": "UKMTO Alerts", "channel": "ukmto_official", "cat": "Schifffahrt", "klasse": "offiziell"},
    # War Monitor (@WarMonitors) und Intel Slava (@intelSlava) entfernt 05.12.2026: rainbet-Sponsoring.
    {"name": "Liveuamap", "channel": "liveuamap", "cat": "OSINT/Militär", "klasse": "osint", "sprache": "en",
     "vertrauen": "hinweis", "vertrauen_grund": "ukrainischer Ursprung"},
    {"name": "WarTranslated", "channel": "wartranslated", "cat": "OSINT/Militär", "klasse": "osint", "sprache": "en",
     "vertrauen": "eingeschraenkt", "vertrauen_grund": "ukrainebezogen, Quellen unregelmäßig"},
    {"name": "OSINT613", "channel": "osint613", "cat": "OSINT/Militär", "klasse": "osint", "sprache": "en",
     "vertrauen": "eingeschraenkt", "vertrauen_grund": "israelisch geprägt"},
    {"name": "Clash Report", "channel": "clashreport", "cat": "OSINT/Militär"},
    {"name": "BNO News", "channel": "bnonews", "cat": "Eilmeldungen", "klasse": "community"}
]


def to_str(val, default="") -> str:
    """Konvertiert jeden Wert (auch verschachtelte Dicts/Lists) garantiert in einen sauberen String."""
    if val is None:
        return default
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, dict):
        for k in ["summary", "text", "description", "content", "value", "reason", "point", "indicator", "takeaway", "forecast", "dynamics"]:
            if k in val and val[k]:
                return to_str(val[k], default)
        return str(val)
    if isinstance(val, list):
        items = [to_str(x) for x in val if x is not None]
        return ", ".join([i for i in items if i])
    return str(val).strip()


# ============================================================
# PIPELINE 1: GDELT PROJECT DOC 2.0 API
# ============================================================
def fetch_gdelt_data() -> list:
    logging.info("[GDELT] Starte Abfrage der GDELT DOC 2.0 API...")
    query = "(geopolitics OR military OR shipping OR centralbank OR sanctions OR embargo OR missile)"
    url = f"https://api.gdeltproject.org/api/v2/doc/doc?query={query}&mode=artlist&maxrecords=35&format=json&sort=date"
    
    articles = []
    try:
        # GDELT erlaubt höchstens eine Anfrage je 5 Sekunden (sonst HTTP 429): bis zu 3 Versuche mit Pause.
        res = None
        for versuch in range(3):
            res = requests.get(url, headers=FEED_HEADERS, timeout=12)
            if res.status_code != 429:
                break
            if versuch < 2:
                logging.warning(f"[GDELT] HTTP 429 (Versuch {versuch + 1}/3), warte 7 s")
                time.sleep(7)
            else:
                logging.warning("[GDELT] HTTP 429 (Versuch 3/3)")
        if res.status_code != 200:
            logging.warning(f"[GDELT] Abfrage ohne Erfolg: HTTP {res.status_code}")
        if res.status_code == 200:
            data = res.json()
            raw_arts = data.get("articles", [])
            for a in raw_arts:
                title = to_str(a.get("title"))
                link = to_str(a.get("url"))
                domain = to_str(a.get("domain"), "GDELT Global")
                seendate = to_str(a.get("seendate"))

                if title and link:
                    articles.append({
                        "title": title,
                        "summary": f"GDELT Realtime Event Signal von Source [{domain}] (Datum: {seendate})",
                        "link": link,
                        "source": f"GDELT ({domain})",
                        "category": "GDELT/OSINT",
                        "bias": "RAW-SIGNAL",
                        "weight": 1.1,
                        # GDELT DOC erfasst vor allem Web-Nachrichten, zählt deshalb als Mainstream
                        "klasse": "mainstream", "region": "Global", "land": None, "sprache": None,
                        "published": None,
                    })
            pipeline_health["gdelt_articles"] = len(articles)
            logging.info(f"[GDELT] {len(articles)} Signale erfolgreich geladen.")
    except Exception as e:
        logging.warning(f"[GDELT] Fehler bei Abfrage: {e}")
    
    return articles


# ============================================================
# PIPELINE 2: TELEGRAM OSINT CHANNEL STREAM
# ============================================================
_TG_NACHRICHT = re.compile(
    r'data-post="(?P<post>[^"]+)".*?<div class="tgme_widget_message_text[^"]*"[^>]*>(?P<text>.*?)</div>'
    r'(?:.*?<time[^>]*datetime="(?P<zeit>[^"]+)")?',
    re.DOTALL,
)


def fetch_single_telegram_channel(item: dict) -> list:
    """Öffentliche Web-Vorschau t.me/s/<kanal> (ohne Konto). Kanäle ohne Vorschau liefern nichts."""
    channel = item["channel"]
    source_name = item["name"]
    category = item["cat"]
    url = f"https://t.me/s/{channel}"

    posts = []
    try:
        res = requests.get(url, headers=FEED_HEADERS, timeout=10)
        if res.status_code != 200 or "/s/" not in res.url:
            feed_fehler[f"Telegram @{channel}"] = f"HTTP {res.status_code}" if res.status_code != 200 else "keine öffentliche Vorschau"
            return []
        bloecke = res.text.split('class="tgme_widget_message_wrap')[1:]
        for block in bloecke[-20:]:
            m = _TG_NACHRICHT.search(block)
            if not m:
                continue
            clean_msg = re.sub(r"<br\s*/?>", " ", m.group("text"))
            clean_msg = re.sub(r"<[^>]+>", "", clean_msg)
            clean_msg = re.sub(r"\s+", " ", html.unescape(clean_msg)).strip()
            if len(clean_msg) > 20:
                post = {
                    "title": clean_msg[:160],
                    "summary": clean_msg[:300],
                    "link": f"https://t.me/{m.group('post')}",
                    "source": f"Telegram: @{channel}",
                    "category": category,
                    "bias": "TELEGRAM-RAW-OSINT",
                    "weight": 1.0,
                    "klasse": item.get("klasse", "osint"), "region": item.get("region", "Global"),
                    "land": None, "sprache": item.get("sprache", "en"),
                    "published": m.group("zeit"),
                }
                if item.get("vertrauen"):
                    post["vertrauen"] = item["vertrauen"]
                if item.get("vertrauen_grund"):
                    post["vertrauen_grund"] = item["vertrauen_grund"]
                posts.append(post)
        if not posts:
            feed_fehler[f"Telegram @{channel}"] = "keine Beiträge erkannt"
    except Exception as e:
        feed_fehler[f"Telegram @{channel}"] = type(e).__name__
        logging.debug(f"[TELEGRAM] Fehler bei @{channel}: {e}")

    return posts


def fetch_all_telegram_osint() -> list:
    logging.info(f"[TELEGRAM] Starte Ingestion für {len(TELEGRAM_OSINT_CHANNELS)} OSINT-Kanäle...")
    all_posts = []
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(fetch_single_telegram_channel, ch) for ch in TELEGRAM_OSINT_CHANNELS]
        for f in as_completed(futures):
            res = f.result()
            if res:
                all_posts.extend(res)

    pipeline_health["telegram_posts"] = len(all_posts)
    logging.info(f"[TELEGRAM] {len(all_posts)} Live-Meldungen erfasst.")
    return all_posts


# ============================================================
# ZUSATZEINGABE: Sammler auf sarah (scripts/sarah_abholen.sh spiegelt die Tagesdateien auf die Box)
# ============================================================
SARAH_DIR = os.environ.get("ARGUS_SARAH_DIR", "/workspace/argus-sarah-daten")
SARAH_MAX_ALTER_STUNDEN = 36


def lade_sarah_eintraege(vorhandene: list, verzeichnis: str = None, jetzt: datetime = None) -> list:
    """Liest die vom Sammler auf sarah gesammelten Einträge der letzten 36 Stunden (JSONL je Tag).

    Nur zusätzliche Eingabe: Einträge, deren Link schon im Live-Abruf steckt, werden übersprungen.
    Gewicht, Tendenz, Region und Land kommen aus sources.py bzw. TELEGRAM_OSINT_CHANNELS. Fehlt das Verzeichnis
    oder ist es leer, passiert nichts (Rückgabe: leere Liste).
    """
    verzeichnis = os.path.join(verzeichnis or SARAH_DIR, "feeds")
    if not os.path.isdir(verzeichnis):
        return []
    jetzt = jetzt or datetime.now(timezone.utc)
    grenze = jetzt.timestamp() - SARAH_MAX_ALTER_STUNDEN * 3600
    bekannte_links = {a.get("link") for a in vorhandene if a.get("link")}
    stamm = {s.get("name"): s for s in SOURCES}
    tg = {"Telegram: @" + c["channel"]: c for c in TELEGRAM_OSINT_CHANNELS}
    neue = []
    for datei in sorted(os.listdir(verzeichnis))[-3:]:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.jsonl", datei):
            continue
        try:
            with open(os.path.join(verzeichnis, datei), encoding="utf-8") as f:
                zeilen = f.readlines()
        except OSError:
            continue
        for zeile in zeilen:
            try:
                e = json.loads(zeile)
                abruf = datetime.fromisoformat(e["abruf"]).timestamp()
            except Exception:
                continue
            link = e.get("url") or ""
            if abruf < grenze or not e.get("titel") or link in bekannte_links:
                continue
            bekannte_links.add(link)
            q = stamm.get(e.get("quelle"), {})
            kanal = tg.get(e.get("quelle"), {})
            eintrag = {
                "title": e["titel"], "summary": e.get("zusammenfassung", ""), "link": link,
                "source": e.get("quelle"), "category": e.get("kategorie") or q.get("cat", "General"),
                "bias": q.get("bias", "TELEGRAM-RAW-OSINT" if kanal else "NEUTRAL"),
                "weight": q.get("weight", 1.0 if kanal else 0.8),
                "klasse": e.get("klasse") or q.get("klasse", "mainstream"),
                "region": q.get("region", kanal.get("region", "Global")), "land": q.get("land"),
                "sprache": e.get("sprache") or q.get("sprache"), "published": e.get("veroeffentlicht"),
            }
            for feld in ("vertrauen", "vertrauen_grund"):
                if kanal.get(feld):
                    eintrag[feld] = kanal[feld]
            neue.append(eintrag)
    if neue:
        logging.info(f"[SARAH] {len(neue)} zusätzliche Einträge aus dem Sammler auf sarah.")
    return neue



# ============================================================
# PIPELINE 3: OPENSKY LIVE ADS-B TRACKER
# ============================================================
def fetch_opensky_flights() -> list:
    regions = [
        {"name": "Schwarzes Meer / Osteuropa", "bbox": (40.0, 25.0, 52.0, 42.0)},
        {"name": "Naher Osten / Rotes Meer", "bbox": (12.0, 32.0, 36.0, 52.0)},
        {"name": "Taiwan-Straße / Ostasien", "bbox": (15.0, 115.0, 28.0, 126.0)},
    ]

    mil_keywords = ["FORTE", "LAGR", "HOMER", "JAKE", "DUKE", "HAWK", "RRR", "NATO", "CNV", "NAVY", "USAF", "BAF", "GAF"]
    flight_hotspots = []
    total_found = 0

    auth = (OPENSKY_USER, OPENSKY_PASSWORD) if (OPENSKY_USER and OPENSKY_PASSWORD) else None

    for reg in regions:
        lamin, lomin, lamax, lomax = reg["bbox"]
        url = f"https://opensky-network.org/api/states/all?lamin={lamin}&lomin={lomin}&lamax={lamax}&lomax={lomax}"

        try:
            res = requests.get(url, auth=auth, headers=FEED_HEADERS, timeout=10)
            if res.status_code == 200:
                data = res.json()
                states = data.get("states", []) or []
                
                region_count = 0
                for st in states:
                    callsign = (st[1] or "").strip()
                    longitude = st[5]
                    latitude = st[6]
                    altitude = st[7]
                    velocity = st[9]
                    on_ground = st[8]

                    if latitude is None or longitude is None or on_ground:
                        continue

                    is_mil = any(kw in callsign.upper() for kw in mil_keywords)

                    # Nur militärisch erkennbare Callsigns; zivile Flüge sind kein Brennpunkt.
                    if is_mil:
                        alt_km = round((altitude or 0) / 1000, 1)
                        speed_kmh = round((velocity or 0) * 3.6)
                        display_name = f"Flug {callsign}" if callsign else f"ADS-B Signal {st[0][:6].upper()}"

                        flight_hotspots.append({
                            "name": display_name,
                            "region": reg["name"],
                            "lat": float(latitude),
                            "lon": float(longitude),
                            "lng": float(longitude),
                            "type": "flight",
                            "intensity": "INFO",
                            "description": f"Callsign: {callsign or 'Unbekannt'} | Höhe: {alt_km} km | Speed: {speed_kmh} km/h",
                            "impact": f"Militärisch erkennbares Callsign, OpenSky ({reg['name']}); Flugbewegung, kein Lagebefund"
                        })
                        region_count += 1
                        total_found += 1
        except Exception as e:
            logging.warning(f"[OPENSKY] Fehler bei Abfrage von {reg['name']}: {e}")

    # Keine erfundenen Ersatzflüge: ohne echte OpenSky-Antwort bleibt die Liste leer, der Status sagt es ehrlich.
    if not flight_hotspots:
        pipeline_health["opensky_status"] = "KEINE DATEN (OpenSky nicht erreichbar oder leer)"
        return []

    pipeline_health["opensky_status"] = f"SUCCESS ({total_found} Signale)"
    return flight_hotspots


# ============================================================
# PERSISTENTES GRAPHEN MERGING & DECAY
# ============================================================
def load_existing_graph(filepath="data.json") -> dict:
    if not os.path.exists(filepath):
        return {"nodes": [], "edges": []}
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            old_data = json.load(f)
            gn = old_data.get("graph_network", {})
            if isinstance(gn, dict):
                return {
                    "nodes": gn.get("nodes", []),
                    "edges": gn.get("edges", gn.get("links", []))
                }
    except Exception as e:
        logging.warning(f"[GRAPH Memory] Konnte alten Graphen nicht laden: {e}")
    return {"nodes": [], "edges": []}


def merge_and_decay_graph(new_graph: dict, old_graph: dict, max_age_days: int = 14) -> dict:
    now_dt = datetime.now(timezone.utc)
    today_str = now_dt.strftime("%Y-%m-%d")

    node_dict = {}

    for n in old_graph.get("nodes", []):
        if not isinstance(n, dict): continue
        raw_id = to_str(n.get("id") or n.get("name") or n.get("label", ""))
        nid = raw_id.lower()
        if not nid: continue

        node_dict[nid] = {
            "id": nid,
            "label": to_str(n.get("label") or n.get("name"), raw_id),
            "group": to_str(n.get("group"), "actor"),
            "val": int(n.get("val", 5)),
            "first_seen": to_str(n.get("first_seen"), today_str),
            "last_seen": to_str(n.get("last_seen"), today_str),
            "seen_today": False
        }

    for n in new_graph.get("nodes", []):
        if not isinstance(n, dict): continue
        raw_id = to_str(n.get("id") or n.get("name") or n.get("label", ""))
        nid = raw_id.lower()
        if not nid: continue

        new_val = int(n.get("val", 5))
        new_group = to_str(n.get("group"), "actor")
        new_label = to_str(n.get("label") or n.get("name"), raw_id)

        if nid in node_dict:
            node_dict[nid]["val"] = min(22, node_dict[nid]["val"] + max(1, new_val // 2))
            node_dict[nid]["last_seen"] = today_str
            node_dict[nid]["seen_today"] = True
            if new_group and new_group != "actor":
                node_dict[nid]["group"] = new_group
        else:
            node_dict[nid] = {
                "id": nid,
                "label": new_label,
                "group": new_group,
                "val": max(5, new_val),
                "first_seen": today_str,
                "last_seen": today_str,
                "seen_today": True
            }

    final_nodes = []
    for nid, n in node_dict.items():
        if not n["seen_today"]:
            try:
                last_dt = datetime.strptime(n["last_seen"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
                age_days = (now_dt - last_dt).days
            except Exception:
                age_days = 0

            if age_days > max_age_days:
                continue
            else:
                n["val"] = max(3, n["val"] - 1)

        del n["seen_today"]
        final_nodes.append(n)

    valid_node_ids = {n["id"] for n in final_nodes}
    edge_dict = {}

    for e in old_graph.get("edges", []):
        if not isinstance(e, dict): continue
        src = to_str(e.get("from") or e.get("source")).lower()
        tgt = to_str(e.get("to") or e.get("target")).lower()
        if not src or not tgt: continue

        edge_key = f"{src}-->{tgt}"
        edge_dict[edge_key] = {
            "from": src, "to": tgt, "source": src, "target": tgt,
            "label": to_str(e.get("label")), "last_seen": to_str(e.get("last_seen"), today_str), "seen_today": False
        }

    for e in new_graph.get("edges", []):
        if not isinstance(e, dict): continue
        src = to_str(e.get("from") or e.get("source")).lower()
        tgt = to_str(e.get("to") or e.get("target")).lower()
        if not src or not tgt: continue

        edge_key = f"{src}-->{tgt}"
        lbl = to_str(e.get("label"))

        if edge_key in edge_dict:
            edge_dict[edge_key]["last_seen"] = today_str
            edge_dict[edge_key]["seen_today"] = True
            if lbl: edge_dict[edge_key]["label"] = lbl
        else:
            edge_dict[edge_key] = {
                "from": src, "to": tgt, "source": src, "target": tgt,
                "label": lbl, "last_seen": today_str, "seen_today": True
            }

    final_edges = []
    for e_key, e in edge_dict.items():
        if e["from"] not in valid_node_ids or e["to"] not in valid_node_ids:
            continue

        if not e["seen_today"]:
            try:
                last_dt = datetime.strptime(e["last_seen"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
                age_days = (now_dt - last_dt).days
            except Exception:
                age_days = 0

            if age_days > max_age_days:
                continue

        del e["seen_today"]
        final_edges.append(e)

    pipeline_health["graph_merge_status"] = f"SUCCESS ({len(final_nodes)} Nodes)"
    return {"nodes": final_nodes, "edges": final_edges, "links": final_edges}


def select_balanced_articles(articles: list, max_count: int = 140) -> list:
    if not articles:
        return []

    sorted_articles = sorted(articles, key=lambda x: x.get("weight", 1.0), reverse=True)
    cat_groups = {}
    for a in sorted_articles:
        cat = a.get("category", "General")
        if cat not in cat_groups:
            cat_groups[cat] = []
        cat_groups[cat].append(a)

    balanced = []
    while len(balanced) < max_count and any(cat_groups.values()):
        for cat in list(cat_groups.keys()):
            if cat_groups[cat]:
                balanced.append(cat_groups[cat].pop(0))
            if len(balanced) >= max_count:
                break
    return balanced


def harmonize_and_validate_schema(data: dict, debate_summary: str, live_flights: list = None, old_graph: dict = None) -> dict:
    if not isinstance(data, dict):
        data = {}

    # 1. AMPEL & TEXTE ABSICHERN
    # Weder die Regeln noch das optionale lokale LLM bewerten die Ampel: ohne Wert bleibt sie GRAU.
    default_ampel = "GRAU"
    default_reason = "regelbasiert, ohne KI – keine LLM-Ampelbewertung."
    data["ampel_status"] = to_str(data.get("ampel_status"), default_ampel).upper()
    data["ampel_reason_simple"] = to_str(data.get("ampel_reason_simple"), default_reason)
    
    exec_sum = to_str(data.get("daily_executive_summary"), "Für diesen Durchlauf liegt kein vollständiges Briefing vor.")
    data["daily_executive_summary"] = exec_sum
    data["daily_executive_summary_simple"] = to_str(data.get("daily_executive_summary_simple"), exec_sum)

    # 2. KEY TAKEAWAYS DUAL-MAPPING
    raw_takeaways = data.get("key_takeaways") or data.get("simple_key_takeaways") or []
    if not isinstance(raw_takeaways, list):
        raw_takeaways = [raw_takeaways] if raw_takeaways else []
    
    clean_takeaways = []
    for t in raw_takeaways:
        s = to_str(t)
        if s and s != "[object Object]":
            clean_takeaways.append(s)
    
    data["key_takeaways"] = clean_takeaways
    data["simple_key_takeaways"] = clean_takeaways

    # 3. GEOSCORE & DEFCON: fehlende Werte bleiben leer, es werden keine Kennzahlen erfunden.
    geoscore_val = data.get("overall_geoscore")
    if geoscore_val is None:
        geoscore_val = data.get("geoscore")
    geoscore_num = _optional_int(geoscore_val)
    if geoscore_num is None:
        data["overall_geoscore"] = None
        data["geoscore"] = {"current_score": None, "status": "nicht bewertet (keine KI-Bewertung)"}
    else:
        data["overall_geoscore"] = geoscore_num
        data["geoscore"] = {"current_score": geoscore_num, "status": "bewertet"}

    defcon_val = data.get("defcon_level")
    if defcon_val is None:
        defcon_val = data.get("defcon")
    defcon_num = _optional_int(defcon_val)
    if defcon_num is None:
        data["defcon_level"] = None
        data["defcon"] = None
        data["defcon_status"] = {"level": None, "label": "nicht bewertet (keine KI-Bewertung)"}
    else:
        data["defcon_level"] = defcon_num
        data["defcon"] = defcon_num
        data["defcon_status"] = {"level": defcon_num, "label": f"DEFCON {defcon_num}"}

    data["market_regime"] = to_str(data.get("market_regime"), "keine KI-Bewertung")
    data["top_risk"] = to_str(data.get("top_risk"), "keine KI-Bewertung")

    # 4. ANALYSE-TEXT (früher "Schwarm-Debatte")
    ds_clean = to_str(debate_summary)
    data["game_theory_analysis"] = to_str(data.get("game_theory_analysis"), ds_clean if ds_clean else "Keine Spieltheorie-Debatte erfasst.")

    # 5. HOTSPOTS MIT AUTOMATISCHER LAT/LON-KORREKTUR
    hotspots = data.get("conflict_hotspots", [])
    if not isinstance(hotspots, list): hotspots = []

    cleaned_hotspots = []
    for h in hotspots:
        if isinstance(h, dict):
            try:
                raw_lat = float(h.get("lat", 0))
                raw_lon = float(h.get("lon") if "lon" in h else h.get("lng", 0))

                if abs(raw_lat) > 90 and abs(raw_lon) <= 90:
                    raw_lat, raw_lon = raw_lon, raw_lat

                h["lat"] = raw_lat
                h["lon"] = raw_lon
                h["lng"] = raw_lon
                h["name"] = to_str(h.get("name") or h.get("region"), "Hotspot")
                h["region"] = to_str(h.get("region") or h.get("name"), "Region")
                h["description"] = to_str(h.get("description") or h.get("impact"), "Erhöhte Aktivität")
                h["impact"] = to_str(h.get("impact") or h.get("description"), "Geopolitische Auswirkung")
                h["type"] = to_str(h.get("type"), "conflict").lower()
                cleaned_hotspots.append(h)
            except (ValueError, TypeError):
                continue

    if live_flights and isinstance(live_flights, list):
        cleaned_hotspots.extend(live_flights)

    data["conflict_hotspots"] = cleaned_hotspots

    # 6. HISTORISCHE PARALLELEN
    hist = data.get("historical_precedents", [])
    clean_hist = []
    if isinstance(hist, list):
        for h in hist:
            if isinstance(h, dict):
                c_evt = to_str(h.get("current_event") or h.get("event"), "Aktuelles Ereignis")
                h_ana = to_str(h.get("historical_analog") or h.get("similarity"), "Historische Parallele")
                t_away = to_str(h.get("takeaway"), "")
                clean_hist.append({
                    "event": c_evt,
                    "current_event": c_evt,
                    "historical_analog": h_ana,
                    "similarity": h_ana,
                    "takeaway": t_away
                })
    data["historical_precedents"] = clean_hist

    # 7. PREDICTIVE HORIZON (Zukunfts-Prognose Matrix)
    ph = data.get("predictive_horizon", [])
    if isinstance(ph, dict):
        prob = _optional_int(ph.get("base_case_probability_pct"))
        summary = to_str(ph.get("base_case_summary"), "keine KI-Prognose (regelbasiert, ohne KI).")
        inds = ph.get("leading_indicators_to_watch", [])
        clean_inds = [to_str(x) for x in inds if to_str(x)]
        data["predictive_horizon"] = {
            "base_case_probability_pct": prob,
            "base_case_summary": summary,
            "leading_indicators_to_watch": clean_inds,
            "horizon_list": []
        }
    elif isinstance(ph, list) and len(ph) > 0:
        first_item = ph[0] if isinstance(ph[0], dict) else {}
        indicators = first_item.get("early_warning_indicators", []) if isinstance(first_item, dict) else []
        clean_inds = [to_str(ind) for ind in indicators if to_str(ind)]
        summary = to_str(first_item.get("forecast"), "Stabile Trendfortsetzung.") if isinstance(first_item, dict) else to_str(first_item)
        data["predictive_horizon"] = {
            "base_case_probability_pct": None,
            "base_case_summary": summary,
            "leading_indicators_to_watch": clean_inds,
            "horizon_list": ph
        }
    else:
        data["predictive_horizon"] = {
            "base_case_probability_pct": None,
            "base_case_summary": "keine KI-Prognose (regelbasiert, ohne KI).",
            "leading_indicators_to_watch": [],
            "horizon_list": []
        }

    # 8. INNENPOLITIK MATRIX
    dpm = data.get("domestic_policy_matrix", [])
    clean_dpm = []
    if isinstance(dpm, list):
        for m in dpm:
            if isinstance(m, dict):
                clean_dpm.append({
                    "region": to_str(m.get("region"), "Region"),
                    "stability": to_str(m.get("stability"), "GELB").upper(),
                    "dynamics": to_str(m.get("dynamics") or m.get("spillover"), "Lage im Wandel.")
                })
    data["domestic_policy_matrix"] = clean_dpm

    # 9. EQUITY ROTATION (Aktien Top/Flop)
    eq = data.get("equity_rotation", {})
    if not isinstance(eq, dict): eq = {}
    sp = data.get("stock_picks", {})
    if not isinstance(sp, dict): sp = {}

    buys = eq.get("top5_buys") or sp.get("top_5_buys") or []
    sells = eq.get("flop5_sells") or sp.get("flop_5_sells") or []

    def clean_stock_list(items, default_type="BUY"):
        formatted = []
        if isinstance(items, list):
            for b in items:
                if isinstance(b, dict):
                    formatted.append({
                        "ticker": to_str(b.get("ticker") or b.get("asset"), default_type),
                        "name": to_str(b.get("name") or b.get("asset"), "Sektor"),
                        "asset": to_str(b.get("asset") or b.get("name"), "Sektor"),
                        "reason": to_str(b.get("reason"), "Positiver Makro-Impuls")
                    })
                elif isinstance(b, str) and b.strip():
                    formatted.append({
                        "ticker": default_type,
                        "name": b.strip(),
                        "asset": b.strip(),
                        "reason": "Makro-Impuls"
                    })
        return formatted

    f_buys = clean_stock_list(buys, "BUY")
    f_sells = clean_stock_list(sells, "SELL")

    data["equity_rotation"] = {"top5_buys": f_buys, "flop5_sells": f_sells}
    data["stock_picks"] = {"top_5_buys": f_buys, "flop_5_sells": f_sells}

    # 10. KASKADEN-GRAPH
    raw_gn = data.get("graph_network", {})
    if not isinstance(raw_gn, dict): raw_gn = {"nodes": [], "edges": []}
    data["graph_network"] = merge_and_decay_graph(raw_gn, old_graph or {"nodes": [], "edges": []})

    data["timestamp"] = datetime.now(timezone.utc).isoformat()
    data["pipeline_health"] = pipeline_health

    return data


def _feed_zeit(entry) -> str | None:
    t = entry.get("published_parsed") or entry.get("updated_parsed")
    if not t:
        return None
    try:
        return datetime(*t[:6], tzinfo=timezone.utc).isoformat()
    except Exception:
        return None


def fetch_single_feed(source: dict) -> list:
    url = source.get("url")
    name = source.get("name", "Unknown")
    category = source.get("cat", source.get("category", "General"))
    bias = source.get("bias", "NEUTRAL")
    weight = source.get("weight", 1.0)

    if not url or not isinstance(url, str): return []
    url = url.strip().strip("[]()")

    if url.startswith("/"):
        url = f"{RSSHUB_BASE_URL.rstrip('/')}{url}"

    articles = []
    try:
        parsed, status = None, None
        for headers in (RSS_HEADERS, FEED_HEADERS):
            response = requests.get(url, headers=headers, timeout=FEED_TIMEOUT, allow_redirects=True)
            status = response.status_code
            if status == 200:
                parsed = feedparser.parse(response.content)
                if parsed.entries:
                    break
            if status in (404, 410, 429):
                break  # anderer User-Agent ändert daran nichts; 429 nicht erneut anfragen
        if status != 200:
            feed_fehler[name] = f"HTTP {status}"
            return []
        if not parsed or not parsed.entries:
            feed_fehler[name] = "leer"
            return []

        # Alle Einträge einlesen (früher nur 8); die Gewichtung je Quelle passiert in signale.py.
        for entry in parsed.entries:
            title = html.unescape(to_str(entry.get("title")))
            summary = to_str(entry.get("summary") or entry.get("description"))
            link = to_str(entry.get("link"))
            summary_clean = html.unescape(re.sub(r"<[^>]+>", "", summary))[:300]

            if title:
                articles.append({
                    "title": title, "summary": summary_clean, "link": link,
                    "source": name, "category": category, "bias": bias, "weight": weight,
                    "klasse": source.get("klasse", "mainstream"), "region": source.get("region", "Global"),
                    "land": source.get("land"), "sprache": source.get("sprache"),
                    "published": _feed_zeit(entry),
                })
        return articles
    except Exception as e:
        feed_fehler[name] = type(e).__name__
        return []


feed_fehler: dict = {}


def fetch_all_feeds(sources_list: list) -> list:
    pipeline_health["feeds_total"] = len(sources_list)
    all_articles = []
    successful = 0
    failed = 0

    logging.info(f"Starte RSS-Ingestion für {len(sources_list)} Quellen...")
    with ThreadPoolExecutor(max_workers=MAX_FEED_WORKERS) as executor:
        future_to_source = {executor.submit(fetch_single_feed, src): src for src in sources_list}
        for future in as_completed(future_to_source):
            res = future.result()
            if res:
                all_articles.extend(res)
                successful += 1
            else:
                failed += 1

    pipeline_health["feeds_successful"] = successful
    pipeline_health["feeds_failed"] = failed
    if feed_fehler:
        from collections import Counter
        gruende = Counter(feed_fehler.values())
        logging.warning("[FEEDS] Fehlgeschlagen nach Grund: " + ", ".join(f"{g}: {n}" for g, n in gruende.most_common()))
        logging.info("[FEEDS] Fehlerliste: " + "; ".join(f"{k} ({v})" for k, v in sorted(feed_fehler.items())))
    return all_articles


# ============================================================
# OPTIONALES LOKALES OPEN-SOURCE-LLM (OLLAMA)
# ============================================================
def ollama_model_available() -> tuple:
    """Prüft, ob unter OLLAMA_HOST ein Ollama läuft und OLLAMA_MODEL geladen ist."""
    try:
        res = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
    except requests.RequestException as e:
        return False, f"Ollama unter {OLLAMA_HOST} nicht erreichbar ({type(e).__name__})"
    if res.status_code != 200:
        return False, f"Ollama antwortet mit HTTP {res.status_code}"
    try:
        names = [to_str(m.get("name")) for m in (res.json().get("models") or []) if isinstance(m, dict)]
    except ValueError:
        return False, "Ollama lieferte keine gültige Modellliste"
    wanted = OLLAMA_MODEL if ":" in OLLAMA_MODEL else f"{OLLAMA_MODEL}:latest"
    if wanted in names or OLLAMA_MODEL in names:
        return True, "ok"
    return False, f"Modell {OLLAMA_MODEL} ist nicht geladen (vorhanden: {', '.join(names) or 'keine'})"


def ollama_chat(system_prompt: str, user_prompt: str, temperature: float = 0.2, num_predict: int = 900) -> str:
    """Ein Aufruf an die lokale Ollama-Chat-API (/api/chat). Gibt den Antworttext oder '' zurück."""
    try:
        res = requests.post(
            f"{OLLAMA_HOST}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "stream": False,
                **({"think": OLLAMA_THINK_WERT} if OLLAMA_THINK_WERT is not None else {}),
                "options": {
                    "temperature": temperature,
                    "num_ctx": OLLAMA_NUM_CTX,
                    "num_predict": num_predict,
                    **({"num_thread": OLLAMA_NUM_THREAD} if OLLAMA_NUM_THREAD else {}),
                },
            },
            timeout=OLLAMA_TIMEOUT,
        )
    except requests.RequestException as e:
        pipeline_health["errors"].append(f"Ollama nicht erreichbar: {type(e).__name__}")
        logging.warning(f"[OLLAMA] Anfrage fehlgeschlagen: {e}")
        return ""
    if res.status_code != 200:
        pipeline_health["errors"].append(f"Ollama HTTP {res.status_code}")
        logging.warning(f"[OLLAMA] HTTP {res.status_code}")
        return ""
    try:
        return to_str((res.json().get("message") or {}).get("content"))
    except (ValueError, AttributeError):
        pipeline_health["errors"].append("Ollama lieferte keine gültige Antwort")
        return ""


EINORDNUNG_SYSTEM = (
    "Du bist ein nüchterner Lageanalyst. Du erhältst ausschließlich regelbasiert berechnete Kennzahlen. "
    "Schreibe auf Deutsch eine Einordnung von 150 bis 250 Wörtern in ganzen Sätzen, ohne Überschriften und ohne Listen. "
    "Verwende nur Länder, Zahlen und Sachverhalte, die in den Kennzahlen stehen. Erfinde keine Ereignisse, Ursachen, "
    "Namen oder Zahlen, und nenne keine Nachrichten, die nicht in den Kennzahlen stehen. Wenn etwas unklar ist, sag das. "
    "Gib keine Anlageempfehlungen."
)


def kennzahlen_text(lg: dict) -> str:
    """Kompakte, deterministische Textfassung der Kennzahlen für das Modell."""
    de = lage.de
    z = []
    g = lg.get("gdelt", {})
    if g.get("status") == "OK":
        z.append(f"GDELT-Konfliktereignisse (CAMEO 18–20), letzte 24 Stunden, Stichprobe 24 Stundendateien: "
                 f"Anteil an allen Ereignissen {de(g.get('konfliktanteil_24h_pct'))} % gegenüber {de(g.get('konfliktanteil_7t_pct'))} % im 7-Tage-Mittel (z {de(g.get('konfliktanteil_z'))}).")
        z.append("Brennpunkte (Land: Ereignisse 24 h; 7-Tage-Mittel; Faktor; z; mittlerer Ton 24 h gegenüber 7 Tagen):")
        for l in lg.get("brennpunkte", []):
            z.append(f"- {l['land']}: {l['ereignisse_24h']}; {de(l['mittel_7t'], 1)}; {de(l['faktor'])}; {de(l['z'])}; Ton {de(l['ton_24h'])} gegenüber {de(l['ton_7t'])}")
    else:
        z.append(f"GDELT: {g.get('status')}")
    m = lg.get("maerkte", {})
    teile = []
    for key in ("brent", "gold", "vix", "eurusd", "us10y"):
        e = m.get(key, {})
        if e.get("status") == "OK":
            teile.append(f"{e['name']} {de(e['wert'])} (1 Tag {de(e['aenderung_1t_pct'], 1, True)} %, 5 Tage {de(e['aenderung_5t_pct'], 1, True)} %)")
    if teile:
        z.append("Märkte (Schlusskurse " + (m.get("vix", {}).get("stand") or "") + "): " + "; ".join(teile) + ".")
    if isinstance(m.get("zinskurve_10j_3m_pp"), (int, float)):
        z.append(f"Zinskurve 10 Jahre minus 3 Monate: {de(m['zinskurve_10j_3m_pp'], 2, True)} Prozentpunkte.")
    f = lg.get("militaerfluege", {})
    if f.get("regionen"):
        z.append("Militärisch markierte Luftfahrzeuge (Momentaufnahme adsb.lol): " +
                 "; ".join(f"{k} {v}" for k, v in f["regionen"].items()) + ".")
    sig = lg.get("signale", [])
    z.append("Regel-Signale: " + ("; ".join(f"[{s['stufe']}] {s['text']}" for s in sig) if sig else "keine") + ".")
    idx = lg.get("index", {})
    z.append(f"Lage-Index (Regel): {idx.get('wert')} von 100, Ampel {lg.get('ampel')}. Markt-Regime: {lg.get('markt_regime')}.")
    return "\n".join(z)


def _pruefe_einordnung(text: str, eingabe: str) -> str:
    """Gibt einen Ablehnungsgrund zurück oder '' wenn der Text die Prüfungen besteht."""
    woerter = len(text.split())
    if woerter < 100 or woerter > 330:
        return f"Länge {woerter} Wörter"
    def zahlen(s):
        return {x.replace(",", ".").rstrip(".") for x in re.findall(r"\d+(?:[.,]\d+)?", s)}
    erlaubt = zahlen(eingabe) | {str(i) for i in range(0, 11)} | {"24", "100", "150", "250"}
    fremd = sorted(zahlen(text) - erlaubt)
    if len(fremd) > 2:
        return "Zahlen ohne Grundlage: " + ", ".join(fremd[:6])
    fremde_laender = [n for n in set(lage.FIPS.values()) if n in text and n not in eingabe]
    if fremde_laender:
        return "Länder ohne Grundlage: " + ", ".join(sorted(fremde_laender)[:5])
    return ""


def einordnung_lokal(lg: dict) -> dict:
    """Kurze Einordnung eines lokalen Open-Source-Modells, nur aus den Kennzahlen. Bei Fehlern leer."""
    leer = {"text": "", "modell": OLLAMA_MODEL}
    ok, reason = ollama_model_available()
    if not ok:
        pipeline_health["llm_status"] = "NICHT VERFÜGBAR"
        pipeline_health["errors"].append(reason)
        return {**leer, "status": f"NICHT VERFÜGBAR ({reason})"}
    eingabe = kennzahlen_text(lg)
    prompt = ("Kennzahlen des heutigen Laufs:\n\n" + eingabe +
              "\n\nAufgabe: Ordne diese Kennzahlen in 150 bis 250 Wörtern ein. Was ist auffällig gegenüber dem Normalniveau, "
              "was ist unauffällig, und was sollte man im Blick behalten? Nur auf Basis der Kennzahlen.")
    start = time.time()
    text = ollama_chat(EINORDNUNG_SYSTEM, prompt, temperature=0.2, num_predict=OLLAMA_NUM_PREDICT).strip()
    dauer = round(time.time() - start, 1)
    pipeline_health["llm_dauer_s"] = dauer
    if not text:
        pipeline_health["llm_status"] = "KEINE AUSGABE"
        return {**leer, "status": f"KEINE AUSGABE ({dauer} s)"}
    grund = _pruefe_einordnung(text, eingabe)
    if grund:
        pipeline_health["llm_status"] = "VERWORFEN"
        logging.warning(f"[OLLAMA] Einordnung verworfen: {grund}")
        return {**leer, "status": f"VERWORFEN ({grund})", "dauer_s": dauer}
    pipeline_health["llm_status"] = "AKTIV"
    pipeline_health["synthesizer_status"] = "EINORDNUNG"
    logging.info(f"[OLLAMA] Einordnung von {OLLAMA_MODEL} übernommen ({dauer} s, {len(text.split())} Wörter).")
    return {"text": text, "modell": OLLAMA_MODEL, "label": f"Einordnung (Modell {OLLAMA_MODEL}, automatisch)",
            "status": "OK", "dauer_s": dauer, "woerter": len(text.split())}


def lage_in_briefing(data: dict, lg: dict, live_flights: list) -> dict:
    """Überträgt die regelbasierte Lage in die Dashboard-Felder (Ampel, Geoscore, Regime, Hotspots, Überblick)."""
    de = lage.de
    data = dict(data)
    data["lage"] = lg
    data["ampel_status"] = lg["ampel"]
    data["ampel_reason_simple"] = lg["ampel_grund"]
    data["overall_geoscore"] = lg["index"]["wert"]
    data["geoscore"] = lg["index"]["wert"]
    data["market_regime"] = lg["markt_regime"]
    sig = [s for s in lg.get("signale", []) if s["stufe"] in ("hoch", "erhöht")]
    sig.sort(key=lambda s: 0 if s["stufe"] == "hoch" else 1)
    data["top_risk"] = sig[0]["text"] if sig else "keine Regel-Signale"
    data["predictive_horizon"] = {
        "base_case_probability_pct": None,
        "base_case_summary": "keine Prognose (regelbasiert, ohne KI).",
        "leading_indicators_to_watch": [s["text"] for s in lg.get("signale", [])][:8],
    }
    hotspots = []
    for l in lg.get("brennpunkte", []):
        if l.get("lat") is None or l.get("lon") is None:
            continue
        stufe = next((s["stufe"] for s in lg.get("signale", []) if s["text"].startswith(l["land"] + ":")), None)
        hotspots.append({
            "name": l["land"], "region": l["land"], "lat": l["lat"], "lon": l["lon"], "lng": l["lon"],
            "type": "conflict",
            "intensity": "ROT" if stufe == "hoch" else ("GELB" if stufe else "GRAU"),
            "description": f"{l['ereignisse_24h']} Konfliktereignisse in 24 h (7-Tage-Mittel {de(l['mittel_7t'], 1)}, Faktor {de(l['faktor'])}, z {de(l['z'])})",
            "impact": f"GDELT, regelbasiert; Ton {de(l['ton_24h'])} gegenüber {de(l['ton_7t'])}",
        })
    for fl in (lg.get("militaerfluege") or {}).get("fluege", []):
        hotspots.append({
            "name": f"Flug {fl['callsign']}" if fl.get("callsign") else f"Militärflug {fl.get('typ') or ''}".strip(),
            "region": fl["region"], "lat": fl["lat"], "lon": fl["lon"], "lng": fl["lon"], "type": "flight",
            "intensity": "INFO",
            "description": f"Callsign: {fl.get('callsign') or 'unbekannt'} | Typ: {fl.get('typ') or '–'} | Höhe: {fl.get('hoehe_ft') or '–'} ft",
            "impact": "adsb.lol, militärisch markiert; Flugbewegung, kein Lagebefund",
        })
    bekannte = {(round(h["lat"], 1), round(h["lon"], 1)) for h in hotspots if h["type"] == "flight"}
    for fl in live_flights or []:
        if (round(fl["lat"], 1), round(fl["lon"], 1)) not in bekannte:
            hotspots.append(fl)
    data["conflict_hotspots"] = hotspots

    # Überblick: zuerst die Lage, dann das Top 5 der Schlagzeilen
    zeilen = [f"Lage {CURRENT_DATE_STR} (regelbasiert, ohne KI): Lage-Index {lg['index']['wert'] if lg['index']['wert'] is not None else '–'}/100, Ampel {lg['ampel']}."]
    if lg.get("brennpunkte"):
        zeilen.append("Brennpunkte nach GDELT: " + ", ".join(
            f"{l['land']} ({l['ereignisse_24h']}, Faktor {de(l['faktor'])})" for l in lg["brennpunkte"][:5]) + ".")
    if sig:
        zeilen.append("Signale: " + "; ".join(s["text"] for s in sig[:4]) + ".")
    data["daily_executive_summary"] = "\n".join(zeilen) + "\n\n" + to_str(data.get("daily_executive_summary"))
    data["daily_executive_summary_simple"] = data["daily_executive_summary"]
    data["synthesis_method"] = "regelbasiert, ohne KI (lage.py + Top 5 der Schlagzeilen)"
    return data


# ============================================================
# DELTA SNAPSHOT TRACKING
# ============================================================
def _optional_int(value, default=None):
    """Ganzzahl oder None; erfindet keine Fallback-Scores."""
    if isinstance(value, dict):
        value = value.get("current_score", value.get("level"))
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def build_delta_snapshot(old_data: dict, new_data: dict) -> dict:
    """Vergleicht den letzten Lauf mit dem aktuellen."""
    if not old_data or not isinstance(old_data, dict):
        return {
            "has_previous": False,
            "ampel_prev": None,
            "ampel_now": new_data.get("ampel_status", "GRAU"),
            "ampel_changed": False,
            "geoscore_prev": None,
            "geoscore_now": _optional_int(new_data.get("overall_geoscore")),
            "geoscore_delta": None,
            "defcon_prev": None,
            "defcon_now": _optional_int(new_data.get("defcon_level")),
            "nodes_prev": 0,
            "nodes_now": len((new_data.get("graph_network") or {}).get("nodes") or []),
            "hotspots_now": len(new_data.get("conflict_hotspots") or []),
            "summary": "Erster Lauf – noch kein Vergleich möglich."
        }

    prev_ampel = to_str(old_data.get("ampel_status"), "GELB").upper()
    now_ampel = to_str(new_data.get("ampel_status"), "GRAU").upper()

    prev_geo = _optional_int(
        old_data.get("overall_geoscore")
        if old_data.get("overall_geoscore") is not None
        else (old_data.get("geoscore") or {}).get("current_score")
    )
    now_geo = _optional_int(new_data.get("overall_geoscore"))

    prev_def = _optional_int(old_data.get("defcon_level"))
    now_def = _optional_int(new_data.get("defcon_level"))

    nodes_prev = len((old_data.get("graph_network") or {}).get("nodes") or [])
    nodes_now = len((new_data.get("graph_network") or {}).get("nodes") or [])
    hotspots_now = len(new_data.get("conflict_hotspots") or [])

    if now_geo is not None and prev_geo is not None:
        geo_d = now_geo - prev_geo
    else:
        geo_d = None

    parts = []
    if prev_ampel != now_ampel:
        parts.append(f"Ampel {prev_ampel} → {now_ampel}")
    if geo_d is not None and geo_d != 0:
        parts.append(f"Geoscore {prev_geo} → {now_geo} ({'+' if geo_d > 0 else ''}{geo_d})")
    elif now_geo is None and prev_geo is not None:
        parts.append("Geoscore nicht bewertet (keine KI-Bewertung)")
    if now_def is not None and prev_def is not None and prev_def != now_def:
        parts.append(f"DEFCON {prev_def} → {now_def}")
    elif now_def is None and prev_def is not None:
        parts.append("DEFCON nicht bewertet (keine KI-Bewertung)")
    if nodes_now != nodes_prev:
        parts.append(f"Graph-Knoten {nodes_prev} → {nodes_now}")

    return {
        "has_previous": True,
        "ampel_prev": prev_ampel,
        "ampel_now": now_ampel,
        "ampel_changed": prev_ampel != now_ampel,
        "geoscore_prev": prev_geo,
        "geoscore_now": now_geo,
        "geoscore_delta": geo_d,
        "defcon_prev": prev_def,
        "defcon_now": now_def,
        "nodes_prev": nodes_prev,
        "nodes_now": nodes_now,
        "hotspots_now": hotspots_now,
        "summary": " · ".join(parts) if parts else "Keine wesentliche Änderung zur Vortageslage."
    }


def _lade_json(pfad: str, standard):
    if os.path.exists(pfad):
        try:
            with open(pfad, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return standard
    return standard


def _schreibe_json(pfad: str, daten) -> None:
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=2)


def fruehwarnung_lauf(articles: list, lage_daten) -> dict:
    jetzt = datetime.now(timezone.utc)
    heute = jetzt.astimezone(ZoneInfo("Europe/Berlin")).date()
    vergangen = archiv.lese_vergangene(heute)
    a_info = archiv.schreibe(articles, jetzt)
    logging.info(f"[ARCHIV] {a_info['tag']}: {a_info['eintraege']} Einträge ({a_info['neu']} neu), "
                 f"Vortage im Archiv: {len(vergangen)}, entfernt: {a_info['entfernt']}")
    verlauf = _lade_json("signale_verlauf.json", {})
    block, verlauf_neu = signale.berechne(articles, vergangen, lage_daten, verlauf, jetzt)
    _schreibe_json("signale_verlauf.json", verlauf_neu)
    block["quellenlage"].update({
        "feedsGesamt": pipeline_health.get("feeds_total"),
        "feedsOk": pipeline_health.get("feeds_successful"),
        "telegramBeitraege": pipeline_health.get("telegram_posts"),
        "archiv": a_info,
    })
    logging.info(f"[SIGNALE] {len(block['fruehsignale'])} Frühsignale, eingeholt: {len(block['eingeholt'])}")

    # Stufe 3: Szenarien nur mit lokalem Modell und nur, wenn eingeschaltet
    sz_an = LLM_ENABLED and _env_flag("SZENARIEN_ENABLED", default=True)
    if sz_an:
        verfuegbar, grund = ollama_model_available()
        if not verfuegbar:
            sz_an = False
            logging.warning(f"[SZENARIEN] Modell nicht verfügbar: {grund}")
    sz = szenarien.erzeuge(block, _lade_json("szenarien.json", {}),
                           enabled=sz_an,
                           host=OLLAMA_HOST, modell=OLLAMA_MODEL, timeout=_env_int("SZENARIEN_TIMEOUT", 1200),
                           num_ctx=_env_int("SZENARIEN_NUM_CTX", 12288), num_thread=OLLAMA_NUM_THREAD,
                           lex=szenarien.lexikon(articles))
    pipeline_health["szenarien_status"] = sz["status"]
    pipeline_health["szenarien_verworfen"] = sz.get("verworfen", [])
    # Stufe 4: Gedächtnis fortschreiben (auch ohne neue Szenarien: stärker/schwächer/verworfen nach Regel)
    gd = gedaechtnis.fortschreiben(_lade_json("szenarien.json", {}), sz.get("szenarien", []), block, lage_daten, jetzt)
    _schreibe_json("szenarien.json", gd["datei"])
    block.update({
        "modelle": [sz["modell"]] if sz.get("modell") and sz.get("szenarien") else [],
        "szenarien_status": sz["status"],
        "szenarien": gd["seite_szenarien"],
        "gedaechtnis": gd["aenderungen"],
        "zurBestaetigung": gd["zur_bestaetigung"],
    })
    pipeline_health["fruehwarnung_status"] = (
        f"{len(block['fruehsignale'])} Frühsignale | Szenarien: {sz['status']} | Gedächtnis: "
        f"{len(gd['datei'].get('szenarien', []))} gesamt, {len(gd['aenderungen'])} Änderungen"
    )
    return block


def main():
    logging.info(f"=== ARGUS GRID v3.0 Multi-Source Pipeline ({CURRENT_DATE_STR}) ===")
    old_graph = load_existing_graph("data.json")

    old_full = {}
    if os.path.exists("data.json"):
        try:
            with open("data.json", "r", encoding="utf-8") as f:
                old_full = json.load(f)
        except Exception:
            old_full = {}

    articles = fetch_all_feeds(SOURCES)
    gdelt_articles = fetch_gdelt_data()
    articles.extend(gdelt_articles)
    tg_posts = fetch_all_telegram_osint()
    articles.extend(tg_posts)
    articles.extend(lade_sarah_eintraege(articles))
    live_flights = fetch_opensky_flights()

    final_data = {}
    debate_summary = ""

    # Basis ist immer das regelbasierte Top 5 (ohne KI). Es dient nur noch als Mainstream-Abgleich;
    # dafür wie bisher höchstens 8 Einträge je Feed, damit Massenfeeds nicht alles überdecken.
    je_feed = {}
    gekappt = []
    for a in articles:
        n = je_feed.get(a.get("source"), 0)
        if n < 8:
            gekappt.append(a)
            je_feed[a.get("source")] = n + 1
    selected = select_balanced_articles(gekappt, max_count=120) if gekappt else []
    final_data = build_rule_based_briefing(selected)

    if not LLM_ENABLED:
        mark_llm_disabled()
        logging.info("LLM_ENABLED=false – kein LLM, nur regelbasierte Auswertung.")
    else:
        pipeline_health["llm_backend"] = f"Ollama @ {OLLAMA_HOST} ({OLLAMA_MODEL})"
        pipeline_health["swarm_debate_status"] = "NICHT VERWENDET"

    # Deterministische Lageanalyse (lage.py): GDELT-Rohexporte, Märkte, Militärflüge, feste Regeln.
    history = []
    if os.path.exists("history.json"):
        try:
            with open("history.json", "r", encoding="utf-8") as f:
                history = json.load(f) or []
        except Exception:
            history = []
    lage_daten = None
    try:
        lage_daten = lage.baue_lage(history)
        pipeline_health["lage_status"] = (
            f"GDELT: {lage_daten['gdelt'].get('status')} | "
            f"Märkte: {sum(1 for v in lage_daten['maerkte'].values() if isinstance(v, dict) and v.get('status') == 'OK')} OK | "
            f"adsb.lol: {lage_daten['militaerfluege'].get('status')}"
        )
        pipeline_health["gdelt_events_24h"] = lage_daten["gdelt"].get("ereignisse_24h_gesamt", 0)
    except Exception as e:
        pipeline_health["errors"].append(f"Lageanalyse: {type(e).__name__}")
        pipeline_health["lage_status"] = f"FEHLER ({type(e).__name__})"
        logging.warning(f"[LAGE] Fehler: {e}")
    if lage_daten:
        final_data = lage_in_briefing(final_data, lage_daten, live_flights)
        live_flights = []  # schon in conflict_hotspots enthalten

    # Optionale Einordnung durch ein lokales Modell, nur aus den Kennzahlen
    if lage_daten and LLM_ENABLED:
        try:
            final_data["lage"]["einordnung"] = einordnung_lokal(lage_daten)
        except Exception as e:
            pipeline_health["errors"].append(f"Einordnung: {type(e).__name__}")
            logging.warning(f"[OLLAMA] Einordnung fehlgeschlagen: {e}")
    if lage_daten:
        final_data["lage"].setdefault("einordnung", {"text": "", "modell": None,
                                                     "status": "DEAKTIVIERT" if not LLM_ENABLED else "KEINE AUSGABE"})

    # Frühwarnung (Stufe 1–4): Archiv, Frühsignale ohne KI, optional Szenarien (lokales Modell), Gedächtnis
    try:
        final_data["fruehwarnung"] = fruehwarnung_lauf(articles, lage_daten)
    except Exception as e:
        pipeline_health["errors"].append(f"Frühwarnung: {type(e).__name__}")
        pipeline_health["fruehwarnung_status"] = f"FEHLER ({type(e).__name__})"
        logging.warning(f"[FRÜHWARNUNG] Fehler: {e}")

    final_data = harmonize_and_validate_schema(
        final_data, debate_summary, live_flights=live_flights, old_graph=old_graph
    )
    if lage_daten:
        final_data["geoscore"]["status"] = "regelbasiert (lage.py)"
        final_data["defcon_status"] = {"level": None, "label": "nicht verwendet"}
    final_data["delta"] = build_delta_snapshot(old_full, final_data)

    if lage_daten and lage_daten["index"]["wert"] is not None:
        datum_berlin = datetime.now(ZoneInfo("Europe/Berlin")).date().isoformat()
        history = lage.history_fortschreiben(history, lage.history_eintrag(lage_daten, datum_berlin))
        try:
            with open("history.json", "w", encoding="utf-8") as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logging.warning(f"[HISTORY] Schreibfehler: {e}")

    try:
        with open("data.json", "w", encoding="utf-8") as f:
            json.dump(final_data, f, ensure_ascii=False, indent=2)
        logging.info(
            f"Pipeline fertig. Feeds: {pipeline_health['feeds_successful']}/{pipeline_health['feeds_total']} | "
            f"GDELT: {pipeline_health['gdelt_articles']} | TG: {pipeline_health['telegram_posts']} | "
            f"LLM: {pipeline_health.get('llm_status')} | "
            f"Synthesizer: {pipeline_health.get('synthesizer_status')} | "
            f"Delta: {final_data['delta'].get('summary', '—')} → data.json"
        )
    except Exception as e:
        logging.critical(f"Schreibfehler: {e}")


if __name__ == "__main__":
    main()
