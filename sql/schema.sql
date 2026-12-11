-- Schéma PostgreSQL du modèle AnalyseEffectifsPowerBI.
-- Même modèle en étoile que les CSV du dossier donnees/ : une table de
-- faits au grain « un salarié et un mois », entourée de six dimensions.
-- Après création, importer les CSV par exemple avec :
--   \copy dim_mois FROM 'donnees/DimMois.csv' WITH (FORMAT csv, HEADER true)
-- (adapter les noms de colonnes si besoin, l'ordre est celui des CSV).

CREATE TABLE dim_mois (
    mois_id       INTEGER PRIMARY KEY,
    date_debut    DATE NOT NULL,
    annee         INTEGER NOT NULL,
    trimestre     INTEGER NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    mois          INTEGER NOT NULL CHECK (mois BETWEEN 1 AND 12),
    nom_mois      TEXT NOT NULL,
    annee_mois    TEXT NOT NULL,
    jours_ouvres  INTEGER NOT NULL CHECK (jours_ouvres > 0)
);

CREATE TABLE dim_service (
    service_id INTEGER PRIMARY KEY,
    service    TEXT NOT NULL
);

CREATE TABLE dim_contrat (
    contrat_id INTEGER PRIMARY KEY,
    contrat    TEXT NOT NULL
);

CREATE TABLE dim_categorie (
    categorie_id INTEGER PRIMARY KEY,
    categorie    TEXT NOT NULL
);

CREATE TABLE dim_site (
    site_id INTEGER PRIMARY KEY,
    site    TEXT NOT NULL
);

-- Salariés anonymisés : identifiant numérique, genre, tranche d'âge.
CREATE TABLE dim_salarie (
    salarie_id  INTEGER PRIMARY KEY,
    genre       TEXT NOT NULL CHECK (genre IN ('Femme', 'Homme')),
    tranche_age TEXT NOT NULL
);

CREATE TABLE faits_effectifs (
    mois_id         INTEGER NOT NULL REFERENCES dim_mois (mois_id),
    salarie_id      INTEGER NOT NULL REFERENCES dim_salarie (salarie_id),
    service_id      INTEGER NOT NULL REFERENCES dim_service (service_id),
    contrat_id      INTEGER NOT NULL REFERENCES dim_contrat (contrat_id),
    categorie_id    INTEGER NOT NULL REFERENCES dim_categorie (categorie_id),
    site_id         INTEGER NOT NULL REFERENCES dim_site (site_id),
    jours_ouvres    INTEGER NOT NULL CHECK (jours_ouvres > 0),
    jours_absence   INTEGER NOT NULL
                    CHECK (jours_absence >= 0
                           AND jours_absence <= jours_ouvres),
    salaire_brut    NUMERIC(10, 2) NOT NULL CHECK (salaire_brut > 0),
    entree          INTEGER NOT NULL CHECK (entree IN (0, 1)),
    sortie          INTEGER NOT NULL CHECK (sortie IN (0, 1)),
    anciennete_mois INTEGER NOT NULL CHECK (anciennete_mois >= 0),
    -- Jamais une entrée et une sortie le même mois.
    CHECK (NOT (entree = 1 AND sortie = 1)),
    PRIMARY KEY (mois_id, salarie_id)
);

CREATE INDEX idx_faits_service ON faits_effectifs (service_id);
CREATE INDEX idx_faits_contrat ON faits_effectifs (contrat_id);
CREATE INDEX idx_faits_categorie ON faits_effectifs (categorie_id);
CREATE INDEX idx_faits_site ON faits_effectifs (site_id);
CREATE INDEX idx_faits_salarie ON faits_effectifs (salarie_id);
