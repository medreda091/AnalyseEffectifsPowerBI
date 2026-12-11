# AnalyseEffectifsPowerBI

Projet de pilotage des effectifs en Power BI pour **NovaMaison**, une
enseigne fictive d'équipement de la maison. Le modèle suit l'effectif
passé de **432 salariés en janvier 2024 à 460 en novembre 2026**,
répartis sur 6 services, 3 types de contrat, 3 catégories et 3 sites,
soit 15 708 lignes salarié-mois pour 807 salariés distincts.

L'objectif est de pratiquer la chaîne BI complète sur le sujet RH
classique : modélisation en étoile, préparation des données dans Power
Query, mesures DAX, et une version PostgreSQL du même modèle. Le point
technique central du projet : **l'effectif est un stock** (la
photographie de fin de mois, qui ne s'additionne jamais d'un mois sur
l'autre), alors que la masse salariale, les entrées, les sorties et les
jours d'absence sont des **flux additifs**. Le turnover se calcule donc
sur 12 mois glissants, rapporté à l'effectif mensuel moyen.

Les données sont fictives, anonymisées et générées de façon déterministe,
avec des services volontairement contrastés (logistique et relation
client qui tournent beaucoup, informatique mieux payée et plus stable),
une saisonnalité de l'absentéisme (épidémies hivernales, creux d'été)
et des fins de CDD et d'alternance.

![Aperçu des indicateurs](apercu/apercu_indicateurs.png)

*Aperçu généré en Python (matplotlib) à partir des mêmes données, pour
illustrer les résultats ci-dessous. Ce n'est pas une capture Power BI :
le rapport se construit dans Power BI Desktop avec les assets du dossier
`powerbi/` (voir le mode d'emploi plus bas).*

## Questions métier

Le rapport doit permettre de répondre à :

1. L'effectif grossit-il, et dans quels services ?
2. Où le turnover est-il le plus fort, et les départs arrivent-ils tôt ?
3. Où l'absentéisme pèse-t-il le plus, et à quelle saison ?
4. Que coûte la masse salariale, et comment se répartit-elle ?
5. Que vaut l'écart salarial femmes-hommes, brut et à catégorie égale ?

## Modèle de données

Modèle en étoile : une table de faits au grain « un salarié et un mois »,
entourée de six dimensions.

```mermaid
flowchart LR
    DimMois["DimMois<br/>35 mois"] --> FaitsEffectifs
    DimService["DimService<br/>6 services"] --> FaitsEffectifs
    DimContrat["DimContrat<br/>CDI, CDD, alternance"] --> FaitsEffectifs
    DimCategorie["DimCategorie<br/>3 catégories"] --> FaitsEffectifs
    DimSite["DimSite<br/>3 sites"] --> FaitsEffectifs
    DimSalarie["DimSalarie<br/>807 salariés anonymisés"] --> FaitsEffectifs
    FaitsEffectifs["FaitsEffectifs<br/>15 708 lignes salarié-mois<br/>absences, salaire, entrées,<br/>sorties, ancienneté"]
```

| Table | Grain | Contenu |
|---|---|---|
| `FaitsEffectifs` | 1 salarié × 1 mois | service, contrat, catégorie, site, jours ouvrés, jours d'absence, salaire brut du mois, entrée, sortie, ancienneté en mois |
| `DimMois` | 1 mois | date de début, année, trimestre, nom du mois, jours ouvrés |
| `DimService` | 1 service | production, logistique, commercial, relation client, informatique, fonctions support |
| `DimContrat` | 1 contrat | CDI, CDD, alternance |
| `DimCategorie` | 1 catégorie | employés, techniciens et agents de maîtrise, cadres |
| `DimSite` | 1 site | siège, entrepôt, usine |
| `DimSalarie` | 1 salarié | identifiant anonymisé, genre, tranche d'âge (aucun nom) |

Cohérence garantie ligne par ligne, contrôlée par les tests comme par
les contraintes SQL : les absences ne dépassent jamais les jours ouvrés,
on n'entre et ne sort jamais le même mois, les mois d'un salarié sont
consécutifs et son ancienneté avance d'un mois à la fois.

## Définitions des KPI

Les mêmes définitions sont appliquées en DAX, en SQL et en Python.

| Indicateur | Définition |
|---|---|
| Effectif | Salariés présents au dernier mois du contexte (stock, jamais la somme des mois) |
| Effectif moyen mensuel | Moyenne des effectifs de fin de mois sur la période |
| Turnover 12 mois | Sorties des 12 derniers mois / effectif moyen mensuel de la même période |
| Part des sorties première année | Sorties avant 12 mois d'ancienneté / sorties |
| Taux d'absentéisme | Jours d'absence / jours ouvrés |
| Jours d'absence par salarié | Jours d'absence de la période / effectif moyen mensuel (à lire sur 12 mois) |
| Masse salariale | Somme des salaires bruts mensuels (flux additif) |
| Salaire brut moyen CDI | Moyenne limitée aux CDI, pour ne pas mélanger les alternances |
| Salaire brut médian | Médiane des salaires du dernier mois |
| Ancienneté médiane | Médiane de l'ancienneté des présents au dernier mois |
| Écart salarial femmes-hommes | (Salaire moyen hommes − femmes) / salaire moyen hommes |

## Résultats sur les données du projet

Chiffres calculés par `scripts/valider_et_calculer.py` sur les CSV
versionnés, sur les 12 derniers mois sauf mention contraire :

- **460 salariés, turnover de 21,6 %** (99 sorties, 107 entrées) et
  **absentéisme de 5,59 %**, soit 14,6 jours d'absence par salarié et
  par an. L'effectif a grossi de 432 à 460 salariés en 35 mois, mais la
  masse salariale mensuelle a progressé bien plus vite : de 1,19 M€ à
  1,47 M€ (**+23,6 %**), sous l'effet des augmentations générales, de
  l'ancienneté et du poids croissant des services mieux payés. Masse
  salariale des 12 derniers mois : **17,32 M€**.
- Deux services concentrent les difficultés : la **logistique**
  (turnover 31,4 %, absentéisme 7,63 %, ancienneté médiane 2,2 ans) et
  la **relation client** (31,0 %, 7,49 %, salaire moyen le plus bas à
  2 241 €). La **production** suit (24,2 % de turnover, 6,98 %
  d'absentéisme), en partie à cause des fins de CDD. À l'autre bout,
  l'**informatique** affiche 2,37 % d'absentéisme et le salaire moyen le
  plus élevé (4 990 €), et le **commercial** le turnover le plus faible
  (8,9 %), avec une part variable qui fait fluctuer les salaires.
- **38,4 % des sorties surviennent avant un an d'ancienneté** : c'est
  le signal classique d'un recrutement ou d'une intégration à revoir,
  surtout en logistique (44,8 % des sorties) et en production (42,3 %).
- L'absentéisme est très saisonnier : **7,34 % en janvier** en moyenne
  sur la période, contre **3,59 % en août**. Prévoir les renforts et
  les remplacements sur le premier trimestre vaut mieux qu'un budget
  d'absence lissé sur l'année.
- Le salaire brut moyen est de **3 146 €**, mais le médian n'est que de
  **2 675 €** : les 74 cadres (16 % de l'effectif, 5 876 € en moyenne)
  représentent 28,7 % de la masse salariale et tirent la moyenne vers
  le haut. Le salaire moyen limité aux CDI (414 salariés, 90 % de
  l'effectif) est de 3 291 € ; les 33 CDD et 13 alternances expliquent
  une bonne part de l'écart avec la moyenne tous contrats.
- L'écart salarial femmes-hommes illustre le piège de l'indicateur
  brut : en moyenne, les femmes gagnent ici **0,9 % de plus** que les
  hommes (3 205 € contre 3 177 €), alors qu'à catégorie égale elles
  gagnent **1,6 à 3,9 % de moins** dans chacune des trois catégories.
  L'explication est la composition des effectifs : les femmes sont plus
  souvent cadres (18 % contre 14 %) et moins présentes en production et
  en logistique, les services les moins payés. Un écart brut sans
  décomposition par catégorie ou par service ne veut rien dire.

## Mode d'emploi Power BI Desktop

Le dépôt ne contient pas de fichier `.pbix` : il fournit les assets prêts
à importer (requêtes Power Query et mesures DAX), ce qui rend le modèle
lisible et versionnable dans Git.

1. **Paramètre de dossier** : dans Power BI Desktop, *Accueil > Gérer
   les paramètres > Nouveau paramètre*, créer `DossierDonnees` (type
   Texte) pointant vers le dossier `donnees/` du projet sur votre poste
   (voir `powerbi/powerquery/DossierDonnees.m`).
2. **Requêtes** : pour chaque fichier de `powerbi/powerquery/`
   (`FaitsEffectifs.m`, `DimMois.m`, `DimService.m`, `DimContrat.m`,
   `DimCategorie.m`, `DimSite.m`, `DimSalarie.m`), créer une requête
   vide (*Obtenir des données > Requête vide*), ouvrir l'éditeur avancé,
   coller le contenu, et nommer la requête exactement comme le fichier.
   Chaque requête lit le CSV, promeut les en-têtes, type les colonnes et
   nettoie (clés nulles, doublons, lignes incohérentes).
3. **Charger** les sept tables dans le modèle.
4. **Relations** (vue Modèle, sens unique de la dimension vers les faits) :
   - `DimMois[MoisId]` → `FaitsEffectifs[MoisId]`
   - `DimService[ServiceId]` → `FaitsEffectifs[ServiceId]`
   - `DimContrat[ContratId]` → `FaitsEffectifs[ContratId]`
   - `DimCategorie[CategorieId]` → `FaitsEffectifs[CategorieId]`
   - `DimSite[SiteId]` → `FaitsEffectifs[SiteId]`
   - `DimSalarie[SalarieId]` → `FaitsEffectifs[SalarieId]`
5. **Tri des mois** : trier `DimMois[NomMois]` par `DimMois[Mois]` et
   `DimMois[AnneeMois]` par `DimMois[MoisId]`, pour que les courbes
   mensuelles soient dans l'ordre chronologique.
6. **Mesures** : créer une table vide `_Mesures` (*Accueil > Entrer des
   données*), puis ajouter une à une les 21 mesures de
   `powerbi/mesures.dax` (*Nouvelle mesure*), en appliquant le format
   indiqué en commentaire (pourcentage, monnaie, entier). Commencer par
   `Effectif` : les mesures de turnover et d'ancienneté en dépendent.
7. **Pages du rapport** (suggestion) :
   - *Vue d'ensemble* : cartes Effectif, Turnover 12 mois, Taux
     d'absentéisme, Masse salariale 12 mois, Ancienneté médiane ;
     courbe de l'effectif et de l'absentéisme par mois ; segments
     Service, Contrat, Catégorie.
   - *Turnover et absences* : turnover et absentéisme par service,
     part des sorties première année, entrées et sorties par mois.
   - *Salaires* : salaire moyen et médian par catégorie, part des
     cadres, écart salarial femmes-hommes brut puis segmenté par
     catégorie pour montrer l'effet de composition.

## Version PostgreSQL

Le même modèle existe en SQL dans `sql/` :

- `sql/schema.sql` crée les sept tables avec clés primaires, clés
  étrangères, contraintes de domaine et la cohérence des absences et
  des entrées/sorties en contraintes `CHECK`, puis les index sur les
  clés étrangères.
- `sql/vues.sql` définit six vues d'analyse avec les mêmes définitions
  que les mesures DAX : évolution mensuelle, turnover par service sur
  12 mois, saisonnalité de l'absentéisme, structure des contrats,
  salaires par catégorie (part de masse salariale en fonction fenêtre)
  et écart salarial par catégorie et genre. Les médianes utilisent
  `percentile_cont`.

Après création des tables, les CSV s'importent par exemple avec
`\copy dim_mois FROM 'donnees/DimMois.csv' WITH (FORMAT csv, HEADER true)`.
Power BI peut alors se brancher sur la base plutôt que sur les fichiers.

## Scripts Python

```bash
pip install -r requirements.txt

# Régénérer les données (déterministe : même graine, mêmes CSV)
python3 scripts/generer_donnees.py

# Valider le modèle et afficher les KPI
python3 scripts/valider_et_calculer.py
python3 scripts/valider_et_calculer.py --json   # sortie JSON

# Régénérer l'aperçu visuel du README
python3 scripts/generer_apercu.py

# Lancer les tests
python3 -m pytest tests -q
```

La validation contrôle l'unicité du couple salarié-mois, l'intégrité
référentielle vers chaque dimension, les absences bornées par les jours
ouvrés, les mois consécutifs de chaque salarié et la progression de son
ancienneté.

## Structure du projet

```
AnalyseEffectifsPowerBI/
├── donnees/                  # CSV du modèle en étoile (35 mois)
│   ├── FaitsEffectifs.csv
│   ├── DimMois.csv
│   ├── DimService.csv
│   ├── DimContrat.csv
│   ├── DimCategorie.csv
│   ├── DimSite.csv
│   └── DimSalarie.csv
├── powerbi/
│   ├── mesures.dax           # 21 mesures DAX
│   └── powerquery/           # requêtes M prêtes à coller
├── sql/
│   ├── schema.sql            # schéma PostgreSQL
│   └── vues.sql              # 6 vues d'analyse
├── scripts/
│   ├── generer_donnees.py
│   ├── valider_et_calculer.py
│   └── generer_apercu.py
├── tests/                    # 17 tests (données, KPI, assets)
├── apercu/
│   └── apercu_indicateurs.png
└── .github/workflows/ci.yml
```

## Limites

- Données fictives et simulées : les effectifs, absences et salaires
  suivent des règles simples, pas l'historique réel d'une entreprise.
- Pas de conversion de CDD ou d'alternance en CDI, pas de mobilité
  interne entre services, pas de temps partiel : le contrat et le
  service d'un salarié restent fixes pendant tout son parcours.
- Les absences regroupent tous les motifs (maladie, accident, congé
  sans solde…) hors congés payés, sans distinction : un vrai pilotage
  RH sépare au moins la maladie des autres motifs.
- Le salaire est le brut mensuel hors charges patronales ; la masse
  salariale du projet n'est donc pas le coût employeur complet.
- L'écart salarial par catégorie reste une lecture simple : un vrai
  diagnostic croise aussi le service, l'ancienneté, le temps de travail
  et le poste précis.
- Pas de fichier `.pbix` versionné : le rapport se reconstruit dans
  Power BI Desktop à partir des requêtes Power Query et des mesures DAX.
