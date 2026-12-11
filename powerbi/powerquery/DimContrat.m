// Dimension contrat : CDI, CDD, alternance.
// Coller dans une requête vide nommée "DimContrat".
let
    Source = Csv.Document(
        File.Contents(DossierDonnees & "\DimContrat.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    EnTetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(EnTetes, {
        {"ContratId", Int64.Type},
        {"Contrat", type text}
    }),
    SansClesNulles = Table.SelectRows(Types, each [ContratId] <> null),
    SansDoublons = Table.Distinct(SansClesNulles, {"ContratId"})
in
    SansDoublons
