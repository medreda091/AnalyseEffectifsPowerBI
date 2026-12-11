"""Tests des KPI et des assets Power BI / SQL livrés avec le projet."""

import sys
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))
from valider_et_calculer import calculer_kpis, charger  # noqa: E402

KPIS = calculer_kpis(charger())


class TestKpis(unittest.TestCase):
    def test_coherence_globale(self):
        g = KPIS["global_12_mois"]
        self.assertTrue(0 < g["taux_absenteisme"] < 0.15)
        self.assertTrue(0 < g["turnover_12_mois"] < 0.6)
        self.assertEqual(g["solde_net"], g["entrees"] - g["sorties"])
        self.assertGreater(g["masse_salariale"], 0)

    def test_effectif_stock_pas_somme(self):
        # L'effectif du dernier mois est très inférieur au nombre de
        # lignes des 12 derniers mois : c'est un stock, pas un flux.
        g = KPIS["global_12_mois"]
        lignes_12_mois = sum(
            r["effectif"] for r in KPIS["par_mois"].values())
        self.assertLess(g["effectif"] * 12, lignes_12_mois + g["effectif"])

    def test_sommes_par_service(self):
        total = KPIS["global_12_mois"]["effectif"]
        self.assertEqual(
            sum(r["effectif"]
                for r in KPIS["par_service_12_mois"].values()), total)
        self.assertEqual(
            sum(r["sorties"]
                for r in KPIS["par_service_12_mois"].values()),
            KPIS["global_12_mois"]["sorties"])

    def test_services_contrastes(self):
        services = KPIS["par_service_12_mois"]
        # La logistique et la relation client tournent et s'absentent
        # beaucoup plus que l'informatique dans la simulation.
        self.assertGreater(services["Logistique"]["turnover_12_mois"],
                           services["Informatique"]["turnover_12_mois"])
        self.assertGreater(services["Relation client"]["taux_absenteisme"],
                           services["Informatique"]["taux_absenteisme"])
        self.assertGreater(services["Informatique"]["salaire_moyen"],
                           services["Relation client"]["salaire_moyen"])

    def test_saisonnalite_absence(self):
        mois = KPIS["par_mois"]
        janvier = [r["taux_absenteisme"] for cle, r in mois.items()
                   if cle.endswith("-01")]
        aout = [r["taux_absenteisme"] for cle, r in mois.items()
                if cle.endswith("-08")]
        self.assertGreater(sum(janvier) / len(janvier),
                           sum(aout) / len(aout))

    def test_salaire_median_inferieur_au_moyen(self):
        # Les cadres tirent la moyenne vers le haut.
        g = KPIS["global_12_mois"]
        self.assertLess(g["salaire_median"], g["salaire_moyen"])

    def test_ecart_salarial_par_categorie(self):
        # À catégorie égale, l'écart est positif dans la simulation,
        # même si l'écart brut dépend de la composition des effectifs.
        for categorie, ecart in \
                KPIS["ecart_salarial_par_categorie"].items():
            self.assertGreater(ecart, 0, categorie)

    def test_mesures_dax_presentes(self):
        dax = (RACINE / "powerbi" / "mesures.dax").read_text(
            encoding="utf-8")
        for mesure in ("Effectif =", "Turnover 12 mois =",
                       "Taux d'absentéisme =", "Masse salariale 12 mois =",
                       "Salaire brut moyen CDI =",
                       "Ancienneté médiane (années) ="):
            self.assertIn(mesure, dax)
        # 21 mesures : les lignes « Nom = » hors variables VAR.
        lignes = [ligne for ligne in dax.splitlines()
                  if ligne.endswith(" =")
                  and not ligne.startswith((" ", "/", "VAR"))]
        self.assertEqual(len(lignes), 21)

    def test_requetes_powerquery_presentes(self):
        dossier = RACINE / "powerbi" / "powerquery"
        for nom in ("DimMois", "DimService", "DimContrat", "DimCategorie",
                    "DimSite", "DimSalarie", "FaitsEffectifs",
                    "DossierDonnees"):
            self.assertTrue((dossier / f"{nom}.m").exists(), nom)

    def test_sql_present(self):
        schema = (RACINE / "sql" / "schema.sql").read_text(encoding="utf-8")
        vues = (RACINE / "sql" / "vues.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE faits_effectifs", schema)
        self.assertEqual(vues.count("CREATE VIEW"), 6)

    def test_apercu_present(self):
        self.assertTrue(
            (RACINE / "apercu" / "apercu_indicateurs.png").exists())


if __name__ == "__main__":
    unittest.main()
