-- Vues d'analyse PostgreSQL, avec les mêmes définitions que les
-- mesures DAX et le script Python : effectif = photographie du mois
-- (jamais la somme des mois), absentéisme = absences / jours ouvrés,
-- turnover 12 mois = sorties des 12 derniers mois / effectif mensuel
-- moyen de la même période.

-- Évolution mensuelle : effectif, entrées, sorties, absentéisme,
-- masse salariale et salaire moyen, mois par mois.
CREATE VIEW vue_mensuelle AS
SELECT
    m.annee_mois,
    COUNT(*) AS effectif,
    SUM(f.entree) AS entrees,
    SUM(f.sortie) AS sorties,
    SUM(f.entree) - SUM(f.sortie) AS solde_net,
    ROUND(SUM(f.jours_absence)::numeric / SUM(f.jours_ouvres), 4)
        AS taux_absenteisme,
    SUM(f.salaire_brut) AS masse_salariale,
    ROUND(AVG(f.salaire_brut), 2) AS salaire_moyen,
    ROUND((percentile_cont(0.5) WITHIN GROUP
           (ORDER BY f.salaire_brut))::numeric, 2) AS salaire_median
FROM faits_effectifs f
JOIN dim_mois m ON m.mois_id = f.mois_id
GROUP BY m.annee_mois, m.mois_id
ORDER BY m.mois_id;

-- Turnover et absentéisme par service sur les 12 derniers mois.
-- L'effectif moyen est calculé mois par mois avant d'être moyenné :
-- c'est le dénominateur du turnover.
CREATE VIEW vue_turnover_par_service AS
WITH douze_mois AS (
    SELECT * FROM faits_effectifs
    WHERE mois_id > (SELECT MAX(mois_id) FROM dim_mois) - 12
),
effectifs AS (
    SELECT service_id, mois_id, COUNT(*) AS effectif_mois
    FROM douze_mois
    GROUP BY service_id, mois_id
),
moyennes AS (
    SELECT service_id, AVG(effectif_mois) AS effectif_moyen
    FROM effectifs
    GROUP BY service_id
),
flux AS (
    SELECT
        service_id,
        SUM(entree) AS entrees,
        SUM(sortie) AS sorties,
        SUM(jours_absence) AS jours_absence,
        SUM(jours_ouvres) AS jours_ouvres,
        AVG(salaire_brut) AS salaire_moyen
    FROM douze_mois
    GROUP BY service_id
)
SELECT
    s.service,
    (SELECT COUNT(*) FROM douze_mois d
     WHERE d.service_id = s.service_id
       AND d.mois_id = (SELECT MAX(mois_id) FROM dim_mois)) AS effectif,
    ROUND(m.effectif_moyen, 1) AS effectif_moyen,
    f.entrees,
    f.sorties,
    ROUND(f.sorties::numeric / m.effectif_moyen, 4) AS turnover_12_mois,
    ROUND(f.jours_absence::numeric / f.jours_ouvres, 4)
        AS taux_absenteisme,
    ROUND(f.salaire_moyen, 2) AS salaire_moyen
FROM flux f
JOIN dim_service s ON s.service_id = f.service_id
JOIN moyennes m ON m.service_id = f.service_id
ORDER BY turnover_12_mois DESC;

-- Absentéisme par service et par mois calendaire : la saisonnalité
-- (épidémies hivernales, creux d'été) se lit en colonnes de mois.
CREATE VIEW vue_absenteisme_saison AS
SELECT
    m.mois,
    m.nom_mois,
    ROUND(SUM(f.jours_absence)::numeric / SUM(f.jours_ouvres), 4)
        AS taux_absenteisme
FROM faits_effectifs f
JOIN dim_mois m ON m.mois_id = f.mois_id
GROUP BY m.mois, m.nom_mois
ORDER BY m.mois;

-- Structure des contrats au dernier mois : part de chaque contrat
-- dans l'effectif (photographie, pas somme des mois).
CREATE VIEW vue_structure_contrats AS
SELECT
    c.contrat,
    COUNT(*) AS effectif,
    ROUND(COUNT(*)::numeric
          / SUM(COUNT(*)) OVER (), 4) AS part_effectif,
    ROUND(AVG(f.salaire_brut), 2) AS salaire_moyen,
    ROUND((percentile_cont(0.5) WITHIN GROUP
           (ORDER BY f.anciennete_mois))::numeric / 12, 1)
        AS anciennete_mediane_ans
FROM faits_effectifs f
JOIN dim_contrat c ON c.contrat_id = f.contrat_id
WHERE f.mois_id = (SELECT MAX(mois_id) FROM dim_mois)
GROUP BY c.contrat
ORDER BY effectif DESC;

-- Salaires par catégorie au dernier mois, avec la part de chaque
-- catégorie dans la masse salariale du mois (fonction fenêtre).
CREATE VIEW vue_salaires_par_categorie AS
SELECT
    cat.categorie,
    COUNT(*) AS effectif,
    ROUND(AVG(f.salaire_brut), 2) AS salaire_moyen,
    ROUND((percentile_cont(0.5) WITHIN GROUP
           (ORDER BY f.salaire_brut))::numeric, 2) AS salaire_median,
    ROUND(SUM(f.salaire_brut)
          / SUM(SUM(f.salaire_brut)) OVER (), 4) AS part_masse_salariale
FROM faits_effectifs f
JOIN dim_categorie cat ON cat.categorie_id = f.categorie_id
WHERE f.mois_id = (SELECT MAX(mois_id) FROM dim_mois)
GROUP BY cat.categorie
ORDER BY salaire_moyen DESC;

-- Écart salarial femmes / hommes au dernier mois, brut et par
-- catégorie : les deux lectures ne racontent pas la même histoire,
-- parce que la composition des effectifs diffère.
CREATE VIEW vue_ecart_salarial AS
SELECT
    cat.categorie,
    sal.genre,
    COUNT(*) AS effectif,
    ROUND(AVG(f.salaire_brut), 2) AS salaire_moyen
FROM faits_effectifs f
JOIN dim_categorie cat ON cat.categorie_id = f.categorie_id
JOIN dim_salarie sal ON sal.salarie_id = f.salarie_id
WHERE f.mois_id = (SELECT MAX(mois_id) FROM dim_mois)
GROUP BY cat.categorie, sal.genre
ORDER BY cat.categorie, sal.genre;
