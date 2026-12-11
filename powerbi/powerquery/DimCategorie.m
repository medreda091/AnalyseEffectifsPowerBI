// Dimension catégorie socioprofessionnelle.
// Coller dans une requête vide nommée "DimCategorie".
let
    Source = Csv.Document(
        File.Contents(DossierDonnees & "\DimCategorie.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    EnTetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(EnTetes, {
        {"CategorieId", Int64.Type},
        {"Categorie", type text}
    }),
    SansClesNulles = Table.SelectRows(Types, each [CategorieId] <> null),
    SansDoublons = Table.Distinct(SansClesNulles, {"CategorieId"})
in
    SansDoublons
