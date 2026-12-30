#!/usr/bin/env python3
"""
ARGUS GRID v3.0 - Global Intelligence Sources Directory (Reparierte Version)
Vollständiges weltweites Quellverzeichnis mit aktiven Primärquellen-Feeds.
"""

# ABRUF: update_dashboard.py fragt zuerst mit einem ehrlichen RSS-Leser-User-Agent an und nur bei Fehler
# einmal mit Browser-Kennung. Gesperrte Feeds (403/429) werden nicht umgangen, sondern gezählt.
#
# FELDER JE FEED (für signale.py, Stand 05.12.2026):
#   klasse  – mainstream | offiziell | alternativ | investigativ | osint | fach | community | thinktank | staatsnah
#             (staatsnah und alternativ zählen als Frühsignal, werden aber als "einseitig" gekennzeichnet)
#   region  – Weltregion der Quelle (Europa, Nordamerika, Asien-Pazifik, Nahost, Afrika, Lateinamerika,
#             Russland/Eurasien) oder Global
#   land    – Land der Quelle (Kürzel) oder None
#   sprache – Sprache der Feed-Einträge (gemessen am 05.12.2026, sonst nach Land)
#
# Endpunkt-Wechsel am 05.12.2026 (gleiche Quelle, anderer offizieller Feed): Telegraph, CGTN, ZeroHedge,
# Manova, Economic Times, Europäischer Rat, Hintergrund; IOM über den IOM-Feed bei ReliefWeb (OCHA).

SOURCES = [
    # ==========================================
    # 🇺🇸🇨🇦 1. NORDAMERIKA (USA & KANADA)
    # ==========================================
    {"name": "MSNBC / NBC News", "url": "https://feeds.nbcnews.com/nbcnews/public/news", "cat": "US/Politik", "weight": 0.90, "bias": "US-LEFT-LIBERAL", "klasse": "mainstream", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "New York Times World", "url": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml", "cat": "US/Presse", "weight": 0.95, "bias": "US-LEFT-LIBERAL", "klasse": "mainstream", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Fox News Latest", "url": "https://moxie.foxnews.com/google-publisher/latest.xml", "cat": "US/Politik", "weight": 0.95, "bias": "US-CONSERVATIVE", "klasse": "mainstream", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "National Review", "url": "https://www.nationalreview.com/feed/", "cat": "US/Politik", "weight": 0.85, "bias": "US-CONSERVATIVE", "klasse": "mainstream", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "The Washington Times", "url": "https://www.washingtontimes.com/rss/headlines/news/", "cat": "US/Politik", "weight": 0.85, "bias": "US-CONSERVATIVE", "klasse": "mainstream", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Wall Street Journal (MarketWatch Alt)", "url": "https://feeds.content.dowjones.io/public/rss/mw_topstories", "cat": "US/Finanzen", "weight": 0.95, "bias": "US-CONSERVATIVE-BUSINESS", "klasse": "mainstream", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Reason Magazine", "url": "https://reason.com/feed/", "cat": "US/Debatte", "weight": 0.80, "bias": "US-LIBERTARIAN", "klasse": "alternativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "CBC News World (Kanada)", "url": "https://www.cbc.ca/webfeed/rss/rss-world", "cat": "CA/Presse", "weight": 0.90, "bias": "CA-CENTER-LIBERAL", "klasse": "mainstream", "region": "Nordamerika", "land": "CA", "sprache": "en"},
    {"name": "The Globe and Mail (Kanada)", "url": "https://www.theglobeandmail.com/arc/outboundfeeds/rss/category/world/", "cat": "CA/Presse", "weight": 0.90, "bias": "CA-CENTER-RIGHT", "klasse": "mainstream", "region": "Nordamerika", "land": "CA", "sprache": "en"},

    # ==========================================
    # 🇩🇪🇦🇹🇨🇭 2. DEUTSCHLAND & DACH-RAUM
    # ==========================================
    {"name": "taz die tageszeitung", "url": "https://taz.de/rss.xml", "cat": "DE/Politik", "weight": 0.85, "bias": "DE-LEFT-PROGRESSIVE", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Der Spiegel", "url": "https://www.spiegel.de/schlagzeilen/tops/index.rss", "cat": "DE/Medien", "weight": 0.90, "bias": "DE-LEFT-LIBERAL", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Süddeutsche Zeitung", "url": "https://rss.sueddeutsche.de/rss/Topthemen", "cat": "DE/Presse", "weight": 0.90, "bias": "DE-LEFT-LIBERAL", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "FAZ Politik", "url": "https://www.faz.net/rss/aktuell/", "cat": "DE/Presse", "weight": 0.90, "bias": "DE-CONSERVATIVE", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Die Welt", "url": "https://www.welt.de/feeds/latest.rss", "cat": "DE/Presse", "weight": 0.85, "bias": "DE-CONSERVATIVE", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "NZZ International", "url": "https://www.nzz.ch/international.rss", "cat": "CH/Presse", "weight": 0.95, "bias": "DE-CONSERVATIVE-LIBERAL", "klasse": "mainstream", "region": "Europa", "land": "CH", "sprache": "de"},
    {"name": "Die Zeit Online", "url": "https://newsfeed.zeit.de/index", "cat": "DE/Presse", "weight": 0.90, "bias": "DE-CENTER-LIBERAL", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Handelsblatt", "url": "https://www.handelsblatt.com/contentexport/feed/top-themen", "cat": "DE/Finanzen", "weight": 0.90, "bias": "DE-LIBERAL-BUSINESS", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},

    # ==========================================
    # 🇬🇧 3. GROSSBRITANNIEN (UK)
    # ==========================================
    {"name": "The Guardian World", "url": "https://www.theguardian.com/world/rss", "cat": "UK/Presse", "weight": 0.90, "bias": "UK-LEFT-LIBERAL", "klasse": "mainstream", "region": "Europa", "land": "UK", "sprache": "en"},
    {"name": "The Telegraph", "url": "https://www.telegraph.co.uk/rss.xml", "cat": "UK/Presse", "weight": 0.85, "bias": "UK-CONSERVATIVE", "klasse": "mainstream", "region": "Europa", "land": "UK", "sprache": "en"},
    {"name": "BBC World News", "url": "https://feeds.bbci.co.uk/news/world/rss.xml", "cat": "UK/Medien", "weight": 0.95, "bias": "MAINSTREAM-CENTER", "klasse": "mainstream", "region": "Europa", "land": "UK", "sprache": "en"},
    {"name": "Financial Times", "url": "https://www.ft.com/news-feed?format=rss", "cat": "UK/Finanzen", "weight": 0.95, "bias": "CENTER-LIBERAL", "klasse": "mainstream", "region": "Europa", "land": "UK", "sprache": "en"},

    # ==========================================
    # 🇫🇷🇮🇹🇪🇸🇳🇱🇧🇪 4. WEST- & SÜDEUROPA
    # ==========================================
    {"name": "Le Monde (Frankreich)", "url": "https://www.lemonde.fr/rss/une.xml", "cat": "FR/Presse", "weight": 0.90, "bias": "FR-CENTER-LEFT", "klasse": "mainstream", "region": "Europa", "land": "FR", "sprache": "fr"},
    {"name": "Le Figaro (Frankreich)", "url": "https://www.lefigaro.fr/rss/figaro_actualites.xml", "cat": "FR/Presse", "weight": 0.90, "bias": "FR-CONSERVATIVE", "klasse": "mainstream", "region": "Europa", "land": "FR", "sprache": "fr"},
    {"name": "France 24 English", "url": "https://www.france24.com/en/rss", "cat": "FR/Medien", "weight": 0.90, "bias": "EU-CENTER", "klasse": "mainstream", "region": "Europa", "land": "FR", "sprache": "en"},
    {"name": "ANSA English (Italien)", "url": "https://www.ansa.it/sito/ansait_rss.xml", "cat": "IT/Agentur", "weight": 0.90, "bias": "IT-CENTER", "klasse": "mainstream", "region": "Europa", "land": "IT", "sprache": "en"},
    {"name": "El País (Spanien)", "url": "https://ep00.epimg.net/rss/elpais/portada.xml", "cat": "ES/Presse", "weight": 0.90, "bias": "ES-CENTER-LEFT", "klasse": "mainstream", "region": "Europa", "land": "ES", "sprache": "es"},
    {"name": "El Mundo (Spanien)", "url": "https://e00-elmundo.uecdn.es/elmundo/rss/portada.xml", "cat": "ES/Presse", "weight": 0.85, "bias": "ES-CENTER-RIGHT", "klasse": "mainstream", "region": "Europa", "land": "ES", "sprache": "es"},
    {"name": "NRC Handelsblad (Niederlande)", "url": "https://www.nrc.nl/rss/", "cat": "NL/Presse", "weight": 0.85, "bias": "NL-LIBERAL", "klasse": "mainstream", "region": "Europa", "land": "NL", "sprache": "nl"},

    # ==========================================
    # 🇸🇪🇳🇴🇩🇰🇫🇮 5. SKANDINAVIEN & NORDEUROPA
    # ==========================================
    {"name": "SVT Nyheter (Schweden)", "url": "https://www.svt.se/nyheter/rss.xml", "cat": "SE/Medien", "weight": 0.85, "bias": "NORDIC-CENTER", "klasse": "mainstream", "region": "Europa", "land": "SE", "sprache": "sv"},
    {"name": "NRK Nyheter (Norwegen)", "url": "https://www.nrk.no/nyheter/siste.rss", "cat": "NO/Medien", "weight": 0.85, "bias": "NORDIC-CENTER", "klasse": "mainstream", "region": "Europa", "land": "NO", "sprache": "no"},
    {"name": "DR Nyheder (Dänemark)", "url": "https://www.dr.dk/nyheder/service/feeds/allenyheder", "cat": "DK/Medien", "weight": 0.85, "bias": "NORDIC-CENTER", "klasse": "mainstream", "region": "Europa", "land": "DK", "sprache": "da"},

    # ==========================================
    # 🇵🇱🇪🇪🇱🇹 6. OSTEUROPA, BALTIKUM & NATO-OSTFLANKE
    # ==========================================
    {"name": "Notes from Poland", "url": "https://notesfrompoland.com/feed/", "cat": "PL/Presse", "weight": 0.85, "bias": "PL-ANALYTICAL", "klasse": "mainstream", "region": "Europa", "land": "PL", "sprache": "en"},
    {"name": "ERR News (Estland / Baltikum)", "url": "https://news.err.ee/rss", "cat": "EE/Medien", "weight": 0.85, "bias": "BALTIC-CENTER", "klasse": "mainstream", "region": "Europa", "land": "EE", "sprache": "et"},
    {"name": "LRT English (Litauen)", "url": "https://www.lrt.lt/en/news-in-english?rss", "cat": "LT/Medien", "weight": 0.85, "bias": "BALTIC-CENTER", "klasse": "mainstream", "region": "Europa", "land": "LT", "sprache": "en"},

    # ==========================================
    # 🏛️🇷🇸🇬🇷🇹🇷 7. BALKAN, SÜDOSTEUROPA & TÜRKEI
    # ==========================================
    {"name": "Balkan Insight (BIRN)", "url": "https://balkaninsight.com/feed/", "cat": "Balkan/OSINT", "weight": 0.90, "bias": "INDEPENDENT-REGIONAL", "klasse": "investigativ", "region": "Europa", "land": None, "sprache": "en"},
    {"name": "eKathimerini (Griechenland)", "url": "https://www.ekathimerini.com/rss/", "cat": "GR/Presse", "weight": 0.85, "bias": "GR-CENTER-RIGHT", "klasse": "mainstream", "region": "Europa", "land": "GR", "sprache": "en"},
    {"name": "B92 Vesti (Serbien)", "url": "https://www.b92.net/info/rss/vesti.xml", "cat": "RS/Presse", "weight": 0.80, "bias": "BALKAN-REGIONAL", "klasse": "mainstream", "region": "Europa", "land": "RS", "sprache": "en"},

    # ==========================================
    # 🇯🇵🇰🇷🇹🇼🇦🇺🇳🇿 8. OSTASIEN, TAIWAN & OZEANIEN
    # ==========================================
    {"name": "Yonhap News (Südkorea)", "url": "https://en.yna.co.kr/RSS/news.xml", "cat": "KR/Agentur", "weight": 0.90, "bias": "KR-OFFICIAL", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "KR", "sprache": "en"},
    {"name": "The Japan Times (Japan)", "url": "https://www.japantimes.co.jp/feed/", "cat": "JP/Presse", "weight": 0.90, "bias": "JP-CENTER-LIBERAL", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "JP", "sprache": "en"},
    {"name": "NHK World News (Japan)", "url": "https://www3.nhk.or.jp/rss/news/cat0.xml", "cat": "JP/Medien", "weight": 0.90, "bias": "OFFIZIELL", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "JP", "sprache": "en"},
    {"name": "ABC News Australia", "url": "https://www.abc.net.au/news/feed/51120/rss.xml", "cat": "AU/Medien", "weight": 0.90, "bias": "AU-CENTER-LEFT", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "AU", "sprache": "en"},
    {"name": "Australian Financial Review", "url": "https://www.afr.com/rss/feed.xml", "cat": "AU/Finanzen", "weight": 0.85, "bias": "AU-BUSINESS-RIGHT", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "AU", "sprache": "en"},
    {"name": "RNZ News (Neuseeland)", "url": "https://www.rnz.co.nz/rss/news.xml", "cat": "NZ/Medien", "weight": 0.85, "bias": "NZ-CENTER", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "NZ", "sprache": "en"},

    # ==========================================
    # 🇮🇩🇸🇬🇻🇳 9. SÜDOSTASIEN & ASEAN
    # ==========================================

    # ==========================================
    # 🇮🇱🇸🇦🇦🇪🇮🇷 10. NAHER OSTEN & GOLFSTAATEN
    # ==========================================
    {"name": "Times of Israel", "url": "https://www.timesofisrael.com/feed/", "cat": "IL/Presse", "weight": 0.85, "bias": "IL-CENTER", "klasse": "mainstream", "region": "Nahost", "land": "IL", "sprache": "en"},
    {"name": "Jerusalem Post", "url": "https://www.jpost.com/rss/rssfeedsfrontpage.aspx", "cat": "IL/Presse", "weight": 0.85, "bias": "IL-RIGHT", "klasse": "mainstream", "region": "Nahost", "land": "IL", "sprache": "en"},

    # ==========================================
    # 🇰🇿🇦🇲🇬🇪 11. ZENTRALASIEN & KAUKASUS
    # ==========================================

    # ==========================================
    # 🌍🇿🇦🇳🇬🇰🇪🇪🇬 12. AFRIKA (KEY PLAYERS)
    # ==========================================
    {"name": "AllAfrica (Google News Aggregator)", "url": "https://news.google.com/rss/search?q=when:24h+site:allafrica.com&hl=en-US&gl=US&ceid=US:en", "cat": "AF/Aggregator", "weight": 0.90, "bias": "AFRICA-PAN-REGIONAL", "klasse": "mainstream", "region": "Afrika", "land": None, "sprache": "en"},
    {"name": "The Guardian Nigeria", "url": "https://guardian.ng/feed/", "cat": "NG/Presse", "weight": 0.85, "bias": "NG-INDEPENDENT", "klasse": "mainstream", "region": "Afrika", "land": "NG", "sprache": "en"},
    {"name": "Daily Nation (Kenia)", "url": "https://nation.africa/kenya/rss", "cat": "KE/Presse", "weight": 0.85, "bias": "KE-CENTER", "klasse": "mainstream", "region": "Afrika", "land": "KE", "sprache": "en"},
    {"name": "Ahram Online (Ägypten)", "url": "https://english.ahram.org.eg/rss/World.xml", "cat": "EG/Presse", "weight": 0.80, "bias": "EG-SEMI-OFFICIAL", "klasse": "staatsnah", "region": "Afrika", "land": "EG", "sprache": "en"},
    {"name": "Addis Standard (Äthiopien)", "url": "https://addisstandard.com/feed/", "cat": "ET/Presse", "weight": 0.85, "bias": "ET-INDEPENDENT", "klasse": "mainstream", "region": "Afrika", "land": "ET", "sprache": "en"},

    # ==========================================
    # 🌎🇲🇽🇦🇷🇧🇷 13. LATEINAMERIKA & MEXIKO
    # ==========================================
    {"name": "MercoPress (Südamerika)", "url": "https://en.mercopress.com/rss/", "cat": "LATAM/Agentur", "weight": 0.85, "bias": "INDEPENDENT-REGIONAL", "klasse": "mainstream", "region": "Lateinamerika", "land": None, "sprache": "en"},
    {"name": "Folha de S.Paulo (Brasilien)", "url": "https://feeds.folha.uol.com.br/mundo/rss091.xml", "cat": "BR/Presse", "weight": 0.85, "bias": "BR-CENTER-LEFT", "klasse": "mainstream", "region": "Lateinamerika", "land": "BR", "sprache": "pt"},
    {"name": "Buenos Aires Times (Argentinien)", "url": "https://www.batimes.com.ar/feed", "cat": "AR/Presse", "weight": 0.80, "bias": "AR-CENTER", "klasse": "mainstream", "region": "Lateinamerika", "land": "AR", "sprache": "en"},
    {"name": "InSight Crime (LATAM OSINT)", "url": "https://insightcrime.org/feed/", "cat": "LATAM/OSINT", "weight": 0.90, "bias": "VERIFIED-ANALYSIS", "klasse": "osint", "region": "Lateinamerika", "land": None, "sprache": "en"},

    # ==========================================
    # 🌾 14. LANDWIRTSCHAFT & ERNÄHRUNGSSICHERHEIT
    # ==========================================
    {"name": "Agrarheute (DACH)", "url": "https://www.agrarheute.com/rss.xml", "cat": "Agrar", "weight": 0.90, "bias": "AGRAR-INDUSTRY", "klasse": "fach", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "AgWeb (US & Global Ag)", "url": "https://www.agweb.com/rss/all", "cat": "Agrar", "weight": 0.90, "bias": "AGRAR-MARKETS", "klasse": "fach", "region": "Nordamerika", "land": "US", "sprache": "en"},

    # ==========================================
    # 🌪️ 15. WETTER, KLIMA & EXTREMEREIGNISSE
    # ==========================================
    {"name": "NOAA National Hurricane Center", "url": "https://www.nhc.noaa.gov/index-at.xml", "cat": "Wetter/Extreme", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Nordamerika", "land": "US", "sprache": "en"},

    # ==========================================
    # ⚕️ 16. MEDIZIN, EPIDEMIOLOGIE & BIO-SECURITY
    # ==========================================
    {"name": "CDC Health Updates", "url": "https://tools.cdc.gov/api/v2/resources/media/132608.rss", "cat": "Medizin", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Nordamerika", "land": "US", "sprache": "en"},

    # ==========================================
    # 🕵️‍♂️ 17. INVESTIGATIV-NETZWERKE & RECHERCHEN
    # ==========================================
    {"name": "OCCRP (Organized Crime & Corruption)", "url": "https://www.occrp.org/en/feed", "cat": "Investigativ Net", "weight": 0.95, "bias": "VERIFIED-INVESTIGATIVE", "klasse": "investigativ", "region": "Global", "land": None, "sprache": "en"},
    {"name": "ICIJ (Panama/Pandora Papers)", "url": "https://www.icij.org/feed/", "cat": "Investigativ Net", "weight": 0.95, "bias": "VERIFIED-INVESTIGATIVE", "klasse": "investigativ", "region": "Global", "land": None, "sprache": "en"},
    {"name": "ProPublica", "url": "https://www.propublica.org/feeds/propublica/main", "cat": "Investigativ US", "weight": 0.90, "bias": "US-INVESTIGATIVE", "klasse": "investigativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Disclose (Frankreich)", "url": "https://disclose.ngo/feed/", "cat": "Investigativ FR", "weight": 0.85, "bias": "FR-INVESTIGATIVE", "klasse": "investigativ", "region": "Europa", "land": "FR", "sprache": "fr"},
    {"name": "Follow the Money (EU)", "url": "https://www.ftm.eu/feed", "cat": "Investigativ EU", "weight": 0.85, "bias": "EU-FINANCIAL-INVESTIGATIVE", "klasse": "investigativ", "region": "Europa", "land": "EU", "sprache": "en"},
    {"name": "Meduza English (Russland Exil)", "url": "https://meduza.io/rss/en/all", "cat": "RU/Exil-Investigativ", "weight": 0.90, "bias": "RU-CRITICAL", "klasse": "investigativ", "region": "Russland/Eurasien", "land": "RU", "sprache": "en"},

    # ==========================================
    # ⚓ 18. SCHATTENFLOTTEN, SANKTIONEN & ILLIZITE STRÖME
    # ==========================================
    {"name": "C4ADS (Data-Driven Security Analysis)", "url": "https://c4ads.org/feed/", "cat": "Schattennetzwerke", "weight": 0.95, "bias": "VERIFIED-OSINT", "klasse": "osint", "region": "Nordamerika", "land": "US", "sprache": "en"},

    # ==========================================
    # ⚔️ 19. KONFLIKT-DATEN, MILIZEN & GREY-ZONE (PMCs / NGOs)
    # ==========================================
    {"name": "International Crisis Group (ICG)", "url": "https://www.crisisgroup.org/rss.xml", "cat": "NGO/Frühwarnung", "weight": 0.95, "bias": "ANALYTICAL-NEUTRAL", "klasse": "thinktank", "region": "Global", "land": None, "sprache": "en"},
    {"name": "Grey Dynamics (Private Intelligence)", "url": "https://greydynamics.com/feed/", "cat": "Private Intel", "weight": 0.85, "bias": "TACTICAL-INTEL", "klasse": "thinktank", "region": "Europa", "land": "UK", "sprache": "en"},
    {"name": "Small Arms Survey", "url": "https://www.smallarmssurvey.org/rss.xml", "cat": "Waffenströme", "weight": 0.85, "bias": "VERIFIED-ANALYSIS", "klasse": "thinktank", "region": "Europa", "land": "CH", "sprache": "en"},

    # ==========================================
    # ☢️ 20. NUKLEARE PROLIFERATION & RÜSTUNGSKONTROLLE
    # ==========================================
    {"name": "Arms Control Association", "url": "https://www.armscontrol.org/rss.xml", "cat": "Rüstungskontrolle", "weight": 0.90, "bias": "ANALYTICAL", "klasse": "thinktank", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "CTBTO (Atomtest-Überwachung)", "url": "https://www.ctbto.org/rss.xml", "cat": "Nuklear", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Global", "land": None, "sprache": "en"},

    # ==========================================
    # 💻 21. CYBER-ESPIONAGE & ZERO-DAY WATCHDOGS
    # ==========================================
    {"name": "Citizen Lab (Spyware & Surveillance)", "url": "https://citizenlab.ca/feed/", "cat": "Cyber-Espionage", "weight": 0.95, "bias": "VERIFIED-TECHNICAL", "klasse": "osint", "region": "Nordamerika", "land": "CA", "sprache": "en"},

    # ==========================================
    # 💰 22. SCHATTENFINANZEN & GELDWÄSCHE
    # ==========================================
    {"name": "FATF-GAFI (Geldwäsche-Monitoring)", "url": "https://www.fatf-gafi.org/en/news.xml", "cat": "Schattenfinanzen", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Global", "land": None, "sprache": "en"},
    {"name": "Transparency International", "url": "https://www.transparency.org/en/press/rss", "cat": "Korruption", "weight": 0.85, "bias": "NGO-GLOBAL", "klasse": "investigativ", "region": "Global", "land": None, "sprache": "en"},

    # ==========================================
    # 💬 23. REDDIT COMMUNITY OSINT FEEDS
    # ==========================================
    {"name": "r/OSINT", "url": "https://www.reddit.com/r/OSINT/.rss", "cat": "Community", "weight": 0.85, "bias": "COMMUNITY-TECHNICAL", "klasse": "community", "region": "Global", "land": None, "sprache": "en"},
    {"name": "r/CredibleDefense", "url": "https://www.reddit.com/r/CredibleDefense/.rss", "cat": "Community", "weight": 0.85, "bias": "COMMUNITY-DEFENSE", "klasse": "community", "region": "Global", "land": None, "sprache": "en"},
    {"name": "r/LessCredibleDefence", "url": "https://www.reddit.com/r/LessCredibleDefence/.rss", "cat": "Community", "weight": 0.70, "bias": "COMMUNITY-DEFENSE", "klasse": "community", "region": "Global", "land": None, "sprache": "en"},
    {"name": "r/Economics", "url": "https://www.reddit.com/r/Economics/.rss", "cat": "Community", "weight": 0.75, "bias": "COMMUNITY-MACRO", "klasse": "community", "region": "Global", "land": None, "sprache": "en"},
    {"name": "r/Macroeconomics", "url": "https://www.reddit.com/r/Macroeconomics/.rss", "cat": "Community", "weight": 0.75, "bias": "COMMUNITY-MACRO", "klasse": "community", "region": "Global", "land": None, "sprache": "en"},
    {"name": "r/Commodities", "url": "https://www.reddit.com/r/Commodities/.rss", "cat": "Community", "weight": 0.75, "bias": "COMMUNITY-COMMODITIES", "klasse": "community", "region": "Global", "land": None, "sprache": "en"},

    # ==========================================
    # 🔍 24. FREIE, ALTERNATIVE & KONTRÄRE MEDIEN
    # ==========================================
    {"name": "Reitschuster", "url": "https://reitschuster.de/feed/", "cat": "Alternativ DE", "weight": 0.80, "bias": "DE-CRITICAL-JOURNALISM", "klasse": "alternativ", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Apollo News", "url": "https://apollo-news.net/feed/", "cat": "Debatte DE", "weight": 0.80, "bias": "DE-CONSERVATIVE-LIBERAL", "klasse": "alternativ", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Global Research (Kanada)", "url": "https://www.globalresearch.ca/feed", "cat": "Alternativ Global", "weight": 0.75, "bias": "COUNTER-HEGEMONIC", "klasse": "alternativ", "region": "Nordamerika", "land": "CA", "sprache": "en"},
    {"name": "OffGuardian (UK)", "url": "https://off-guardian.org/feed/", "cat": "Alternativ UK", "weight": 0.75, "bias": "CRITICAL-SKEPTIC", "klasse": "alternativ", "region": "Europa", "land": "UK", "sprache": "en"},
    {"name": "SouthFront (Militär OSINT)", "url": "https://southfront.press/feed/", "cat": "Militär Alternativ", "weight": 0.75, "bias": "MULTIPOLAR-MILITARY", "klasse": "alternativ", "region": "Russland/Eurasien", "land": "RU", "sprache": "en"},
    {"name": "Ansage.org", "url": "https://ansage.org/feed/", "cat": "Debatte DE", "weight": 0.75, "bias": "DE-CRITICAL", "klasse": "alternativ", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Scheerpost", "url": "https://scheerpost.com/feed/", "cat": "Investigativ", "weight": 0.80, "bias": "US-LEFT-CRITICAL", "klasse": "alternativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Naked Capitalism", "url": "https://www.nakedcapitalism.com/feed", "cat": "Makro", "weight": 0.85, "bias": "FINANCIAL-CRITIQUE", "klasse": "alternativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Consortium News", "url": "https://consortiumnews.com/feed/", "cat": "Investigativ", "weight": 0.80, "bias": "COUNTER-NARRATIVE", "klasse": "alternativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Glenn Greenwald", "url": "https://greenwald.substack.com/feed", "cat": "Journalismus", "weight": 0.85, "bias": "MEDIA-CRITIQUE", "klasse": "alternativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Aaron Maté Substack", "url": "https://mate.substack.com/feed", "cat": "Journalismus", "weight": 0.80, "bias": "FOREIGN-POLICY-CRITIQUE", "klasse": "alternativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "The Duran", "url": "https://theduran.com/feed/", "cat": "Geopolitik", "weight": 0.75, "bias": "BRICS-MULTIPOLAR", "klasse": "alternativ", "region": "Global", "land": None, "sprache": "en"},
    {"name": "ZeroHedge", "url": "https://cms.zerohedge.com/fullrss2.xml", "cat": "Alternativ", "weight": 0.75, "bias": "CONTRARIAN-FINANCE", "klasse": "alternativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "The Intercept", "url": "https://theintercept.com/feed/?rss", "cat": "Investigativ", "weight": 0.85, "bias": "INVESTIGATIVE-LEFT", "klasse": "investigativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "The Grayzone", "url": "https://thegrayzone.com/feed/", "cat": "Investigativ", "weight": 0.70, "bias": "ANTI-HEGEMONIC", "klasse": "alternativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "MintPress News", "url": "https://www.mintpressnews.com/feed/", "cat": "Alternativ", "weight": 0.70, "bias": "ANTI-IMPERIALIST", "klasse": "alternativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "UnHerd", "url": "https://unherd.com/feed/", "cat": "Debatte", "weight": 0.85, "bias": "UK-CONTRARIAN", "klasse": "alternativ", "region": "Europa", "land": "UK", "sprache": "en"},
    {"name": "Antiwar.com", "url": "https://www.antiwar.com/blog/feed/", "cat": "Friedenspolitik", "weight": 0.80, "bias": "NON-INTERVENTIONIST", "klasse": "alternativ", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "NachDenkSeiten", "url": "https://www.nachdenkseiten.de/?feed=rss2", "cat": "Medienkritik", "weight": 0.80, "bias": "DE-ALTERNATIVE-LEFT", "klasse": "alternativ", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Apolut", "url": "https://apolut.net/feed/", "cat": "Alternativ DE", "weight": 0.70, "bias": "DE-ALTERNATIVE", "klasse": "alternativ", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Anti-Spiegel", "url": "https://www.anti-spiegel.ru/feed/", "cat": "Alternativ RU/DE", "weight": 0.65, "bias": "PRO-RUSSIA-DE", "klasse": "alternativ", "region": "Russland/Eurasien", "land": "RU", "sprache": "de"},
    {"name": "Telepolis", "url": "https://www.telepolis.de/news-atom.xml", "cat": "Magazin DE", "weight": 0.80, "bias": "DE-CRITICAL-TECH", "klasse": "alternativ", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Tichys Einblick", "url": "https://www.tichyseinblick.de/feed/", "cat": "Debatte DE", "weight": 0.75, "bias": "DE-CONSERVATIVE", "klasse": "alternativ", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Overton Magazin", "url": "https://overton-magazin.de/feed/", "cat": "Geopolitik DE", "weight": 0.80, "bias": "DE-ANALYTICAL", "klasse": "alternativ", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Manova / Rubikon", "url": "https://www.manova.news/artikel.atom", "cat": "Alternativ DE", "weight": 0.70, "bias": "DE-CRITICAL", "klasse": "alternativ", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Hintergrund Magazin", "url": "https://www.hintergrund.de/feed", "cat": "Geopolitik DE", "weight": 0.80, "bias": "DE-CRITICAL", "klasse": "alternativ", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Caitlin Johnstone", "url": "https://caitlinjohnstone.com.au/feed/", "cat": "Kolumne", "weight": 0.75, "bias": "INDEPENDENT-OPINION", "klasse": "alternativ", "region": "Asien-Pazifik", "land": "AU", "sprache": "en"},

    # ==========================================
    # 🎯 25. PREDICTION MARKETS & REAL-TIME SIGNALS
    # ==========================================
    {"name": "Polymarket Geopolitics & War", "url": "https://news.google.com/rss/search?q=when:24h+%22Polymarket%22+(geopolitics+OR+war+OR+election)&hl=en-US&gl=US&ceid=US:en", "cat": "Prediction Markets", "weight": 0.95, "bias": "CROWD-WISDOM", "klasse": "community", "region": "Global", "land": None, "sprache": "en"},
    {"name": "Kalshi Macro Odds", "url": "https://news.google.com/rss/search?q=when:24h+%22Kalshi%22+(odds+OR+fed)&hl=en-US&gl=US&ceid=US:en", "cat": "Prediction Markets", "weight": 0.90, "bias": "CROWD-WISDOM", "klasse": "community", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "X / Twitter OSINT Live", "url": "https://news.google.com/rss/search?q=when:24h+(site:x.com+OR+site:twitter.com)+%22OSINT%22&hl=en-US&gl=US&ceid=US:en", "cat": "OSINT / X", "weight": 0.85, "bias": "ALTERNATIVE", "klasse": "community", "region": "Global", "land": None, "sprache": "en"},

    # ==========================================
    # 🏛️ 26. ZENTRALBANKEN, REGIERUNGEN & STAATLICHE STELLEN
    # ==========================================
    {"name": "Federal Reserve Press", "url": "https://www.federalreserve.gov/feeds/press_all.xml", "cat": "Zentralbank", "weight": 1.00, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Fed Speeches & Minutes", "url": "https://www.federalreserve.gov/feeds/speeches.xml", "cat": "Zentralbank", "weight": 1.00, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Atlanta Fed / NY Fed", "url": "https://www.atlantafed.org/rss/gdpnow", "cat": "Makro/Fed", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "EZB (Europ. Zentralbank)", "url": "https://www.ecb.europa.eu/rss/press.html", "cat": "Zentralbank", "weight": 1.00, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Europa", "land": "EU", "sprache": "en"},
    {"name": "Bank of England (BoE)", "url": "https://www.bankofengland.co.uk/rss/news", "cat": "Zentralbank", "weight": 1.00, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Europa", "land": "UK", "sprache": "en"},
    {"name": "Bank of Canada (BoC)", "url": "https://www.bankofcanada.ca/content_type/press-releases/feed/", "cat": "Zentralbank", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Nordamerika", "land": "CA", "sprache": "en"},

    # --- BRICS & Emerging Market Central Banks ---
    {"name": "Banco Central do Brasil (BCB)", "url": "https://www.bcb.gov.br/api/feed/pt-br/noticias", "cat": "Zentralbank", "weight": 0.90, "bias": "BRICS-LATAM", "klasse": "offiziell", "region": "Lateinamerika", "land": "BR", "sprache": "pt"},

    # --- Commodity & Regional Key Monetary Authorities ---
    {"name": "Reserve Bank of Australia (RBA)", "url": "https://www.rba.gov.au/rss/rss-cb-media-releases.xml", "cat": "Zentralbank", "weight": 0.90, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Asien-Pazifik", "land": "AU", "sprache": "en"},
    {"name": "Sveriges Riksbank (Schweden)", "url": "https://www.riksbank.se/en-gb/rss/press-releases/", "cat": "Zentralbank", "weight": 0.85, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Europa", "land": "SE", "sprache": "en"},
    {"name": "Bank of Korea (BoK)", "url": "https://www.bok.or.kr/eng/bbs/B0000008/rss.do?menuNo=400030", "cat": "Zentralbank", "weight": 0.90, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Asien-Pazifik", "land": "KR", "sprache": "en"},

    # --- Supranationale Finanzorganisationen & Regierungen ---
    {"name": "OECD Newsroom", "url": "https://www.oecd.org/newsroom/index.xml", "cat": "Intl. Org", "weight": 0.90, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Global", "land": None, "sprache": "en"},
    {"name": "EU-Kommission Press", "url": "https://ec.europa.eu/commission/presscorner/api/rss", "cat": "Regierung/EU", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Europa", "land": "EU", "sprache": "en"},
    {"name": "Europäischer Rat", "url": "https://www.consilium.europa.eu/en/rss/pressreleases.ashx", "cat": "Regierung/EU", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Europa", "land": "EU", "sprache": "en"},
    {"name": "US Dept of State", "url": "https://www.state.gov/rss-feed/press-releases/feed/", "cat": "Diplomatie", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Schweizer Bundesrat", "url": "https://www.admin.ch/gov/de/start/dokumentation/medienmitteilungen.rss.html", "cat": "Regierung", "weight": 0.90, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Europa", "land": "CH", "sprache": "de"},

    # ==========================================
    # 🚶 27. MIGRATION, VERTREIBUNG & HUMANITÄRE DATEN
    # ==========================================
    {"name": "UNHCR Press Releases", "url": "https://www.unhcr.org/rss/news.xml", "cat": "UNHCR", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Global", "land": None, "sprache": "en"},
    {"name": "IOM News", "url": "https://reliefweb.int/updates/rss.xml?source=1255", "cat": "IOM", "weight": 0.95, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Global", "land": None, "sprache": "en"},
    {"name": "ReliefWeb UN OCHA", "url": "https://reliefweb.int/updates/rss.xml", "cat": "Humanitär", "weight": 0.90, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Global", "land": None, "sprache": "en"},

    # ==========================================
    # 📊 28. ENERGIE, ROHSTOFFE, LOGISTIK & ANLEIHESTRESS
    # ==========================================
    {"name": "OPEC Monthly Report", "url": "https://www.opec.org/opec_web/en/rss.xml", "cat": "Energie", "weight": 0.90, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Nahost", "land": None, "sprache": "en"},
    {"name": "Baker Hughes Rig Count", "url": "https://rigcount.bakerhughes.com/rss/rig-count", "cat": "Energie", "weight": 0.85, "bias": "OFFIZIELL", "klasse": "fach", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "AGSI+ Gas Storage", "url": "https://www.gie.eu/feed/", "cat": "Energie", "weight": 0.90, "bias": "OFFIZIELL", "klasse": "fach", "region": "Europa", "land": "EU", "sprache": "en"},
    {"name": "Freightos Shipping", "url": "https://www.freightos.com/feed/", "cat": "Container", "weight": 0.85, "bias": "LOGISTICS", "klasse": "fach", "region": "Global", "land": None, "sprache": "en"},
    {"name": "Baltic Dry Index", "url": "https://hellenicshippingnews.com/category/shipping-news/dry-bulk-market/feed/", "cat": "Logistik", "weight": 0.90, "bias": "LOGISTICS", "klasse": "fach", "region": "Global", "land": None, "sprache": "en"},
    {"name": "MOVE Index / Bonds (MarketWatch)", "url": "https://feeds.content.dowjones.io/public/rss/mw_topstories", "cat": "Bond Stress", "weight": 0.90, "bias": "MARKETS", "klasse": "mainstream", "region": "Nordamerika", "land": "US", "sprache": "en"},

    # ==========================================
    # 🛡️ 29. OSINT, MILITÄR, SATELLITEN, CYBER & SEE
    # ==========================================
    {"name": "Oryx OSINT (Google Search)", "url": "https://news.google.com/rss/search?q=when:24h+site:oryxspioenkop.com", "cat": "OSINT / Militär", "weight": 0.90, "bias": "ALTERNATIVE", "klasse": "osint", "region": "Global", "land": None, "sprache": "en"},
    {"name": "Lloyd's List", "url": "https://lloydslist.maritimeintelligence.informa.com/rss", "cat": "Schifffahrt", "weight": 0.90, "bias": "MARITIME", "klasse": "fach", "region": "Europa", "land": "UK", "sprache": "en"},
    {"name": "US Naval Institute", "url": "https://news.usni.org/feed", "cat": "Marine OSINT", "weight": 0.90, "bias": "WESTERN-DEFENSE", "klasse": "osint", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Naval News", "url": "https://www.navalnews.com/feed/", "cat": "Schifffahrt", "weight": 0.90, "bias": "WESTERN-DEFENSE", "klasse": "osint", "region": "Global", "land": None, "sprache": "en"},
    {"name": "War on the Rocks", "url": "https://warontherocks.com/feed/", "cat": "Militäranalyse", "weight": 0.90, "bias": "WESTERN-DEFENSE", "klasse": "thinktank", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Bellingcat", "url": "https://www.bellingcat.com/feed/", "cat": "OSINT / Satellit", "weight": 0.90, "bias": "VERIFIED-OSINT", "klasse": "osint", "region": "Global", "land": None, "sprache": "en"},
    {"name": "Critical Threats", "url": "https://www.criticalthreats.org/rss", "cat": "Militäranalyse", "weight": 0.85, "bias": "WESTERN", "klasse": "thinktank", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "CISA Cyber Alerts", "url": "https://www.cisa.gov/cybersecurity-advisories/all.xml", "cat": "Cyber / Infrastruktur", "weight": 1.00, "bias": "OFFIZIELL", "klasse": "offiziell", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Dark Reading", "url": "https://www.darkreading.com/rss.xml", "cat": "Cyber", "weight": 0.85, "bias": "CYBER-INDUSTRY", "klasse": "fach", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Submarine Telecoms", "url": "https://subtelforum.com/feed/", "cat": "Infrastruktur", "weight": 0.85, "bias": "INFRASTRUCTURE", "klasse": "fach", "region": "Global", "land": None, "sprache": "en"},
    {"name": "Offshore Energy", "url": "https://www.offshore-energy.biz/feed/", "cat": "Infrastruktur", "weight": 0.85, "bias": "ENERGY-INDUSTRY", "klasse": "fach", "region": "Global", "land": None, "sprache": "en"},
    {"name": "gCaptain Maritime", "url": "https://gcaptain.com/feed/", "cat": "Schifffahrt", "weight": 0.85, "bias": "MARITIME", "klasse": "fach", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Splash247 Shipping", "url": "https://splash247.com/feed/", "cat": "Schifffahrt", "weight": 0.85, "bias": "MARITIME", "klasse": "fach", "region": "Global", "land": None, "sprache": "en"},
    {"name": "Flightradar24 Blog", "url": "https://www.flightradar24.com/blog/feed/", "cat": "Luftfahrt OSINT", "weight": 0.85, "bias": "AVIATION", "klasse": "osint", "region": "Global", "land": None, "sprache": "en"},

    # ==========================================
    # 🌍 30. WELT-NACHRICHTENAGENTUREN, DIPLOMATIE & BRICS
    # ==========================================
    {"name": "Associated Press (Google Search Feed)", "url": "https://news.google.com/rss/search?q=when:24h+site:apnews.com", "cat": "Agentur", "weight": 0.95, "bias": "CENTER-NEUTRAL", "klasse": "mainstream", "region": "Nordamerika", "land": "US", "sprache": "en"},
    {"name": "Reuters World (Google Search Feed)", "url": "https://news.google.com/rss/search?q=when:24h+site:reuters.com", "cat": "Agentur", "weight": 0.95, "bias": "CENTER-NEUTRAL", "klasse": "mainstream", "region": "Europa", "land": "UK", "sprache": "en"},
    {"name": "Agence France-Presse (EN)", "url": "https://www.afp.com/en/news-hub/rss", "cat": "Agentur", "weight": 0.90, "bias": "EU-CENTER", "klasse": "mainstream", "region": "Europa", "land": "FR", "sprache": "fr"},
    {"name": "Xinhua (Google Search Feed)", "url": "https://news.google.com/rss/search?q=when:24h+site:xinhuanet.com", "cat": "BRICS", "weight": 0.85, "bias": "BRICS-CHINA", "klasse": "staatsnah", "region": "Asien-Pazifik", "land": "CN", "sprache": "en"},
    {"name": "IRNA / Anadolu Agency", "url": "https://en.irna.ir/rss", "cat": "BRICS", "weight": 0.80, "bias": "BRICS-MIDDLEEAST", "klasse": "staatsnah", "region": "Nahost", "land": "IR", "sprache": "en"},
    {"name": "Kremlin News", "url": "http://en.kremlin.ru/rss/news", "cat": "BRICS / RU", "weight": 0.85, "bias": "BRICS-RUSSIA", "klasse": "staatsnah", "region": "Russland/Eurasien", "land": "RU", "sprache": "en"},
    {"name": "CGTN World", "url": "https://www.cgtn.com/subscribe/rss/section/world.xml", "cat": "BRICS", "weight": 0.80, "bias": "BRICS-CHINA", "klasse": "staatsnah", "region": "Asien-Pazifik", "land": "CN", "sprache": "en"},
    {"name": "TASS World", "url": "https://tass.com/rss/v2.xml", "cat": "BRICS", "weight": 0.80, "bias": "BRICS-RUSSIA", "klasse": "staatsnah", "region": "Russland/Eurasien", "land": "RU", "sprache": "en"},
    {"name": "Economic Times India", "url": "https://economictimes.indiatimes.com/news/international/world-news/rssfeeds/858478126.cms", "cat": "BRICS / IN", "weight": 0.85, "bias": "BRICS-INDIA", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "IN", "sprache": "en"},
    {"name": "Al Jazeera", "url": "https://www.aljazeera.com/xml/rss/all.xml", "cat": "BRICS / Arabisch", "weight": 0.85, "bias": "MIDDLEEAST-GLOBAL", "klasse": "staatsnah", "region": "Nahost", "land": "QA", "sprache": "en"},
    {"name": "South China Morning Post", "url": "https://www.scmp.com/rss/91/feed", "cat": "BRICS / HK", "weight": 0.85, "bias": "BRICS-ASIA", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "HK", "sprache": "en"},
    {"name": "The Cradle", "url": "https://thecradle.co/feed", "cat": "Alternative", "weight": 0.80, "bias": "MIDDLEEAST-ALTERNATIVE", "klasse": "alternativ", "region": "Nahost", "land": None, "sprache": "en"},
    {"name": "Asia Times", "url": "https://asiatimes.com/feed/", "cat": "Geopolitik", "weight": 0.85, "bias": "ASIA-ANALYTICAL", "klasse": "alternativ", "region": "Asien-Pazifik", "land": "HK", "sprache": "en"},

    # ==========================================
    # 💡 31. THINK TANKS & QUALITÄTSPRESSE
    # ==========================================
    {"name": "Quincy Institute", "url": "https://quincyinst.org/feed/", "cat": "Think Tank", "weight": 0.90, "bias": "REALIST-DIPLOMACY", "klasse": "thinktank", "region": "Nordamerika", "land": "US", "sprache": "en"},
    # Seit 30.12.2026 (Martin): mehr Deutschland/Europa, China, Indien und Russland.
    {"name": "tagesschau Inland", "url": "https://www.tagesschau.de/inland/index~rss2.xml", "cat": "DE/Presse", "weight": 0.9, "bias": "REGIONAL-DE", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "tagesschau Wirtschaft", "url": "https://www.tagesschau.de/wirtschaft/index~rss2.xml", "cat": "DE/Finanzen", "weight": 0.9, "bias": "REGIONAL-DE", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Deutsche Welle Deutsch", "url": "https://rss.dw.com/rdf/rss-de-all", "cat": "DE/Presse", "weight": 0.9, "bias": "REGIONAL-DE", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "Handelsblatt Finanzen", "url": "https://www.handelsblatt.com/contentexport/feed/finanzen", "cat": "DE/Finanzen", "weight": 0.9, "bias": "REGIONAL-DE", "klasse": "fach", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "FAZ Wirtschaft", "url": "https://www.faz.net/rss/aktuell/wirtschaft/", "cat": "DE/Finanzen", "weight": 0.9, "bias": "REGIONAL-DE", "klasse": "mainstream", "region": "Europa", "land": "DE", "sprache": "de"},
    {"name": "EUobserver", "url": "https://euobserver.com/rss", "cat": "EU/Presse", "weight": 0.9, "bias": "REGIONAL-EU", "klasse": "mainstream", "region": "Europa", "land": "EU", "sprache": "en"},
    {"name": "Euronews Business", "url": "https://www.euronews.com/rss?format=mrss&level=theme&name=business", "cat": "EU/Finanzen", "weight": 0.9, "bias": "REGIONAL-EU", "klasse": "fach", "region": "Europa", "land": "EU", "sprache": "en"},
    {"name": "Reuters Europe (Google Search Feed)", "url": "https://news.google.com/rss/search?q=when:24h+site:reuters.com/world/europe", "cat": "EU/Agentur", "weight": 0.9, "bias": "REGIONAL-UK", "klasse": "mainstream", "region": "Europa", "land": "UK", "sprache": "en"},
    {"name": "SCMP China", "url": "https://www.scmp.com/rss/4/feed", "cat": "CN/Presse", "weight": 0.9, "bias": "REGIONAL-HK", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "HK", "sprache": "en"},
    {"name": "SCMP Business", "url": "https://www.scmp.com/rss/92/feed", "cat": "CN/Finanzen", "weight": 0.9, "bias": "REGIONAL-HK", "klasse": "fach", "region": "Asien-Pazifik", "land": "HK", "sprache": "en"},
    {"name": "Caixin Global (Google Search Feed)", "url": "https://news.google.com/rss/search?q=when:24h+site:caixinglobal.com&hl=en-US&gl=US&ceid=US:en", "cat": "CN/Finanzen", "weight": 0.9, "bias": "REGIONAL-CN", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "CN", "sprache": "en"},
    {"name": "Hong Kong Free Press", "url": "https://hongkongfp.com/feed/", "cat": "CN/Presse", "weight": 0.85, "bias": "REGIONAL-HK", "klasse": "investigativ", "region": "Asien-Pazifik", "land": "HK", "sprache": "en"},
    {"name": "The Hindu National", "url": "https://www.thehindu.com/news/national/feeder/default.rss", "cat": "IN/Presse", "weight": 0.9, "bias": "REGIONAL-IN", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "IN", "sprache": "en"},
    {"name": "Economic Times India National", "url": "https://economictimes.indiatimes.com/news/india/rssfeeds/81582957.cms", "cat": "IN/Presse", "weight": 0.9, "bias": "REGIONAL-IN", "klasse": "mainstream", "region": "Asien-Pazifik", "land": "IN", "sprache": "en"},
    {"name": "Mint Markets", "url": "https://www.livemint.com/rss/markets", "cat": "IN/Finanzen", "weight": 0.9, "bias": "REGIONAL-IN", "klasse": "fach", "region": "Asien-Pazifik", "land": "IN", "sprache": "en"},
    {"name": "The Moscow Times", "url": "https://www.themoscowtimes.com/rss/news", "cat": "RU/Exil", "weight": 0.85, "bias": "REGIONAL-RU", "klasse": "investigativ", "region": "Russland/Eurasien", "land": "RU", "sprache": "en"},
    {"name": "Interfax Russia", "url": "https://www.interfax.ru/rss.asp", "cat": "RU/Agentur", "weight": 0.9, "bias": "REGIONAL-RU", "klasse": "mainstream", "region": "Russland/Eurasien", "land": "RU", "sprache": "ru"},
    {"name": "Kommersant News", "url": "https://www.kommersant.ru/RSS/news.xml", "cat": "RU/Finanzen", "weight": 0.9, "bias": "REGIONAL-RU", "klasse": "mainstream", "region": "Russland/Eurasien", "land": "RU", "sprache": "ru"},
]
