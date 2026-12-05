#!/usr/bin/env python3
"""Quellen, die am 02.12.2026 als dauerhaft tot aus sources.py genommen wurden.

Nachtrag 04.12.2026 (Martin, Entscheidungsliste 18:35): „Federal Reserve Press“ und
„Economic Times India“ sind wieder in sources.py; hier stehen noch 60 Einträge.

Nachtrag 05.12.2026 (Martin, t847u): ISW, IAEA und IWF/IMF wegen dauerhaft HTTP 403
(aus dem Actions-Runner und von der Box) aus der aktiven Liste genommen; jetzt 63 Einträge.

Kriterium: HTTP 404, oder SSL-Fehler bzw. leerer Feed bei zwei aufeinanderfolgenden Abrufen.
Feeds mit HTTP 403, Reddit-429 und HTTP 500 bleiben in sources.py (meist vorübergehend).

Zum Wiederaufnehmen den Eintrag nach sources.py zurückkopieren (Felder grund und entfernt_am weglassen).
"""

ENTFERNT = [
    {"name": "IAEA Press Releases (IAEO)", "url": "https://www.iaea.org/rss/press.xml", "cat": "Nuklear", "weight": 1.00, "bias": "OFFIZIELL", "grund": "HTTP 403 dauerhaft (Actions-Runner und Box)", "entfernt_am": "2026-12-05"},
    {"name": "IWF (IMF News)", "url": "https://www.imf.org/en/News/rss", "cat": "Intl. Org", "weight": 0.95, "bias": "OFFIZIELL", "grund": "HTTP 403 dauerhaft (Actions-Runner und Box)", "entfernt_am": "2026-12-05"},
    {"name": "ISW (Institute for the Study of War)", "url": "https://www.understandingwar.org/rss.xml", "cat": "Militäranalyse", "weight": 0.85, "bias": "WESTERN", "grund": "HTTP 403 dauerhaft (Actions-Runner und Box)", "entfernt_am": "2026-12-05"},
    {"name": "ACLED (Armed Conflict Location Data)", "url": "https://acleddata.com/feed/", "cat": "Konfliktdaten", "weight": 1.0, "bias": "RAW-DATA-VERIFIED", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Asahi Shimbun AJW (Japan)", "url": "https://www.asahi.com/ajw/rss/", "cat": "JP/Presse", "weight": 0.85, "bias": "JP-CENTER-LEFT", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Auf1", "url": "https://auf1.tv/rss", "cat": "Alternativ AT/DE", "weight": 0.7, "bias": "AT-ALTERNATIVE", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Bank of Japan (BoJ)", "url": "https://www.boj.or.jp/en/rss/release.xml", "cat": "Zentralbank", "weight": 1.0, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Berliner Tageszeitung", "url": "https://www.berlinertageszeitung.de/feed", "cat": "Medien DE", "weight": 0.7, "bias": "DE-INDEPENDENT", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "BIS (Bank f. Intl. Zahlungsverkehr)", "url": "https://www.bis.org/doclist/all.rss", "cat": "Zentralbank", "weight": 1.0, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Carnegie Endowment", "url": "https://carnegieendowment.org/rss/solr.xml", "cat": "Think Tank", "weight": 0.9, "bias": "ANALYTICAL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Central Bank of Russia (CBR)", "url": "https://www.cbr.ru/eng/rss/RssNews", "cat": "Zentralbank", "weight": 0.95, "bias": "BRICS-RUSSIA", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "CERT-EU", "url": "https://cert.europa.eu/publications/warnings/feed.xml", "cat": "Cyber / Infrastruktur", "weight": 0.95, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Channel NewsAsia (CNA ASEAN)", "url": "https://www.channelnewsasia.com/api/v1/rss-outbound/rssnews/cna-asia.xml", "cat": "ASEAN/Medien", "weight": 0.85, "bias": "ASIA-CENTER", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "CIDRAP (Biosecurity & Pandemic)", "url": "https://www.cidrap.umn.edu/feed", "cat": "Medizin/OSINT", "weight": 0.95, "bias": "VERIFIED-EPIDEMIOLOGY", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "DWD Pressemitteilungen", "url": "https://www.dwd.de/DE/service/rss/pressemitteilungen_rss.xml", "cat": "Wetter/DE", "weight": 0.9, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "ECDC Disease Threats", "url": "https://www.ecdc.europa.eu/en/rss.xml", "cat": "Medizin", "weight": 0.9, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "EIA Petroleum Report", "url": "https://www.eia.gov/rss/petroleum.xml", "cat": "Energie", "weight": 0.95, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "El Universal (Mexiko)", "url": "https://www.eluniversal.com.mx/rss/mundo.xml", "cat": "MX/Presse", "weight": 0.8, "bias": "MX-CENTER", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Eurasianet (Zentralasien/Kaukasus)", "url": "https://eurasianet.org/feed", "cat": "Zentralasien", "weight": 0.85, "bias": "INDEPENDENT-ANALYTICAL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "FAO News & Press Releases", "url": "https://www.fao.org/news/rss-feed/en/", "cat": "Agrar", "weight": 0.95, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Focus Taiwan (CNA)", "url": "https://focustaiwan.tw/rss/news.xml", "cat": "TW/Presse", "weight": 0.9, "bias": "TW-CENTER", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Frontex Alerts", "url": "https://www.frontex.europa.eu/news/rss/", "cat": "Grenzen", "weight": 0.9, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "IEA Oil Reports", "url": "https://www.iea.org/rss/news", "cat": "Energie", "weight": 0.95, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Kharon Risk & Sanctions", "url": "https://www.kharon.com/rss", "cat": "Sanktionen", "weight": 0.9, "bias": "FINANCIAL-INTEL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Kyodo News", "url": "https://english.kyodonews.net/rss/news.xml", "cat": "Agentur", "weight": 0.85, "bias": "ASIA-WESTERN", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Mandiant / Google Threat Intel", "url": "https://cloud.google.com/feeds/blog-threat-intelligence.xml", "cat": "Cyber-Threats", "weight": 0.95, "bias": "CYBER-INTEL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Maritime Executive", "url": "https://maritime-executive.com/rss", "cat": "Schifffahrt", "weight": 0.85, "bias": "MARITIME", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Moon of Alabama", "url": "https://www.moonofalabama.org/index.rdf", "cat": "Militär-Blog", "weight": 0.8, "bias": "TACTICAL-MILITARY-CRITIQUE", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Multipolar Magazin", "url": "https://multipolar-magazin.de/feed", "cat": "Geopolitik DE", "weight": 0.75, "bias": "DE-MULTIPOLAR", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "NOAA News", "url": "https://www.noaa.gov/rss/news.xml", "cat": "Wetter/Klima", "weight": 0.95, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Norges Bank (Norwegen / Staatsfonds)", "url": "https://www.norges-bank.no/en/rss/press-releases/", "cat": "Zentralbank", "weight": 0.9, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "NOS Nieuws (Niederlande)", "url": "https://feeds.nos.nl/nosnieuws-buitenland", "cat": "NL/Medien", "weight": 0.85, "bias": "NL-CENTER", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Perun / Covert Cabal", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UC36myo2OAn4L0E4Lq94T6tA", "cat": "OSINT / Analyse", "weight": 0.85, "bias": "ANALYTICAL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "ProMED-mail", "url": "https://promedmail.org/feed/", "cat": "Medizin/OSINT", "weight": 0.95, "bias": "INDEPENDENT-EPIDEMIOLOGY", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "r/geopolitics", "url": "https://www.reddit.com/r/geopolitics/.rss", "cat": "Community", "weight": 0.8, "bias": "COMMUNITY-ANALYTICAL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Reserve Bank of India (RBI)", "url": "https://rbi.org.in/rss/pressreleases.xml", "cat": "Zentralbank", "weight": 0.95, "bias": "BRICS-INDIA", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Schweizerische Nationalbank (SNB)", "url": "https://www.snb.ch/de/service/rss/media_releases.xml", "cat": "Zentralbank", "weight": 1.0, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "South African Reserve Bank (SARB)", "url": "https://www.resbank.co.za/en/home/newsroom/rss.xml", "cat": "Zentralbank", "weight": 0.85, "bias": "AFRICA-MACRO", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "The Jakarta Post (Indonesien)", "url": "https://www.thejakartapost.com/rss/paper", "cat": "ID/Presse", "weight": 0.8, "bias": "ID-CENTER", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "The National UAE", "url": "https://www.thenationalnews.com/rss/world.xml", "cat": "UAE/Presse", "weight": 0.8, "bias": "GULF-OFFICIAL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "The Spectator", "url": "https://www.spectator.co.uk/feed/", "cat": "UK/Debatte", "weight": 0.8, "bias": "UK-CONSERVATIVE", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Transition News (Schweiz)", "url": "https://transition-news.org/feed", "cat": "Alternativ CH", "weight": 0.8, "bias": "CH-CRITICAL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "TRT World (Türkei)", "url": "https://www.trtworld.com/rss/world", "cat": "TR/Medien", "weight": 0.85, "bias": "TR-GOVERNMENT-ALIGNED", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Weltbank News", "url": "https://www.worldbank.org/en/news/rss", "cat": "Intl. Org", "weight": 0.95, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "White House Briefing", "url": "https://www.whitehouse.gov/briefing-room/feed/", "cat": "Regierung", "weight": 0.95, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "WHO Newsroom", "url": "https://www.who.int/feeds/entity/mediacentre/news/en/rss.xml", "cat": "Medizin", "weight": 0.95, "bias": "OFFIZIELL", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "Yle News English (Finnland)", "url": "https://feeds.yle.fi/news/v1/recent.rss?publisher=yle-news", "cat": "FI/Medien", "weight": 0.85, "bias": "NORDIC-CENTER", "grund": "HTTP 404", "entfernt_am": "2026-12-02"},
    {"name": "CNN World", "url": "https://rss.cnn.com/rss/edition.rss", "cat": "US/Politik", "weight": 0.95, "bias": "US-LEFT-LIBERAL", "grund": "SSLError", "entfernt_am": "2026-12-02"},
    {"name": "Corriere della Sera (Italien)", "url": "https://xml2.corriere.it/rss/esteri.xml", "cat": "IT/Presse", "weight": 0.85, "bias": "IT-CENTER-RIGHT", "grund": "SSLError", "entfernt_am": "2026-12-02"},
    {"name": "News24 (Südafrika)", "url": "https://feeds.24.com/articles/news24/SouthAfrica/rss", "cat": "ZA/Presse", "weight": 0.85, "bias": "ZA-CENTER-LIBERAL", "grund": "SSLError", "entfernt_am": "2026-12-02"},
    {"name": "Severe Weather Europe", "url": "https://www.severeweather.eu/feed/", "cat": "Wetter/OSINT", "weight": 0.9, "bias": "METEO-ANALYSIS", "grund": "SSLError", "entfernt_am": "2026-12-02"},
    {"name": "VRT NWS (Belgien)", "url": "https://rss.vrt.be/vrtnws_buitenland.xml", "cat": "BE/Medien", "weight": 0.85, "bias": "BE-CENTER", "grund": "SSLError", "entfernt_am": "2026-12-02"},
    {"name": "Bloomberg Markets (CNBC Alt)", "url": "https://search.cnbc.com/rs/search/combinedAsset/rss.xml?partnerId=wrss01&id=10000664", "cat": "US/Finanzen", "weight": 0.95, "bias": "CENTER-LIBERAL", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
    {"name": "GDACS Disaster Alerts", "url": "https://www.gdacs.org/xml/rss.xml", "cat": "Warnsystem", "weight": 0.95, "bias": "OFFIZIELL", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
    {"name": "ISS Africa (Security Studies)", "url": "https://issafrica.org/rss/all", "cat": "AF/ThinkTank", "weight": 0.9, "bias": "VERIFIED-ANALYSIS", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
    {"name": "MarineTraffic Blog", "url": "https://www.marinetraffic.com/blog/feed/", "cat": "Marine OSINT", "weight": 0.85, "bias": "MARITIME", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
    {"name": "NASA Natural Hazards", "url": "https://earthobservatory.nasa.gov/feeder/natural_hazards.rss", "cat": "Satellit", "weight": 0.95, "bias": "OFFIZIELL", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
    {"name": "National Post (Kanada)", "url": "https://nationalpost.com/feed/", "cat": "CA/Presse", "weight": 0.85, "bias": "CA-CONSERVATIVE", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
    {"name": "People's Bank of China (Caixin Alt)", "url": "https://news.google.com/rss/search?q=when:24h+site:caixinglobals.com+PBoC", "cat": "Zentralbank", "weight": 1.0, "bias": "BRICS", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
    {"name": "Republik (Schweiz)", "url": "https://www.republik.ch/feed", "cat": "Investigativ", "weight": 0.85, "bias": "INDEPENDENT-SWISS", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
    {"name": "Russ. Aussenministerium", "url": "https://mid.ru/en/rss.php", "cat": "Diplomatie", "weight": 0.85, "bias": "BRICS-RUSSIA", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
    {"name": "TankerTrackers Blog", "url": "https://tankertrackers.com/news/feed", "cat": "Schattenflotte", "weight": 0.9, "bias": "MARITIME-OSINT", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
    {"name": "USGS Earthquakes", "url": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/5.5_day.atom", "cat": "Seismik", "weight": 1.0, "bias": "OFFIZIELL", "grund": "leer/kein Feed", "entfernt_am": "2026-12-02"},
]
