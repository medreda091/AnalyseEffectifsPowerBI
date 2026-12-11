// Dimension site : siège, entrepôt, usine.
// Coller dans une requête vide nommée "DimSite".
let
    Source = Csv.Document(
        File.Contents(DossierDonnees & "\DimSite.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    EnTetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(EnTetes, {
        {"SiteId", Int64.Type},
        {"Site", type text}
    }),
    SansClesNulles = Table.SelectRows(Types, each [SiteId] <> null),
    SansDoublons = Table.Distinct(SansClesNulles, {"SiteId"})
in
    SansDoublons
