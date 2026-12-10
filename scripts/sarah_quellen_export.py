#!/usr/bin/env python3
"""Gibt die Quellenliste für den Sammler auf sarah als JSON aus (stdout).

Quellen: sources.SOURCES (RSS/Atom) und TELEGRAM_OSINT_CHANNELS aus update_dashboard.py (öffentliche
Web-Vorschau t.me/s/<kanal>). update_dashboard.py wird nur per ast gelesen, nicht importiert.
Relative URLs (RSSHub-Pfade) werden übersprungen. Ändert nichts im Repo.
"""
import ast
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
import sources  # noqa: E402


def telegram_kanaele():
    baum = ast.parse(open(os.path.join(REPO, "update_dashboard.py"), encoding="utf-8").read())
    for knoten in baum.body:
        if isinstance(knoten, ast.Assign) and any(getattr(t, "id", "") == "TELEGRAM_OSINT_CHANNELS" for t in knoten.targets):
            return ast.literal_eval(knoten.value)
    return []


def main():
    liste = []
    for s in sources.SOURCES:
        url = (s.get("url") or "").strip()
        if not url.startswith("http"):
            continue
        liste.append({"name": s["name"], "url": url, "klasse": s.get("klasse", "mainstream"),
                      "kategorie": s.get("cat", ""), "sprache": s.get("sprache"), "typ": "feed"})
    for k in telegram_kanaele():
        liste.append({"name": "Telegram: @" + k["channel"], "url": "https://t.me/s/" + k["channel"],
                      "klasse": k.get("klasse", "osint"), "kategorie": k.get("cat", ""),
                      "sprache": k.get("sprache", "en"), "typ": "telegram"})
    json.dump(liste, sys.stdout, ensure_ascii=False, indent=0)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
