// Table de faits : une ligne par salarié et par mois (photographie
// mensuelle). Coller dans une requête vide nommée "FaitsEffectifs".
let
    Source = Csv.Document(
        File.Contents(DossierDonnees & "\FaitsEffectifs.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    EnTetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(EnTetes, {
        {"MoisId", Int64.Type},
        {"SalarieId", Int64.Type},
        {"ServiceId", Int64.Type},
        {"ContratId", Int64.Type},
        {"CategorieId", Int64.Type},
        {"SiteId", Int64.Type},
        {"JoursOuvres", Int64.Type},
        {"JoursAbsence", Int64.Type},
        {"SalaireBrut", type number},
        {"Entree", Int64.Type},
        {"Sortie", Int64.Type},
        {"AncienneteMois", Int64.Type}
    }),
    SansClesNulles = Table.SelectRows(Types, each [SalarieId] <> null),
    // Nettoyage : absences bornées par les jours ouvrés, salaire positif,
    // et jamais une entrée et une sortie le même mois.
    Coherentes = Table.SelectRows(SansClesNulles, each
        [JoursAbsence] >= 0
        and [JoursAbsence] <= [JoursOuvres]
        and [SalaireBrut] > 0
        and not ([Entree] = 1 and [Sortie] = 1)
    ),
    SansDoublons = Table.Distinct(Coherentes, {"MoisId", "SalarieId"})
in
    SansDoublons
