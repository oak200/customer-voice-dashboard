"""Writes the report (PBIR) for the customer voice dashboard: 6 pages, theme, tabs and visuals.

Run after build_model.py and make_background.py:  python build_report.py
"""
import hashlib
import json
import shutil
from pathlib import Path

from layout import *  # noqa: F401,F403

ROOT = Path(__file__).resolve().parent.parent
NAME = "Customer Voice Dashboard"
REP = ROOT / f"{NAME}.Report"
DEF = REP / "definition"
RES = REP / "StaticResources" / "RegisteredResources"
THEME = "CustomerVoiceTheme.json"
VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"

SEGMENT_COLOURS = {
    "Happy customers": "#2E8B57", "Mixed feelings": "#B5C0D0", "Chasing a refund": "#E4572E",
    "Let down by the delivery": "#9E2A2B", "Priced out": "#F2C14E", "Members who feel short-changed": "#6A4C93",
    "Fighting the app": "#3F88C5", "Other complaints": "#8C93A3",
}


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")


def vid(key):
    return hashlib.md5(key.encode()).hexdigest()[:20]


# ---------------------------------------------------------------- expression helpers
def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def s(v):
    return lit(f"'{v}'")


def b(v):
    return lit("true" if v else "false")


def n(v, suffix="D"):
    return lit(f"{v}{suffix}")


def colour(c):
    return {"solid": {"color": lit(f"'{c}'")}}


def P(**kw):
    return [{"properties": kw}]


def col(t, c):
    return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}


def mea(m):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "KPI"}}, "Property": m}}


def proj(field, active=False, name=None):
    inner_ = next(iter(field.values()))
    ent = inner_["Expression"]["SourceRef"]["Entity"]
    prop = inner_["Property"]
    out = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if active:
        out["active"] = True
    if name:
        out["displayName"] = name
    return out


def container_objects(header=False):
    off = P(show=b(False))
    return {"background": off, "border": off, "title": off, "dropShadow": off, "visualHeader": P(show=b(header))}


def vc(page, key, x, y, w, h, z, visual, filters=None):
    name = vid(page + "/" + key)
    obj = {"$schema": VC, "name": name,
           "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
           "visual": visual}
    if filters:
        obj["filterConfig"] = {"filters": filters}
    return name, obj


# ---------------------------------------------------------------- visual builders
def card(measure, size, font="Segoe UI Semibold", fixed=TEXT, wrap=False):
    objects = {
        "labels": P(fontSize=n(size), color=colour(fixed), fontFamily=s(font), labelDisplayUnits=n(1)),
        "categoryLabels": P(show=b(False)),
    }
    if wrap:
        objects["wordWrap"] = P(show=b(True))
    return {"visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj(mea(measure))]}}},
            "objects": objects, "visualContainerObjects": container_objects(), "drillFilterOtherVisuals": True}


def slicer(field, dropdown, single=False, sync=None):
    objects = {
        "data": P(mode=s("Dropdown" if dropdown else "Basic")),
        "general": P(orientation=n(0 if dropdown else 1), selfFilterEnabled=b(False)),
        "selection": P(singleSelect=b(single), strictSingleSelect=b(single), selectAllCheckboxEnabled=b(False)),
        "header": P(show=b(False)),
        "items": P(fontColor=colour(TEXT), background=colour(PANEL), textSize=n(9),
                   fontFamily=s("Segoe UI Semibold"), outlineStyle=n(0), padding=n(4)),
    }
    v = {"visualType": "slicer",
         "query": {"queryState": {"Values": {"projections": [proj(field, active=True)]}}},
         "objects": objects, "visualContainerObjects": container_objects(), "drillFilterOtherVisuals": True}
    if sync:
        v["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
    return v


def tab_button(label, target_page, active):
    fill = HERO if active else PANEL
    fg = "#FFFFFF" if active else TEXT
    objects = {
        "icon": [{"properties": {"show": b(False)}}],
        "text": [{"properties": {"show": b(True)}},
                 {"properties": {"text": s(label), "horizontalAlignment": s("center"), "fontColor": colour(fg),
                                 "fontSize": n(9), "fontFamily": s("Segoe UI Semibold"), "bold": b(False)},
                  "selector": {"id": "default"}}],
        "shape": [{"properties": {"tileShape": s("rectangleRoundedByPixel"), "rectangleRoundedCurve": n(14, "L")},
                   "selector": {"id": "default"}}],
        "fill": [{"properties": {"show": b(True)}},
                 {"properties": {"fillColor": colour(fill), "transparency": n(0)}, "selector": {"id": "default"}}],
        "outline": [{"properties": {"show": b(not active)}},
                    {"properties": {"lineColor": colour(LINE), "weight": n(1)}, "selector": {"id": "default"}}],
    }
    return {"visualType": "actionButton", "objects": objects,
            "visualContainerObjects": {
                "visualLink": P(show=b(True), type=s("PageNavigation"), navigationSection=s(target_page)),
                "border": P(show=b(False))},
            "drillFilterOtherVisuals": True}


def axis_objects(cat=True, val=False, grid=False, cat_size=9, inner_padding=None, margin=None, scalar=False,
                 vmin=None, vmax=None):
    ca = dict(show=b(cat), showAxisTitle=b(False), labelColor=colour(TEXT), fontSize=n(cat_size),
              fontFamily=s("Segoe UI"))
    if margin is not None:
        ca["maxMarginFactor"] = n(margin, "L")
    if scalar:
        ca["axisType"] = s("Scalar")
    if inner_padding is not None:
        ca["innerPadding"] = n(inner_padding, "L")
    va = dict(show=b(val), showAxisTitle=b(False), gridlineShow=b(grid), labelColor=colour(MUTED),
              fontSize=n(8), fontFamily=s("Segoe UI"))
    if grid:
        va["gridlineColor"] = colour(LINE)
    if vmin is not None:
        va["start"] = n(vmin)
    if vmax is not None:
        va["end"] = n(vmax)
    return {"categoryAxis": P(**ca), "valueAxis": P(**va)}


def labels_obj(show=True, size=9, units=0, precision=None):
    kw = dict(show=b(show), color=colour(MUTED), fontSize=n(size), fontFamily=s("Segoe UI"),
              enableBackground=b(False), labelDisplayUnits=n(units))
    if precision is not None:
        kw["labelPrecision"] = n(precision, "L")
    return P(**kw)


def legend_obj(show=True, pos="TopLeft"):
    return P(show=b(show), position=s(pos), labelColor=colour(MUTED), fontSize=n(9), fontFamily=s("Segoe UI"),
             showTitle=b(False))


def fill_rules(default, highlights=(), series=None):
    """default colour; highlights = [(column field, value, colour)]; series = [(queryRef, colour)]"""
    rules = [{"properties": {"fill": colour(default)}}]
    for field, value, c in highlights:
        rules.append({"properties": {"fill": colour(c)},
                      "selector": {"data": [{"scopeId": {"Comparison": {
                          "ComparisonKind": 0, "Left": field, "Right": {"Literal": {"Value": f"'{value}'"}}}}}]}})
    for ref, c in series or []:
        rules.append({"properties": {"fill": colour(c)}, "selector": {"metadata": ref}})
    return rules


def chart(vtype, roles, objects, sort=None, header=True):
    q = {"queryState": {r: {"projections": p} for r, p in roles.items()}}
    if sort:
        q["sortDefinition"] = {"sort": [{"field": f, "direction": d} for f, d in sort]}
    return {"visualType": vtype, "query": q, "objects": objects,
            "visualContainerObjects": container_objects(header=header), "drillFilterOtherVisuals": True}


def grid_objects(size=9.5, pad=6, wrap=False):
    return {
        "columnHeaders": P(fontColor=colour("#FFFFFF"), backColor=colour(HERO), fontFamily=s("Segoe UI Semibold"),
                           fontSize=n(size - 0.5), wordWrap=b(True), alignment=s("Center")),
        "values": P(fontColorPrimary=colour(TEXT), backColorPrimary=colour(PANEL), fontColorSecondary=colour(TEXT),
                    backColorSecondary=colour("#F6F8FB"), fontFamily=s("Segoe UI"), fontSize=n(size),
                    wordWrap=b(wrap)),
        "total": P(fontColor=colour(TEXT), backColor=colour(PALE), fontFamily=s("Segoe UI Semibold"),
                   fontSize=n(size)),
        "grid": P(gridHorizontal=b(wrap), gridHorizontalColor=colour(LINE), gridVertical=b(False),
                  rowPadding=n(pad), outlineColor=colour(LINE)),
    }


def table(projections, size=9.5, pad=6, wrap=False, widths=None, totals=False, sort=None):
    objects = grid_objects(size, pad, wrap)
    if not totals:
        objects["total"] = P(totals=b(False))
    if widths:
        objects["columnWidth"] = [{"properties": {"value": n(w)}, "selector": {"metadata": ref}} for ref, w in widths]
    return chart("tableEx", {"Values": projections}, objects, sort=sort)


def matrix(rows, cols, values, size=8.5, pad=2):
    objects = grid_objects(size, pad)
    objects["rowHeaders"] = P(fontColor=colour(TEXT), backColor=colour(PANEL), fontFamily=s("Segoe UI"),
                              fontSize=n(size))
    objects["subTotals"] = P(rowSubtotals=b(False), columnSubtotals=b(False))
    return chart("pivotTable", {"Rows": rows, "Columns": cols, "Values": values}, objects)


def bool_filter(key, table_name, column, value=True):
    return [{
        "name": "F" + vid(key)[:12], "field": col(table_name, column), "type": "Categorical",
        "filter": {"Version": 2, "From": [{"Name": "r", "Entity": table_name, "Type": 0}],
                   "Where": [{"Condition": {"In": {
                       "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "r"}}, "Property": column}}],
                       "Values": [[{"Literal": {"Value": "true" if value else "false"}}]]}}}]}}]


# ---------------------------------------------------------------- pages
BRAND = col("Brands", "Brand")
SEGMENT = col("Segments", "Segment")
THEME_COL = col("Themes", "Theme")
BRAND_FILLS = [(BRAND, name, c) for name, c in BRANDS]


def common(page_key, visuals):
    for i, (k, pid, label, _) in enumerate(PAGES):
        x = TAB_X0 + i * (TAB_W + TAB_GAP)
        visuals.append(vc(page_key, "tab-" + k, x, TAB_Y, TAB_W, TAB_H, 9000 + i, tab_button(label, pid, k == page_key)))


def controls(pk, v):
    (bx, _, bw), (px, _, pw), (mx, _, mw) = CONTROLS
    v.append(vc(pk, "brand-slicer", bx, CTRL_Y, bw, 30, 700, slicer(BRAND, True, sync="Brand")))
    v.append(vc(pk, "platform-slicer", px, CTRL_Y - 2, pw, 34, 710,
                slicer(col("Platforms", "Platform"), False, sync="Platform")))
    v.append(vc(pk, "month-slicer", mx, CTRL_Y, mw, 30, 720, slicer(col("Calendar", "Month Label"), True, sync="Month")))
    x, y, w, h = CONTEXT_BOX
    v.append(vc(pk, "context", x + 10, y + 2, w - 20, h - 4, 800, card("Page Context", 9, "Segoe UI", fixed=TEXT)))


def panel_box(pk, key):
    return next(p for p in PANELS[pk] if p[0] == key)


def overview_page():
    pk, v = "overview", []
    common(pk, v)
    controls(pk, v)
    for i, (m, _, _) in enumerate(KPIS):
        x = kpi_x(i)
        v.append(vc(pk, f"kpi-{m}", x + 8, KPI_Y + 52, KPI_W - 16, 36, 1000 + i,
                    card(m, 22, fixed=ACCENT if m == "Negative Share" else TEXT)))
        v.append(vc(pk, f"kpi-{m}-sub", x + 8, KPI_Y + 86, KPI_W - 16, 22, 1100 + i,
                    card(f"{m} Sub", 8.5, "Segoe UI", fixed=MUTED)))

    x, y, w, h = inner(panel_box(pk, "weekly"))
    week = col("Calendar", "Week Start")
    obj = {**axis_objects(cat=True, val=True, grid=True, cat_size=8, scalar=True, vmin=1, vmax=5),
           "labels": labels_obj(False), "legend": legend_obj(True, "TopRight"),
           "dataPoint": fill_rules(HERO, BRAND_FILLS),
           "lineStyles": P(strokeWidth=n(3, "L"), showMarker=b(True), markerSize=n(4))}
    v.append(vc(pk, "weekly", x, y, w, h, 2000, chart(
        "lineChart", {"Category": [proj(week, True)], "Series": [proj(BRAND)], "Y": [proj(mea("Avg Stars"))]},
        obj, sort=[(week, "Ascending")])))

    x, y, w, h = inner(panel_box(pk, "brands"))
    v.append(vc(pk, "brand-table", x + 4, y + 2, w - 8, 150, 2100, table(
        [proj(BRAND), proj(mea("Review Count"), name="Reviews"), proj(mea("Avg Stars"), name="Avg stars"),
         proj(mea("Store Rating"), name="Store rating"), proj(mea("Negative Share"), name="1-2 stars"),
         proj(mea("Reply Rate"), name="Replied to")], size=9, pad=5)))
    obj = {**axis_objects(inner_padding=25, cat_size=9, val=False), "labels": labels_obj(True, 9, precision=1),
           "legend": legend_obj(True, "TopRight"),
           "dataPoint": fill_rules(HERO, series=[("KPI.Store Rating", SOFT), ("KPI.Avg Stars", ACCENT)])}
    v.append(vc(pk, "brand-gap", x, y + 160, w, h - 160, 2200, chart(
        "clusteredColumnChart", {"Category": [proj(BRAND, True)],
                                 "Y": [proj(mea("Store Rating"), name="Store rating"),
                                       proj(mea("Avg Stars"), name="Written reviews")]},
        obj, sort=[(BRAND, "Ascending")])))
    return v


def themes_page():
    pk, v = "themes", []
    common(pk, v)
    controls(pk, v)
    x, y, w, h = inner(panel_box(pk, "share"))
    obj = {**axis_objects(inner_padding=30, cat_size=9, margin=50), "labels": labels_obj(True, 9),
           "legend": legend_obj(False), "dataPoint": fill_rules(HERO, [(THEME_COL, "Easy and convenient", UP)])}
    v.append(vc(pk, "share", x, y, w, h, 2000, chart(
        "barChart", {"Category": [proj(THEME_COL, True)], "Y": [proj(mea("Theme Share"))]}, obj,
        sort=[(mea("Theme Share"), "Descending")])))

    x, y, w, h = inner(panel_box(pk, "stars"))
    obj = {**axis_objects(inner_padding=30, cat_size=9, margin=50), "labels": labels_obj(True, 9, precision=1),
           "legend": legend_obj(False), "dataPoint": fill_rules(ACCENT, [(THEME_COL, "Easy and convenient", UP)])}
    v.append(vc(pk, "stars", x, y, w, h, 2100, chart(
        "barChart", {"Category": [proj(THEME_COL, True)], "Y": [proj(mea("Avg Stars"))]}, obj,
        sort=[(mea("Avg Stars"), "Ascending")])))

    x, y, w, h = inner(panel_box(pk, "matrix"))
    v.append(vc(pk, "matrix", x + 4, y, w - 8, h, 2200, matrix(
        [proj(THEME_COL, True)], [proj(BRAND)], [proj(mea("Theme Share"), name="Share")], size=9, pad=10)))
    return v


def segments_page():
    pk, v = "segments", []
    common(pk, v)
    controls(pk, v)
    x, y, w, h = inner(panel_box(pk, "table"))
    v.append(vc(pk, "seg-table", x + 4, y, w - 8, h, 2000, table(
        [proj(SEGMENT), proj(mea("Segment Share"), name="Share"), proj(mea("Avg Stars"), name="Avg stars"),
         proj(mea("Long-time Share"), name="Long-time"), proj(mea("Member Share"), name="Members"),
         proj(mea("Leaving Share"), name="Say leaving"), proj(mea("Top Theme"), name="Top theme")],
        size=9, pad=4, sort=[(SEGMENT, "Ascending")])))

    x, y, w, h = inner(panel_box(pk, "mix"))
    v.append(vc(pk, "mix-matrix", x + 4, y, w - 8, h, 2100, matrix(
        [proj(SEGMENT, True)], [proj(BRAND)], [proj(mea("Segment Share"), name="Share")], size=9, pad=4)))

    x, y, w, h = inner(panel_box(pk, "quote"))
    v.append(vc(pk, "quote", x + 8, y + 4, w - 16, h - 44, 2200, card("Example Quote", 12, "Segoe UI", fixed=TEXT, wrap=True)))
    v.append(vc(pk, "quote-source", x + 8, y + h - 36, w - 16, 30, 2210, card("Quote Source", 9, "Segoe UI", fixed=MUTED)))

    x, y, w, h = inner(panel_box(pk, "leaving"))
    obj = {**axis_objects(inner_padding=20, cat_size=8.5, margin=45), "labels": labels_obj(True, 8.5),
           "legend": legend_obj(False),
           "dataPoint": fill_rules(SOFT, [(SEGMENT, "Members who feel short-changed", ACCENT)])}
    v.append(vc(pk, "leaving", x, y, w, h, 2300, chart(
        "barChart", {"Category": [proj(SEGMENT, True)], "Y": [proj(mea("Leaving Share"))]}, obj,
        sort=[(mea("Leaving Share"), "Descending")])))
    return v


def reviews_page():
    pk, v = "reviews", []
    common(pk, v)
    v.append(vc(pk, "brand-slicer", 20, CTRL_Y, 250, 30, 700, slicer(BRAND, True, sync="Brand")))
    v.append(vc(pk, "theme-slicer", 284, CTRL_Y, 230, 30, 710, slicer(THEME_COL, True)))
    v.append(vc(pk, "segment-slicer", 528, CTRL_Y, 230, 30, 720, slicer(SEGMENT, True)))
    v.append(vc(pk, "stars-slicer", 772, CTRL_Y, 230, 30, 730, slicer(col("Reviews", "Stars"), True)))
    v.append(vc(pk, "count", 1026, 86, 204, 30, 800, card("Listed Text", 9, "Segoe UI", fixed=TEXT)))
    x, y, w, h = inner(panel_box(pk, "list"))
    date = col("Reviews", "Date")
    v.append(vc(pk, "list", x + 4, y, w - 8, h, 2000, table(
        [proj(date, name="Date"), proj(col("Reviews", "Brand")), proj(col("Reviews", "Platform"), name="Store"),
         proj(col("Reviews", "Stars")), proj(col("Reviews", "Segment")), proj(col("Reviews", "Review"))],
        size=9, pad=5, wrap=True,
        widths=[("Reviews.Date", 80), ("Reviews.Brand", 80), ("Reviews.Platform", 90), ("Reviews.Stars", 60),
                ("Reviews.Segment", 170), ("Reviews.Review", 690)],
        sort=[(date, "Descending")]), filters=bool_filter("quotable", "Reviews", "Quotable")))
    return v


def insights_page():
    pk, v = "insights", []
    common(pk, v)
    for i, x in enumerate(INSIGHT_COLS, 1):
        v.append(vc(pk, f"value{i}", x + 8, INSIGHT_Y + 66, INSIGHT_W - 16, 44, 1000 + i,
                    card(f"Insight {i} Value", 18, fixed=ACCENT)))
        v.append(vc(pk, f"text{i}", x + 8, INSIGHT_Y + 112, INSIGHT_W - 16, 116, 1100 + i,
                    card(f"Insight {i} Text", 9.5, "Segoe UI", fixed=TEXT, wrap=True)))
    x, y, w, h = inner(panel_box(pk, "ev1"))
    obj = {**axis_objects(inner_padding=25, cat_size=9), "labels": labels_obj(True, 8.5, precision=1),
           "legend": legend_obj(True, "TopRight"),
           "dataPoint": fill_rules(HERO, series=[("KPI.Store Rating", SOFT), ("KPI.Avg Stars", ACCENT)])}
    v.append(vc(pk, "ev1", x, y, w, h, 2000, chart(
        "clusteredColumnChart", {"Category": [proj(BRAND, True)],
                                 "Y": [proj(mea("Store Rating"), name="Store rating"),
                                       proj(mea("Avg Stars"), name="Written reviews")]},
        obj, sort=[(BRAND, "Ascending")])))
    x, y, w, h = inner(panel_box(pk, "ev2"))
    obj = {**axis_objects(inner_padding=30, cat_size=9.5), "labels": labels_obj(True, 9.5), "legend": legend_obj(False),
           "dataPoint": fill_rules(SOFT, BRAND_FILLS)}
    v.append(vc(pk, "ev2", x, y, w, h, 2100, chart(
        "barChart", {"Category": [proj(BRAND, True)], "Y": [proj(mea("Reply Rate"))]}, obj,
        sort=[(mea("Reply Rate"), "Descending")])))
    x, y, w, h = inner(panel_box(pk, "ev3"))
    obj = {**axis_objects(inner_padding=20, cat_size=8, margin=50), "labels": labels_obj(True, 8.5), "legend": legend_obj(False),
           "dataPoint": fill_rules(SOFT, [(SEGMENT, "Members who feel short-changed", ACCENT)])}
    v.append(vc(pk, "ev3", x, y, w, h, 2200, chart(
        "barChart", {"Category": [proj(SEGMENT, True)], "Y": [proj(mea("Leaving Share"))]}, obj,
        sort=[(mea("Leaving Share"), "Descending")])))
    return v


def guide_page():
    v = []
    common("guide", v)
    return v


def page_json(pid, label, bg):
    return {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
        "name": pid, "displayName": label, "displayOption": "FitToPage", "height": H, "width": W,
        "objects": {
            "background": P(image={"image": {
                "name": s(label + " background"),
                "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1,
                                                         "ItemName": bg}}},
                "scaling": s("Fit")}}, transparency=n(0)),
            "outspace": P(color=colour(CANVAS), transparency=n(0)),
        },
    }


def theme():
    off = [{"show": False}]
    return {
        "name": "Customer voice",
        "dataColors": [HERO, ACCENT, SOFT, "#1B998B", "#F49D37", "#3F88C5", "#6A4C93", "#8C93A3"],
        "background": CANVAS, "foreground": TEXT, "tableAccent": HERO,
        "good": UP, "neutral": MUTED, "bad": DOWN,
        "textClasses": {
            "callout": {"fontFace": "Segoe UI Semibold", "color": TEXT},
            "title": {"fontFace": "Segoe UI Semibold", "color": TEXT},
            "header": {"fontFace": "Segoe UI Semibold", "color": TEXT},
            "label": {"fontFace": "Segoe UI", "color": MUTED},
        },
        "visualStyles": {"*": {"*": {"background": off, "border": off, "dropShadow": off}}},
    }


def main():
    if DEF.exists():
        shutil.rmtree(DEF, ignore_errors=True)  # a folder locked by Desktop or OneDrive is left; tidied below
    RES.mkdir(parents=True, exist_ok=True)
    base = REP / "StaticResources" / "SharedResources" / "BaseThemes" / "CY22SU11.json"
    if not base.exists():
        src = ROOT.parent / "Member Summary Dashboard" / "Member Summary Dashboard.Report" / "StaticResources" / \
            "SharedResources" / "BaseThemes" / "CY22SU11.json"
        base.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, base)
    write(RES / THEME, theme())

    write(ROOT / f"{NAME}.pbip", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}})
    write(REP / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    write(REP / ".platform", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": "4b9e2c71-8a3d-4f6e-b1c5-d7e0a2f39c84"}})
    write(DEF / "version.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"})
    images = [f"cv_{k}.png" for k, _, _, _ in PAGES]
    write(DEF / "report.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY22SU11", "reportVersionAtImport": {"visual": "1.8.78", "report": "2.0.78",
                                                                         "page": "1.3.78"}, "type": "SharedResources"},
            "customTheme": {"name": THEME, "reportVersionAtImport": {"visual": "1.8.91", "report": "2.0.91",
                                                                      "page": "1.3.91"}, "type": "RegisteredResources"}},
        "objects": {"section": P(verticalAlignment=s("Top")), "outspacePane": P(expanded=b(False))},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY22SU11", "path": "BaseThemes/CY22SU11.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": THEME, "path": THEME, "type": "CustomTheme"}] +
                      [{"name": i, "path": i, "type": "Image"} for i in images]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True},
    })
    write(DEF / "pages" / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [pid for _, pid, _, _ in PAGES], "activePageName": PAGES[0][1]})
    builders = {"overview": overview_page, "themes": themes_page, "segments": segments_page,
                "reviews": reviews_page, "insights": insights_page, "guide": guide_page}
    total = 0
    for k, pid, label, _ in PAGES:
        pdir = DEF / "pages" / pid
        write(pdir / "page.json", page_json(pid, label, f"cv_{k}.png"))
        names = set()
        for name, obj in builders[k]():
            assert name not in names, f"duplicate visual key on {k}"
            names.add(name)
            write(pdir / "visuals" / name / "visual.json", obj)
            total += 1
    leftovers = [d for d in (DEF / "pages").glob("*/visuals/*") if not (d / "visual.json").exists()]
    for d in leftovers:
        shutil.rmtree(d, ignore_errors=True)
    stuck = [d.name for d in leftovers if d.exists()]
    print(f"report: {len(PAGES)} pages, {total} visuals" + (f"; could not remove empty folders {stuck}" if stuck else ""))


if __name__ == "__main__":
    main()
