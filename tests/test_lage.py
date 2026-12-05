"""Offline-Tests der Regeln in lage.py und der Einordnungs-Prüfung (python -m unittest discover tests)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lage  # noqa: E402


def land(code, n, mittel, z, ton=-5.0, ton7=-5.0, n20=0):
    return {"code": code, "land": lage.FIPS.get(code, code), "ereignisse_24h": n, "mittel_7t": mittel,
            "faktor": round(n / mittel, 2) if mittel else None, "z": z, "massengewalt_24h": n20,
            "ton_24h": ton, "ton_7t": ton7, "goldstein_24h": -9.5, "lat": 1.0, "lon": 2.0}


def gdelt(laender, z=0.0):
    return {"status": "OK", "konfliktanteil_z": z, "laender": laender}


def markt(wert, d1=0.0, d5=0.0):
    return {"status": "OK", "wert": wert, "aenderung_1t_pct": d1, "aenderung_5t_pct": d5, "name": "x"}


class RegelTests(unittest.TestCase):
    def test_konflikt_hoch_und_erhoeht(self):
        g = gdelt([land("PK", 94, 34.3, 3.6), land("NI", 65, 43.1, 1.68), land("US", 600, 500, 0.9)])
        r = lage.signale_und_index(g, {}, {}, [])
        stufen = {s["text"].split(":")[0]: s["stufe"] for s in r["signale"]}
        self.assertEqual(stufen.get("Pakistan"), "hoch")
        self.assertEqual(stufen.get("Nigeria"), "erhöht")
        self.assertNotIn("USA", stufen)

    def test_unter_mindestmenge_kein_signal(self):
        g = gdelt([land("CU", 17, 3.0, 8.0)])
        self.assertEqual(lage.signale_und_index(g, {}, {}, [])["signale"], [])

    def test_ohne_gdelt_kein_index_und_grau(self):
        r = lage.signale_und_index({"status": "KEINE DATEN"}, {"vix": markt(35)}, {}, [])
        self.assertIsNone(r["index"]["wert"])
        self.assertEqual(r["ampel"], "GRAU")

    def test_index_und_ampel(self):
        r = lage.signale_und_index(gdelt([], z=0.0), {"vix": markt(12), "brent": markt(80, 0, 0)}, {}, [])
        self.assertEqual(r["index"]["wert"], 10)  # nur 10 von 100 Punkten aus der Konfliktkomponente
        self.assertEqual(r["ampel"], "GRÜN")
        r = lage.signale_und_index(gdelt([land("PK", 94, 30, 4), land("RS", 120, 40, 3)], z=3.0),
                                   {"vix": markt(31), "brent": markt(80, 6, 12)}, {}, [])
        self.assertEqual(r["ampel"], "ROT")

    def test_markt_regeln(self):
        r = lage.signale_und_index(gdelt([]), {"vix": markt(26), "brent": markt(90, -6, -2), "gold": markt(4000, 3)}, {}, [])
        regeln = {s["regel"] for s in r["signale"]}
        self.assertTrue({"vix", "oel", "gold"} <= regeln)

    def test_militaerflug_braucht_verlauf(self):
        flug = {"regionen": {"Ostsee / Baltikum": 10}}
        self.assertFalse([s for s in lage.signale_und_index(gdelt([]), {}, flug, [])["signale"] if s["regel"] == "militaerflug"])
        hist = [{"lage": {"militaerfluege": {"Ostsee / Baltikum": 2}}}] * 3
        self.assertTrue([s for s in lage.signale_und_index(gdelt([]), {}, flug, hist)["signale"] if s["regel"] == "militaerflug"])

    def test_history_idempotent(self):
        lg = {"gdelt": {}, "maerkte": {}, "militaerfluege": {}, "signale": [], "index": {"wert": 40}, "ampel": "GELB"}
        h = [{"date": "22.07", "score": 85, "defcon": 4}]
        h = lage.history_fortschreiben(h, lage.history_eintrag(lg, "2026-12-05"))
        h = lage.history_fortschreiben(h, lage.history_eintrag(lg, "2026-12-05"))
        self.assertEqual(len(h), 2)
        self.assertEqual(h[0]["date"], "22.07")

    def test_de_format(self):
        self.assertEqual(lage.de(2.745), "2,75" if f"{2.745:.2f}" == "2.75" else "2,74")
        self.assertEqual(lage.de(-1.5, 1, True), "-1,5")
        self.assertEqual(lage.de(None), "–")


class EinordnungPruefung(unittest.TestCase):
    def setUp(self):
        os.environ.setdefault("LLM_ENABLED", "false")
        import update_dashboard
        self.ud = update_dashboard

    def test_fremde_zahlen_und_laender(self):
        eingabe = "Pakistan: 94; 34,3; 2,74; 3,60. VIX 21,7."
        gut = ("Pakistan fällt mit 94 Konfliktereignissen auf, 2,74-fach über dem Mittel. " * 12).strip()
        self.assertEqual(self.ud._pruefe_einordnung(gut, eingabe), "")
        schlecht = gut + " In Frankreich gab es 512 Tote und 77 Verletzte bei 1234 Vorfällen."
        self.assertNotEqual(self.ud._pruefe_einordnung(schlecht, eingabe), "")
        self.assertNotEqual(self.ud._pruefe_einordnung("zu kurz", eingabe), "")


if __name__ == "__main__":
    unittest.main()
