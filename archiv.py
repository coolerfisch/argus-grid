#!/usr/bin/env python3
"""
ARGUS GRID – 30-Tage-Archiv der eingelesenen Meldungen (nur Titel, Link, Quelle, Metadaten).

Je Berliner Kalendertag eine Datei archiv/JJJJ-MM-TT.jsonl.gz. Mehrere Läufe am selben Tag
werden zusammengeführt (Schlüssel: Link, sonst Quelle + Titel). Dateien älter als
ARCHIV_TAGE werden beim Schreiben entfernt (rollierendes Archiv, von Martin freigegeben).
Kein Teaser-/Volltext, damit nur Titel und Links öffentlich im Repo liegen.
"""
from __future__ import annotations

import gzip
import io
import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

BERLIN = ZoneInfo("Europe/Berlin")
ARCHIV_DIR = os.environ.get("ARGUS_ARCHIV_DIR", "archiv")
ARCHIV_TAGE = 30
FELDER = ("title", "link", "source", "klasse", "region", "land", "sprache", "published", "seen", "vertrauen", "vertrauen_grund")
_DATEI = re.compile(r"^(\d{4}-\d{2}-\d{2})\.jsonl\.gz$")


def _schluessel(a: dict) -> str:
    link = (a.get("link") or "").strip()
    if link and "t.me/s/" not in link:
        return link
    return f"{a.get('source', '')}|{(a.get('title') or '').strip().lower()}"


def kompakt(a: dict, seen_iso: str) -> dict:
    out = {k: a.get(k) for k in FELDER if k not in ("seen",) and a.get(k) not in (None, "")}
    out["title"] = (out.get("title") or "").strip()[:300]
    out["seen"] = a.get("seen") or seen_iso
    return out


def pfad(tag: date, basis: str = None) -> str:
    return os.path.join(basis or ARCHIV_DIR, f"{tag.isoformat()}.jsonl.gz")


def lese_tag(tag: date, basis: str = None) -> list:
    p = pfad(tag, basis)
    if not os.path.exists(p):
        return []
    out = []
    with gzip.open(p, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return out


def _schreibe_gz(p: str, eintraege: list) -> None:
    roh = "".join(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n" for e in eintraege).encode("utf-8")
    buf = io.BytesIO()
    # mtime=0: gleicher Inhalt ergibt gleiche Datei (keine unnötigen Git-Änderungen)
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as gz:
        gz.write(roh)
    tmp = p + ".tmp"
    with open(tmp, "wb") as f:
        f.write(buf.getvalue())
    os.replace(tmp, p)


def schreibe(artikel: list, jetzt: datetime | None = None, basis: str = None) -> dict:
    """Führt die Meldungen dieses Laufs in die Tagesdatei zusammen und hält 30 Tage vor."""
    jetzt = jetzt or datetime.now(timezone.utc)
    tag = jetzt.astimezone(BERLIN).date()
    basis = basis or ARCHIV_DIR
    os.makedirs(basis, exist_ok=True)
    seen_iso = jetzt.astimezone(timezone.utc).isoformat(timespec="seconds")
    vorhanden = lese_tag(tag, basis)
    index = {_schluessel(e): e for e in vorhanden}
    neu = 0
    for a in artikel or []:
        if not (a.get("title") or "").strip():
            continue
        k = _schluessel(a)
        if k in index:
            continue
        index[k] = kompakt(a, seen_iso)
        neu += 1
    eintraege = sorted(index.values(), key=lambda e: (e.get("seen") or "", e.get("source") or "", e.get("title") or ""))
    _schreibe_gz(pfad(tag, basis), eintraege)
    entfernt = raeume_auf(tag, basis)
    return {"tag": tag.isoformat(), "eintraege": len(eintraege), "neu": neu, "entfernt": entfernt}


def raeume_auf(heute: date, basis: str = None) -> list:
    basis = basis or ARCHIV_DIR
    grenze = heute - timedelta(days=ARCHIV_TAGE - 1)
    entfernt = []
    for name in sorted(os.listdir(basis)) if os.path.isdir(basis) else []:
        m = _DATEI.match(name)
        if m and date.fromisoformat(m.group(1)) < grenze:
            os.remove(os.path.join(basis, name))
            entfernt.append(name)
    return entfernt


def lese_vergangene(heute: date, tage: int = ARCHIV_TAGE, basis: str = None) -> dict:
    """{datum_iso: [eintraege]} für die Tage VOR heute (höchstens `tage`)."""
    out = {}
    for i in range(1, tage + 1):
        t = heute - timedelta(days=i)
        e = lese_tag(t, basis)
        if e:
            out[t.isoformat()] = e
    return out
