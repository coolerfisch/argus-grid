#!/usr/bin/env python3
"""
ARGUS GRID – Frühsignale ohne KI (Stufe 2, Konzept docs/konzept-fruehwarnung.md).

Liest alle Meldungen des Laufs, vergleicht sie mit dem 30-Tage-Archiv und bildet Frühsignale:
  - Neuheit über 24–72 h (unabhängige Quellen je Begriff gegen die Vortage)
  - Nischenvorsprung (mehrere Nischenklassen berichten, der Mainstream kaum)
  - Konvergenz über Quellenklassen und Weltregionen
  - GDELT-Abgleich (Konfliktereignisse im genannten Land, aus lage.py)
  - Markt-Abgleich (passendes Instrument mit auffälliger Tagesbewegung, aus lage.py)
  - Verlauf (signale_verlauf.json) inkl. Vorlauf: wann holt der Mainstream ein Nischensignal ein

Alles deterministisch: gleiche Eingabe, gleiche Ausgabe. Jede Punktvergabe hat einen ausgegebenen Grund.
"""
from __future__ import annotations

import html
import re
import statistics
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

BERLIN = ZoneInfo("Europe/Berlin")

KLASSEN = ("mainstream", "offiziell", "alternativ", "investigativ", "osint", "fach", "community", "thinktank", "staatsnah")
NISCHE = {"offiziell", "alternativ", "investigativ", "osint", "fach", "community", "thinktank", "staatsnah"}
EINSEITIG = {"staatsnah", "alternativ"}
KLASSEN_NAME = {
    "mainstream": "Mainstream", "offiziell": "Offiziell", "alternativ": "Alternativ", "investigativ": "Investigativ",
    "osint": "OSINT", "fach": "Fachquelle", "community": "Community", "thinktank": "Thinktank", "staatsnah": "Staatsnah",
}

# Schwellen (siehe Konzept, Abschnitt 2.2)
MIN_QUELLEN = 2
NEUHEIT_FAKTOR = 3.0
LUECKE_MIN_NISCHE = 2
LUECKE_MAX_MAIN = 1
KONV_MIN_KLASSEN = 3
KONV_MIN_REGIONEN = 2
GDELT_Z = 2.0
MARKT_Z = 2.0
MAINSTREAM_JA = 3
MAX_SIGNALE = 10
DAUERTHEMA_QUELLEN = 30      # Begriff in so vielen Quellen: kein Frühsignal mehr, sondern Dauerthema
VERLAUF_TAGE = 90
SELTEN_DF = 6                # Wort in höchstens so vielen Meldungen des Tages gilt als selten

PUNKTE = {"neuheit": 3, "steigt": 2, "luecke": 3, "konvergenz": 2, "gdelt": 2, "markt": 1, "einseitig": -3, "vertrauen": -3}


def _ist_eingeschraenkt(a: dict) -> bool:
    return (a.get("vertrauen") or "") == "eingeschraenkt"


STOPWORDS = set("""
der die das und oder ein eine einer einem einen eines im in am an auf aus von mit für fur des dem den ist sind war
wird werden bei nach vor über uber unter als auch nur noch nicht kein keine zum zur ins ums sich wie was wer wo warum
gegen ohne mehr neue neuer neues neuen jetzt heute gestern morgen erste ersten soll sollen will wollen kann können
hat haben hatte seit beim bis doch zwei drei sagt sagen laut dass damit sein seine ihre ihr einen schon immer
the a an and or of to for on at by from with as is are was were be been its it this that these those new after
over into vs amid says say said report reports update updates live breaking eilmeldung news video watch why how
what about their they have has had will would could should more than then also just first last year years week
weeks day days time times world latest today could amid against amidst under between during while where when who
which there here than them him her his our your you we us out off up down back still very most many much some
such only other another make makes made take takes took get gets got calls call called new top big set sets
les des une pour dans sur avec par est sont aux qui que pas plus del los las por con una para como sus
""".split())

# Länder-/Ortsnamen (en/de) -> FIPS-10-4 (GDELT). Nur eindeutige Namen; bewusst knapp gehalten.
LAENDER = {
    "UP": ["ukraine", "ukrainian", "ukrainische", "ukrainischen", "ukrainer", "kyiv", "kiev", "kiew", "kharkiv", "charkiw", "odesa", "odessa", "zaporizhzhia", "donbas", "donbass"],
    "RS": ["russia", "russian", "russland", "russische", "russischen", "russischer", "moscow", "moskau", "kremlin", "kreml", "putin"],
    "CH": ["china", "chinese", "chinesische", "chinesischen", "beijing", "peking", "xinjiang"],
    "TW": ["taiwan", "taiwanese", "taipei"],
    "IR": ["iran", "iranian", "iranische", "iranischen", "tehran", "teheran", "hormuz"],
    "IS": ["israel", "israeli", "israelische", "israelischen", "netanyahu", "jerusalem", "tel aviv"],
    "GZ": ["gaza", "gazastreifen", "hamas", "rafah"],
    "LE": ["lebanon", "libanon", "lebanese", "hezbollah", "hisbollah", "beirut"],
    "SY": ["syria", "syrian", "syrien", "damascus", "damaskus"],
    "IZ": ["iraq", "irak", "iraqi", "baghdad", "bagdad"],
    "YM": ["yemen", "jemen", "houthi", "houthis", "huthi"],
    "SA": ["saudi", "saudi-arabien", "riyadh", "riad"],
    "TU": ["turkey", "türkiye", "türkei", "turkish", "türkische", "ankara", "erdogan", "erdoğan"],
    "PK": ["pakistan", "pakistani", "islamabad", "balochistan", "belutschistan"],
    "IN": ["india", "indian", "indien", "indische", "new delhi", "neu-delhi", "modi"],
    "AF": ["afghanistan", "afghan", "taliban", "kabul"],
    "KN": ["north korea", "nordkorea", "pyongyang", "kim jong"],
    "KS": ["south korea", "südkorea", "seoul"],
    "JA": ["japan", "japanese", "japanische", "tokyo", "tokio"],
    "VM": ["vietnam", "vietnamese", "hanoi"],
    "RP": ["philippines", "philippinen", "philippine", "manila"],
    "BM": ["myanmar", "burma"],
    "US": ["united states", "u.s.", "usa", "washington", "pentagon", "white house", "weißes haus", "trump"],
    "CA": ["canada", "kanada", "canadian", "ottawa"],
    "MX": ["mexico", "mexiko", "mexican"],
    "VE": ["venezuela", "venezuelan", "caracas", "maduro"],
    "CO": ["colombia", "kolumbien"],
    "BR": ["brazil", "brasilien", "brazilian", "lula"],
    "AR": ["argentina", "argentinien", "milei"],
    "HA": ["haiti"],
    "CU": ["cuba", "kuba"],
    "GM": ["germany", "deutschland", "german", "bundesregierung", "berlin", "merz"],
    "FR": ["france", "frankreich", "french", "französische", "paris", "macron"],
    "UK": ["britain", "british", "großbritannien", "united kingdom", "london", "starmer"],
    "PL": ["poland", "polen", "polish", "warsaw", "warschau"],
    "BO": ["belarus", "lukashenko", "lukaschenko", "minsk"],
    "EN": ["estonia", "estland"],
    "LG": ["latvia", "lettland"],
    "LH": ["lithuania", "litauen"],
    "FI": ["finland", "finnland"],
    "SW": ["sweden", "schweden"],
    "HU": ["hungary", "ungarn", "orban", "orbán"],
    "RO": ["romania", "rumänien"],
    "MD": ["moldova", "moldau", "transnistria", "transnistrien"],
    "GG": ["georgia", "georgien", "tbilisi", "tiflis"],
    "AM": ["armenia", "armenien"],
    "AJ": ["azerbaijan", "aserbaidschan"],
    "RI": ["serbia", "serbien", "belgrade", "belgrad"],
    "KV": ["kosovo"],
    "EG": ["egypt", "ägypten", "egyptian", "cairo", "kairo"],
    "LY": ["libya", "libyen"],
    "SU": ["sudan", "sudanese", "khartoum", "darfur"],
    "OD": ["south sudan", "südsudan"],
    "ET": ["ethiopia", "äthiopien", "ethiopian", "tigray", "amhara"],
    "SO": ["somalia", "somali", "al-shabaab", "mogadishu"],
    "KE": ["kenya", "kenia", "nairobi"],
    "NI": ["nigeria", "nigerian", "abuja", "lagos"],
    "ML": ["mali"],
    "UV": ["burkina faso"],
    "NG": ["niger"],
    "CG": ["congo", "kongo", "kinshasa", "goma", "m23"],
    "SF": ["south africa", "südafrika"],
    "VE_": [],
}
LAENDER.pop("VE_", None)

# Themen -> Marktinstrument (Schlüssel aus lage.MAERKTE)
MARKT_THEMEN = [
    ("brent", ["oil", "crude", "brent", "opec", "öl", "rohöl", "ölpreis", "tanker", "refinery", "raffinerie", "hormuz", "red sea", "rotes meer"]),
    ("erdgas", ["gas", "lng", "erdgas", "pipeline", "gasspeicher"]),
    ("weizen", ["wheat", "weizen", "grain", "getreide", "harvest", "ernte", "fertilizer", "dünger"]),
    ("gold", ["gold", "sanctions", "sanktionen", "reserves", "reserven"]),
    ("kupfer", ["copper", "kupfer", "mining", "bergbau", "rare earth", "seltene erden", "lithium"]),
    ("us10y", ["treasury", "treasuries", "bond", "bonds", "anleihen", "yield", "rendite", "fed", "rate hike", "zinsen"]),
    ("vix", ["selloff", "sell-off", "crash", "volatility", "panic", "ausverkauf"]),
    ("eurusd", ["euro", "ecb", "ezb", "dollar"]),
]

_ALIAS = []
for _code, _namen in LAENDER.items():
    for _n in _namen:
        _ALIAS.append((_n, _code))
_ALIAS.sort(key=lambda x: -len(x[0]))


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", html.unescape(text or "")).lower()
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[‘’´`]", "'", text)
    return text


def tokens(title: str) -> list:
    t = _norm(title)
    t = re.sub(r"'s\b", "", t)
    t = re.sub(r"[^0-9a-zäöüßàáâéèêëíìîóòôúùûçñ\-\. ]+", " ", t)
    out = []
    for raw in t.split():
        tok = raw.strip("-.")
        if len(tok) < 4 or tok in STOPWORDS or tok.isdigit():
            continue
        out.append(tok)
    return out


def laender_in(title: str) -> set:
    t = " " + re.sub(r"[^0-9a-zäöüßàáâéèêëíìîóòôúùûçñ\-\. ]+", " ", _norm(title)) + " "
    gef = set()
    for name, code in _ALIAS:
        if f" {name} " in t:
            gef.add(code)
    return gef


def begriffe(title: str) -> set:
    """Begriffe eines Titels: Einzelwörter, benachbarte Wortpaare und Länder (LAND:XX)."""
    tk = tokens(title)
    out = set(tk)
    out.update(f"{a} {b}" for a, b in zip(tk, tk[1:]))
    out.update(f"LAND:{c}" for c in laender_in(title))
    return out


def _zeit(a: dict) -> datetime | None:
    for k in ("published", "seen"):
        v = a.get(k)
        if not v:
            continue
        try:
            d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        except ValueError:
            try:
                d = parsedate_to_datetime(str(v))
            except (TypeError, ValueError):
                continue
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d
    return None


def _schluessel(a: dict) -> str:
    return (a.get("link") or "").strip() or f"{a.get('source')}|{(a.get('title') or '').strip().lower()}"


def _stamm(t: str) -> str:
    return t[:-1] if len(t) >= 6 and t.endswith("s") and not t.endswith("ss") else t


def wortmenge(title: str) -> set:
    return {_stamm(t) for t in tokens(title)}


def _basis(vergangen: dict, artikel_alt: list, heute: date) -> tuple:
    """Vortage als {datum: [(quelle, wortmenge)]}. Fehlt das Archiv, Feed-Rückblick der letzten 7 Tage."""
    tage = {}
    for tag_iso, eintraege in sorted(vergangen.items()):
        tage[tag_iso] = [(a.get("source"), wortmenge(a.get("title", ""))) for a in eintraege]
    art = "Archiv"
    if len(tage) < 3 and artikel_alt:
        frueh = (heute - timedelta(days=7)).isoformat()
        je_tag = defaultdict(list)
        for a in artikel_alt:
            z = _zeit(a)
            if z:
                t = z.astimezone(BERLIN).date().isoformat()
                if frueh <= t < heute.isoformat():
                    je_tag[t].append(a)
        for tag_iso, eintraege in je_tag.items():
            if tag_iso not in tage:
                tage[tag_iso] = [(a.get("source"), wortmenge(a.get("title", ""))) for a in eintraege]
        art = "Archiv + Feed-Rückblick (7 Tage)" if vergangen else "Feed-Rückblick 7 Tage (Archiv noch leer)"
    return dict(sorted(tage.items())), art


def _treffer(kern: list, wm: set) -> bool:
    need = 2 if len(kern) >= 2 else 1
    return len(wm & set(kern)) >= need


def _cluster(arts: list) -> list:
    """Meldungen zu Geschichten bündeln: gemeinsame seltene Wörter (nicht Allerweltswörter)."""
    ws = [wortmenge(a.get("title", "")) for a in arts]
    df = defaultdict(int)
    for w in ws:
        for t in w:
            df[t] += 1
    max_df = max(25, int(len(arts) * 0.015))
    clusters = []          # {"items": [idx], "zaehl": {wort: n}, "kern": set}
    index = defaultdict(set)
    for i, a in enumerate(arts):
        r = {t for t in ws[i] if 2 <= df[t] <= max_df}
        best, best_ov = None, 0
        kand = set()
        for t in r:
            kand.update(index.get(t, ()))
        for ci in sorted(kand):
            gemein = r & clusters[ci]["kern"]
            ov = len(gemein)
            # mindestens 3 gemeinsame Wörter, oder 2, davon eines wirklich selten (verhindert "drone"+"ukrainian"-Ketten)
            if (ov >= 3 or (ov == 2 and min(df[t] for t in gemein) <= SELTEN_DF)) and ov > best_ov:
                best, best_ov = ci, ov
        if best is None:
            clusters.append({"items": [i], "zaehl": {t: 1 for t in r}, "kern": set(r)})
            ci = len(clusters) - 1
        else:
            ci = best
            c = clusters[ci]
            c["items"].append(i)
            for t in r:
                c["zaehl"][t] = c["zaehl"].get(t, 0) + 1
            grenze = max(2, len(c["items"]) / 2)
            c["kern"] = {t for t, n in c["zaehl"].items() if n >= grenze}
        for t in clusters[ci]["kern"]:
            index[t].add(ci)
    out = []
    for c in clusters:
        items = [arts[i] for i in c["items"]]
        if len({a.get("source") for a in items}) < MIN_QUELLEN:
            continue
        kern = sorted(c["kern"], key=lambda t: (-c["zaehl"][t], df[t], t))[:4]
        if not kern:
            continue
        out.append({"artikel": items, "kern": kern, "df": {t: df[t] for t in kern}})
    return out


def _markt_treffer(text_norm: str, maerkte: dict):
    for key, worte in MARKT_THEMEN:
        if any(re.search(rf"(?<![a-zäöü]){re.escape(w)}(?![a-zäöü])", text_norm) for w in worte):
            m = maerkte.get(key) or {}
            if m.get("status") == "OK" and m.get("z_1t") is not None:
                return key, m
            return key, None
    return None, None


def _bewerte(kern: list, arts: list, basis_tage: dict, lage_daten: dict) -> dict:
    n_basis_tage = len(basis_tage)
    quellen = {}
    for a in arts:
        quellen.setdefault(a.get("source"), a)
    klassen = defaultdict(set)
    for name, a in quellen.items():
        klassen[a.get("klasse") or "mainstream"].add(name)
    n_q = len(quellen)
    n_main = len(klassen.get("mainstream", ()))
    nische_kl = {k for k in klassen if k in NISCHE}
    n_nische = sum(len(v) for k, v in klassen.items() if k in NISCHE)
    regionen = {a.get("region") for a in quellen.values() if a.get("region") and a.get("region") != "Global"}
    sprachen = {a.get("sprache") for a in quellen.values() if a.get("sprache")}
    einseitig = all((a.get("klasse") or "mainstream") in EINSEITIG for a in quellen.values())
    nur_eingeschraenkt = bool(quellen) and all(_ist_eingeschraenkt(a) for a in quellen.values())
    hat_eingeschraenkt = any(_ist_eingeschraenkt(a) for a in quellen.values())

    gruende, punkte = [], 0
    reihe = [len({q for q, wm in basis_tage[t] if _treffer(kern, wm)}) for t in basis_tage]
    mittel = statistics.mean(reihe) if reihe else 0.0
    faktor = round((n_q + 1) / (mittel + 1), 2)
    tage_mit = sum(1 for x in reihe if x > 0)
    neu = n_basis_tage >= 3 and tage_mit <= 1
    if n_basis_tage >= 1 and (faktor >= NEUHEIT_FAKTOR or neu):
        punkte += PUNKTE["neuheit"]
        gruende.append(f"neu (an {tage_mit} von {n_basis_tage} Vortagen genannt)" if neu
                       else f"Neuheit {faktor:.1f}-fach über dem Mittel der Vortage".replace(".", ","))
    if len(reihe) >= 2 and 0 < reihe[-1] and reihe[-2] < reihe[-1] < n_q:
        punkte += PUNKTE["steigt"]
        gruende.append(f"steigt seit 72 h ({reihe[-2]} → {reihe[-1]} → {n_q} Quellen)")
    luecke = n_nische >= LUECKE_MIN_NISCHE and len(nische_kl) >= 2 and n_main <= LUECKE_MAX_MAIN
    if luecke:
        punkte += PUNKTE["luecke"]
        gruende.append(f"Nischenvorsprung ({n_nische} Nischenquellen aus {len(nische_kl)} Klassen, Mainstream {n_main})")
    konv = len(klassen) >= KONV_MIN_KLASSEN or len(regionen) >= KONV_MIN_REGIONEN
    if konv:
        punkte += PUNKTE["konvergenz"]
        gruende.append(f"Konvergenz ({len(klassen)} Klassen, {len(regionen)} Regionen)")

    # Länder der Geschichte: in mindestens der Hälfte (mind. 2) der Meldungen genannt
    zaehl = defaultdict(int)
    for a in arts:
        for c in laender_in(a.get("title", "")):
            zaehl[c] += 1
    laender = sorted(c for c, n in zaehl.items() if n >= max(2, len(arts) / 2) or (len(arts) <= 3 and n >= 1 and n == max(zaehl.values())))
    gdelt_info = None
    lk = ((lage_daten or {}).get("gdelt") or {}).get("laender_kompakt") or {}
    for c in laender:
        g = lk.get(c)
        if g and g.get("z") is not None and g["z"] >= GDELT_Z:
            gdelt_info = {"land": c, "z": g["z"], "ereignisse_24h": g["n"]}
            punkte += PUNKTE["gdelt"]
            gruende.append(f"GDELT: Konfliktereignisse im Land {c} auffällig (z {g['z']:.2f})".replace(".", ","))
            break

    text = " ".join(_norm(a.get("title", "")) for a in arts)
    mkey, m = _markt_treffer(text, (lage_daten or {}).get("maerkte") or {})
    markt_info = None
    if mkey:
        if m is not None:
            bewegt = abs(m["z_1t"]) >= MARKT_Z
            markt_info = {"instrument": mkey, "name": m.get("name"), "z_1t": m["z_1t"],
                          "aenderung_1t_pct": m.get("aenderung_1t_pct"), "eingepreist": bewegt}
            if bewegt:
                punkte += PUNKTE["markt"]
                gruende.append(f"Markt reagiert ({m.get('name')}, z {m['z_1t']:.2f})".replace(".", ","))
        else:
            markt_info = {"instrument": mkey, "eingepreist": None}
    if einseitig:
        punkte += PUNKTE["einseitig"]
        gruende.append("einseitig (nur staatsnahe/alternative Quellen)")
    if hat_eingeschraenkt:
        punkte += PUNKTE["vertrauen"]
        gruende.append("eingeschränkt vertrauenswürdige Quellen")

    mainstream = "ja" if n_main >= MAINSTREAM_JA else ("teilweise" if n_main >= 1 else "nein")
    return {
        "punkte": punkte, "gruende": gruende, "n_quellen": n_q, "n_main": n_main, "n_nische": n_nische,
        "klassen": sorted(klassen), "regionen": sorted(regionen), "sprachen": sorted(sprachen),
        "einseitig": einseitig, "vertrauen_eingeschraenkt": hat_eingeschraenkt,
        "nur_eingeschraenkt": nur_eingeschraenkt, "luecke": luecke, "konvergenz": konv, "neuheit_faktor": faktor,
        "mainstream": mainstream, "gdelt": gdelt_info, "markt": markt_info, "laender": laender,
        "quellen": sorted(quellen), "basis_reihe": reihe,
    }


def _belege(arts: list, kern: list, n: int = 6) -> list:
    """Belege, je Quelle höchstens einer; Nischenquellen zuerst, dann beste Passung zum Kern."""
    gesehen, out = set(), []
    def rang(a):
        return ((a.get("klasse") or "mainstream") == "mainstream",
                -len(wortmenge(a.get("title", "")) & set(kern)), a.get("source") or "", a.get("title") or "")
    for a in sorted(arts, key=rang):
        if a.get("source") in gesehen:
            continue
        gesehen.add(a.get("source"))
        ein = {"titel": (a.get("title") or "")[:200], "quelle": a.get("source"),
               "klasse": a.get("klasse") or "mainstream", "url": a.get("link") or "",
               "zeit": a.get("published") or a.get("seen")}
        if a.get("vertrauen"):
            ein["vertrauen"] = a["vertrauen"]
        if a.get("vertrauen_grund"):
            ein["vertrauen_grund"] = a["vertrauen_grund"]
        out.append(ein)
        if len(out) >= n:
            break
    return out


def berechne(artikel: list, vergangen: dict, lage_daten: dict | None, verlauf: dict | None,
             jetzt: datetime | None = None) -> tuple:
    """Gibt (fruehwarnung_block, verlauf_neu) zurück."""
    jetzt = jetzt or datetime.now(timezone.utc)
    heute = jetzt.astimezone(BERLIN).date()
    grenze = jetzt - timedelta(hours=24)

    eindeutig = {}
    for a in artikel or []:
        if (a.get("title") or "").strip():
            eindeutig.setdefault(_schluessel(a), a)
    aktuell, alt = [], []
    for a in eindeutig.values():
        z = _zeit(a)
        (alt if (z is not None and z < grenze) else aktuell).append(a)
    aktuell.sort(key=lambda a: (str(_zeit(a) or ""), a.get("source") or "", a.get("title") or ""))

    basis_tage, basis_art = _basis(vergangen or {}, alt, heute)
    geschichten = _cluster(aktuell)

    kandidaten = []
    for g in geschichten:
        if len({a.get("source") for a in g["artikel"]}) > DAUERTHEMA_QUELLEN:
            continue
        r = _bewerte(g["kern"], g["artikel"], basis_tage, lage_daten)
        if r.get("nur_eingeschraenkt"):
            continue  # kein Signal allein auf eingeschränkt vertrauenswürdigen Quellen
        kandidaten.append((r["punkte"], r["n_nische"], -r["n_main"], " ".join(g["kern"]), g, r))
    kandidaten.sort(key=lambda x: (x[0], x[1], x[2], x[3]), reverse=True)

    signale = []
    for punkte, _, _, _, g, r in kandidaten:
        if punkte <= 0 or len(signale) >= MAX_SIGNALE:
            break
        belege = _belege(g["artikel"], g["kern"])
        signale.append({
            "id": f"S-{heute.strftime('%m%d')}-{len(signale) + 1:02d}",
            "titel": belege[0]["titel"] if belege else " ".join(g["kern"]),
            "begriffe": list(g["kern"]),
            "score": punkte,
            "grund": "; ".join(r["gruende"]),
            **{k: r[k] for k in ("n_quellen", "n_main", "n_nische", "klassen", "regionen", "sprachen", "einseitig",
                                 "vertrauen_eingeschraenkt", "luecke", "konvergenz", "neuheit_faktor", "mainstream",
                                 "gdelt", "markt", "laender", "quellen")},
            "klassen_name": [KLASSEN_NAME.get(k, k) for k in r["klassen"]],
            "belege": belege,
        })

    verlauf = dict(verlauf or {})
    heute_wm = [(a.get("source"), a.get("klasse") or "mainstream", wortmenge(a.get("title", ""))) for a in aktuell]
    eingeholt = _vorlauf(verlauf, heute_wm, heute)
    eintrag = {"datum": heute.isoformat(),
               "signale": [{"id": x["id"], "begriffe": x["begriffe"], "titel": x["titel"], "score": x["score"],
                            "mainstream": x["mainstream"], "n_main": x["n_main"], "n_nische": x["n_nische"],
                            "quellen": x["quellen"]} for x in signale]}
    tage = [t for t in verlauf.get("tage", []) if t.get("datum") != eintrag["datum"]]
    tage.append(eintrag)
    tage = sorted(tage, key=lambda t: t["datum"])[-VERLAUF_TAGE:]
    alle_eingeholt = [e for e in verlauf.get("eingeholt", []) if e.get("eingeholt_am") != heute.isoformat()] + eingeholt
    verlauf_neu = {"tage": tage, "eingeholt": alle_eingeholt[-500:], "quellenbilanz": _bilanz(alle_eingeholt)}

    n_feeds = len({a.get("source") for a in eindeutig.values()})
    n_nische_feeds = len({a.get("source") for a in eindeutig.values() if (a.get("klasse") or "mainstream") in NISCHE})
    block = {
        "stand": jetzt.astimezone(BERLIN).strftime("%d.%m.%Y, %H:%M Uhr"),
        "methode": "regelbasiert, ohne KI (signale.py)",
        "regeln": {
            "geschichte": "Meldungen mit mindestens 2 gemeinsamen seltenen Wörtern bilden eine Geschichte; mindestens 2 unabhängige Quellen",
            "neuheit": f"+{PUNKTE['neuheit']}: in ≥ {NEUHEIT_FAKTOR:g}-mal so vielen Quellen wie im Mittel der Vortage oder an höchstens 1 von ≥ 3 Vortagen genannt",
            "steigt": f"+{PUNKTE['steigt']}: Quellenzahl an den letzten beiden Vortagen und heute steigend",
            "luecke": f"+{PUNKTE['luecke']}: ≥ {LUECKE_MIN_NISCHE} Nischenquellen aus ≥ 2 Nischenklassen, Mainstream ≤ {LUECKE_MAX_MAIN}",
            "konvergenz": f"+{PUNKTE['konvergenz']}: ≥ {KONV_MIN_KLASSEN} Quellenklassen oder ≥ {KONV_MIN_REGIONEN} Weltregionen",
            "gdelt": f"+{PUNKTE['gdelt']}: GDELT-Konfliktereignisse im genannten Land z ≥ {GDELT_Z:g}",
            "markt": f"+{PUNKTE['markt']}: passendes Marktinstrument mit |z| ≥ {MARKT_Z:g} am Vortag",
            "einseitig": f"{PUNKTE['einseitig']}: nur staatsnahe/alternative Quellen (bleibt sichtbar, gekennzeichnet)",
            "vertrauen": f"{PUNKTE['vertrauen']}: mindestens eine eingeschränkt vertrauenswürdige Quelle (gekennzeichnet); allein auf solchen Quellen entsteht kein Signal",
            "mainstream": f"ja: ≥ {MAINSTREAM_JA} Mainstream-Quellen, teilweise: 1–2, nein: 0",
        },
        "fruehsignale": signale,
        "eingeholt": eingeholt,
        "quellenlage": {"feedsMitMeldungen": n_feeds, "nischeFeedsMitMeldungen": n_nische_feeds,
                        "meldungen24h": len(aktuell), "meldungenGesamt": len(eindeutig),
                        "geschichten": len(geschichten), "verlaufTage": len(basis_tage), "basis": basis_art},
    }
    return block, verlauf_neu


def _vorlauf(verlauf: dict, heute_wm: list, heute: date) -> list:
    """Nischensignale der Vortage, die der Mainstream heute aufgreift (≥ 3 Mainstream-Quellen)."""
    schon = {e.get("id") for e in verlauf.get("eingeholt", [])}
    out = []
    for tag in verlauf.get("tage", []):
        if tag.get("datum") >= heute.isoformat():
            continue
        for s in tag.get("signale", []):
            if s.get("mainstream") != "nein" or s.get("id") in schon or not s.get("begriffe"):
                continue
            kern = [b for b in s["begriffe"] if not b.startswith("Land ")]
            main = {q for q, kl, wm in heute_wm if kl == "mainstream" and _treffer(kern, wm)}
            if len(main) >= MAINSTREAM_JA:
                out.append({"id": s["id"], "titel": s.get("titel"), "erstmals": tag["datum"],
                            "eingeholt_am": heute.isoformat(),
                            "vorlauf_tage": (heute - date.fromisoformat(tag["datum"])).days,
                            "quellen": s.get("quellen", []), "mainstream_heute": len(main)})
                schon.add(s["id"])
    return out


def _bilanz(eingeholt: list) -> dict:
    b = defaultdict(int)
    for e in eingeholt:
        for q in e.get("quellen", []):
            b[q] += 1
    return dict(sorted(b.items(), key=lambda x: (-x[1], x[0])))
