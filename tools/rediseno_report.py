# -*- coding: utf-8 -*-
"""Reconstruye el diseño de PracticaFinal2.pbix (PBIR) - tema oscuro SuperStore."""
import json, os, shutil, sys, zipfile, copy
from PIL import Image, ImageDraw, ImageFilter

SRC = sys.argv[1]          # pbix de entrada (con medidas ya guardadas)
OUT = sys.argv[2]          # pbix de salida
WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")

# ---------------- Paleta ----------------
BG_TOP, BG_BOTTOM = (11, 17, 36), (8, 11, 24)
HEADER_L, HEADER_R = (27, 38, 88), (46, 33, 98)
CARD = "#141B38"
CARD_ALT = "#18204A"
BORDER = "#2A3566"
HEAD_BG = "#1F2A58"
HEAD_TXT = "#A9B8FF"
TEXT = "#E8ECF8"
MUTED = "#9AA4C7"
GRID = "#26315F"
CYAN, VIOLET, GREEN, AMBER, PINK = "#4CC9F0", "#9D7BFF", "#3DDC97", "#F7B267", "#FF6B9A"
FONT = "Segoe UI"
FONT_SB = "'Segoe UI Semibold', wf_segoe-ui_semibold, helvetica, arial, sans-serif"

# ---------------- Helpers JSON ----------------
def lit(v):
    return {"expr": {"Literal": {"Value": v}}}
def s(v):   # string literal
    return lit("'" + v + "'")
def b(v):
    return lit("true" if v else "false")
def d(v):
    return lit(f"{v}D")
def L(v):
    return lit(f"{v}L")
def col(hexc):
    return {"solid": {"color": s(hexc)}}
def mcol(measure):
    return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": measure}}}}}
def props(**kw):
    return [{"properties": kw}]
def column(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}
def measure(prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": prop}}

def container(title, subtitle=None, card=True):
    o = {
        "title": props(show=b(bool(title)), text=s(title or ""), fontColor=col(TEXT), fontSize=d(14),
                       bold=b(False), fontFamily=s(FONT_SB), alignment=s("left")),
        "subTitle": props(show=b(bool(subtitle)), text=s(subtitle or ""), fontColor=col(MUTED), fontSize=d(10)),
        "divider": props(show=b(False)),
        "background": props(show=b(card), color=col(CARD), transparency=d(0)),
        "border": props(show=b(card), color=col(BORDER), radius=d(14), width=d(1)),
        "dropShadow": props(show=b(False)),
        "padding": props(top=d(12), bottom=d(10), left=d(14), right=d(14)),
        "visualHeader": props(show=b(True), background=col(CARD), foreground=col(MUTED), border=col(CARD)),
    }
    return o

def strip_theme_colors(node):
    """Sustituye colores ThemeDataColor heredados por literales del nuevo tema."""
    if isinstance(node, dict):
        if "ThemeDataColor" in node:
            cid = node["ThemeDataColor"]["ColorId"]
            return {"Literal": {"Value": "'" + (TEXT if cid == 0 else CARD) + "'"}}
        return {k: strip_theme_colors(v) for k, v in node.items()}
    if isinstance(node, list):
        return [strip_theme_colors(x) for x in node]
    return node

def pos(x, y, w, h, z, tab=None):
    return {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": tab if tab is not None else z}

VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.13.0/schema.json"

def textbox(name, x, y, w, h, z, text, size, color, bold=False):
    style = {"fontFamily": "Segoe UI Semibold" if bold else FONT, "fontSize": f"{size}pt", "color": color}
    if bold:
        style["fontWeight"] = "bold"
    return {
        "$schema": VC_SCHEMA, "name": name, "position": pos(x, y, w, h, z, 1000 + z),
        "visual": {"visualType": "textbox",
                   "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": text, "textStyle": style}]}]}}]},
                   "visualContainerObjects": {"background": props(show=b(False)), "border": props(show=b(False)),
                                               "padding": props(top=d(0), bottom=d(0), left=d(0), right=d(0)),
                                               "visualHeader": props(show=b(False))},
                   "drillFilterOtherVisuals": True},
    }

def table_style(font=11):
    return {
        "grid": props(gridHorizontal=b(True), gridHorizontalColor=col(GRID), gridHorizontalWeight=d(1),
                      gridVertical=b(False), outlineColor=col(BORDER), rowPadding=d(4), textSize=d(font)),
        "columnHeaders": props(backColor=col(HEAD_BG), fontColor=col(HEAD_TXT), bold=b(True), fontSize=d(font),
                               alignment=s("Center"), fontFamily=s(FONT_SB), wordWrap=b(True)),
        "values": props(fontColorPrimary=col(TEXT), fontColorSecondary=col(TEXT), backColorPrimary=col(CARD),
                        backColorSecondary=col(CARD_ALT), fontSize=d(font)),
        "total": props(backColor=col(HEAD_BG), fontColor=col(TEXT), bold=b(True), fontSize=d(font), totals=b(True)),
    }

def axis_style(obj):
    obj.setdefault("categoryAxis", props())[0]["properties"].update(
        labelColor=col(MUTED), titleColor=col(MUTED), fontSize=d(10), bold=b(False))
    obj.setdefault("valueAxis", props())[0]["properties"].update(
        labelColor=col(MUTED), titleColor=col(MUTED), fontSize=d(10), bold=b(False), gridlineColor=col(GRID),
        gridlineShow=b(True), secLabelColor=col(MUTED), secTitleColor=col(MUTED), secFontSize=d(10))
    obj["legend"] = props(show=b(True), labelColor=col(MUTED), fontSize=d(10), bold=b(False), position=s("Top"))

# ---------------- Carga ----------------
if os.path.exists(WORK):
    shutil.rmtree(WORK)
with zipfile.ZipFile(SRC) as z:
    z.extractall(WORK)
if len(sys.argv) > 3:
    with zipfile.ZipFile(sys.argv[3]) as z2:
        with open(os.path.join(WORK, "DataModel"), "wb") as fdm:
            fdm.write(z2.read("DataModel"))
    order = [i.filename for i in z.infolist()]
    ctypes = {i.filename: i.compress_type for i in z.infolist()}

R = os.path.join(WORK, "Report")
DEF = os.path.join(R, "definition")
P1 = os.path.join(DEF, "pages", "2055f9bb7b1588dbf795")
P2 = os.path.join(DEF, "pages", "3c77dab9f4a1aa29975e")

def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)
def wj(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, separators=(",", ":"))
def vpath(page, name):
    return os.path.join(page, "visuals", name, "visual.json")
def load_visual(page, name):
    v = rj(vpath(page, name))
    return strip_theme_colors(v)

# ---------------- Fondo 1920x1080 ----------------
RES = os.path.join(R, "StaticResources", "RegisteredResources")
for f in os.listdir(RES):
    os.remove(os.path.join(RES, f))
W, H, HB = 1920, 1080, 104
img = Image.new("RGB", (W, H))
dr = ImageDraw.Draw(img)
for yy in range(H):
    t = yy / (H - 1)
    dr.line([(0, yy), (W, yy)], fill=tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3)))
# halo suave
glow = Image.new("RGB", (W, H), (0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse([1300, -400, 2300, 500], fill=(40, 30, 110))
gd.ellipse([-500, 700, 500, 1500], fill=(10, 60, 90))
glow = glow.filter(ImageFilter.GaussianBlur(160))
img = Image.blend(img, Image.composite(glow, img, Image.new("L", (W, H), 255)), 0.35)
dr = ImageDraw.Draw(img)
# barra superior de distinto color
for xx in range(W):
    t = xx / (W - 1)
    dr.line([(xx, 0), (xx, HB)], fill=tuple(int(HEADER_L[i] + (HEADER_R[i] - HEADER_L[i]) * t) for i in range(3)))
# línea de acento degradada cian -> violeta -> ámbar
stops = [(0, (76, 201, 240)), (0.5, (157, 123, 255)), (1, (247, 178, 103))]
for xx in range(W):
    t = xx / (W - 1)
    for (a, ca), (bb, cb) in zip(stops, stops[1:]):
        if a <= t <= bb:
            u = (t - a) / (bb - a)
            c = tuple(int(ca[i] + (cb[i] - ca[i]) * u) for i in range(3))
    dr.line([(xx, HB), (xx, HB + 3)], fill=c)
BGNAME = "Fondo_SuperStore_1920x1080.png"
img.save(os.path.join(RES, BGNAME), optimize=True)

# ---------------- Tema ----------------
theme = {
    "name": "SuperStore Dark",
    "dataColors": [CYAN, VIOLET, GREEN, AMBER, PINK, "#5B8DEF", "#FFD166", "#2EC4B6", "#C77DFF", "#FF9F6B"],
    "background": CARD, "foreground": TEXT, "tableAccent": CYAN,
    "good": GREEN, "neutral": AMBER, "bad": "#FF6B6B",
    "maximum": "#15A150", "center": "#86E3A8", "minimum": "#F05252",
    "textClasses": {
        "callout": {"fontFace": "Segoe UI Semibold", "color": TEXT},
        "title": {"fontFace": "Segoe UI Semibold", "color": TEXT, "fontSize": 14},
        "header": {"fontFace": "Segoe UI Semibold", "color": TEXT},
        "label": {"fontFace": FONT, "color": MUTED},
    },
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": BORDER}}, "radius": 14}],
            "title": [{"fontColor": {"solid": {"color": TEXT}}, "fontSize": 14}],
            "visualHeader": [{"background": {"solid": {"color": CARD}}, "foreground": {"solid": {"color": MUTED}}}],
        }},
        "page": {"*": {
            "background": [{"color": {"solid": {"color": "#0B1124"}}, "transparency": 0}],
            "outspace": [{"color": {"solid": {"color": "#070B17"}}}],
        }},
    },
}
THEMEFILE = "SuperStoreDark.json"
wj(os.path.join(RES, THEMEFILE), theme)

rep = rj(os.path.join(DEF, "report.json"))
rep["themeCollection"]["customTheme"] = {"name": THEMEFILE,
                                         "reportVersionAtImport": rep["themeCollection"]["baseTheme"]["reportVersionAtImport"],
                                         "type": "RegisteredResources"}
for pk in rep["resourcePackages"]:
    if pk["name"] == "RegisteredResources":
        pk["items"] = [{"name": BGNAME, "path": BGNAME, "type": "Image"},
                       {"name": THEMEFILE, "path": THEMEFILE, "type": "CustomTheme"}]
wj(os.path.join(DEF, "report.json"), rep)

def page_bg(page_obj):
    page_obj["width"], page_obj["height"] = 1920, 1080
    page_obj["objects"]["background"] = [{"properties": {
        "image": {"image": {"name": s(BGNAME),
                            "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": BGNAME}}},
                            "scaling": s("Fit")}},
        "transparency": d(0)}}]
    page_obj["objects"]["outspace"] = props(color=col("#070B17"))

def header(page, title, subtitle):
    wj(vpath(page, "hdrTitle"), textbox("hdrTitle", 32, 12, 1000, 48, 100, title, 24, "#FFFFFF", bold=True))
    wj(vpath(page, "hdrSubtitle"), textbox("hdrSubtitle", 33, 60, 1500, 32, 101, subtitle, 11, "#C9D2F2"))

# =====================================================================
# DASHBOARD 1
# =====================================================================
pg = rj(os.path.join(P1, "page.json"))
pg["displayName"] = "Dashboard 1 - Medidas DAX"
page_bg(pg)
wj(os.path.join(P1, "page.json"), pg)
header(P1, "Dashboard 1 - Medidas DAX",
       "SuperStore 2011-2014 - Ranking de productos más vendidos, gastos de envío trimestrales 2014, "
       "beneficio promedio de productos de Arte y clientes de Suiza")

# --- Ranking productos ---
v = load_visual(P1, "ad97be9ff8a55d66bbc2")
v["position"] = pos(24, 124, 600, 932, 0)
o = table_style(11)
o["columnWidth"] = [
    {"properties": {"value": d(70)}, "selector": {"metadata": "_Medidas.Ranking Productos"}},
    {"properties": {"value": d(360)}, "selector": {"metadata": "Product.product_name"}},
    {"properties": {"value": d(120)}, "selector": {"metadata": "_Medidas.Total Ventas"}},
]
o["columnFormatting"] = [
    {"properties": {"alignment": s("Center"), "fontColor": col(CYAN)}, "selector": {"metadata": "_Medidas.Ranking Productos"}},
    {"properties": {"alignment": s("Right")}, "selector": {"metadata": "_Medidas.Total Ventas"}},
]
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container("Ranking de productos más vendidos", "Ventas totales 2011-2014")
wj(vpath(P1, "ad97be9ff8a55d66bbc2"), v)

# --- Gastos de envío trimestrales 2014 ---
v = load_visual(P1, "5a5438ea3c7549987998")
v["position"] = pos(648, 124, 1248, 448, 1)
o = {}
axis_style(o)
o["dataPoint"] = [
    {"properties": {"fill": col(CYAN)}, "selector": {"metadata": "_Medidas.Gastos de envio Trimestre 2014"}},
    {"properties": {"fill": col(AMBER)}, "selector": {"metadata": "_Medidas.Promedio de gastos de envío"}},
]
o["lineStyles"] = props(strokeWidth=L(3), showMarker=b(True), markerSize=d(5))
o["y2Axis"] = props(show=b(True), secLabelColor=col(MUTED), secBold=b(False))
o["labels"] = props(show=b(True), color=col(TEXT), fontSize=d(9), labelDensity=d(40))
o["zoom"] = props(show=b(False))
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container(
    "Gastos de envío trimestrales 2014 (acumulado del trimestre) y gasto medio por envío",
    "Office Supplies · año 2014 · por mes")
wj(vpath(P1, "5a5438ea3c7549987998"), v)

# --- Matriz beneficio Arte: jerarquía Año > Trimestre > Mes + formato condicional ---
v = load_visual(P1, "18cbfa4fabae8ee4e2c5")
v["position"] = pos(648, 588, 820, 468, 2)
qs = v["visual"]["query"]["queryState"]
qs["Rows"]["projections"] = [
    {"field": column("Date", "Año"), "queryRef": "Date.Año", "nativeQueryRef": "Año", "active": True},
    {"field": column("Date", "Trimestre"), "queryRef": "Date.Trimestre", "nativeQueryRef": "Trimestre", "active": True},
    {"field": column("Date", "MesNombre"), "queryRef": "Date.MesNombre", "nativeQueryRef": "Mes", "displayName": "Mes", "active": True},
]
qs["Values"]["projections"][0]["displayName"] = "Beneficio medio"
v["visual"]["query"]["sortDefinition"] = {"sort": [{"field": column("Date", "Año"), "direction": "Ascending"}]}
# Estado inicial: solo nivel Año visible, con botones +/- para desplegar
v["visual"]["expansionStates"] = [{"roles": ["Rows"], "levels": [
    {"queryRefs": ["Date.Año"], "isCollapsed": True, "isPinned": True},
    {"queryRefs": ["Date.Trimestre"], "isCollapsed": True, "isPinned": True},
    {"queryRefs": ["Date.MesNombre"], "isPinned": True}], "root": {}}]
o = table_style(13)
o["rowHeaders"] = props(fontColor=col(TEXT), backColor=col(CARD), fontSize=d(13), bold=b(True),
                        showExpandCollapseButtons=b(True), steppedLayoutIndentation=d(14), wordWrap=b(False))
o["subTotals"] = [
    {"properties": {"backColor": col(CARD_ALT), "fontColor": col(TEXT), "bold": b(True), "rowSubtotals": b(True)}, "selector": {"id": "Row"}},
    {"properties": {"backColor": col(CARD_ALT), "fontColor": col(TEXT), "columnSubtotals": b(True)}, "selector": {"id": "Column"}},
]
o["rowTotal"] = props(backColor=col(HEAD_BG), fontColor=col(TEXT), bold=b(True))
o["columnTotal"] = props(backColor=col(HEAD_BG), fontColor=col(TEXT), bold=b(True))
o["values"].append({
    "properties": {"backColor": mcol("Color Beneficio Arte"), "fontColor": mcol("Color Texto Beneficio Arte")},
    "selector": {"data": [{"dataViewWildcard": {"matchingOption": 0}}], "metadata": "_Medidas.Beneficio Promedio Art"},
})
o["grid"][0]["properties"].update(gridVertical=b(True), gridVerticalColor=col(CARD), gridVerticalWeight=d(2),
                                  gridHorizontalColor=col(CARD), gridHorizontalWeight=d(2))
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container(
    "Beneficio promedio de productos de Arte por mercado",
    "Excluye pedidos de prioridad Critical · pulsa + para desplegar Trimestre y Mes")
v["filterConfig"]["filters"].append({"name": "fTrimestre", "field": column("Date", "Trimestre"), "type": "Categorical"})
v["filterConfig"]["filters"].append({"name": "fMesNombre", "field": column("Date", "MesNombre"), "type": "Categorical"})
wj(vpath(P1, "18cbfa4fabae8ee4e2c5"), v)

# --- Clientes de Suiza + Segmento ---
v = load_visual(P1, "7c0cf64d661848c48c4d")
v["position"] = pos(1484, 588, 412, 468, 3)
pr = v["visual"]["query"]["queryState"]["Values"]["projections"]
pr.insert(1, {"field": column("Clientes Suiza", "segment"), "queryRef": "Clientes Suiza.segment",
              "nativeQueryRef": "Segmento", "displayName": "Segmento"})
pr[2]["displayName"] = pr[2]["nativeQueryRef"] = "Ventas"
o = table_style(11)
o["columnWidth"] = [
    {"properties": {"value": d(150)}, "selector": {"metadata": "Clientes Suiza.customer_name"}},
    {"properties": {"value": d(110)}, "selector": {"metadata": "Clientes Suiza.segment"}},
    {"properties": {"value": d(90)}, "selector": {"metadata": "Sum(Clientes Suiza.Importe acumulado)"}},
]
o["columnFormatting"] = [{"properties": {"alignment": s("Right")}, "selector": {"metadata": "Sum(Clientes Suiza.Importe acumulado)"}}]
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container("Clientes de Suiza", "Ventas acumuladas > 1.000")
v["filterConfig"]["filters"].append({"name": "fSegmento", "field": column("Clientes Suiza", "segment"), "type": "Categorical"})
wj(vpath(P1, "7c0cf64d661848c48c4d"), v)

# =====================================================================
# DASHBOARD 2
# =====================================================================
pg = rj(os.path.join(P2, "page.json"))
pg["displayName"] = "Dashboard 2 - Cuadro de mandos"
page_bg(pg)
# El segmentador de Año no debe filtrar los visuales con año fijo (2014 y 2013 vs 2012)
pg["visualInteractions"] = [
    {"source": "slicerAnio", "target": "0f07b7e4d213a6c7aec8", "type": "NoFilter"},
    {"source": "slicerAnio", "target": "7077064fa94e36c02b54", "type": "NoFilter"},
]
wj(os.path.join(P2, "page.json"), pg)
header(P2, "Dashboard 2 - Cuadro de mandos general",
       "SuperStore 2011-2014 - Ventas, beneficios y datos generales")

# --- Segmentadores (mismo estilo) en la cabecera ---
def slicer_objects():
    return {
        "data": props(mode=s("Dropdown")),
        "general": props(orientation=d(0), outlineColor=col(BORDER), outlineWeight=d(1)),
        "header": props(show=b(True), fontFamily=s(FONT_SB), fontColor=col("#C9D2F2"), textSize=d(10), outline=s("None")),
        "items": props(background=col(HEAD_BG), fontColor=col(TEXT), bold=b(False), textSize=d(11), outline=s("None")),
        "selection": props(selectAllCheckboxEnabled=b(True), singleSelect=b(False)),
    }
def slicer_container():
    o = container(None, card=True)
    o["background"] = props(show=b(True), color=col("#141B38"), transparency=d(30))
    o["border"] = props(show=b(True), color=col("#3B4A8A"), radius=d(10), width=d(1))
    o["padding"] = props(top=d(4), bottom=d(4), left=d(10), right=d(10))
    return o

def not_blank(entity, prop):
    return {"name": "nb" + prop.replace("ñ", "n"), "field": column(entity, prop), "type": "Categorical", "howCreated": "User",
            "filter": {"Version": 2, "From": [{"Name": "t", "Entity": entity, "Type": 0}],
                       "Where": [{"Condition": {"Not": {"Expression": {"In": {
                           "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
                           "Values": [[{"Literal": {"Value": "null"}}]]}}}}}]}}

v = load_visual(P2, "6c3aa6d317f1cfd9c1f6")       # País (existente)
v["position"] = pos(1096, 16, 256, 74, 5)
v["visual"]["query"]["queryState"]["Values"]["projections"][0]["displayName"] = "País"
v["visual"]["objects"] = slicer_objects()
v["visual"]["visualContainerObjects"] = slicer_container()
v["filterConfig"] = {"filters": [not_blank("Territory", "country")]}
wj(vpath(P2, "6c3aa6d317f1cfd9c1f6"), v)

def new_slicer(name, x, entity, prop, label, z):
    sv = copy.deepcopy(v)
    sv["name"] = name
    sv["position"] = pos(x, 16, 256, 74, z)
    sv["visual"]["query"] = {"queryState": {"Values": {"projections": [
        {"field": column(entity, prop), "queryRef": f"{entity}.{prop}", "nativeQueryRef": label, "active": True, "displayName": label}]}}}
    sv["filterConfig"] = {"filters": [not_blank(entity, prop)]}
    wj(vpath(P2, name), sv)
new_slicer("slicerCategoria", 1368, "Product", "category", "Categoría", 9)
new_slicer("slicerAnio", 1640, "Date", "Año", "Año", 10)

# --- KPIs ---
v = load_visual(P2, "97931b8163d94007cadc")
v["position"] = pos(24, 120, 1872, 112, 0)
pr = v["visual"]["query"]["queryState"]["Data"]["projections"]
pr.append({"field": measure("Nº Pedidos"), "queryRef": "_Medidas.Nº Pedidos", "nativeQueryRef": "Nº Pedidos"})
pr.append({"field": measure("Crec. Ventas vs Año Ant."), "queryRef": "_Medidas.Crec. Ventas vs Año Ant.",
           "nativeQueryRef": "Crec. ventas vs año ant.", "displayName": "Crec. ventas vs año ant."})
v["filterConfig"]["filters"] += [
    {"name": "fPedidos", "field": measure("Nº Pedidos"), "type": "Advanced"},
    {"name": "fCrec", "field": measure("Crec. Ventas vs Año Ant."), "type": "Advanced"}]
o = v["visual"]["objects"]
o["layout"] = props(style=s("Cards"), calloutSize=d(40), alignment=s("middle"), maxTiles=L(7))
o["value"] = [{"properties": {"horizontalAlignment": s("center"), "fontColor": col("#FFFFFF"), "fontSize": d(24),
                              "fontFamily": s(FONT_SB)}, "selector": {"id": "default"}},
              {"properties": {"fontColor": col(GREEN)}, "selector": {"metadata": "_Medidas.Crec. Ventas vs Año Ant."}}]
o["label"] = [{"properties": {"fontColor": col(MUTED), "fontSize": d(11), "bold": b(False), "position": s("aboveValue")},
               "selector": {"id": "default"}}]
o["divider"] = [{"properties": {"show": b(True), "color": col(BORDER)}, "selector": {"id": "default"}}]
o["fillCustom"] = props(show=b(False))
v["visual"]["objects"] = o
vco = container(None)
vco["padding"] = props(top=d(6), bottom=d(6), left=d(6), right=d(6))
v["visual"]["visualContainerObjects"] = vco
wj(vpath(P2, "97931b8163d94007cadc"), v)

# --- Combo ventas 2014 ---
v = load_visual(P2, "0f07b7e4d213a6c7aec8")
v["position"] = pos(24, 248, 700, 396, 1)
o = {}
axis_style(o)
o["categoryAxis"][0]["properties"]["axisType"] = s("Categorical")
o["dataPoint"] = [{"properties": {"fill": col(AMBER)}, "selector": {"metadata": "_Medidas.Promedio de gastos de envío"}}]
o["lineStyles"] = props(strokeWidth=L(3), showMarker=b(True))
o["zoom"] = props(show=b(False))
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container("Ventas 2014 por categoría y gasto medio de envío", "Por mes · año 2014")
wj(vpath(P2, "0f07b7e4d213a6c7aec8"), v)

# --- Tabla ventas 2013 vs 2012 ---
v = load_visual(P2, "7077064fa94e36c02b54")
v["position"] = pos(740, 248, 804, 396, 2)
pr = v["visual"]["query"]["queryState"]["Values"]["projections"]
names = {"Date.MesNombre": "Mes", "Product.sub_category": "Subcategoría", "_Medidas.Total Ventas": "Ventas 2013",
         "_Medidas.Ventas Año Anterior": "Ventas 2012", "_Medidas.Diferencia Ventas": "Diferencia"}
for p in pr:
    p["displayName"] = p["nativeQueryRef"] = names[p["queryRef"]]
pr.append({"field": measure("% Variación Ventas"), "queryRef": "_Medidas.% Variación Ventas",
           "nativeQueryRef": "% Variación", "displayName": "% Variación"})
v["visual"]["query"]["sortDefinition"] = {"sort": [{"field": column("Date", "MesNombre"), "direction": "Ascending"}]}
v["filterConfig"]["filters"].append({"name": "fPctVar", "field": measure("% Variación Ventas"), "type": "Advanced"})
o = table_style(11)
o["columnWidth"] = [
    {"properties": {"value": d(105)}, "selector": {"metadata": "Date.MesNombre"}},
    {"properties": {"value": d(125)}, "selector": {"metadata": "Product.sub_category"}},
    {"properties": {"value": d(125)}, "selector": {"metadata": "_Medidas.Total Ventas"}},
    {"properties": {"value": d(125)}, "selector": {"metadata": "_Medidas.Ventas Año Anterior"}},
    {"properties": {"value": d(125)}, "selector": {"metadata": "_Medidas.Diferencia Ventas"}},
    {"properties": {"value": d(125)}, "selector": {"metadata": "_Medidas.% Variación Ventas"}},
]
o["columnFormatting"] = [
    {"properties": {"alignment": s("Right")}, "selector": {"metadata": m}}
    for m in ["_Medidas.Total Ventas", "_Medidas.Ventas Año Anterior", "_Medidas.Diferencia Ventas", "_Medidas.% Variación Ventas"]]
for m in ["_Medidas.Diferencia Ventas", "_Medidas.% Variación Ventas"]:
    o["values"].append({"properties": {"fontColor": mcol("Color Variación Ventas")},
                        "selector": {"data": [{"dataViewWildcard": {"matchingOption": 0}}], "metadata": m}})
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container("Ventas 2013 vs 2012 por subcategoría",
                                                  "Copiers, Labels y Storage · verde = crece, rojo = cae")
wj(vpath(P2, "7077064fa94e36c02b54"), v)

# --- Dispersión regiones ---
v = load_visual(P2, "54f59c903115055cb128")
v["position"] = pos(24, 660, 700, 396, 3)
o = {}
axis_style(o)
o["legend"] = props(show=b(False))
o["categoryAxis"][0]["properties"]["gridlineColor"] = col(GRID)
o["markers"] = props(borderShow=b(True), transparency=d(15))
o["categoryLabels"] = props(show=b(True), color=col(TEXT), fontSize=d(9))
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container("Ventas vs beneficio por región", "Tamaño de la burbuja = importe de descuento")
wj(vpath(P2, "54f59c903115055cb128"), v)

# --- Mapa (deshabilitado en Desktop) -> barras de ventas y margen por mercado ---
v = load_visual(P2, "f755aafa48d336f0b17e")
v["position"] = pos(740, 660, 804, 396, 4)
v["visual"]["visualType"] = "clusteredBarChart"
v["visual"]["query"] = {
    "queryState": {
        "Category": {"projections": [{"field": column("Territory", "market"), "queryRef": "Territory.market",
                                       "nativeQueryRef": "Mercado", "displayName": "Mercado", "active": True}]},
        "Y": {"projections": [{"field": measure("Total Ventas"), "queryRef": "_Medidas.Total Ventas", "nativeQueryRef": "Total Ventas"}]},
        "Tooltips": {"projections": [
            {"field": measure("Beneficio Total"), "queryRef": "_Medidas.Beneficio Total", "nativeQueryRef": "Beneficio Total"},
            {"field": measure("Margen %"), "queryRef": "_Medidas.Margen %", "nativeQueryRef": "Margen %"}]},
    },
    "sortDefinition": {"sort": [{"field": measure("Total Ventas"), "direction": "Descending"}]},
}
o = {}
axis_style(o)
o["legend"] = props(show=b(False))
o["dataPoint"] = props(fill=col(VIOLET))
o["labels"] = props(show=b(True), color=col(TEXT), fontSize=d(10), labelDisplayUnits=d(1000))
o["valueAxis"][0]["properties"]["show"] = b(False)
v["visual"]["objects"] = o
v["visual"]["visualContainerObjects"] = container("Ventas por mercado", "Pasa el ratón para ver beneficio y margen")
v.pop("filterConfig", None)
wj(vpath(P2, "f755aafa48d336f0b17e"), v)

# --- Medidores ---
gauges = [("d9290e041c412b4cb2bf", "Descuento total aplicado", PINK, 248),
          ("785b00cddb394b16fb67", "Gastos de envío totales", AMBER, 523),
          ("3aadb8ab5612ae1717f6", "Unidades vendidas", CYAN, 798)]
for i, (name, title, color, y) in enumerate(gauges):
    v = load_visual(P2, name)
    v["position"] = pos(1560, y, 336, 258, 6 + i)
    v["visual"]["objects"] = {
        "dataPoint": props(fill=col(color), target=col(TEXT)),
        "axis": props(),
        "labels": props(color=col(MUTED), fontSize=d(9)),
        "calloutValue": props(color=col("#FFFFFF"), fontSize=d(22)),
        "target": props(color=col(TEXT)),
    }
    v["visual"]["visualContainerObjects"] = container(title)
    wj(vpath(P2, name), v)

pj = rj(os.path.join(DEF, "pages", "pages.json"))
pj["activePageName"] = "2055f9bb7b1588dbf795"
wj(os.path.join(DEF, "pages", "pages.json"), pj)

# ---------------- Empaquetado ----------------
ct_path = os.path.join(WORK, "[Content_Types].xml")
with open(ct_path, encoding="utf-8-sig") as f:
    ctx = f.read()
ctx = ctx.replace('<Override PartName="/SecurityBindings" ContentType="" />', "")
with open(ct_path, "w", encoding="utf-8-sig") as f:
    f.write(ctx)
os.remove(os.path.join(WORK, "SecurityBindings"))

allfiles = []
for root, _, files in os.walk(WORK):
    for fn in files:
        allfiles.append(os.path.relpath(os.path.join(root, fn), WORK).replace("\\", "/"))
first = [f for f in order if f in allfiles and f != "DataModel"]
rest = sorted(f for f in allfiles if f not in first and f != "DataModel")
with zipfile.ZipFile(OUT, "w") as z:
    for f in first + rest + ["DataModel"]:
        ctype = ctypes.get(f, zipfile.ZIP_DEFLATED)
        z.write(os.path.join(WORK, f), f, compress_type=ctype)
print("OK ->", OUT, len(allfiles), "files")
