"""Writes the semantic model (TMDL) for the customer voice dashboard.

Every table loads from this repository's public GitHub URLs (Web.Contents with a fixed base URL and a
RelativePath), so the Power BI service can refresh it on a schedule without a gateway.

Run:  python build_model.py
"""
import json
import uuid
from pathlib import Path

from layout import BRANDS, SEGMENTS, THEMES

ROOT = Path(__file__).resolve().parent.parent
NAME = "Customer Voice Dashboard"
SM = ROOT / f"{NAME}.SemanticModel"
DEF = SM / "definition"
BASE_URL = "https://raw.githubusercontent.com/oak200/customer-voice-dashboard/main/"


def gid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "customer-voice/" + key))


def q(name):
    return f"'{name}'" if any(c in name for c in " ()-&/.'") else name


TMDL = {"text": "string", "int": "int64", "num": "double", "date": "dateTime", "datetime": "dateTime", "bool": "boolean"}
FMT = {"int": "#,0", "num": "0.000", "date": "d mmm yyyy", "datetime": "d mmm yyyy hh:nn"}


def column(table, name, kind, sort_by=None, hidden=False, fmt=None, summarize=False):
    tt = TMDL[kind]
    lines = [f"\tcolumn {q(name)}", f"\t\tdataType: {tt}"]
    f = fmt or FMT.get(kind)
    if f:
        lines.append(f"\t\tformatString: {f}")
    if hidden:
        lines.append("\t\tisHidden")
    lines.append(f"\t\tlineageTag: {gid(table + '.' + name)}")
    lines.append(f"\t\tsummarizeBy: {'sum' if summarize else 'none'}")
    lines.append(f"\t\tsourceColumn: {name}")
    if sort_by:
        lines.append(f"\t\tsortByColumn: {q(sort_by)}")
    lines.append("")
    lines.append("\t\tannotation SummarizationSetBy = Automatic")
    if kind == "date":
        lines += ["", "\t\tannotation UnderlyingDateTimeDataType = Date"]
    lines.append("")
    return "\n".join(lines)


def m_partition(table, m_lines):
    body = "\n".join("\t\t\t\t" + l for l in m_lines)
    return (f"\tpartition {q(table)} = m\n\t\tmode: import\n\t\tsource =\n{body}\n\n"
            f"\tannotation PBI_ResultType = Table\n")


def table_tmdl(table, cols, m, hidden=False):
    out = [f"table {q(table)}", f"\tlineageTag: {gid(table)}"]
    if hidden:
        out.append("\tisHidden")
    out.append("")
    for c in cols:
        out.append(column(table, *c))
    out.append(m_partition(table, m))
    return "\n".join(out)


def measure(name, expr, fmt=None, folder=None, hidden=False):
    expr = expr.strip("\n")
    if "\n" in expr:
        body = "\n".join("\t\t\t" + l for l in expr.split("\n"))
        out = f"\tmeasure {q(name)} =\n{body}\n"
    else:
        out = f"\tmeasure {q(name)} = {expr}\n"
    if fmt:
        out += f"\t\tformatString: {fmt}\n"
    if hidden:
        out += "\t\tisHidden\n"
    if folder:
        out += f"\t\tdisplayFolder: {folder}\n"
    out += f"\t\tlineageTag: {gid('m.' + name)}\n"
    return out + "\n"


# ---------------------------------------------------------------- Power Query
LOADER = [
    '    Opts = [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv],',
    "    Load = (path as text) as table =>",
    "        Table.PromoteHeaders(Csv.Document(Web.Contents(BaseUrl, [RelativePath = path]), Opts), [PromoteAllScalars = true]),",
    '    Months = Load("data/manifest.csv")[month],',
    '    LoadAll = (kind as text) as table => Table.Combine(List.Transform(Months, each Load("data/" & kind & "/" & _ & ".csv"))),',
]


def reviews_m():
    return ["let", *LOADER,
            '    Raw = LoadAll("reviews"),',
            '    Scores = Table.RemoveColumns(LoadAll("scores"), {"review_date"}),',
            '    Keyed = Table.AddColumn(Raw, "review_key", each (if [platform] = "App Store" then "A-" else "G-") & [review_id], type text),',
            '    Joined = Table.NestedJoin(Keyed, {"review_key"}, Scores, {"review_key"}, "s", JoinKind.LeftOuter),',
            '    Expanded = Table.ExpandTableColumn(Joined, "s", {"sentiment", "sentiment_label", "words", "long_time", "member", "leaving", "theme_count", "segment", "quote_ok"}),',
            "    Blanks = Table.ReplaceValue(Expanded, \"\", null, Replacer.ReplaceValue, Table.ColumnNames(Expanded)),",
            "    ToBool = (v) => if v = null then null else Text.Lower(v) = \"true\",",
            '    Logic = Table.TransformColumns(Blanks, {{"replied", ToBool, type logical}, {"long_time", ToBool, type logical}, {"member", ToBool, type logical}, {"leaving", ToBool, type logical}, {"quote_ok", ToBool, type logical}}),',
            '    Typed = Table.TransformColumnTypes(Logic, {{"review_date", type datetime}, {"reply_date", type datetime}, {"collected_at", type datetime}, {"rating", Int64.Type}, {"thumbs_up", Int64.Type}, {"sentiment", type number}, {"words", Int64.Type}, {"theme_count", Int64.Type}}, "en-US"),',
            '    AddDate = Table.AddColumn(Typed, "Date", each DateTime.Date([review_date]), type date),',
            '    AddStars = Table.AddColumn(AddDate, "Stars", each Text.From([rating]) & (if [rating] = 1 then " star" else " stars"), type text),',
            '    AddReply = Table.AddColumn(AddStars, "Reply Hours", each if [reply_date] = null then null else Duration.TotalHours([reply_date] - [review_date]), type number),',
            '    Renamed = Table.RenameColumns(AddReply, {{"review_key", "Review Key"}, {"platform", "Platform"}, {"brand", "Brand"}, {"review_date", "Review Date"}, {"rating", "Rating"}, {"app_version", "App Version"}, {"title", "Title"}, {"text", "Review"}, {"thumbs_up", "Thumbs Up"}, {"replied", "Replied"}, {"collected_at", "Collected At"}, {"sentiment", "Sentiment"}, {"sentiment_label", "Sentiment Label"}, {"words", "Words"}, {"long_time", "Long-time Customer"}, {"member", "Member"}, {"leaving", "Says Leaving"}, {"theme_count", "Theme Count"}, {"segment", "Segment"}, {"quote_ok", "Quotable"}}),',
            '    Kept = Table.SelectColumns(Renamed, {"Review Key", "Platform", "Brand", "Review Date", "Date", "Rating", "Stars", "App Version", "Title", "Review", "Thumbs Up", "Replied", "Reply Hours", "Collected At", "Sentiment", "Sentiment Label", "Words", "Long-time Customer", "Member", "Says Leaving", "Theme Count", "Segment", "Quotable"})',
            "in", "    Kept"]


REVIEW_COLS = [
    ("Review Key", "text", None, True), ("Platform", "text"), ("Brand", "text"),
    ("Review Date", "datetime"), ("Date", "date"), ("Rating", "int", None, False, "0"),
    ("Stars", "text", "Rating"), ("App Version", "text"), ("Title", "text"), ("Review", "text"),
    ("Thumbs Up", "int"), ("Replied", "bool"), ("Reply Hours", "num", None, False, "#,0.0"),
    ("Collected At", "datetime", None, True), ("Sentiment", "num", None, False, "+0.00;-0.00;0.00"),
    ("Sentiment Label", "text"), ("Words", "int"), ("Long-time Customer", "bool"), ("Member", "bool"),
    ("Says Leaving", "bool"), ("Theme Count", "int"), ("Segment", "text"), ("Quotable", "bool"),
]


def themes_link_m():
    return ["let", *LOADER,
            '    Raw = LoadAll("themes"),',
            '    Kept = Table.SelectColumns(Raw, {"review_key", "theme"}),',
            '    Renamed = Table.RenameColumns(Kept, {{"review_key", "Review Key"}, {"theme", "Theme"}})',
            "in", "    Renamed"]


def apps_m():
    return ["let",
            '    Opts = [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv],',
            '    Raw = Table.PromoteHeaders(Csv.Document(Web.Contents(BaseUrl, [RelativePath = "data/apps.csv"]), Opts), [PromoteAllScalars = true]),',
            '    Typed = Table.TransformColumnTypes(Raw, {{"snapshot_date", type date}, {"store_rating", type number}, {"rating_count", Int64.Type}}, "en-US"),',
            '    Renamed = Table.RenameColumns(Typed, {{"snapshot_date", "Snapshot Date"}, {"brand", "Brand"}, {"platform", "Platform"}, {"store_rating", "Headline Rating"}, {"rating_count", "Rating Count"}})',
            "in", "    Renamed"]


def static_m(cols, rows):
    head = ", ".join(f"{c} = {t}" for c, t in cols)
    body = ", ".join("{" + ", ".join(json.dumps(v) for v in r) + "}" for r in rows)
    return ["let", f"    Source = #table(type table [{head}], {{{body}}})", "in", "    Source"]


def calendar_m():
    return ["let",
            "    Start = #date(2026, 9, 1),",
            "    Finish = Date.From(DateTimeZone.FixedUtcNow()),",
            "    Dates = List.Dates(Start, Duration.Days(Finish - Start) + 1, #duration(1, 0, 0, 0)),",
            '    Base = Table.FromList(Dates, Splitter.SplitByNothing(), {"Date"}),',
            '    Typed = Table.TransformColumnTypes(Base, {{"Date", type date}}),',
            '    AddWeek = Table.AddColumn(Typed, "Week Start", each Date.StartOfWeek([Date], Day.Monday), type date),',
            '    AddMonth = Table.AddColumn(AddWeek, "Month", each Date.StartOfMonth([Date]), type date),',
            '    AddLabel = Table.AddColumn(AddMonth, "Month Label", each Date.ToText([Date], "MMM yyyy", "en-US"), type text),',
            '    AddSort = Table.AddColumn(AddLabel, "Month Sort", each Date.Year([Date]) * 100 + Date.Month([Date]), Int64.Type)',
            "in", "    AddSort"]


# ---------------------------------------------------------------- measures
CTX_LIST = """IF(ISFILTERED({col}), CONCATENATEX(VALUES({col}), {col}, ", ", {col}, ASC), "{all}")"""


def measures():
    R = "'Reviews'"
    out = [
        measure("Review Count", f"COUNTROWS({R})", "#,0", "Reviews"),
        measure("Avg Stars", f"AVERAGE({R}[Rating])", "0.00", "Reviews"),
        measure("Negative Share", f"DIVIDE(CALCULATE([Review Count], {R}[Rating] <= 2), [Review Count])", "0%", "Reviews"),
        measure("Positive Share", f"DIVIDE(CALCULATE([Review Count], {R}[Rating] >= 4), [Review Count])", "0%", "Reviews"),
        measure("Avg Sentiment", f"AVERAGE({R}[Sentiment])", "+0.00;-0.00;0.00", "Reviews"),
        measure("Leaving Share", f"DIVIDE(CALCULATE([Review Count], {R}[Says Leaving] = TRUE()), [Review Count])", "0.0%", "Reviews"),
        measure("Member Share", f"DIVIDE(CALCULATE([Review Count], {R}[Member] = TRUE()), [Review Count])", "0.0%", "Reviews"),
        measure("Long-time Share", f"DIVIDE(CALCULATE([Review Count], {R}[Long-time Customer] = TRUE()), [Review Count])", "0.0%", "Reviews"),
        measure("Play Reviews", f"CALCULATE([Review Count], {R}[Platform] = \"Google Play\")", "#,0", "Replies"),
        measure("Reply Rate", f"""VAR AllPlay = [Play Reviews]
VAR Answered = CALCULATE([Play Reviews], {R}[Replied] = TRUE()) + 0
RETURN
    IF(AllPlay > 0, DIVIDE(Answered, AllPlay))""", "0.0%", "Replies"),
        measure("Median Reply Hours", f"MEDIAN({R}[Reply Hours])", "#,0.0", "Replies"),
        measure("Store Rating", """VAR LatestDay = CALCULATE(MAX('Apps'[Snapshot Date]), ALL('Apps'[Snapshot Date]))
RETURN
    CALCULATE(
        DIVIDE(SUMX('Apps', 'Apps'[Headline Rating] * 'Apps'[Rating Count]), SUM('Apps'[Rating Count])),
        'Apps'[Snapshot Date] = LatestDay
    )""", "0.00", "Store"),
        measure("Rating Gap", "[Store Rating] - [Avg Stars]", "0.00", "Store"),
        measure("Theme Reviews", "DISTINCTCOUNT('Review Themes'[Review Key])", "#,0", "Themes"),
        measure("Theme Share", "DIVIDE([Theme Reviews], CALCULATE([Review Count], REMOVEFILTERS('Themes')))", "0%", "Themes"),
        measure("Segment Share", "DIVIDE([Review Count], CALCULATE([Review Count], REMOVEFILTERS('Segments')))", "0%", "Segments"),
        measure("Top Theme", """VAR Ranked = TOPN(1, FILTER(ALL('Themes'[Theme]), [Theme Reviews] > 0), [Theme Reviews], DESC)
RETURN
    MAXX(Ranked, 'Themes'[Theme])""", None, "Segments"),
        measure("Example Quote", f"""VAR Best = TOPN(1, FILTER({R}, {R}[Quotable] = TRUE()), {R}[Thumbs Up], DESC, {R}[Review Date], DESC)
VAR Quote = MAXX(Best, {R}[Review])
RETURN
    IF(ISBLANK(Quote), "No quotable review for this selection.", UNICHAR(8220) & Quote & UNICHAR(8221))""", None, "Segments"),
        measure("Quote Source", f"""VAR Best = TOPN(1, FILTER({R}, {R}[Quotable] = TRUE()), {R}[Thumbs Up], DESC, {R}[Review Date], DESC)
RETURN
    MAXX(
        Best,
        {R}[Brand] & "  ·  " & {R}[Stars] & "  ·  " & {R}[Platform] & "  ·  " & FORMAT({R}[Date], "d mmm yyyy")
            & IF({R}[Thumbs Up] > 0, "  ·  " & {R}[Thumbs Up] & " found it helpful", "")
    )""", None, "Segments"),
        measure("Last Refreshed", f"""VAR T = CALCULATE(MAX({R}[Collected At]), REMOVEFILTERS())
RETURN
    "Refreshed " & FORMAT(T, "d mmm yyyy, hh:nn") & " UTC\"""", None, "Page text"),
        measure("Page Context", f"""VAR BrandText = {CTX_LIST.format(col="'Brands'[Brand]", all="All brands")}
VAR StoreText = {CTX_LIST.format(col="'Platforms'[Platform]", all="both stores")}
VAR FirstDay = MIN({R}[Date])
VAR LastDay = MAX({R}[Date])
VAR Span = IF(ISBLANK(FirstDay), "no reviews", FORMAT(FirstDay, "d mmm") & " to " & FORMAT(LastDay, "d mmm yyyy"))
RETURN
    BrandText & "   ·   " & StoreText & "   ·   " & Span & "   ·   " & [Last Refreshed]""", None, "Page text"),
    ]
    # KPI tile subtext
    out += [
        measure("Listed Text", 'FORMAT(CALCULATE([Review Count], \'Reviews\'[Quotable] = TRUE()), "#,0") & " reviews listed"', None, "Page text"),
        measure("Review Count Sub", '"Since " & FORMAT(MIN(\'Reviews\'[Date]), "d mmm yyyy")', None, "Page text"),
        measure("Avg Stars Sub", '"Sentiment score " & FORMAT([Avg Sentiment], "+0.00;-0.00")', None, "Page text"),
        measure("Store Rating Sub", '"Gap of " & FORMAT([Rating Gap], "0.0") & " stars to written reviews"', None, "Page text"),
        measure("Negative Share Sub", 'FORMAT([Positive Share], "0%") & " give 4 or 5 stars"', None, "Page text"),
        measure("Leaving Share Sub", 'FORMAT(CALCULATE([Review Count], \'Reviews\'[Says Leaving] = TRUE()), "#,0") & " reviews"', None, "Page text"),
    ]
    # insights (calculated on all data)
    MEM = '"Members who feel short-changed"'
    out += [
        measure("Min Store Rating", "MINX(VALUES('Brands'[Brand]), [Store Rating])", "0.0", "Insights"),
        measure("Max Store Rating", "MAXX(VALUES('Brands'[Brand]), [Store Rating])", "0.0", "Insights"),
        measure("Insight 1 Value", 'FORMAT([Store Rating], "0.0") & " in the store, " & FORMAT([Avg Stars], "0.0") & " in reviews"', None, "Insights"),
        measure("Insight 1 Text", '"Every app shows a headline rating between " & FORMAT([Min Store Rating], "0.0") & " and " & FORMAT([Max Store Rating], "0.0") & ". Written reviews average " & FORMAT([Avg Stars], "0.0") & " stars, and " & FORMAT([Negative Share], "0%") & " give 1 or 2. Happy customers tap five stars and move on; unhappy ones write. The written reviews are where the problems are."', None, "Insights"),
        measure("Top Reply Brand", "MAXX(TOPN(1, VALUES('Brands'[Brand]), [Reply Rate], DESC), 'Brands'[Brand])", None, "Insights"),
        measure("Top Reply Rate", "VAR B = [Top Reply Brand]\nRETURN\n    CALCULATE([Reply Rate], 'Brands'[Brand] = B)", "0%", "Insights"),
        measure("Other Reply Rate", "VAR B = [Top Reply Brand]\nRETURN\n    CALCULATE([Reply Rate], 'Brands'[Brand] <> B)", "0.0%", "Insights"),
        measure("Insight 2 Value", 'FORMAT(1 - [Reply Rate], "0%") & " get no reply"', None, "Insights"),
        measure("Insight 2 Text", '"On Google Play, " & [Top Reply Brand] & " replies to " & FORMAT([Top Reply Rate], "0%") & " of its reviews. The other three together reply to " & FORMAT([Other Reply Rate], "0.0%") & ". A reply to a 1-star review is a free chance to win back a customer, and other shoppers read it too."', None, "Insights"),
        measure("Members Leaving", f"CALCULATE([Leaving Share], 'Segments'[Segment] = {MEM})", "0%", "Insights"),
        measure("Others Leaving", f"CALCULATE([Leaving Share], 'Reviews'[Rating] <= 2, 'Segments'[Segment] <> {MEM})", "0%", "Insights"),
        measure("Members Long-time", f"CALCULATE([Long-time Share], 'Segments'[Segment] = {MEM})", "0%", "Insights"),
        measure("Others Long-time", f"CALCULATE([Long-time Share], 'Reviews'[Rating] <= 2, 'Segments'[Segment] <> {MEM})", "0%", "Insights"),
        measure("Insight 3 Value", 'FORMAT(DIVIDE([Members Leaving], [Others Leaving]), "0.0") & "x as likely to leave"', None, "Insights"),
        measure("Insight 3 Text", '"Unhappy members of DashPass, Uber One, Instacart+ and Grubhub+ talk about deleting the app or switching in " & FORMAT([Members Leaving], "0%") & " of their reviews, against " & FORMAT([Others Leaving], "0%") & " for other complaints. " & FORMAT([Members Long-time], "0%") & " say they have been customers for years (" & FORMAT([Others Long-time], "0%") & " for others). These are the customers worth the most, and the easiest to lose."', None, "Insights"),
    ]
    return out


def kpi_table():
    out = ["table KPI", f"\tlineageTag: {gid('KPI')}", ""]
    out += measures()
    out.append(column("KPI", "Value", "text", hidden=True))
    out.append(m_partition("KPI", ["let", '    Source = #table(type table [Value = text], {})', "in", "    Source"]))
    return "\n".join(out)


RELS = [  # from (many), to (one), both directions?
    ("Reviews", "Date", "Calendar", "Date", False),
    ("Reviews", "Brand", "Brands", "Brand", False),
    ("Reviews", "Platform", "Platforms", "Platform", False),
    ("Reviews", "Segment", "Segments", "Segment", False),
    ("Review Themes", "Review Key", "Reviews", "Review Key", True),
    ("Review Themes", "Theme", "Themes", "Theme", False),
    ("Apps", "Brand", "Brands", "Brand", False),
    ("Apps", "Platform", "Platforms", "Platform", False),
]


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def main():
    tables = {
        "Reviews": table_tmdl("Reviews", REVIEW_COLS, reviews_m()),
        "Review Themes": table_tmdl("Review Themes", [("Review Key", "text"), ("Theme", "text")], themes_link_m(), hidden=False),
        "Apps": table_tmdl("Apps", [("Snapshot Date", "date"), ("Brand", "text"), ("Platform", "text"),
                                    ("Headline Rating", "num", None, False, "0.00"), ("Rating Count", "int")], apps_m()),
        "Brands": table_tmdl("Brands", [("Brand", "text", "Brand Order"), ("Brand Order", "int", None, True, "0"),
                                        ("Brand Colour", "text", None, True)],
                             static_m([("Brand", "text"), ("#\"Brand Order\"", "Int64.Type"), ("#\"Brand Colour\"", "text")],
                                      [(b, i + 1, c) for i, (b, c) in enumerate(BRANDS)])),
        "Platforms": table_tmdl("Platforms", [("Platform", "text")],
                                static_m([("Platform", "text")], [("App Store",), ("Google Play",)])),
        "Themes": table_tmdl("Themes", [("Theme", "text", "Theme Order"), ("Theme Order", "int", None, True, "0")],
                             static_m([("Theme", "text"), ("#\"Theme Order\"", "Int64.Type")],
                                      [(t, i + 1) for i, t in enumerate(THEMES)])),
        "Segments": table_tmdl("Segments", [("Segment", "text", "Segment Order"), ("Segment Order", "int", None, True, "0"),
                                            ("Description", "text")],
                               static_m([("Segment", "text"), ("#\"Segment Order\"", "Int64.Type"), ("Description", "text")],
                                        [(s, i + 1, d) for i, (s, d) in enumerate(SEGMENTS)])),
        "Calendar": table_tmdl("Calendar", [("Date", "date"), ("Week Start", "date", None, False, "d mmm"),
                                            ("Month", "date", None, False, "mmm yyyy"),
                                            ("Month Label", "text", "Month Sort"), ("Month Sort", "int", None, True, "0")],
                               calendar_m()),
    }
    write(SM / ".platform", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": gid("semantic-model")}}, indent=2))
    write(SM / "definition.pbism", json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {}}, indent=2))
    write(DEF / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n\n")
    names = list(tables) + ["KPI"]
    refs = "\n".join(f"ref table {q(t)}" for t in names)
    write(DEF / "model.tmdl", f"""model Model
\tculture: en-US
\tdefaultPowerBIDataSourceVersion: powerBI_V3
\tsourceQueryCulture: en-US
\tdataAccessOptions
\t\tlegacyRedirects
\t\treturnErrorValuesAsNull

annotation PBI_QueryOrder = {json.dumps(["BaseUrl"] + names)}

annotation __PBI_TimeIntelligenceEnabled = 0

annotation PBI_ProTooling = ["DevMode"]

{refs}

""")
    write(DEF / "expressions.tmdl", f"""expression BaseUrl = "{BASE_URL}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
\tlineageTag: {gid('BaseUrl')}

\tannotation PBI_NavigationStepName = Navigation

\tannotation PBI_ResultType = Text

""")
    rels = []
    for ft, fc, tt, tc, both in RELS:
        r = f"relationship {gid('rel.' + ft + fc + tt)}\n"
        if both:
            r += "\tcrossFilteringBehavior: bothDirections\n"
        r += f"\tfromColumn: {q(ft)}.{q(fc)}\n\ttoColumn: {q(tt)}.{q(tc)}\n"
        rels.append(r)
    write(DEF / "relationships.tmdl", "\n".join(rels) + "\n")
    tdir = DEF / "tables"
    for old in tdir.glob("*.tmdl") if tdir.exists() else []:
        old.unlink()
    for t, text in tables.items():
        write(tdir / f"{t}.tmdl", text)
    write(tdir / "KPI.tmdl", kpi_table())
    print("model:", ", ".join(names))


if __name__ == "__main__":
    main()
