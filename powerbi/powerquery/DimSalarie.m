// Dimension salarié anonymisée : genre et tranche d'âge, aucun nom.
// Coller dans une requête vide nommée "DimSalarie".
let
    Source = Csv.Document(
        File.Contents(DossierDonnees & "\DimSalarie.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    EnTetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(EnTetes, {
        {"SalarieId", Int64.Type},
        {"Genre", type text},
        {"TrancheAge", type text}
    }),
    SansClesNulles = Table.SelectRows(Types, each [SalarieId] <> null),
    SansDoublons = Table.Distinct(SansClesNulles, {"SalarieId"})
in
    SansDoublons
