// Dimension service : les six services de NovaMaison.
// Coller dans une requête vide nommée "DimService".
let
    Source = Csv.Document(
        File.Contents(DossierDonnees & "\DimService.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    EnTetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(EnTetes, {
        {"ServiceId", Int64.Type},
        {"Service", type text}
    }),
    SansClesNulles = Table.SelectRows(Types, each [ServiceId] <> null),
    SansDoublons = Table.Distinct(SansClesNulles, {"ServiceId"})
in
    SansDoublons
