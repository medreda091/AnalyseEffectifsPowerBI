"""Génère les données d'effectifs de NovaMaison, de façon déterministe.

Modèle en étoile au grain « un salarié et un mois » : chaque ligne de la
table de faits est la photographie mensuelle d'un salarié présent dans
l'entreprise (service, contrat, catégorie, site, jours ouvrés, jours
d'absence, salaire brut du mois, entrée ou sortie éventuelle dans le mois).

Ce grain impose une règle de lecture centrale du projet : l'effectif est
un stock de fin de mois, il ne s'additionne jamais d'un mois sur l'autre.
La masse salariale, les entrées, les sorties et les jours d'absence sont
au contraire des flux additifs.

Les données sont fictives et anonymisées (identifiants numériques, aucun
nom). La graine fixe garantit que deux exécutions produisent exactement
les mêmes CSV.
"""

import calendar
import csv
import math
import random
from datetime import date
from pathlib import Path

GRAINE = 20261211
DOSSIER_DONNEES = Path(__file__).resolve().parent.parent / "donnees"
PREMIER_MOIS = (2024, 1)
NOMBRE_MOIS = 35  # janvier 2024 à novembre 2026

# (service, effectif de départ, croissance annuelle de l'effectif cible,
#  turnover annuel de base, absentéisme de base, part de femmes,
#  facteur de salaire, site habituel)
SERVICES = [
    ("Production", 112, -0.02, 0.13, 0.050, 0.34, 0.96, "Usine"),
    ("Logistique", 86, 0.03, 0.22, 0.056, 0.38, 0.92, "Entrepôt"),
    ("Commercial", 70, 0.05, 0.15, 0.024, 0.46, 1.12, "Siège"),
    ("Relation client", 64, 0.02, 0.20, 0.052, 0.68, 0.90, "Siège"),
    ("Informatique", 46, 0.09, 0.12, 0.018, 0.30, 1.28, "Siège"),
    ("Fonctions support", 54, 0.01, 0.09, 0.029, 0.62, 1.04, "Siège"),
]

# (contrat, part à l'embauche selon le service, facteur de salaire,
#  facteur sur la probabilité mensuelle de sortie)
# La part dépend du service : beaucoup de CDD en logistique et en
# production, presque uniquement du CDI en informatique.
CONTRATS = ["CDI", "CDD", "Alternance"]
PARTS_CONTRATS = {
    "Production": [0.70, 0.23, 0.07],
    "Logistique": [0.64, 0.29, 0.07],
    "Commercial": [0.88, 0.04, 0.08],
    "Relation client": [0.76, 0.17, 0.07],
    "Informatique": [0.90, 0.02, 0.08],
    "Fonctions support": [0.88, 0.05, 0.07],
}
FACTEUR_SALAIRE_CONTRAT = {"CDI": 1.0, "CDD": 0.96, "Alternance": 0.46}
FACTEUR_SORTIE_CONTRAT = {"CDI": 1.0, "CDD": 2.2, "Alternance": 1.5}

# (catégorie, salaire brut mensuel de base en euros, parts par service)
CATEGORIES = [
    ("Employés", 2150),
    ("Techniciens et agents de maîtrise", 2950),
    ("Cadres", 4600),
]
PARTS_CATEGORIES = {
    "Production": [0.72, 0.23, 0.05],
    "Logistique": [0.74, 0.20, 0.06],
    "Commercial": [0.38, 0.34, 0.28],
    "Relation client": [0.76, 0.17, 0.07],
    "Informatique": [0.10, 0.42, 0.48],
    "Fonctions support": [0.34, 0.36, 0.30],
}

SITES = ["Siège", "Entrepôt", "Usine"]
NOMS_MOIS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]

# Absentéisme saisonnier : épidémies hivernales, creux d'été (les congés
# payés ne sont pas comptés comme des absences dans ce projet).
SAISON_ABSENCE = {
    1: 1.35, 2: 1.25, 3: 1.05, 4: 0.95, 5: 0.85, 6: 0.80,
    7: 0.65, 8: 0.60, 9: 0.90, 10: 1.05, 11: 1.20, 12: 1.15,
}


def choix_pondere(rng, elements, poids):
    tirage = rng.random() * sum(poids)
    cumul = 0.0
    for element, poids_element in zip(elements, poids):
        cumul += poids_element
        if tirage <= cumul:
            return element
    return elements[-1]


def construire_mois():
    mois = []
    annee, numero = PREMIER_MOIS
    for rang in range(NOMBRE_MOIS):
        jours = calendar.monthrange(annee, numero)[1]
        jours_ouvres = sum(
            1 for jour in range(1, jours + 1)
            if date(annee, numero, jour).weekday() < 5
        )
        mois.append({
            "MoisId": rang + 1,
            "DateDebut": date(annee, numero, 1).isoformat(),
            "Annee": annee,
            "Trimestre": (numero - 1) // 3 + 1,
            "Mois": numero,
            "NomMois": NOMS_MOIS[numero - 1],
            "AnneeMois": f"{annee}-{numero:02d}",
            "JoursOuvres": jours_ouvres,
        })
        numero += 1
        if numero > 12:
            numero = 1
            annee += 1
    return mois


def tranche_age(age):
    if age < 25:
        return "Moins de 25 ans"
    if age < 35:
        return "25-34 ans"
    if age < 45:
        return "35-44 ans"
    if age < 55:
        return "45-54 ans"
    return "55 ans et plus"


def creer_salarie(rng, identifiant, service, mois_entree, anciennete_initiale):
    """Crée un salarié fictif. mois_entree est négatif pour les salariés
    déjà présents avant janvier 2024."""
    nom_service = service[0]
    contrat = choix_pondere(rng, CONTRATS, PARTS_CONTRATS[nom_service])
    categorie = choix_pondere(
        rng, [c[0] for c in CATEGORIES], PARTS_CATEGORIES[nom_service])
    if contrat == "Alternance":
        age = rng.randint(19, 26)
        categorie = "Employés"
    elif categorie == "Cadres":
        age = int(min(62, max(26, rng.gauss(41, 7))))
    else:
        age = int(min(62, max(20, rng.gauss(37, 10))))
    return {
        "SalarieId": identifiant,
        "service": service,
        "contrat": contrat,
        "categorie": categorie,
        "site": service[7] if rng.random() < 0.92 else choix_pondere(
            rng, SITES, [0.55, 0.25, 0.20]),
        "genre": "Femme" if rng.random() < service[5] else "Homme",
        "age_entree": age,
        "mois_entree": mois_entree,
        "anciennete_depart": anciennete_initiale,
        # Écart salarial individuel stable dans le temps : expérience,
        # négociation, poste précis. Légèrement défavorable aux femmes
        # dans la simulation, pour pouvoir mesurer l'écart dans le modèle.
        "facteur_individuel": rng.lognormvariate(0, 0.11),
        "fragilite_absence": rng.lognormvariate(0, 0.55),
    }


def salaire_du_mois(rng, salarie, ligne_mois, anciennete):
    base = dict(CATEGORIES)[salarie["categorie"]]
    # Augmentation générale de 2,4 % chaque 1er janvier.
    annees_ecoulees = ligne_mois["Annee"] - 2024
    salaire = base * salarie["service"][6]
    salaire *= FACTEUR_SALAIRE_CONTRAT[salarie["contrat"]]
    salaire *= 1 + min(anciennete, 240) * 0.0012  # ancienneté, plafonnée
    salaire *= salarie["facteur_individuel"]
    if salarie["genre"] == "Femme":
        salaire *= 0.965
    salaire *= 1.024 ** annees_ecoulees
    if salarie["service"][0] == "Commercial":
        # Part variable : les primes font fluctuer le brut d'un mois
        # sur l'autre, avec un pic de fin d'année.
        pic = 1.18 if ligne_mois["Mois"] == 12 else 1.0
        salaire *= rng.lognormvariate(math.log(1.08 * pic), 0.14)
    return round(salaire, 2)


def jours_absence_du_mois(rng, salarie, ligne_mois):
    taux = salarie["service"][4] * SAISON_ABSENCE[ligne_mois["Mois"]]
    esperance = taux * ligne_mois["JoursOuvres"] * salarie["fragilite_absence"]
    # Beaucoup de mois à zéro, quelques arrêts longs : distribution
    # asymétrique, comme dans un vrai fichier d'absences.
    if rng.random() < math.exp(-esperance * 1.6):
        return 0
    jours = 1 + int(rng.expovariate(1 / max(esperance, 0.4)))
    return min(jours, ligne_mois["JoursOuvres"])


def probabilite_sortie(salarie, anciennete):
    probabilite = salarie["service"][3] / 12
    probabilite *= FACTEUR_SORTIE_CONTRAT[salarie["contrat"]]
    if anciennete < 12:
        # Les départs se concentrent sur la première année.
        probabilite *= 1.7
    elif anciennete > 120:
        probabilite *= 0.55
    # Un CDD ou une alternance arrivent à leur terme : sans conversion
    # en CDI (non simulée ici), la sortie devient très probable.
    if salarie["contrat"] == "Alternance" and anciennete >= 30:
        probabilite = max(probabilite, 0.22)
    if salarie["contrat"] == "CDD" and anciennete >= 24:
        probabilite = max(probabilite, 0.12)
    return min(probabilite, 0.35)


def simuler(rng, mois):
    salaries = []
    identifiant = 1
    for service in SERVICES:
        for _ in range(service[1]):
            # Ancienneté de départ : beaucoup de salariés récents,
            # quelques anciens de plus de dix ans.
            anciennete = min(300, int(rng.expovariate(1 / 58)))
            salaries.append(creer_salarie(
                rng, identifiant, service, -anciennete, anciennete))
            identifiant += 1

    lignes_faits = []
    lignes_salaries = {}
    for ligne_mois in mois:
        rang = ligne_mois["MoisId"] - 1
        restants = []
        for salarie in salaries:
            anciennete = salarie["anciennete_depart"] + max(
                0, rang - max(salarie["mois_entree"], 0)) \
                if salarie["mois_entree"] < 0 else rang - salarie["mois_entree"]
            # Pas de sortie le mois même de l'embauche.
            sortie = 1 if salarie["mois_entree"] != rang and \
                rng.random() < probabilite_sortie(salarie, anciennete) else 0
            lignes_faits.append({
                "MoisId": ligne_mois["MoisId"],
                "SalarieId": salarie["SalarieId"],
                "ServiceId": SERVICES.index(salarie["service"]) + 1,
                "ContratId": CONTRATS.index(salarie["contrat"]) + 1,
                "CategorieId": [c[0] for c in CATEGORIES].index(
                    salarie["categorie"]) + 1,
                "SiteId": SITES.index(salarie["site"]) + 1,
                "JoursOuvres": ligne_mois["JoursOuvres"],
                "JoursAbsence": jours_absence_du_mois(
                    rng, salarie, ligne_mois),
                "SalaireBrut": f"{salaire_du_mois(rng, salarie, ligne_mois, anciennete):.2f}",
                "Entree": 1 if salarie["mois_entree"] == rang else 0,
                "Sortie": sortie,
                "AncienneteMois": anciennete,
            })
            if salarie["SalarieId"] not in lignes_salaries:
                lignes_salaries[salarie["SalarieId"]] = salarie
            if not sortie:
                restants.append(salarie)
        salaries = restants

        # Embauches du mois suivant pour tenir l'effectif cible de
        # chaque service (croissance ou décroissance lente).
        if rang + 1 < len(mois):
            for service in SERVICES:
                cible = service[1] * (1 + service[2]) ** ((rang + 1) / 12)
                presents = sum(1 for s in salaries if s["service"] == service)
                embauches = max(0, round(cible - presents
                                         + rng.gauss(0, 1.2)))
                for _ in range(embauches):
                    salaries.append(creer_salarie(
                        rng, identifiant, service, rang + 1, 0))
                    identifiant += 1
    return lignes_faits, lignes_salaries


def lignes_dim_salarie(salaries, mois):
    lignes = []
    for salarie in salaries.values():
        # Tranche d'âge à la fin de la période pour les présents, à la
        # sortie sinon : on ne stocke pas de date de naissance.
        mois_reference = min(max(salarie["mois_entree"], 0), len(mois) - 1)
        annees = (len(mois) - 1 - mois_reference) // 12
        lignes.append({
            "SalarieId": salarie["SalarieId"],
            "Genre": salarie["genre"],
            "TrancheAge": tranche_age(salarie["age_entree"] + annees),
        })
    return sorted(lignes, key=lambda ligne: ligne["SalarieId"])


def ecrire_csv(nom_fichier, lignes, colonnes):
    chemin = DOSSIER_DONNEES / nom_fichier
    with chemin.open("w", newline="", encoding="utf-8") as fichier:
        auteur = csv.DictWriter(fichier, fieldnames=colonnes,
                                extrasaction="ignore")
        auteur.writeheader()
        auteur.writerows(lignes)
    print(f"{nom_fichier} : {len(lignes)} lignes")


def main():
    rng = random.Random(GRAINE)
    DOSSIER_DONNEES.mkdir(parents=True, exist_ok=True)
    mois = construire_mois()
    faits, salaries = simuler(rng, mois)

    ecrire_csv("DimMois.csv", mois, [
        "MoisId", "DateDebut", "Annee", "Trimestre", "Mois", "NomMois",
        "AnneeMois", "JoursOuvres",
    ])
    ecrire_csv("DimService.csv", [
        {"ServiceId": i + 1, "Service": service[0]}
        for i, service in enumerate(SERVICES)
    ], ["ServiceId", "Service"])
    ecrire_csv("DimContrat.csv", [
        {"ContratId": i + 1, "Contrat": contrat}
        for i, contrat in enumerate(CONTRATS)
    ], ["ContratId", "Contrat"])
    ecrire_csv("DimCategorie.csv", [
        {"CategorieId": i + 1, "Categorie": categorie[0]}
        for i, categorie in enumerate(CATEGORIES)
    ], ["CategorieId", "Categorie"])
    ecrire_csv("DimSite.csv", [
        {"SiteId": i + 1, "Site": site} for i, site in enumerate(SITES)
    ], ["SiteId", "Site"])
    ecrire_csv("DimSalarie.csv", lignes_dim_salarie(salaries, mois), [
        "SalarieId", "Genre", "TrancheAge",
    ])
    ecrire_csv("FaitsEffectifs.csv", faits, [
        "MoisId", "SalarieId", "ServiceId", "ContratId", "CategorieId",
        "SiteId", "JoursOuvres", "JoursAbsence", "SalaireBrut",
        "Entree", "Sortie", "AncienneteMois",
    ])


if __name__ == "__main__":
    main()
