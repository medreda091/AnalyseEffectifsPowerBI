"""Tests d'intégrité du modèle en étoile."""

import sys
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))
from valider_et_calculer import charger, valider  # noqa: E402

DONNEES = charger()


class TestDonnees(unittest.TestCase):
    def test_modele_valide(self):
        self.assertTrue(valider(DONNEES))

    def test_dimensions(self):
        self.assertEqual(len(DONNEES["mois"]), 35)
        self.assertEqual(len(DONNEES["services"]), 6)
        self.assertEqual(len(DONNEES["contrats"]), 3)
        self.assertEqual(len(DONNEES["categories"]), 3)
        self.assertEqual(len(DONNEES["sites"]), 3)

    def test_mois_consecutifs(self):
        mois = DONNEES["mois"]
        self.assertEqual(mois[0]["AnneeMois"], "2024-01")
        self.assertEqual(mois[-1]["AnneeMois"], "2026-11")
        ids = [int(m["MoisId"]) for m in mois]
        self.assertEqual(ids, list(range(1, 36)))

    def test_grain_salarie_mois_unique(self):
        couples = [(f["MoisId"], f["SalarieId"]) for f in DONNEES["faits"]]
        self.assertEqual(len(couples), len(set(couples)))

    def test_absences_bornees(self):
        for f in DONNEES["faits"]:
            self.assertLessEqual(int(f["JoursAbsence"]),
                                 int(f["JoursOuvres"]))

    def test_effectif_dernier_mois(self):
        dernier = max(int(m["MoisId"]) for m in DONNEES["mois"])
        effectif = sum(1 for f in DONNEES["faits"]
                       if int(f["MoisId"]) == dernier)
        self.assertTrue(400 < effectif < 550)


if __name__ == "__main__":
    unittest.main()
