"""Offline-Tests für archiv.py, signale.py, szenarien.py (Prüfer) und gedaechtnis.py.
Aufruf: python -m unittest discover tests"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import archiv  # noqa: E402
import gedaechtnis  # noqa: E402
import signale  # noqa: E402
import szenarien  # noqa: E402
import sources  # noqa: E402

JETZT = datetime(2026, 12, 5, 11, 0, tzinfo=timezone.utc)


def art(titel, quelle, klasse="mainstream", region="Europa", sprache="en", stunden=2, link=None,
        vertrauen=None, vertrauen_grund=None):
    d = {"title": titel, "source": quelle, "klasse": klasse, "region": region, "sprache": sprache,
         "link": link or f"https://example.org/{abs(hash((titel, quelle)))}",
         "published": (JETZT - timedelta(hours=stunden)).isoformat()}
    if vertrauen:
        d["vertrauen"] = vertrauen
    if vertrauen_grund:
        d["vertrauen_grund"] = vertrauen_grund
    return d


def lage(z_land=None, markt=None):
    return {"gdelt": {"laender_kompakt": z_land or {}}, "maerkte": markt or {}}


def nische_fall():
    """Drei Nischenquellen aus verschiedenen Klassen melden ein Thema, der Mainstream nicht."""
    a = [
        art("Tanker seized near Strait of Hormuz by unidentified boats", "gCaptain", "fach", "Nordamerika"),
        art("Unidentified boats seize tanker near Strait of Hormuz", "TASS World", "staatsnah", "Russland/Eurasien"),
        art("Hormuz tanker seized: boats unidentified, crew detained", "Bellingcat", "osint", "Global"),
    ]
    # Mainstream redet über etwas anderes
    for i, q in enumerate(["BBC", "CNN", "FAZ", "Spiegel", "NYT"]):
        a.append(art(f"Parliament budget vote delayed again {i}", q))
    return a


class SourcesMeta(unittest.TestCase):
    def test_jeder_feed_hat_klasse_region_sprache(self):
        for s in sources.SOURCES:
            self.assertIn(s.get("klasse"), signale.KLASSEN, s["name"])
            self.assertTrue(s.get("region"), s["name"])
            self.assertTrue(s.get("sprache"), s["name"])


class ArchivTests(unittest.TestCase):
    def test_zusammenfuehren_und_rollieren(self):
        with tempfile.TemporaryDirectory() as d:
            a = [art("Titel eins", "Q1"), art("Titel zwei", "Q2")]
            r1 = archiv.schreibe(a, JETZT, basis=d)
            r2 = archiv.schreibe(a + [art("Titel drei", "Q3")], JETZT + timedelta(hours=3), basis=d)
            self.assertEqual((r1["eintraege"], r2["eintraege"], r2["neu"]), (2, 3, 1))
            e = archiv.lese_tag(JETZT.date(), d)
            self.assertNotIn("summary", e[0])
            marked = art("Trusted title", "Telegram: @osint613", "osint", vertrauen="eingeschraenkt",
                         vertrauen_grund="israelisch geprägt")
            archiv.schreibe([marked], JETZT, basis=d)
            gefunden = [x for x in archiv.lese_tag(JETZT.date(), d) if x["source"] == "Telegram: @osint613"]
            self.assertEqual(gefunden[0]["vertrauen"], "eingeschraenkt")
            self.assertEqual(gefunden[0]["vertrauen_grund"], "israelisch geprägt")
            self.assertNotIn("vertrauen", e[0])
            alt = os.path.join(d, "2026-10-01.jsonl.gz")
            open(alt, "wb").close()
            r3 = archiv.schreibe([], JETZT, basis=d)
            self.assertIn("2026-10-01.jsonl.gz", r3["entfernt"])
            self.assertFalse(os.path.exists(alt))

    def test_gleicher_inhalt_gleiche_datei(self):
        with tempfile.TemporaryDirectory() as d:
            archiv.schreibe([art("A", "Q")], JETZT, basis=d)
            p = archiv.pfad(JETZT.date(), d)
            with open(p, "rb") as f:
                b1 = f.read()
            archiv.schreibe([art("A", "Q")], JETZT, basis=d)
            with open(p, "rb") as f:
                self.assertEqual(b1, f.read())


class SignalTests(unittest.TestCase):
    def test_laender_erkennung(self):
        self.assertEqual(signale.laender_in("Kremlin warns Kyiv over drones"), {"RS", "UP"})
        self.assertEqual(signale.laender_in("Nigerias Präsident"), set())

    def test_nischenvorsprung_und_konvergenz(self):
        block, _ = signale.berechne(nische_fall(), {}, lage(), {}, JETZT)
        s = block["fruehsignale"][0]
        self.assertTrue(s["luecke"])
        self.assertTrue(s["konvergenz"])
        self.assertEqual(s["mainstream"], "nein")
        self.assertIn("Nischenvorsprung", s["grund"])
        self.assertTrue(any("hormuz" in b for b in s["begriffe"]))
        self.assertTrue(all(b["url"] for b in s["belege"]))
        self.assertEqual(s["belege"][0]["klasse"] != "mainstream", True)

    def test_eine_quelle_ist_kein_signal(self):
        a = [art("Strange lights over Lake Ontario observed", "X"), art("Lake Ontario strange lights", "X")]
        block, _ = signale.berechne(a, {}, lage(), {}, JETZT)
        self.assertEqual(block["fruehsignale"], [])

    def test_einseitig_abzug_und_kennzeichnung(self):
        a = [art("Secret biolab discovered in Moldova village", "Anti-Spiegel", "alternativ", "Russland/Eurasien"),
             art("Moldova village biolab discovered, sources say", "TASS World", "staatsnah", "Russland/Eurasien"),
             art("Biolab Moldova village scandal grows", "Global Research", "alternativ", "Nordamerika")]
        block, _ = signale.berechne(a, {}, lage(), {}, JETZT)
        s = block["fruehsignale"][0]
        self.assertTrue(s["einseitig"])
        self.assertIn("einseitig", s["grund"])

    def _vortage(self):
        return {f"2026-12-0{i}": [art(f"Budget vote {i}", f"Q{i}")] for i in (1, 2, 3, 4)}

    def test_kein_signal_allein_aus_eingeschraenkten_quellen(self):
        a = [
            art("Secret convoy near Strait of Hormuz observed at night", "Telegram: @wartranslated", "osint", "Global",
                vertrauen="eingeschraenkt", vertrauen_grund="ukrainebezogen, Quellen unregelmäßig"),
            art("Hormuz secret convoy observed near the strait at night", "Telegram: @osint613", "osint", "Global",
                vertrauen="eingeschraenkt", vertrauen_grund="israelisch geprägt"),
        ]
        ohne = [art(x["title"], x["source"], x["klasse"], x["region"]) for x in a]
        block_ohne, _ = signale.berechne(ohne, self._vortage(), lage(), {}, JETZT)
        self.assertTrue(block_ohne["fruehsignale"], "Vergleichsfall ohne Kennzeichen muss ein Signal ergeben")
        block, _ = signale.berechne(a, self._vortage(), lage(), {}, JETZT)
        self.assertEqual(block["fruehsignale"], [])

    def test_eingeschraenkt_abzug_und_vermerk_am_beleg(self):
        a = nische_fall() + [
            art("Unidentified boats seize tanker near Strait of Hormuz, crew held", "Telegram: @wartranslated", "osint",
                "Global", vertrauen="eingeschraenkt", vertrauen_grund="ukrainebezogen, Quellen unregelmäßig"),
        ]
        block, _ = signale.berechne(a, self._vortage(), lage(), {}, JETZT)
        s = block["fruehsignale"][0]
        self.assertTrue(s["vertrauen_eingeschraenkt"])
        self.assertIn("eingeschränkt vertrauenswürdige Quellen", s["grund"])
        wt = [b for b in s["belege"] if b["quelle"] == "Telegram: @wartranslated"]
        self.assertTrue(wt)
        self.assertEqual(wt[0]["vertrauen"], "eingeschraenkt")
        self.assertEqual(wt[0]["vertrauen_grund"], "ukrainebezogen, Quellen unregelmäßig")

    def test_hinweis_ohne_abzug(self):
        a = [
            art("Tanker seized near Strait of Hormuz by unidentified boats", "gCaptain", "fach", "Nordamerika"),
            art("Unidentified boats seize tanker near Strait of Hormuz", "Liveuamap", "osint", "Global",
                vertrauen="hinweis", vertrauen_grund="ukrainischer Ursprung"),
            art("Hormuz tanker seized: boats unidentified, crew detained", "Bellingcat", "osint", "Global"),
        ]
        block, _ = signale.berechne(a, self._vortage(), lage(), {}, JETZT)
        s = block["fruehsignale"][0]
        self.assertFalse(s["vertrauen_eingeschraenkt"])
        self.assertNotIn("eingeschränkt vertrauenswürdige Quellen", s["grund"])
        lum = [b for b in s["belege"] if b["quelle"] == "Liveuamap"][0]
        self.assertEqual(lum["vertrauen"], "hinweis")
        self.assertEqual(lum["vertrauen_grund"], "ukrainischer Ursprung")

    def test_gdelt_und_markt(self):
        a = nische_fall()
        m = {"brent": {"status": "OK", "z_1t": 2.6, "name": "Brent", "aenderung_1t_pct": 4.1}}
        block, _ = signale.berechne(a, {}, lage({"IR": {"n": 80, "mittel": 20, "z": 3.1}}, m), {}, JETZT)
        s = block["fruehsignale"][0]
        self.assertEqual(s["gdelt"]["land"], "IR")
        self.assertTrue(s["markt"]["eingepreist"])
        self.assertIn("Markt reagiert", s["grund"])

    def test_neuheit_gegen_archiv(self):
        vergangen = {f"2026-12-0{i}": [art(f"Budget vote {i}", f"Q{i}")] for i in (1, 2, 3, 4)}
        block, _ = signale.berechne(nische_fall(), vergangen, lage(), {}, JETZT)
        s = block["fruehsignale"][0]
        self.assertIn("neu (an 0 von 4 Vortagen", s["grund"])
        self.assertEqual(block["quellenlage"]["verlaufTage"], 4)

    def test_vorlauf_wenn_mainstream_einholt(self):
        _, verlauf = signale.berechne(nische_fall(), {}, lage(), {}, JETZT - timedelta(days=2))
        seed = verlauf["tage"][0]["signale"][0]["begriffe"]
        heute = [art(f"Strait of Hormuz tanker seized, navy responds {q}", q) for q in ("BBC", "CNN", "FAZ", "NYT")]
        block, verlauf2 = signale.berechne(heute, {}, lage(), verlauf, JETZT)
        self.assertTrue(block["eingeholt"], seed)
        self.assertEqual(block["eingeholt"][0]["vorlauf_tage"], 2)
        self.assertTrue(verlauf2["quellenbilanz"])

    def test_allerweltswoerter_verketten_nichts(self):
        a = [art(f"Ukrainian drone strike hits {ort} depot", q, k)
             for ort, q, k in (("Kursk", "TASS", "staatsnah"), ("Odesa", "Kyiv Independent", "osint"),
                               ("Belgorod", "Meduza", "investigativ"), ("Lviv", "Telegram", "osint"))]
        a += [art(f"Ukrainian drone {x}", f"Q{x}", "osint") for x in ("tests", "exports", "factory")]
        block, _ = signale.berechne(a, {}, lage(), {}, JETZT)
        for s in block["fruehsignale"]:
            self.assertLessEqual(s["n_quellen"], 4)

    def test_deterministisch(self):
        b1, _ = signale.berechne(nische_fall(), {}, lage(), {}, JETZT)
        b2, _ = signale.berechne(list(reversed(nische_fall())), {}, lage(), {}, JETZT)
        self.assertEqual([s["begriffe"][0] for s in b1["fruehsignale"]], [s["begriffe"][0] for s in b2["fruehsignale"]])


def gutes_szenario(ids, **kw):
    sz = {"titel": "Eskalation um Tanker in der Straße von Hormuz",
          "kurz": "Mehrere Nischenquellen melden einen festgesetzten Tanker. Der Mainstream berichtet noch nicht.",
          "ausloeser": ["festgesetzter Tanker nahe Hormuz"],
          "indikatoren": ["weitere Tanker seized near Hormuz", "Versicherer erhöhen Prämien für Tanker"],
          "wahrscheinlichkeit": "mittel", "horizont": "Wochen",
          "widerlegtWenn": "Tanker wird binnen Tagen freigegeben und es folgen keine weiteren Vorfälle",
          "belege": ids, "bezug": "neu"}
    sz.update(kw)
    return sz


class PrueferTests(unittest.TestCase):
    def setUp(self):
        # zwei Signale: Hormuz + ein zweites Nischenthema
        a = nische_fall() + [
            art("Undersea cable cut reported off Taiwan coast", "Submarine Telecoms", "fach", "Global"),
            art("Taiwan undersea cable cut, coast guard investigates", "Naval News", "osint", "Global"),
        ]
        self.block, _ = signale.berechne(a, {}, lage(), {}, JETZT)
        self.ids = [s["id"] for s in self.block["fruehsignale"]][:2]
        self.lex = szenarien.lexikon(a)

    def antwort(self, *sz):
        return json.dumps({"szenarien": list(sz)}, ensure_ascii=False)

    def test_gutes_szenario_kommt_durch(self):
        r = szenarien.erzeuge(self.block, {}, True, "", "test", antwort=self.antwort(gutes_szenario(self.ids)), lex=self.lex)
        self.assertEqual(len(r["szenarien"]), 1, r["verworfen"])
        self.assertTrue(all(b["url"].startswith("https://example.org/") for b in r["szenarien"][0]["belege"]))

    def test_verwirft_erfundenes(self):
        faelle = {
            "IDs": gutes_szenario(["S-9999-01", self.ids[0]]),
            "Prozent": gutes_szenario(self.ids, kurz="Mit 60 % Wahrscheinlichkeit kommt es zur Eskalation."),
            "Zahl": gutes_szenario(self.ids, kurz="Bereits 14 Tanker wurden festgesetzt."),
            "Land": gutes_szenario(self.ids, kurz="Auch Venezuela ist beteiligt."),
            "Name": gutes_szenario(self.ids, kurz="General Qassem Mahmoudi leitet die Operation."),
            "Wahrscheinlichkeit": gutes_szenario(self.ids, wahrscheinlichkeit="sehr hoch"),
            "Widerlegung": gutes_szenario(self.ids, widerlegtWenn=""),
            "Indikatoren": gutes_szenario(self.ids, indikatoren=["nur einer"]),
        }
        r = szenarien.erzeuge(self.block, {}, True, "", "test", antwort=self.antwort(*faelle.values()), lex=self.lex)
        self.assertEqual(r["szenarien"], [])
        self.assertEqual(len(r["verworfen"]), 5)  # höchstens 5 werden geprüft
        gruende = " | ".join(v["grund"] for v in r["verworfen"])
        for teil in ("gültige Signal-IDs", "Prozentangabe", "Zahl ohne Beleg: 14", "Länder ohne Beleg: VE", "Name ohne Beleg"):
            self.assertIn(teil, gruende)

    def test_ungueltiges_json(self):
        r = szenarien.erzeuge(self.block, {}, True, "", "test", antwort="kein json")
        self.assertTrue(r["status"].startswith("UNGÜLTIGE AUSGABE"))

    def test_ohne_modell_deaktiviert(self):
        r = szenarien.erzeuge(self.block, {}, False, "", "test")
        self.assertTrue(r["status"].startswith("DEAKTIVIERT"))

    def test_verwirft_nur_eingeschraenkte_quellen(self):
        block = {"fruehsignale": []}
        for s in self.block["fruehsignale"][:2]:
            k = dict(s)
            k["belege"] = [{**b, "vertrauen": "eingeschraenkt", "vertrauen_grund": "test"} for b in s["belege"]]
            k["vertrauen_eingeschraenkt"] = True
            block["fruehsignale"].append(k)
        ids = [s["id"] for s in block["fruehsignale"]]
        r = szenarien.erzeuge(block, {}, True, "", "test", antwort=self.antwort(gutes_szenario(ids)), lex=self.lex)
        self.assertEqual(r["szenarien"], [])
        self.assertTrue(any("eingeschränkt vertrauenswürdig" in v["grund"] for v in r["verworfen"]), r["verworfen"])


class GedaechtnisTests(unittest.TestCase):
    def setUp(self):
        self.a = nische_fall() + [
            art("Undersea cable cut reported off Taiwan coast", "Submarine Telecoms", "fach", "Global"),
            art("Taiwan undersea cable cut, coast guard investigates", "Naval News", "osint", "Global"),
        ]
        self.block, _ = signale.berechne(self.a, {}, lage(), {}, JETZT)
        ids = [s["id"] for s in self.block["fruehsignale"]][:2]
        r = szenarien.erzeuge(self.block, {}, True, "", "t", antwort=json.dumps({"szenarien": [gutes_szenario(ids)]}),
                              lex=szenarien.lexikon(self.a))
        self.neu = r["szenarien"]

    def test_lebenszyklus(self):
        g1 = gedaechtnis.fortschreiben({}, self.neu, self.block, lage(), JETZT)
        z = g1["datei"]["szenarien"][0]
        self.assertEqual(z["status"], "vorgeschlagen")
        # am Entstehungstag gilt kein Indikator als eingetroffen (gleiche Signale)
        self.assertTrue(all(i["stand"] == "offen" for i in z["indikatoren"]))
        self.assertEqual(g1["seite_szenarien"][0]["mainstream"], "nein")
        # 8 Tage ohne Stütze -> schwächer, 22 Tage -> verworfen
        leer = {"fruehsignale": []}
        g2 = gedaechtnis.fortschreiben(g1["datei"], [], leer, lage(), JETZT + timedelta(days=8))
        self.assertEqual(g2["datei"]["szenarien"][0]["status"], "schwächer")
        g3 = gedaechtnis.fortschreiben(g2["datei"], [], leer, lage(), JETZT + timedelta(days=22))
        self.assertEqual(g3["datei"]["szenarien"][0]["status"], "verworfen")
        self.assertEqual(g3["seite_szenarien"], [])

    def test_eingetreten_nur_als_vorschlag(self):
        g1 = gedaechtnis.fortschreiben({}, self.neu, self.block, lage(), JETZT)
        # Mainstream holt auf, Indikator trifft ein
        tag2 = [art(f"More tankers seized near Hormuz strait, navy on alert {q}", q, stunden=-20)
                for q in ("BBC", "CNN", "FAZ", "NYT")] + [
            art("Tankers seized near Hormuz: insurers alarmed", "gCaptain", "fach", "Nordamerika", stunden=-20)]
        b2, _ = signale.berechne(tag2, {}, lage({"IR": {"n": 90, "mittel": 20, "z": 3.0}}), {}, JETZT + timedelta(days=1))
        g2 = gedaechtnis.fortschreiben(g1["datei"], [], b2, lage({"IR": {"n": 90, "mittel": 20, "z": 3.0}}),
                                       JETZT + timedelta(days=1))
        z = g2["datei"]["szenarien"][0]
        self.assertNotEqual(z["status"], "eingetreten")
        self.assertEqual([x["id"] for x in g2["zur_bestaetigung"]], [z["id"]])
        self.assertEqual(g2["seite_szenarien"][0]["mainstream"], "ja")
        # Martin bestätigt
        z["eingetreten_bestaetigt"] = "2026-12-06"
        g3 = gedaechtnis.fortschreiben(g2["datei"], [], {"fruehsignale": []}, lage(), JETZT + timedelta(days=1, hours=2))
        self.assertEqual(g3["datei"]["szenarien"][0]["status"], "eingetreten")


if __name__ == "__main__":
    unittest.main()
