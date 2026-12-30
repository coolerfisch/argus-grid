#!/usr/bin/env python3
"""ARGUS GRID – deterministische Lageanalyse (ohne KI).

Quellen (alle kostenlos, ohne Schlüssel):
  * GDELT 2.0 Event-Rohexporte (15-Minuten-Dateien, data.gdeltproject.org)
  * Yahoo Finance Chart-API (Brent, Gold, VIX, EUR/USD, US-Renditen, internationale Aktienindizes, EUR/RUB)
  * EZB-Referenzkurse (eurofxref-hist-90d.xml)
  * adsb.lol /v2/mil (als militärisch markierte Luftfahrzeuge)

Regeln stehen in REGELN (unten) und in README.md. Fehlende Daten bleiben leer, der Status sagt es ehrlich.
Keine Zahl wird geschätzt oder erfunden.
"""
from __future__ import annotations

import csv
import io
import json
import logging
import math
import statistics
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree

import requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) ARGUS-GRID/lage.py (+https://github.com/coolerfisch/argus-grid)"}
GDELT_BASE = "https://data.gdeltproject.org/gdeltv2"
KONFLIKT_ROOTCODES = {"18", "19", "20"}  # CAMEO: 18 Angriff, 19 Kampf, 20 Massengewalt
BASISTAGE = 7
STUNDEN_STICHPROBE = list(range(24))      # je Stunde die :00-Datei, also 24 von 96 Viertelstunden je Tag

# FIPS-10-4-Ländercodes (GDELT ActionGeo_CountryCode) -> Name
FIPS = {
    "AF": "Afghanistan", "AG": "Algerien", "AJ": "Aserbaidschan", "AM": "Armenien", "AO": "Angola", "AR": "Argentinien",
    "AS": "Australien", "AU": "Österreich", "BA": "Bahrain", "BE": "Belgien", "BG": "Bangladesch", "BK": "Bosnien-Herzegowina",
    "BL": "Bolivien", "BM": "Myanmar", "BO": "Belarus", "BR": "Brasilien", "BU": "Bulgarien", "BY": "Burundi", "CA": "Kanada",
    "CB": "Kambodscha", "CD": "Tschad", "CE": "Sri Lanka", "CF": "Kongo (Brazzaville)", "CG": "DR Kongo", "CH": "China",
    "CI": "Chile", "CM": "Kamerun", "CO": "Kolumbien", "CS": "Costa Rica", "CT": "Zentralafrikanische Republik", "CU": "Kuba",
    "CY": "Zypern", "DA": "Dänemark", "DR": "Dominikanische Republik", "EC": "Ecuador", "EG": "Ägypten", "EI": "Irland",
    "EN": "Estland", "ER": "Eritrea", "ES": "El Salvador", "ET": "Äthiopien", "EZ": "Tschechien", "FI": "Finnland",
    "FR": "Frankreich", "GG": "Georgien", "GH": "Ghana", "GM": "Deutschland", "GR": "Griechenland", "GT": "Guatemala",
    "GV": "Guinea", "HA": "Haiti", "HO": "Honduras", "HR": "Kroatien", "HU": "Ungarn", "IC": "Island", "ID": "Indonesien",
    "IN": "Indien", "IR": "Iran", "IS": "Israel", "IT": "Italien", "IV": "Elfenbeinküste", "IZ": "Irak", "JA": "Japan",
    "JM": "Jamaika", "JO": "Jordanien", "KE": "Kenia", "KG": "Kirgisistan", "KN": "Nordkorea", "KS": "Südkorea",
    "KU": "Kuwait", "KV": "Kosovo", "KZ": "Kasachstan", "LA": "Laos", "LE": "Libanon", "LG": "Lettland", "LH": "Litauen",
    "LI": "Liberia", "LY": "Libyen", "MD": "Moldau", "MG": "Mongolei", "MI": "Malawi", "MK": "Nordmazedonien", "ML": "Mali",
    "MO": "Marokko", "MU": "Oman", "MX": "Mexiko", "MY": "Malaysia", "MZ": "Mosambik", "NG": "Niger", "NI": "Nigeria",
    "NL": "Niederlande", "NO": "Norwegen", "NP": "Nepal", "NU": "Nicaragua", "NZ": "Neuseeland", "OD": "Südsudan",
    "PA": "Paraguay", "PE": "Peru", "PK": "Pakistan", "PL": "Polen", "PM": "Panama", "PO": "Portugal", "QA": "Katar",
    "RI": "Serbien", "RO": "Rumänien", "RP": "Philippinen", "RS": "Russland", "RW": "Ruanda", "SA": "Saudi-Arabien",
    "SF": "Südafrika", "SG": "Senegal", "SI": "Slowenien", "SL": "Sierra Leone", "SN": "Singapur", "SO": "Somalia",
    "SP": "Spanien", "SU": "Sudan", "SW": "Schweden", "SY": "Syrien", "SZ": "Schweiz", "TH": "Thailand", "TI": "Tadschikistan",
    "TS": "Tunesien", "TU": "Türkei", "TW": "Taiwan", "TX": "Turkmenistan", "TZ": "Tansania", "UG": "Uganda",
    "UK": "Vereinigtes Königreich", "UP": "Ukraine", "US": "USA", "UV": "Burkina Faso", "UY": "Uruguay", "UZ": "Usbekistan",
    "VE": "Venezuela", "VM": "Vietnam", "WE": "Westjordanland", "GZ": "Gazastreifen", "YM": "Jemen", "ZA": "Sambia",
    "ZI": "Simbabwe", "AE": "Vereinigte Arabische Emirate", "LO": "Slowakei", "EK": "Äquatorialguinea", "MA": "Madagaskar",
}

MAERKTE = [
    # (Schlüssel, Yahoo-Symbol, Anzeigename, Einheit)
    ("brent", "BZ=F", "Brent (Rohöl, USD/Barrel)", "USD"),
    ("gold", "GC=F", "Gold (USD/Unze)", "USD"),
    ("vix", "^VIX", "VIX (Volatilität S&P 500)", "Punkte"),
    ("eurusd", "EURUSD=X", "EUR/USD", "USD"),
    ("us10y", "^TNX", "US-Rendite 10 Jahre", "%"),
    ("us3m", "^IRX", "US-Rendite 3 Monate", "%"),
    # Zusätzlich für den Markt-Abgleich der Frühsignale (signale.py), nicht im Lage-Index
    ("weizen", "ZW=F", "Weizen (CBOT, US-Cent/Bushel)", "US-Cent"),
    ("erdgas", "NG=F", "Erdgas Henry Hub (USD/MMBtu)", "USD"),
    ("kupfer", "HG=F", "Kupfer (USD/lb)", "USD"),
    # Seit 30.12.2026: internationale Aktienindizes, nur Information (nicht im Lage-Index)
    ('dax', '^GDAXI', 'DAX (Deutschland)', 'Punkte'),
    ('eurostoxx50', '^STOXX50E', 'Euro Stoxx 50 (Euroraum)', 'Punkte'),
    ('ftse100', '^FTSE', 'FTSE 100 (Großbritannien)', 'Punkte'),
    ('cac40', '^FCHI', 'CAC 40 (Frankreich)', 'Punkte'),
    ('hangseng', '^HSI', 'Hang Seng (Hongkong)', 'Punkte'),
    ('shanghai', '000001.SS', 'Shanghai Composite (China & Hongkong)', 'Punkte'),
    ('nifty50', '^NSEI', 'Nifty 50 (Indien)', 'Punkte'),
    ('sensex', '^BSESN', 'Sensex (Indien)', 'Punkte'),
    ('eurrub', 'EURRUB=X', 'EUR/RUB (Russland, Währung)', 'RUB'),
    ('sp500', '^GSPC', 'S&P 500 (USA zum Vergleich)', 'Punkte'),
]

FLUG_REGIONEN = [
    # (Name, lat_min, lon_min, lat_max, lon_max)
    ("Schwarzes Meer / Osteuropa", 40.0, 22.0, 56.0, 42.0),
    ("Ostsee / Baltikum", 53.0, 9.0, 66.0, 31.0),
    ("Naher Osten / Rotes Meer / Golf", 12.0, 32.0, 38.0, 60.0),
    ("Taiwan-Straße / Südchinesisches Meer", 5.0, 105.0, 30.0, 126.0),
    ("Koreanische Halbinsel / Japan", 30.0, 124.0, 45.0, 146.0),
]

REGELN = {
    "konflikt_hoch": "Land mit ≥ 30 Konfliktereignissen (CAMEO 18–20) in den letzten 24 h, mindestens 2,0-fach über dem 7-Tage-Mittel und z ≥ 2,0",
    "konflikt_erhoeht": "Land mit ≥ 30 Konfliktereignissen, mindestens 1,5-fach über dem 7-Tage-Mittel und z ≥ 1,5",
    "ton_einbruch": "Land mit ≥ 30 Konfliktereignissen und mittlerem Ton mindestens 1,5 Punkte unter dem 7-Tage-Mittel",
    "massengewalt": "Land mit ≥ 10 Ereignissen der Kategorie 20 (Massengewalt) in den letzten 24 h",
    "vix": "VIX ≥ 25 (erhöht) bzw. ≥ 30 (hoch) oder Tagesanstieg ≥ 20 %",
    "oel": "Brent Tagesänderung ≥ ±5 % oder 5-Tage-Änderung ≥ ±10 %",
    "gold": "Gold Tagesanstieg ≥ 2,5 %",
    "zinsen": "US-Rendite 10 J. Tagesbewegung ≥ 0,15 Prozentpunkte; Zinskurve 10 J. minus 3 M. negativ (Hinweis)",
    "militaerflug": "Militärisch markierte Luftfahrzeuge in einer Beobachtungsregion ≥ 2-fach über dem Mittel der letzten 7 Tage (ab 3 Tagen Verlauf)",
}

INDEX_REGELN = (
    "Lage-Index 0–100 (höher = angespannter), Summe aus: Konfliktanteil weltweit gegenüber 7 Tagen "
    "(0–40 Punkte: 10 + 10 × z, begrenzt), Konflikt-Signale (je 'hoch' 8, je 'erhöht' 4, max. 20), "
    "VIX (0–25 Punkte: linear von 12 bis 40), Brent-5-Tage-Änderung (0–15 Punkte: |Änderung| / 15 % × 15). "
    "Fehlt eine Komponente, wird auf die vorhandenen hochgerechnet; ohne GDELT kein Index. "
    "Ampel: GRÜN < 40, GELB 40–64, ROT ≥ 65; mindestens GELB bei einem 'hoch'-Signal, ROT ab zwei."
)


def de(x, nachkomma: int = 2, vorzeichen: bool = False) -> str:
    """Zahl im deutschen Format (Dezimalkomma)."""
    if x is None:
        return "–"
    t = f"{x:+.{nachkomma}f}" if vorzeichen else f"{x:.{nachkomma}f}"
    return t.replace(".", ",")


def _get(url: str, timeout: int = 25) -> requests.Response:
    return requests.get(url, headers=UA, timeout=timeout)


# ------------------------------------------------------------------ GDELT
def _gdelt_datei(ts: datetime) -> list | None:
    url = f"{GDELT_BASE}/{ts.strftime('%Y%m%d%H%M%S')}.export.CSV.zip"
    for _ in range(2):
        try:
            r = _get(url, timeout=30)
            if r.status_code == 404:
                return None
            if r.status_code != 200:
                continue
            z = zipfile.ZipFile(io.BytesIO(r.content))
            with z.open(z.namelist()[0]) as fh:
                rows = []
                for row in csv.reader(io.TextIOWrapper(fh, encoding="utf-8", errors="replace"), delimiter="\t"):
                    if len(row) < 58:
                        continue
                    rows.append((row[28], row[30], row[34], row[53], row[56], row[57]))
                return rows
        except Exception:
            continue
    return None


def _letzte_gdelt_zeit() -> datetime | None:
    try:
        r = _get(f"{GDELT_BASE}/lastupdate.txt", timeout=20)
        if r.status_code == 200:
            name = r.text.split()[2].rsplit("/", 1)[-1]
            return datetime.strptime(name[:14], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    except Exception:
        pass
    return None


def gdelt_analyse() -> dict:
    ende = _letzte_gdelt_zeit()
    if ende is None:
        return {"status": "KEINE DATEN (GDELT lastupdate.txt nicht erreichbar)"}
    ende = ende.replace(minute=0, second=0)
    # Tag 0 = letzte 24 h, Tag 1..7 = Basislinie
    zeiten = []
    for tag in range(BASISTAGE + 1):
        for h in STUNDEN_STICHPROBE:
            zeiten.append((tag, ende - timedelta(days=tag, hours=h)))
    with ThreadPoolExecutor(max_workers=12) as ex:
        ergebnisse = list(ex.map(lambda t: (t[0], _gdelt_datei(t[1])), zeiten))

    geladen = [0] * (BASISTAGE + 1)
    gesamt = [0] * (BASISTAGE + 1)
    konflikt_gesamt = [0] * (BASISTAGE + 1)
    land = {}  # code -> {"n":[...], "n20":[...], "ton":[[...]...], "gold":[...], "lat":[], "lon":[]}
    for tag, rows in ergebnisse:
        if rows is None:
            continue
        geladen[tag] += 1
        for root, goldstein, ton, cc, lat, lon in rows:
            gesamt[tag] += 1
            if root not in KONFLIKT_ROOTCODES or not cc:
                continue
            konflikt_gesamt[tag] += 1
            d = land.setdefault(cc, {"n": [0] * (BASISTAGE + 1), "n20": [0] * (BASISTAGE + 1),
                                     "ton": [[] for _ in range(BASISTAGE + 1)],
                                     "gold": [[] for _ in range(BASISTAGE + 1)], "lat": [], "lon": []})
            d["n"][tag] += 1
            if root == "20":
                d["n20"][tag] += 1
            try:
                d["ton"][tag].append(float(ton))
                d["gold"][tag].append(float(goldstein))
            except ValueError:
                pass
            if tag == 0:
                try:
                    d["lat"].append(float(lat)); d["lon"].append(float(lon))
                except ValueError:
                    pass

    soll = len(STUNDEN_STICHPROBE)
    if geladen[0] < soll * 0.5 or sum(1 for g in geladen[1:] if g >= soll * 0.5) < 4:
        return {"status": f"UNVOLLSTÄNDIG (geladen je Tag: {geladen}, Soll {soll})", "dateien_je_tag": geladen}

    # Tageswerte auf volle Stichprobe hochrechnen, falls einzelne Dateien fehlen
    def norm(wert, tag):
        return wert * soll / geladen[tag] if geladen[tag] else None

    basis_tage = [t for t in range(1, BASISTAGE + 1) if geladen[t] >= soll * 0.5]
    anteil = [konflikt_gesamt[t] / gesamt[t] if gesamt[t] else None for t in range(BASISTAGE + 1)]
    basis_anteile = [anteil[t] for t in basis_tage if anteil[t] is not None]
    global_z = None
    if anteil[0] is not None and len(basis_anteile) >= 3:
        sd = statistics.pstdev(basis_anteile) or 1e-9
        global_z = round((anteil[0] - statistics.mean(basis_anteile)) / sd, 2)

    laender = []
    for cc, d in land.items():
        heute = norm(d["n"][0], 0)
        basis = [norm(d["n"][t], t) for t in basis_tage]
        mittel = statistics.mean(basis) if basis else 0.0
        sd = statistics.pstdev(basis) if len(basis) > 1 else 0.0
        z = (heute - mittel) / max(sd, math.sqrt(max(mittel, 1.0))) if basis else None
        ton_h = statistics.mean(d["ton"][0]) if d["ton"][0] else None
        ton_b_werte = [x for t in basis_tage for x in d["ton"][t]]
        ton_b = statistics.mean(ton_b_werte) if ton_b_werte else None
        gold_h = statistics.mean(d["gold"][0]) if d["gold"][0] else None
        laender.append({
            "code": cc,
            "land": FIPS.get(cc, cc),
            "ereignisse_24h": round(heute),
            "mittel_7t": round(mittel, 1),
            "faktor": round(heute / mittel, 2) if mittel >= 1 else None,
            "z": round(z, 2) if z is not None else None,
            "massengewalt_24h": round(norm(d["n20"][0], 0)),
            "ton_24h": round(ton_h, 2) if ton_h is not None else None,
            "ton_7t": round(ton_b, 2) if ton_b is not None else None,
            "goldstein_24h": round(gold_h, 2) if gold_h is not None else None,
            "lat": round(statistics.median(d["lat"]), 3) if d["lat"] else None,
            "lon": round(statistics.median(d["lon"]), 3) if d["lon"] else None,
        })
    laender.sort(key=lambda x: x["ereignisse_24h"], reverse=True)
    return {
        "status": "OK",
        "stichprobe": f"{soll} von 96 Viertelstunden-Exporten je Tag (jeweils zur vollen Stunde), Werte auf diese Stichprobe bezogen",
        "zeitraum_ende_utc": ende.isoformat(),
        "dateien_je_tag": geladen,
        "ereignisse_24h_gesamt": gesamt[0],
        "konfliktanteil_24h_pct": round(anteil[0] * 100, 2) if anteil[0] is not None else None,
        "konfliktanteil_7t_pct": round(statistics.mean(basis_anteile) * 100, 2) if basis_anteile else None,
        "konfliktanteil_z": global_z,
        "laender": laender[:25],
        # Kompakt für alle Länder mit mindestens 5 Konfliktereignissen (für signale.py: GDELT-Abgleich je Land)
        "laender_kompakt": {l["code"]: {"n": l["ereignisse_24h"], "mittel": l["mittel_7t"], "z": l["z"]}
                            for l in laender if l["ereignisse_24h"] >= 5},
    }


# ------------------------------------------------------------------ Märkte
def _yahoo(symbol: str) -> dict | None:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(symbol)}?range=3mo&interval=1d"
    try:
        r = _get(url, timeout=20)
        if r.status_code != 200:
            return None
        res = r.json()["chart"]["result"][0]
        ts = res.get("timestamp") or []
        closes = res["indicators"]["quote"][0]["close"]
        reihe = [(t, c) for t, c in zip(ts, closes) if c is not None]
        return {"reihe": reihe, "letzter": res.get("meta", {}).get("regularMarketPrice")}
    except Exception:
        return None


def maerkte_analyse() -> dict:
    out = {}
    for key, sym, name, einheit in MAERKTE:
        y = _yahoo(sym)
        if not y or len(y["reihe"]) < 7:
            out[key] = {"name": name, "symbol": sym, "status": "KEINE DATEN"}
            continue
        werte = [c for _, c in y["reihe"]]
        letzter, vortag, vor5 = werte[-1], werte[-2], werte[-6]
        renditen = [werte[i] / werte[i - 1] - 1 for i in range(1, len(werte)) if werte[i - 1]]
        sd = statistics.pstdev(renditen[:-1]) if len(renditen) > 10 else None
        eintrag = {
            "name": name, "symbol": sym, "einheit": einheit, "status": "OK",
            "stand": datetime.fromtimestamp(y["reihe"][-1][0], tz=timezone.utc).date().isoformat(),
            "wert": round(letzter, 4),
            "aenderung_1t_pct": round((letzter / vortag - 1) * 100, 2),
            "aenderung_5t_pct": round((letzter / vor5 - 1) * 100, 2),
            "z_1t": round(renditen[-1] / sd, 2) if sd else None,
        }
        if key in ("us10y", "us3m"):
            eintrag["aenderung_1t_pp"] = round(letzter - vortag, 3)
        out[key] = eintrag
    # EZB-Referenzkurs
    try:
        r = _get("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml", timeout=20)
        if r.status_code == 200:
            root = ElementTree.fromstring(r.content)
            ns = {"e": "http://www.ecb.int/vocabulary/2002-08-01/eurofxref"}
            tage = root.findall(".//e:Cube[@time]", ns)
            kurse = []
            for t in tage[:6]:
                usd = t.find("e:Cube[@currency='USD']", ns)
                if usd is not None:
                    kurse.append((t.get("time"), float(usd.get("rate"))))
            if len(kurse) >= 2:
                out["ezb_eurusd"] = {"name": "EZB-Referenzkurs EUR/USD", "status": "OK", "stand": kurse[0][0],
                                     "wert": kurse[0][1], "aenderung_1t_pct": round((kurse[0][1] / kurse[1][1] - 1) * 100, 2)}
    except Exception:
        pass
    out.setdefault("ezb_eurusd", {"name": "EZB-Referenzkurs EUR/USD", "status": "KEINE DATEN"})
    if out.get("us10y", {}).get("status") == "OK" and out.get("us3m", {}).get("status") == "OK":
        out["zinskurve_10j_3m_pp"] = round(out["us10y"]["wert"] - out["us3m"]["wert"], 3)
    return out


# ------------------------------------------------------------------ Militärflüge (adsb.lol)
def militaerfluege() -> dict:
    try:
        r = _get("https://api.adsb.lol/v2/mil", timeout=25)
        if r.status_code != 200:
            return {"status": f"KEINE DATEN (adsb.lol HTTP {r.status_code})", "regionen": {}, "fluege": []}
        ac = r.json().get("ac") or []
    except Exception as e:
        return {"status": f"KEINE DATEN (adsb.lol {type(e).__name__})", "regionen": {}, "fluege": []}
    regionen = {name: 0 for name, *_ in FLUG_REGIONEN}
    fluege = []
    for a in ac:
        lat, lon = a.get("lat"), a.get("lon")
        if lat is None or lon is None or a.get("alt_baro") == "ground":
            continue
        for name, la0, lo0, la1, lo1 in FLUG_REGIONEN:
            if la0 <= lat <= la1 and lo0 <= lon <= lo1:
                regionen[name] += 1
                fluege.append({
                    "callsign": (a.get("flight") or "").strip() or None,
                    "typ": a.get("t"), "kennzeichen": a.get("r"), "region": name,
                    "lat": round(lat, 3), "lon": round(lon, 3),
                    "hoehe_ft": a.get("alt_baro") if isinstance(a.get("alt_baro"), (int, float)) else None,
                })
                break
    return {"status": f"OK ({len(ac)} militärisch markierte Luftfahrzeuge weltweit, Momentaufnahme)",
            "weltweit": len(ac), "regionen": regionen, "fluege": fluege[:60]}


# ------------------------------------------------------------------ Regeln, Index, Ampel
def _verlauf_mittel(history: list, pfad: tuple, tage: int = 7):
    werte = []
    for e in (history or [])[-tage:]:
        v = e
        for p in pfad:
            v = v.get(p) if isinstance(v, dict) else None
        if isinstance(v, (int, float)):
            werte.append(v)
    return (statistics.mean(werte), len(werte)) if werte else (None, 0)


def signale_und_index(gdelt: dict, maerkte: dict, flug: dict, history: list) -> dict:
    signale = []
    brennpunkte = []
    if gdelt.get("status") == "OK":
        for l in gdelt["laender"]:
            if l["ereignisse_24h"] >= 30 and l["faktor"] and l["z"] is not None:
                stufe = None
                if l["faktor"] >= 2.0 and l["z"] >= 2.0:
                    stufe = "hoch"
                elif l["faktor"] >= 1.5 and l["z"] >= 1.5:
                    stufe = "erhöht"
                if stufe:
                    signale.append({"regel": "konflikt_" + ("hoch" if stufe == "hoch" else "erhoeht"), "stufe": stufe,
                                    "text": f"{l['land']}: {l['ereignisse_24h']} Konfliktereignisse in 24 h, {de(l['faktor'])}-fach über dem 7-Tage-Mittel ({de(l['mittel_7t'], 1)}), z {de(l['z'])}"})
            if l["ereignisse_24h"] >= 30 and l["ton_24h"] is not None and l["ton_7t"] is not None and l["ton_24h"] - l["ton_7t"] <= -1.5:
                signale.append({"regel": "ton_einbruch", "stufe": "erhöht",
                                "text": f"{l['land']}: Ton {de(l['ton_24h'])} gegenüber {de(l['ton_7t'])} im 7-Tage-Mittel"})
            if l["massengewalt_24h"] >= 10:
                signale.append({"regel": "massengewalt", "stufe": "erhöht",
                                "text": f"{l['land']}: {l['massengewalt_24h']} Ereignisse Kategorie 20 (Massengewalt) in 24 h"})
        # Brennpunkte: Länder mit ≥ 20 Konfliktereignissen, sortiert nach (max(z, 0) + 1) × √Ereignisse,
        # damit sowohl Menge als auch Abweichung vom Normalniveau zählen. Höchstens 8.
        kand = [l for l in gdelt["laender"] if l["ereignisse_24h"] >= 20]
        kand.sort(key=lambda l: (max(l["z"] or 0.0, 0.0) + 1) * math.sqrt(l["ereignisse_24h"]), reverse=True)
        brennpunkte = kand[:8]

    vix = maerkte.get("vix", {})
    if vix.get("status") == "OK":
        if vix["wert"] >= 30:
            signale.append({"regel": "vix", "stufe": "hoch", "text": f"VIX {de(vix['wert'], 1)} (≥ 30)"})
        elif vix["wert"] >= 25 or vix["aenderung_1t_pct"] >= 20:
            signale.append({"regel": "vix", "stufe": "erhöht", "text": f"VIX {de(vix['wert'], 1)}, Tagesänderung {de(vix['aenderung_1t_pct'], 1, True)} %"})
    brent = maerkte.get("brent", {})
    if brent.get("status") == "OK" and (abs(brent["aenderung_1t_pct"]) >= 5 or abs(brent["aenderung_5t_pct"]) >= 10):
        signale.append({"regel": "oel", "stufe": "erhöht",
                        "text": f"Brent {de(brent['wert'])} USD, 1 Tag {de(brent['aenderung_1t_pct'], 1, True)} %, 5 Tage {de(brent['aenderung_5t_pct'], 1, True)} %"})
    gold = maerkte.get("gold", {})
    if gold.get("status") == "OK" and gold["aenderung_1t_pct"] >= 2.5:
        signale.append({"regel": "gold", "stufe": "erhöht", "text": f"Gold {de(gold['aenderung_1t_pct'], 1, True)} % an einem Tag"})
    us10 = maerkte.get("us10y", {})
    if us10.get("status") == "OK" and abs(us10.get("aenderung_1t_pp", 0)) >= 0.15:
        signale.append({"regel": "zinsen", "stufe": "erhöht", "text": f"US-Rendite 10 J. {de(us10['aenderung_1t_pp'], 2, True)} Prozentpunkte"})
    kurve = maerkte.get("zinskurve_10j_3m_pp")
    if isinstance(kurve, (int, float)) and kurve < 0:
        signale.append({"regel": "zinsen", "stufe": "hinweis", "text": f"Zinskurve 10 J. minus 3 M. invertiert ({de(kurve, 2, True)} Pp.)"})
    if flug.get("regionen"):
        for region, n in flug["regionen"].items():
            mittel, tage = _verlauf_mittel(history, ("lage", "militaerfluege", region))
            if tage >= 3 and mittel and n >= 2 * mittel and n >= 4:
                signale.append({"regel": "militaerflug", "stufe": "erhöht",
                                "text": f"{region}: {n} Militärflüge (Mittel {de(mittel, 1)} über {tage} Tage)"})

    # Lage-Index
    komponenten = {}
    if gdelt.get("status") == "OK" and gdelt.get("konfliktanteil_z") is not None:
        komponenten["konflikt"] = (max(0.0, min(40.0, 10 + 10 * gdelt["konfliktanteil_z"])), 40)
        n_hoch = sum(1 for s in signale if s["regel"].startswith("konflikt") and s["stufe"] == "hoch")
        n_erh = sum(1 for s in signale if s["regel"].startswith("konflikt") and s["stufe"] == "erhöht")
        komponenten["brennpunkte"] = (min(20.0, 8 * n_hoch + 4 * n_erh), 20)
    if vix.get("status") == "OK":
        komponenten["vix"] = (max(0.0, min(25.0, (vix["wert"] - 12) / 28 * 25)), 25)
    if brent.get("status") == "OK":
        komponenten["brent"] = (min(15.0, abs(brent["aenderung_5t_pct"]) / 15 * 15), 15)
    index = None
    if "konflikt" in komponenten:
        punkte = sum(p for p, _ in komponenten.values())
        moeglich = sum(m for _, m in komponenten.values())
        index = round(punkte / moeglich * 100)
    n_hoch_alle = sum(1 for s in signale if s["stufe"] == "hoch")
    if index is None:
        ampel, grund = "GRAU", "Keine GDELT-Daten – kein regelbasierter Lage-Index."
    else:
        ampel = "GRÜN" if index < 40 else ("GELB" if index < 65 else "ROT")
        if n_hoch_alle >= 2:
            ampel = "ROT"
        elif n_hoch_alle == 1 and ampel == "GRÜN":
            ampel = "GELB"
        grund = f"Regelbasiert: Lage-Index {index}/100, {n_hoch_alle} Signal(e) 'hoch', {sum(1 for s in signale if s['stufe'] == 'erhöht')} 'erhöht'."
    return {
        "signale": signale,
        "brennpunkte": brennpunkte,
        "index": {"wert": index, "komponenten": {k: {"punkte": round(p, 1), "max": m} for k, (p, m) in komponenten.items()},
                  "regel": INDEX_REGELN},
        "ampel": ampel,
        "ampel_grund": grund,
    }


def markt_regime(maerkte: dict) -> str:
    vix = maerkte.get("vix", {})
    if vix.get("status") != "OK":
        return "keine Marktdaten"
    v = vix["wert"]
    stufe = "ruhig" if v < 16 else ("normal" if v < 22 else ("angespannt" if v < 30 else "Stress"))
    return f"{stufe} (regelbasiert: VIX {de(v, 1)})"


def baue_lage(history: list) -> dict:
    logging.info("[LAGE] GDELT-Rohexporte laden (8 Tage × 24 Dateien)...")
    gdelt = gdelt_analyse()
    logging.info(f"[LAGE] GDELT: {gdelt.get('status')}")
    maerkte = maerkte_analyse()
    logging.info("[LAGE] Märkte: " + ", ".join(f"{k}={v.get('status')}" for k, v in maerkte.items() if isinstance(v, dict)))
    flug = militaerfluege()
    logging.info(f"[LAGE] adsb.lol: {flug.get('status')}")
    bewertung = signale_und_index(gdelt, maerkte, flug, history)
    return {
        "methode": "regelbasiert, ohne KI (lage.py)",
        "stand_utc": datetime.now(timezone.utc).isoformat(),
        "regeln": REGELN,
        "gdelt": gdelt,
        "maerkte": maerkte,
        "militaerfluege": flug,
        **bewertung,
        "markt_regime": markt_regime(maerkte),
    }


def history_eintrag(lage: dict, datum_berlin: str) -> dict:
    g = lage.get("gdelt", {})
    m = lage.get("maerkte", {})
    return {
        "datum": datum_berlin,
        "date": datetime.fromisoformat(datum_berlin).strftime("%d.%m"),
        "score": lage["index"]["wert"],
        "ampel": lage["ampel"],
        "lage": {
            "konfliktanteil_pct": g.get("konfliktanteil_24h_pct"),
            "laender": {l["code"]: l["ereignisse_24h"] for l in (g.get("laender") or [])[:15]},
            "vix": m.get("vix", {}).get("wert"),
            "brent": m.get("brent", {}).get("wert"),
            "gold": m.get("gold", {}).get("wert"),
            "militaerfluege": (lage.get("militaerfluege") or {}).get("regionen") or {},
            "signale": len(lage.get("signale") or []),
        },
    }


def history_fortschreiben(history: list, eintrag: dict, max_eintraege: int = 400) -> list:
    """Ersetzt einen Eintrag desselben Datums (idempotent), hängt sonst an. Alte Einträge bleiben."""
    neu = [e for e in (history or []) if not (isinstance(e, dict) and e.get("datum") == eintrag["datum"])]
    neu.append(eintrag)
    return neu[-max_eintraege:]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    print(json.dumps(baue_lage([]), ensure_ascii=False, indent=2)[:6000])
