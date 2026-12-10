"""Tests für die Zusatzeingabe vom Sammler auf sarah (lade_sarah_eintraege)."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import update_dashboard as ud  # noqa: E402

JETZT = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)


def zeile(titel, url, quelle="Meduza English (Russland Exil)", stunden=2, klasse="investigativ"):
    return json.dumps({"id": titel, "abruf": (JETZT - timedelta(hours=stunden)).isoformat(), "veroeffentlicht": None,
                       "titel": titel, "zusammenfassung": "zus", "url": url, "quelle": quelle,
                       "klasse": klasse, "kategorie": "X", "sprache": "en", "typ": "feed"}, ensure_ascii=False)


class SarahTests(unittest.TestCase):
    def verzeichnis(self, zeilen):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "feeds"))
        with open(os.path.join(d, "feeds", "2026-12-10.jsonl"), "w", encoding="utf-8") as f:
            f.write("\n".join(zeilen) + "\n")
        return d

    def test_fehlendes_verzeichnis_ist_leer(self):
        self.assertEqual(ud.lade_sarah_eintraege([], "/gibt/es/nicht", JETZT), [])

    def test_neue_eintraege_werden_uebernommen_und_doppelte_nicht(self):
        d = self.verzeichnis([zeile("A", "https://x/a"), zeile("B", "https://x/b"), zeile("B2", "https://x/b")])
        vorhandene = [{"link": "https://x/a"}]
        res = ud.lade_sarah_eintraege(vorhandene, d, JETZT)
        self.assertEqual([e["title"] for e in res], ["B"])
        self.assertEqual(res[0]["klasse"], "investigativ")
        self.assertEqual(res[0]["source"], "Meduza English (Russland Exil)")

    def test_alte_eintraege_werden_ignoriert(self):
        d = self.verzeichnis([zeile("alt", "https://x/alt", stunden=40), zeile("neu", "https://x/neu", stunden=5)])
        self.assertEqual([e["title"] for e in ud.lade_sarah_eintraege([], d, JETZT)], ["neu"])

    def test_kaputte_zeile_stoert_nicht(self):
        d = self.verzeichnis(["{kaputt", zeile("ok", "https://x/ok")])
        self.assertEqual(len(ud.lade_sarah_eintraege([], d, JETZT)), 1)


if __name__ == "__main__":
    unittest.main()
