"""Tests zu werkzeuge/marke_einsetzen.py:  python3 -m unittest discover -s werkzeuge"""
import base64
import json
import unittest

from marke_einsetzen import KONF, einsetzen

SCHLUESSEL = base64.b64encode(b"untrusted comment: minisign public key: 0123456789ABCDEF\nRWQAAAAAAAAAAAAA\n").decode()


class EinsetzenTest(unittest.TestCase):
    def setUp(self):
        self.konf = json.loads(KONF.read_text(encoding="utf-8"))

    def test_repo_ist_neutral_und_ohne_schluessel(self):
        self.assertEqual((self.konf["productName"], self.konf["identifier"]), ("Kassenplatz", "app.kassenplatz"))
        self.assertEqual((self.konf["plugins"]["updater"]["pubkey"], self.konf["plugins"]["updater"]["endpoints"]), ("", []))

    def test_werte_landen_in_der_konfiguration(self):
        k = einsetzen(self.konf, {"APP_NAME": "Muster Kasse", "APP_IDENTIFIER": "de.beispiel.kasse", "UPDATER_PUBKEY": SCHLUESSEL,
                                  "GITHUB_REPOSITORY": "konto/kassen-app"})
        self.assertEqual((k["productName"], k["identifier"], k["bundle"]["publisher"]), ("Muster Kasse", "de.beispiel.kasse", "Muster Kasse"))
        self.assertEqual(k["plugins"]["updater"]["pubkey"], SCHLUESSEL)
        self.assertEqual(k["plugins"]["updater"]["endpoints"], ["https://github.com/konto/kassen-app/releases/latest/download/latest.json"])
        self.assertEqual(self.konf["productName"], "Kassenplatz")  # das Original bleibt unberührt

    def test_ohne_name_neutral(self):
        k = einsetzen(self.konf, {"UPDATER_PUBKEY": SCHLUESSEL, "GITHUB_REPOSITORY": "konto/repo"})
        self.assertEqual((k["productName"], k["identifier"]), ("Kassenplatz", "app.kassenplatz"))

    def test_ohne_oder_mit_falschem_schluessel_kein_release(self):
        for s in ("", "kein-base64!", base64.b64encode(b"irgendwas").decode()):
            with self.assertRaises(ValueError):
                einsetzen(self.konf, {"UPDATER_PUBKEY": s, "GITHUB_REPOSITORY": "konto/repo"})

    def test_falsche_angaben(self):
        for env in ({"APP_NAME": "a/b"}, {"APP_IDENTIFIER": "Kassenplatz"}, {"GITHUB_REPOSITORY": "nur-konto"}):
            with self.assertRaises(ValueError, msg=env):
                einsetzen(self.konf, {"UPDATER_PUBKEY": SCHLUESSEL, "GITHUB_REPOSITORY": "konto/repo", **env})


if __name__ == "__main__":
    unittest.main()
