#!/usr/bin/env python3
"""
ARGUS GRID – Szenario-Gedächtnis (Stufe 4), Datei szenarien.json.

Status, die die Maschine setzt:  vorgeschlagen · stärker · schwächer · verworfen
"eingetreten" setzt nur Martin: In szenarien.json beim Szenario "eingetreten_bestaetigt": "JJJJ-MM-TT"
eintragen (oder "verworfen_bestaetigt" für manuelles Verwerfen). Die Maschine meldet nur einen
Vorschlag ("zur Bestätigung"), wenn der Mainstream breit berichtet und ein Indikator oder GDELT passt.

Regeln (deterministisch):
  stärker      – ein heutiges Frühsignal stützt das Szenario (gemeinsame Begriffe/Länder) und
                 ein Indikator gilt als eingetroffen, oder die KI bestätigt es mit neuen Belegen
  schwächer    – 7 Tage ohne stützendes Frühsignal
  verworfen    – 21 Tage ohne stützendes Frühsignal
  vorgeschlagen– neu von der KI, geprüft
"""
from __future__ import annotations

import re
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

import signale

BERLIN = ZoneInfo("Europe/Berlin")
SCHWAECHER_TAGE = 7
VERWORFEN_TAGE = 21
OFFEN = ("vorgeschlagen", "stärker", "schwächer", "unverändert")
MAX_SEITE = 5


def _begriffe_aus_signalen(ids: list, sig: dict) -> list:
    out = []
    for i in ids:
        s = sig.get(i)
        if not s:
            continue
        for b in s.get("begriffe", []):
            if b not in out:
                out.append(b)
        for c in s.get("laender") or []:
            if f"Land {c}" not in out:
                out.append(f"Land {c}")
    return out[:12]


def _stamm(t: str) -> str:
    return t[:-1] if len(t) >= 6 and t.endswith("s") else t


def _worte(texte) -> set:
    out = set()
    for t in texte:
        out.update(_stamm(w) for w in signale.tokens(str(t).replace("Land ", "")) if len(w) >= 5)
    return out


def _stuetzende_signale(z: dict, signale_heute: list) -> list:
    """Heutige Frühsignale, die mit dem Szenario mindestens 2 Wörter teilen, oder 1 Wort und ein Land."""
    zw = _worte(b for b in z.get("begriffe", []) if not b.startswith("Land "))
    zl = {b[5:] for b in z.get("begriffe", []) if b.startswith("Land ")}
    out = []
    for s in signale_heute:
        sw = _worte([s.get("titel", "")] + s.get("begriffe", []) + [b.get("titel", "") for b in s.get("belege", [])])
        gemein = zw & sw
        if len(gemein) >= 2 or (gemein and zl & set(s.get("laender") or [])):
            out.append(s)
    return out


def _indikator_trifft(text: str, signale_heute: list) -> bool:
    worte = {t for t in signale.tokens(text) if len(t) >= 5}
    if len(worte) < 2:
        return False
    for s in signale_heute:
        titel = " ".join([s.get("titel", "")] + [b.get("titel", "") for b in s.get("belege", [])])
        st = set(signale.tokens(titel))
        if len(worte & st) >= 2:
            return True
    return False


def _neue_id(heute: date, vorhandene: set) -> str:
    n = 1
    while f"Z-{heute.strftime('%y%m%d')}-{n:02d}" in vorhandene:
        n += 1
    return f"Z-{heute.strftime('%y%m%d')}-{n:02d}"


def _aehnlich(a: str, b: str) -> float:
    ta, tb = set(signale.tokens(a)), set(signale.tokens(b))
    return len(ta & tb) / max(1, len(ta | tb))


def fortschreiben(datei: dict, neue: list, block: dict, lage_daten: dict | None, jetzt: datetime | None = None) -> dict:
    jetzt = jetzt or datetime.now(timezone.utc)
    heute = jetzt.astimezone(BERLIN).date()
    h_iso = heute.isoformat()
    datei = {"hinweis": __doc__.strip().split("\n\n")[1], "szenarien": [], **(datei or {})}
    alle = datei["szenarien"]
    by_id = {z["id"]: z for z in alle}
    sig_heute = block.get("fruehsignale", [])
    sig = {s["id"]: s for s in sig_heute}
    aenderungen, zur_bestaetigung, heute_beruehrt = [], [], set()

    def setze(z, status, grund):
        alt = z.get("status")
        if alt != status:
            aenderungen.append({"id": z["id"], "titel": z["titel"], "vorher": alt or "–", "jetzt": status, "grund": grund})
        z["status"] = status
        z.setdefault("verlauf", []).append({"datum": h_iso, "status": status, "grund": grund})
        z["verlauf"] = z["verlauf"][-60:]

    # 0) Martins Bestätigungen übernehmen
    for z in alle:
        if z.get("eingetreten_bestaetigt") and z.get("status") != "eingetreten":
            setze(z, "eingetreten", f"von Martin bestätigt am {z['eingetreten_bestaetigt']}")
        elif z.get("verworfen_bestaetigt") and z.get("status") != "verworfen":
            setze(z, "verworfen", f"von Martin verworfen am {z['verworfen_bestaetigt']}")

    # 1) Neue, geprüfte Szenarien der KI einordnen
    for n in neue or []:
        ziel = by_id.get(n.get("bezug")) if n.get("bezug") != "neu" else None
        if ziel is None:
            for z in alle:
                if z.get("status") in OFFEN and _aehnlich(z["titel"], n["titel"]) >= 0.5:
                    ziel = z
                    break
        if ziel is not None and ziel.get("status") in OFFEN:
            neu_belegt = [i for i in n["signale"] if i not in ziel.get("signale", [])]
            ziel.update({k: n[k] for k in ("kurz", "ausloeser", "wahrscheinlichkeit", "horizont", "widerlegtWenn")})
            ziel["indikatoren"] = _indikatoren_mergen(ziel.get("indikatoren", []), n["indikatoren"])
            ziel["signale"] = (ziel.get("signale", []) + neu_belegt)[-20:]
            ziel["belege"] = (n["belege"] + [b for b in ziel.get("belege", []) if b not in n["belege"]])[:8]
            ziel["begriffe"] = list(dict.fromkeys(ziel.get("begriffe", []) + _begriffe_aus_signalen(n["signale"], sig)))[:16]
            ziel["letzte_stuetze"] = h_iso
            ziel["modell_bestaetigt"] = h_iso
            if neu_belegt:
                setze(ziel, "stärker", f"KI bestätigt mit neuen Belegen ({', '.join(neu_belegt)})")
            heute_beruehrt.add(ziel["id"])
            continue
        zid = _neue_id(heute, set(by_id))
        z = {"id": zid, "titel": n["titel"], "kurz": n["kurz"], "angelegt": h_iso,
             "ausloeser": n["ausloeser"], "indikatoren": [{"text": t, "stand": "offen"} for t in n["indikatoren"]],
             "wahrscheinlichkeit": n["wahrscheinlichkeit"], "horizont": n["horizont"],
             "widerlegtWenn": n["widerlegtWenn"], "signale": n["signale"], "belege": n["belege"],
             "begriffe": _begriffe_aus_signalen(n["signale"], sig), "letzte_stuetze": h_iso,
             "modell_bestaetigt": h_iso, "status": None, "verlauf": []}
        setze(z, "vorgeschlagen", "neu aus geprüften Frühsignalen")
        alle.append(z)
        by_id[zid] = z
        heute_beruehrt.add(zid)

    # 2) Offene Szenarien nach Regel fortschreiben
    lk = ((lage_daten or {}).get("gdelt") or {}).get("laender_kompakt") or {}
    for z in alle:
        if z.get("status") not in OFFEN:
            continue
        stuetze = _stuetzende_signale(z, sig_heute)
        z["mainstream"] = "ja" if any(s.get("mainstream") == "ja" for s in stuetze) else (
            z.get("mainstream") or "nein")
        if stuetze:
            z["letzte_stuetze"] = h_iso
            z["stuetzende_signale_heute"] = [s["id"] for s in stuetze]
            neu_eingetroffen = []
            # Indikatoren nur an Signalen prüfen, die das Szenario nicht schon begründet haben
            neue_stuetze = [s for s in stuetze if s["id"] not in z.get("signale", [])]
            for ind in z.get("indikatoren", []):
                if ind.get("stand") == "offen" and _indikator_trifft(ind["text"], neue_stuetze):
                    ind["stand"] = "eingetroffen (Vorschlag)"
                    ind["seit"] = h_iso
                    neu_eingetroffen.append(ind["text"])
            if neu_eingetroffen and z["id"] not in heute_beruehrt:
                setze(z, "stärker", f"Indikator eingetroffen: {neu_eingetroffen[0][:80]}")
            elif z["id"] not in heute_beruehrt and z.get("status") == "schwächer":
                setze(z, "stärker", "wieder gestützt durch " + ", ".join(s["id"] for s in stuetze))
            heute_beruehrt.add(z["id"])
            # Vorschlag "eingetreten" (nur zur Bestätigung durch Martin)
            breit = [s for s in stuetze if s.get("mainstream") == "ja"]
            gdelt_ok = any((lk.get(c) or {}).get("z") is not None and lk[c]["z"] >= signale.GDELT_Z
                           for s in stuetze for c in s.get("laender") or [])
            ind_ok = any(str(i.get("stand", "")).startswith("eingetroffen") for i in z.get("indikatoren", []))
            if breit and (gdelt_ok or ind_ok):
                grund = "Mainstream berichtet breit (" + ", ".join(s["id"] for s in breit) + ")" + \
                        (", GDELT auffällig" if gdelt_ok else "") + (", Indikator eingetroffen" if ind_ok else "")
                z["eingetreten_vorschlag"] = {"datum": h_iso, "grund": grund}
                zur_bestaetigung.append({"id": z["id"], "titel": z["titel"], "grund": grund})
        else:
            z["stuetzende_signale_heute"] = []
            letzte = date.fromisoformat(z.get("letzte_stuetze") or z.get("angelegt") or h_iso)
            tage = (heute - letzte).days
            if tage >= VERWORFEN_TAGE:
                setze(z, "verworfen", f"{tage} Tage ohne stützendes Frühsignal")
            elif tage >= SCHWAECHER_TAGE and z.get("status") != "schwächer":
                setze(z, "schwächer", f"{tage} Tage ohne stützendes Frühsignal")

    datei["stand"] = h_iso
    datei["szenarien"] = alle
    return {"datei": datei, "seite_szenarien": seite(alle, heute_beruehrt), "aenderungen": aenderungen,
            "zur_bestaetigung": zur_bestaetigung}


def _indikatoren_mergen(alt: list, neu_texte: list) -> list:
    out = list(alt)
    for t in neu_texte:
        if not any(_aehnlich(t, i["text"]) >= 0.6 for i in out):
            out.append({"text": t, "stand": "offen"})
    return out[:6]


def seite(alle: list, heute_beruehrt: set) -> list:
    """Felder für argus.fruehwarnung.szenarien auf der Seite (offene Szenarien, heute berührte zuerst)."""
    offen = [z for z in alle if z.get("status") in OFFEN]
    offen.sort(key=lambda z: (z["id"] not in heute_beruehrt, z.get("status") == "schwächer",
                              {"hoch": 0, "mittel": 1, "niedrig": 2}.get(z.get("wahrscheinlichkeit"), 3),
                              z.get("angelegt") or ""))
    out = []
    for z in offen[:MAX_SEITE]:
        out.append({
            "id": z["id"], "titel": z["titel"], "kurz": z.get("kurz", ""), "status": z["status"],
            "wahrscheinlichkeit": z.get("wahrscheinlichkeit"), "horizont": z.get("horizont"),
            "ausloeser": z.get("ausloeser", []),
            "indikatoren": [{"text": i["text"], "stand": i.get("stand", "offen")} for i in z.get("indikatoren", [])],
            "widerlegtWenn": z.get("widerlegtWenn", ""),
            "mainstream": "ja" if z.get("mainstream") == "ja" else "nein",
            "belege": z.get("belege", [])[:6],
            "seit": z.get("angelegt"),
            "eingetretenVorschlag": bool(z.get("eingetreten_vorschlag")),
        })
    return out
