#!/usr/bin/env python3
"""
ARGUS GRID – Szenarien aus Frühsignalen (Stufe 3) mit lokalem Modell (Ollama, z. B. qwen3:14b).

Das Modell sieht nur das Signalpaket (IDs, Titel, Quellenklassen, GDELT-/Marktbefund) und die offenen
Szenarien aus dem Gedächtnis. Es schreibt höchstens 5 Szenarien als JSON. Der deterministische Prüfer
(`pruefe`) verwirft jedes Szenario, das
  1. weniger als 2 gültige Signal-IDs zitiert,
  2. sich nicht auf mindestens 2 unabhängige Quellen stützt, davon mindestens eine Nischenquelle,
  3. Länder nennt, die in den zitierten Signalen nicht vorkommen,
  4. Eigennamen (mehrteilig großgeschrieben) nennt, die in den zitierten Signalen nicht vorkommen,
  5. Zahlen nennt, die nicht in den zitierten Signalen stehen,
  6. Prozentangaben enthält, oder bei dem ein Pflichtfeld fehlt bzw. "widerlegt wenn" leer ist.
Links kommen nie vom Modell, sondern nur aus dem Signalpaket.
"""
from __future__ import annotations

import json
import re
import time

import signale

WAHRSCHEINLICHKEIT = ("niedrig", "mittel", "hoch")
HORIZONT = ("Tage", "Wochen", "Monate")
MAX_SZENARIEN = 5
MIN_BELEGE = 2

SCHEMA = {
    "type": "object",
    "properties": {
        "szenarien": {
            "type": "array",
            "maxItems": MAX_SZENARIEN,
            "items": {
                "type": "object",
                "properties": {
                    "titel": {"type": "string"},
                    "kurz": {"type": "string"},
                    "ausloeser": {"type": "array", "items": {"type": "string"}},
                    "indikatoren": {"type": "array", "items": {"type": "string"}},
                    "wahrscheinlichkeit": {"type": "string", "enum": list(WAHRSCHEINLICHKEIT)},
                    "horizont": {"type": "string", "enum": list(HORIZONT)},
                    "widerlegtWenn": {"type": "string"},
                    "belege": {"type": "array", "items": {"type": "string"}},
                    "bezug": {"type": "string"},
                },
                "required": ["titel", "kurz", "ausloeser", "indikatoren", "wahrscheinlichkeit", "horizont",
                             "widerlegtWenn", "belege", "bezug"],
            },
        }
    },
    "required": ["szenarien"],
}


def _meldung(b: dict) -> str:
    name = signale.KLASSEN_NAME.get(b.get("klasse"), b.get("klasse"))
    zusatz = ""
    if b.get("vertrauen") == "eingeschraenkt":
        zusatz = ", eingeschränkt vertrauenswürdig"
        if b.get("vertrauen_grund"):
            zusatz += f" ({b['vertrauen_grund']})"
    elif b.get("vertrauen") == "hinweis" and b.get("vertrauen_grund"):
        zusatz = f", Hinweis: {b['vertrauen_grund']}"
    return f"{b['titel']} ({b['quelle']}, {name}{zusatz})"


def paket(block: dict, offene: list) -> dict:
    """Signalpaket für das Modell: nur Fakten aus signale.py, keine Links."""
    sig = []
    for s in block.get("fruehsignale", []):
        sig.append({
            "id": s["id"], "titel": s["titel"], "begriffe": s.get("begriffe", []),
            "mainstream": s.get("mainstream"), "einseitig": s.get("einseitig"),
            "vertrauen_eingeschraenkt": s.get("vertrauen_eingeschraenkt"),
            "klassen": s.get("klassen_name") or s.get("klassen"), "regionen": s.get("regionen"),
            "grund": s.get("grund"),
            "meldungen": [_meldung(b) for b in s.get("belege", [])],
        })
    off = [{"id": z["id"], "titel": z["titel"], "indikatoren": [i["text"] for i in z.get("indikatoren", [])]}
           for z in offene]
    return {"signale": sig, "offene_szenarien": off}


PROMPT = """Du bist Analyst eines Frühwarnsystems. Aus den Frühsignalen unten sollst du 3 bis 5 mögliche
Entwicklungen ("Szenarien") ableiten, die sich anbahnen könnten und im Mainstream noch kaum vorkommen.

Strenge Regeln:
- Nutze ausschließlich die Signale unten. Erfinde keine Ereignisse, Orte, Personen, Organisationen oder Zahlen.
- Jedes Szenario zitiert in "belege" mindestens 2 Signal-IDs aus der Liste (z. B. "S-1205-03").
- Nenne nur Länder und Namen, die in den zitierten Signalen vorkommen. Keine Zahlen, außer sie stehen dort.
- Keine Prozentangaben. "wahrscheinlichkeit" nur: niedrig, mittel oder hoch. "horizont" nur: Tage, Wochen oder Monate.
- "indikatoren": 2 bis 5 beobachtbare Dinge, an denen man erkennt, dass das Szenario eintritt.
- "widerlegtWenn": was beobachtet werden müsste, damit das Szenario nicht mehr gilt.
- Signale mit "einseitig": true stammen nur aus staatsnahen oder alternativen Quellen; stütze ein Szenario nicht allein darauf.
- Belege mit "eingeschränkt vertrauenswürdig" (ukrainebezogen oder israelisch geprägt u. a.) sind nicht unbedingt vertrauenswürdig; stütze ein Szenario nicht allein auf solche Quellen.
- Passt ein Szenario zu einem offenen Szenario, trage dessen ID in "bezug" ein, sonst "neu".
- Sind die Signale zu dünn, gib weniger Szenarien aus. Lieber keines als ein schwaches.
- Schreibe auf Deutsch, sachlich, je Feld kurz (Kurzbeschreibung höchstens 2 Sätze).

Antworte nur mit JSON nach dem vorgegebenen Schema.

DATEN:
"""


def _ollama(host: str, modell: str, prompt: str, timeout: int, num_ctx: int, num_thread: int) -> str:
    import requests
    opts = {"temperature": 0.2, "num_ctx": num_ctx, "num_predict": 2500, "seed": 42}
    if num_thread:
        opts["num_thread"] = num_thread
    body = {"model": modell, "stream": False, "think": False, "format": SCHEMA, "options": opts,
            "messages": [{"role": "user", "content": prompt}]}
    r = requests.post(f"{host}/api/chat", json=body, timeout=timeout)
    r.raise_for_status()
    return (r.json().get("message") or {}).get("content") or ""


_ZAHL = re.compile(r"(?<![\w-])\d+(?:[.,]\d+)?(?![\w])")
_EIGENNAME = re.compile(r"\b([A-ZÄÖÜ][\wäöüß\-]+(?:[ \t]+(?:al-|bin[ \t]|von[ \t]|de[ \t])?[A-ZÄÖÜ][\wäöüß\-]+)+)")
_SATZANFANG = re.compile(r"(^|[.!?:;]\s+|\n\s*)([A-ZÄÖÜ])")


def _text(sz: dict) -> str:
    teile = [sz.get("titel", ""), sz.get("kurz", ""), sz.get("widerlegtWenn", "")]
    teile += list(sz.get("ausloeser") or []) + list(sz.get("indikatoren") or [])
    return " \n ".join(str(t) for t in teile)


def lexikon(artikel: list) -> set:
    """Alle Wörter (klein) aus Titeln und Teasern des Laufs: Wörter, die dort nie vorkommen, gelten als unbelegt."""
    lex = set()
    for a in artikel or []:
        lex.update(re.findall(r"[0-9a-zäöüßàáâéèêëíìîóòôúùûçñ\-]+", signale._norm(f"{a.get('title', '')} {a.get('summary', '')}")))
    return lex


def pruefe(sz: dict, block: dict, offene_ids: set, lex: set | None = None) -> tuple:
    """(ok, grund, normalisiertes Szenario)."""
    sig = {s["id"]: s for s in block.get("fruehsignale", [])}
    for feld in ("titel", "kurz", "widerlegtWenn"):
        if not str(sz.get(feld) or "").strip():
            return False, f"Pflichtfeld '{feld}' leer", None
    ind = [str(i).strip() for i in (sz.get("indikatoren") or []) if str(i).strip()]
    aus = [str(i).strip() for i in (sz.get("ausloeser") or []) if str(i).strip()]
    if not (2 <= len(ind) <= 5):
        return False, f"{len(ind)} Indikatoren (erlaubt 2–5)", None
    if not aus:
        return False, "keine Auslöser", None
    w = str(sz.get("wahrscheinlichkeit") or "").strip().lower()
    if w not in WAHRSCHEINLICHKEIT:
        return False, f"Wahrscheinlichkeit '{w}' nicht erlaubt", None
    h = str(sz.get("horizont") or "").strip().capitalize()
    if h not in HORIZONT:
        return False, f"Zeithorizont '{h}' nicht erlaubt", None
    text = _text(sz)
    if "%" in text or re.search(r"\bprozent", text, re.I):
        return False, "Prozentangabe", None
    ids = []
    for b in sz.get("belege") or []:
        b = str(b).strip()
        if b in sig and b not in ids:
            ids.append(b)
    if len(ids) < MIN_BELEGE:
        return False, f"nur {len(ids)} gültige Signal-IDs (mindestens {MIN_BELEGE})", None
    zitiert = [sig[i] for i in ids]
    quellen = {}
    for s in zitiert:
        for bl in s.get("belege", []):
            quellen.setdefault(bl["quelle"], bl["klasse"])
    if len(quellen) < 2:
        return False, "weniger als 2 unabhängige Quellen", None
    if not any(k in signale.NISCHE for k in quellen.values()):
        return False, "keine Nischenquelle unter den Belegen", None
    if all(s.get("einseitig") for s in zitiert):
        return False, "nur einseitige Signale", None
    belege_alle = [bl for s in zitiert for bl in s.get("belege", [])]
    if belege_alle and all(bl.get("vertrauen") == "eingeschraenkt" for bl in belege_alle):
        return False, "nur eingeschränkt vertrauenswürdige Quellen", None
    beleg_text = " ".join([s["titel"] for s in zitiert] + [bl["titel"] for s in zitiert for bl in s.get("belege", [])]
                          + [" ".join(s.get("begriffe", [])) for s in zitiert])
    beleg_norm = signale._norm(beleg_text)
    erlaubte_laender = set()
    for s in zitiert:
        erlaubte_laender.update(s.get("laender") or [])
    erlaubte_laender.update(signale.laender_in(beleg_text))
    fremd = signale.laender_in(text) - erlaubte_laender
    if fremd:
        return False, f"Länder ohne Beleg: {', '.join(sorted(fremd))}", None
    zahlen_beleg = set(_ZAHL.findall(beleg_text))
    for z in _ZAHL.findall(text):
        if z not in zahlen_beleg:
            return False, f"Zahl ohne Beleg: {z}", None
    lex = lex or set()
    # Satzanfänge klein schreiben, sonst gilt im Deutschen fast jeder Satzbeginn als Name
    text_namen = _SATZANFANG.sub(lambda m: m.group(1) + m.group(2).lower(), text)
    for name in _EIGENNAME.findall(text_namen):
        # Mehrteilige großgeschriebene Wortfolge (Name, Organisation): jedes Wort muss in den zitierten
        # Belegen oder wenigstens irgendwo in den heutigen Meldungen vorkommen.
        teile = [signale._norm(t) for t in re.split(r"\s+", name)
                 if len(t) > 2 and signale._norm(t) not in ("von", "der", "des", "bin", "al-", "the")]
        fehlend = [t for t in teile if t not in beleg_norm and t not in lex]
        if len(fehlend) >= 2 or (teile and teile[-1] in fehlend):
            return False, f"Name ohne Beleg: {name}", None
    bezug = str(sz.get("bezug") or "neu").strip()
    if bezug not in offene_ids:
        bezug = "neu"
    belege_out = []
    for s in zitiert:
        for bl in s.get("belege", [])[:3]:
            if bl.get("url"):
                belege_out.append({k: bl[k] for k in ("titel", "quelle", "klasse", "url", "vertrauen", "vertrauen_grund")
                                   if bl.get(k)})
    return True, "", {
        "titel": str(sz["titel"]).strip()[:140], "kurz": str(sz["kurz"]).strip()[:400],
        "ausloeser": aus[:4], "indikatoren": ind[:5], "wahrscheinlichkeit": w, "horizont": h,
        "widerlegtWenn": str(sz["widerlegtWenn"]).strip()[:300], "signale": ids, "bezug": bezug,
        "belege": belege_out[:8],
    }


def erzeuge(block: dict, szen_datei: dict, enabled: bool, host: str, modell: str, timeout: int = 1200,
            num_ctx: int = 12288, num_thread: int = 0, antwort: str | None = None, lex: set | None = None) -> dict:
    """Erzeugt geprüfte Szenarien. `antwort` (Text) ersetzt den Modellaufruf, für Tests."""
    if not enabled and antwort is None:
        return {"status": "DEAKTIVIERT (kein lokales Modell)", "szenarien": [], "verworfen": []}
    if len(block.get("fruehsignale", [])) < 2:
        return {"status": "ZU WENIG SIGNALE", "szenarien": [], "verworfen": []}
    offene = [z for z in (szen_datei or {}).get("szenarien", []) if z.get("status") not in ("verworfen", "eingetreten")]
    daten = paket(block, offene)
    prompt = PROMPT + json.dumps(daten, ensure_ascii=False, indent=1)
    start = time.time()
    if antwort is None:
        try:
            antwort = _ollama(host, modell, prompt, timeout, num_ctx, num_thread)
        except Exception as e:
            return {"status": f"FEHLER ({type(e).__name__})", "szenarien": [], "verworfen": [], "modell": modell}
    dauer = round(time.time() - start, 1)
    try:
        roh = json.loads(antwort)
        liste = roh.get("szenarien") if isinstance(roh, dict) else None
        if not isinstance(liste, list):
            raise ValueError("kein Feld szenarien")
    except Exception as e:
        return {"status": f"UNGÜLTIGE AUSGABE ({type(e).__name__})", "szenarien": [], "verworfen": [],
                "modell": modell, "dauer_s": dauer}
    ok, verworfen = [], []
    ids = {z["id"] for z in offene}
    for sz in liste[:MAX_SZENARIEN]:
        if not isinstance(sz, dict):
            verworfen.append({"titel": "?", "grund": "kein Objekt"})
            continue
        gut, grund, norm = pruefe(sz, block, ids, lex)
        if gut:
            ok.append(norm)
        else:
            verworfen.append({"titel": str(sz.get("titel") or "?")[:120], "grund": grund})
    status = f"OK ({len(ok)} geprüft, {len(verworfen)} verworfen, {dauer} s)" if ok else \
        f"KEINE BELASTBAREN SZENARIEN ({len(verworfen)} verworfen, {dauer} s)"
    return {"status": status, "szenarien": ok, "verworfen": verworfen, "modell": modell, "dauer_s": dauer}
