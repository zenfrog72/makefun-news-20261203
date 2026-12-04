#!/usr/bin/env python3
"""Render news-image-20261203 v5 candidate (1024x1024 JPEG under entry.png).

Fresh implementation from V5-DIAGNOSIS.md section 8: map bottom-left,
326px heroes, serif headlines, pitch-first text zones, one subject per
panel, sourced ALSO lines, prominent DATE CHECK. Facts preserved from
RECHECK.md; Mackay pictured after two-wire verification (ABC + Xinhua).
Deterministic output.

v5.1 micro-fix: hero-1 Thu/Wed split number bar (5 DEAD THU / 24+ DEAD WED)
with enlarged flame/scorch, KPI superscripts removed and 24+ numeral
carrying WED, Nepal headline reframed as a declaration.

v5.2 BTC correction: Thursday close uses the completed-close consensus
(CoinMarketCap/Kraken/CoinGlass $52,761, -10.4%), not the Finnhub/Binance
candle outlier ($51,956, -11.8%). The summary band also carries the
intraday low ($50,785, -13.7% vs the Wed close) so the close and the
intraday extreme are never conflated. Full market audit:
V5.2-MARKET-AUDIT.md (Brent caption labelled settle, Dow/Nasdaq labelled
close, yen labelled a Thu snapshot, Vicuna approver wording fixed).

v5.3 DeepSeek-check fixes (text only; art/map/ALSO/summary/BTC unchanged):
KPI Ukraine labels name the Wed barrage referent; hero headlines carry
the Thu peg; hero-1 dek marks the 36-hurt figure as the by-night settle;
Nepal cons carries the so-far marker (fallback wording, 1 line); Seoul
cons uses the forfeiture-upheld verb; footer gains the Thu 23:59 UTC
data cut-off. Panel 9/11 headline swaps and the panel-8 source swap
measured over budget at current type sizes and were not applied (see
V5-BUILD.md section v5.3 for the measured widths).

v5.3 micro-fix (text only; no type shrunk): panel 9 headline becomes
"Jensen Huang concedes" (181.0px, 1 line) with the Thu peg moved into
the dek ("Thu: chips smuggled to China; records kept.", 2 lines);
panel 11 dek becomes "Thu ruling upholds 5-year term; nine years
total." (2 lines) so the 5-year figure sits in panel text with the
upheld verb kept; panel 8 source becomes "ABC · GEOSCIENCE AUSTRALIA"
(renderer auto-fit 7px, 110.2px, 24.9px clear of the OFFICIAL chip).

v5.4 (Ora Fri 12:59 "Coba alsonya pakai font Arial dan lu bold" +
"nomer 3 ada huruf yang menempel terlalu dekat"): ALSO body set in
Arial-metric bold (Liberation Sans Bold — Arial is not installed;
fc-match substitutes Liberation Sans, metric-compatible with Arial).
All 33 lines stay at 10.5px via column rebalance (221/223/215px) and
a 15px number offset; source tags bold 8px. Hero headlines gain
+1.4px letter-spacing (panel 3 line 1: 275.0 -> 305.8 of 312px);
small headlines measured with <=1.1px headroom on three panels, so
tracking there would force wraps — heroes only. Panel 3 dek +0.2px
and cons +0.4px tracking (both measured inside budget).

v5.5 (Ora Fri 13:04 "nomer 3 parliament P nya menempel di Rajya"):
hero headline line-2 descenders crowded the dek's first line.
Measured glyph gaps (descender bottom -> dek cap top): hero 1 -2px
("straight day" g/y), hero 2 +4px (no descender), hero 3 -2px
("parliament" p over "Rajya"). Heroes 1 and 3 gain a +5px
descender gap before the dek (gap becomes +3px), absorbed by
tightening their dek pitch 19 -> 16.5px so cons/source positions
and the text_end budget are unchanged; hero 2 already clears the
3px minimum and is untouched. A renderer assert now enforces
>=3px descender clearance on every hero.
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageStat

HERE = Path(__file__).resolve().parent
W = H = 1024
MX = 10
CR = 1014

PAPER = (249, 244, 234)
PANEL = (253, 251, 246)
INK = (26, 26, 46)
NAVY = (20, 33, 61)
RED = (176, 30, 40)
BLUE = (27, 58, 110)
BEIGE = (236, 224, 200)
LAND = (226, 212, 177)
SEA = (157, 185, 210)
GREY = (110, 100, 84)
BORDER = (205, 195, 175)

REGIONS = {
    "Europe": (47, 90, 168), "Mid. East": (192, 127, 26), "S. Asia": (224, 123, 36),
    "E. Asia": (176, 30, 36), "SE Asia": (67, 170, 91), "Africa": (122, 90, 46),
    "N. America": (46, 125, 107), "Latin Am.": (123, 75, 166), "Oceania": (74, 144, 184),
    "Global": (107, 107, 107),
}
CHIPS = {
    "CONFIRMED": (31, 78, 121), "OFFICIAL": (90, 60, 140), "REPORTED": (198, 130, 0),
    "RESULT": (27, 94, 32), "CLAIM": (193, 16, 46),
}
SHORT = {"Europe": "EUROPE", "Mid. East": "MID EAST", "S. Asia": "S. ASIA", "E. Asia": "E. ASIA",
         "SE Asia": "SE ASIA", "Africa": "AFRICA", "N. America": "N. AMERICA",
         "Latin Am.": "LATIN AM", "Oceania": "OCEANIA", "Global": "GLOBAL"}

SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

_cache = {}


def F(path, size):
    key = (path, round(float(size), 2))
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, int(round(size)))
    return _cache[key]


def tw(d, s, f):
    return d.textlength(s, font=f)


def fit(d, s, path, size, max_w, min_size=7.0):
    size = float(size)
    while size > min_size and tw(d, s, F(path, size)) > max_w:
        size -= 0.5
    return F(path, size), size


def wrap(d, s, f, max_w):
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if tw(d, t, f) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def tw_t(d, s, f, tracking):
    """Text width with letter-spacing (tracking added between chars).

    Tracking 0 returns the whole-string width so wrap decisions stay
    identical to the untracked renderer (per-char sums lose kerning).
    """
    if not s:
        return 0.0
    if tracking == 0:
        return tw(d, s, f)
    return sum(tw(d, ch, f) for ch in s) + tracking * (len(s) - 1)


def wrap_t(d, s, f, max_w, tracking):
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if tw_t(d, t, f, tracking) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_t(d, xy, s, f, fill, tracking):
    """Draw text with letter-spacing, same top-left anchoring as d.text.

    Tracking 0 draws the whole string in one call so kerning and glyph
    placement stay byte-identical to the untracked renderer.
    """
    if tracking == 0:
        d.text(xy, s, font=f, fill=fill)
        return
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill)
        x += tw(d, ch, f) + tracking


def darken(c, f=0.75):
    return tuple(int(v * f) for v in c)


# --------------------------------------------------------------- content
# dek = facts (adjacent-day parts dated in-text); cons = consequence line.
# Every numeral appears once per panel across art pill / dek / cons (KPI repeat allowed).
PANELS = [
    dict(n=1, hero=True, region="Europe", place="KYIV", pill="24+",
         head="Kyiv hit Thu for third straight day",
         dek="Thu strikes kill five in Kyiv, 36 hurt by night (mayor), mall roof hit. Kyiv declares Fri mourning.",
         cons="Wed barrage: 90+ hurt. Kharkiv mourns Thu.",
         src="REUTERS \u00b7 AP \u00b7 AFP", chip="CONFIRMED", art="ukraine"),
    dict(n=2, hero=True, region="E. Asia", place="BEIJING", pill="STATE VISIT",
         head="Kim departs Thu, ends first state visit",
         dek="Train left Beijing Wed for Tianjin; Kim toured Tianjin Thu, departed for home.",
         cons="Seventh China visit; 21-gun salute Tue.",
         src="REUTERS \u00b7 YONHAP", chip="REPORTED", art="kim"),
    dict(n=3, hero=True, region="S. Asia", place="NEW DELHI", pill="177\u201365",
         head="India votes Thu to grow parliament",
         dek="Rajya Sabha passes Thu; Lok Sabha 363\u2013166 Tue. 14 states must ratify.",
         cons="33% women's reservation aimed for 2029.",
         src="ANI \u00b7 HINDU BUSINESSLINE", chip="RESULT", art="india"),
    dict(n=4, hero=False, region="Mid. East", place="GAZA", pill="4,902",
         head="Gaza boy's funeral Thu",
         dek="Samir drowned Wed in pond; funeral Thu.",
         cons="500 ISF troops to Rafah in 60 days",
         src="BBC \u00b7 REUTERS", chip="CONFIRMED", art="gaza"),
    dict(n=5, hero=False, region="Mid. East", place="RIYADH", pill="4 INJURED",
         head="Riyadh tower hit Thu",
         dek="Houthi missile intercepted Thu; debris falls.",
         cons="Two Saudi, two Egyptian hurt.",
         src="REUTERS \u00b7 SPA", chip="CONFIRMED", art="riyadh"),
    dict(n=6, hero=False, region="Mid. East", place="HORMUZ", pill="$92.94",
         head="Brent slips; Gulf risk",
         dek="MT Glasgow named Thu, hit Wed; IRGC mines Tue.",
         cons="Crew safe; mines unconfirmed.",
         src="REUTERS \u00b7 UKMTO", chip="REPORTED", art="hormuz"),
    dict(n=7, hero=False, region="Global", place="EARTH FLYBY", pill="20:14 UTC",
         head="Clipper past Earth Thu",
         dek="Thu: ~3,200 km off Africa; nine instruments on.",
         cons="49 flybys; Jupiter 2030.",
         src="NASA \u00b7 AP", chip="CONFIRMED", art="clipper"),
    dict(n=8, hero=False, region="Oceania", place="MACKAY", pill="M5.3",
         head="Mackay quake Thu",
         dek="Thu 12:21 off Lindeman Is., 5 km deep; no injuries.",
         cons="Cracks reported; no tsunami.",
         src="ABC \u00b7 GEOSCIENCE AUSTRALIA", chip="OFFICIAL", art="mackay"),
    dict(n=9, hero=False, region="N. America", place="WASH. DC", pill="\u22120.8%",
         head="Jensen Huang concedes",
         dek="Thu: chips smuggled to China; records kept.",
         cons="Confirm Dec 10; CEO back 23 Nov.",
         src="REUTERS \u00b7 WSJ", chip="CONFIRMED", art="huang"),
    dict(n=10, hero=False, region="S. Asia", place="KATHMANDU", pill="3,915",
         head="Nepal declares toll Thu",
         dek="Aug flood: 3,292 Nepalis, 623 foreigners.",
         cons="19 countries; 1,464 found so far.",
         src="AP \u00b7 REUTERS \u00b7 AFP", chip="OFFICIAL", art="nepal"),
    dict(n=11, hero=False, region="E. Asia", place="SEOUL", pill="5 YEARS",
         head="First lady term upheld",
         dek="Thu ruling upholds 5-year term; nine years total.",
         cons="24.4m won forfeiture upheld Thu",
         src="REUTERS \u00b7 KOREA JOONGANG DAILY", chip="RESULT", art="seoul"),
    dict(n=12, hero=False, region="Global", place="CLIMATE", pill="+3.6\u00b0C",
         head="WMO: heat risk rises",
         dek="El Ni\u00f1o strongest since 1950; Nov 2.05\u00b0C Wed.",
         cons="49m more face hunger by 2027.",
         src="WMO \u00b7 REUTERS \u00b7 AP", chip="REPORTED", art="climate"),
    dict(n=13, hero=False, region="Latin Am.", place="HAITI", pill="2,500",
         head="Haiti plant retaken",
         dek="Bukele Thu: joint forces secure Carrefour plant.",
         cons="Operation launched Wed by sea.",
         src="REUTERS \u00b7 AP", chip="CLAIM", art="haiti"),
]

# (number, region, core text, source tag)
ALSO = [
    (14, "E. Asia", "Nikkei +1.61%, Kospi +3.17% Thu", "Reuters"),
    (15, "Africa", "Gambia: 7 candidates; vote Sat", "IEC"),
    (16, "Europe", "NICE backs Wegovy 62.9% v 34.3%", "Reuters"),
    (17, "N. America", "Fort Hood execution off to Sat", "AP"),
    (18, "Europe", "Game 8 drawn; Sindarov 5\u20133", "FIDE"),
    (19, "Latin Am.", "INE fines 359.94m pesos Thu", "Reuters"),
    (20, "Mid. East", "Six partners break with Bennett", "Reuters"),
    (21, "Latin Am.", "EU council meets; no bilateral", "Reuters"),
    (22, "E. Asia", "Yen talks urgent; yen ~160.9 Thu", "Reuters"),
    (23, "N. America", "ISM Services 55.8; claims 181K", "Reuters"),
    (24, "Europe", "EU: 8 steps to cut Russian visas", "Reuters"),
    (25, "Mid. East", "Morocco, Kosovo, Albania to Rafah", "Reuters"),
    (26, "N. America", "Dow \u22120.2%; Nasdaq +0.3% close", "Reuters"),
    (27, "E. Asia", "Japan jets Wed; alert Thu", "Reuters"),
    (28, "Europe", "Estonia mumming joins UNESCO", "UNESCO"),
    (29, "SE Asia", "Duterte trial: Ressa testifies", "AP"),
    (30, "Latin Am.", "Brazil enacts EC 142 security law", "Reuters"),
    (31, "Latin Am.", "Argentina $8.7bn Vicu\u00f1a approved", "Reuters"),
    (32, "Africa", "CARE Nyala drone hit Thu", "Reuters"),
    (33, "Africa", "Cape Town 122 bodies, 30 ID'd", "AP"),
    (34, "Oceania", "Bondi: survivors recall 15 killed", "Reuters"),
    (35, "Europe", "Spain PP+Vox team announced", "Reuters"),
    (36, "Europe", "Denmark\u2013France nuclear pact", "Reuters"),
    (37, "Europe", "Italy rail strike starts 21:00", "Reuters"),
    (38, "SE Asia", "Bali forum opens; $30bn target", "Antara"),
    (39, "Europe", "Meta rejects EU breach claim", "Reuters"),
    (40, "Global", "Disability Day: 1.3bn, 1 in 6", "WHO"),
    (41, "SE Asia", "Komnas HAM: Papua toll 11", "AP"),
    (42, "SE Asia", "Muhyiddin acquitted of sedition", "Reuters"),
    (43, "SE Asia", "Woman shot dead; suspect held", "Reuters"),
    (44, "SE Asia", "UOB breach ~85,000; MAS alerted", "Reuters"),
    (45, "Europe", "Tottenham 1\u20131 Fulham Thu", "Reuters"),
    (46, "S. Asia", "Hasina return deferred (audio)", "Reuters"),
]

DATE_L1 = ("Mauritania boat 28 Nov\u20131 Dec (224 unconfirmed) \u00b7 November 2.05\u00b0C Wed \u00b7 UN Lebanon 1 Dec \u00b7 "
           "Asia floods 1,400 = 2025 \u00b7 Epstein votes 1\u20132 Dec")
DATE_L2 = ("California storm 1\u20132 Dec \u00b7 West Bank fires 30 Nov\u20131 Dec \u00b7 SCOTUS AR-15 Wed \u00b7 Cerebras 1 Dec \u00b7 "
           "Myanmar bus 29 Nov \u00b7 Korea budget Wed \u00b7 Spain vote 29 Nov")
FOOTER = ("Every story happened or was first reported on Thursday 3 December 2026 (any time zone). "
          "Scenes are drawn, not photographs. Data through Thu 23:59 UTC \u2014 tolls and markets may move after publication.")

PINS = [  # (story, lat, lon, region, dx, dy)
    (1, 50.45, 30.52, "Europe", -3, -3), (2, 39.90, 116.40, "E. Asia", -8, -2),
    (3, 28.61, 77.21, "S. Asia", -1, 7), (4, 31.50, 34.45, "Mid. East", -5, -3),
    (5, 24.71, 46.68, "Mid. East", -3, 7), (6, 26.40, 56.30, "Mid. East", 1, -4),
    (8, -21.14, 149.18, "Oceania", 0, 0), (9, 38.90, -77.04, "N. America", 0, 0),
    (10, 27.71, 85.32, "S. Asia", 12, 1), (11, 37.57, 126.98, "E. Asia", 2, 8),
    (13, 18.54, -72.34, "Latin Am.", 6, -2),
]

# Continent outlines as compact "lon,lat;..." strings (geography data).
CONT_STR = [
    "-168,66;-158,71;-140,70;-125,70;-110,68;-95,69;-85,66;-80,62;-78,58;-65,50;-55,47;-65,44;-70,42;-74,39;-76,35;-80,32;-81,26;-84,30;-89,30;-94,29;-97,26;-97,22;-94,18;-90,15;-83,9;-79,9;-83,15;-87,16;-88,21;-90,21;-91,19;-97,16;-102,18;-105,20;-110,24;-114,29;-117,33;-122,37;-124,42;-124,47;-130,54;-140,60;-152,60;-160,58;-165,60;-168,66",
    "-45,60;-40,63;-32,68;-22,70;-20,76;-28,80;-45,80;-55,76;-53,70;-50,64;-45,60",
    "-79,9;-72,12;-64,10;-55,6;-50,0;-44,-3;-35,-8;-39,-13;-40,-21;-48,-26;-52,-33;-58,-39;-62,-41;-65,-45;-67,-50;-68,-54;-71,-54;-73,-50;-73,-44;-72,-37;-70,-30;-70,-20;-75,-15;-77,-12;-80,-5;-80,1;-77,4;-79,9",
    "-17,15;-16,21;-13,27;-9,31;-6,35;0,36;10,37;11,34;20,32;30,31;32,31;35,28;38,22;40,15;43,12;48,11;51,12;51,10;46,4;41,-2;40,-10;38,-18;35,-24;32,-28;28,-33;20,-35;17,-32;15,-27;13,-18;13,-12;9,-1;9,4;4,6;-3,5;-8,4;-13,8;-17,12;-17,15",
    "44,-16;49,-14;50,-18;47,-24;45,-25;44,-22;43,-18;44,-16",
    "-9,43;-2,44;-1,46;-5,48;-1,50;2,51;5,53;8,55;8,57;10,59;5,60;5,62;10,65;14,67;18,69;25,71;32,70;40,68;50,69;60,69;70,72;80,73;90,75;100,77;110,74;120,73;130,72;140,72;150,70;160,70;170,67;178,65;175,62;162,60;158,52;150,45;142,42;140,35;133,34;129,33;126,38;122,38;120,34;122,30;118,25;110,20;108,15;106,9;103,2;100,6;98,10;95,16;92,21;89,22;86,20;80,13;77,8;72,20;66,25;61,25;57,27;52,28;50,29;48,30;47,29;50,26;55,26;56,27;59,22;58,20;55,17;52,15;45,12;43,12;40,15;38,20;35,28;34,28;36,36;30,36;27,37;23,36;22,37;19,40;18,40;15,38;16,40;12,44;10,44;7,44;3,43;0,39;-2,37;-6,36;-9,37;-9,43",
    "-5,50;-3,53;-5,55;-3,58;-1,57;0,54;1,51;-5,50",
    "130,31;133,34;137,35;140,36;141,40;142,44;140,42;139,38;135,35;131,33;130,31",
    "95,5;100,0;105,-3;110,-2;113,1;117,2;120,-2;125,-2;131,-1;136,-2;141,-3;146,-6;150,-9;147,-9;142,-8;136,-7;131,-4;125,-9;120,-10;114,-8;107,-7;100,-2;96,3;95,5",
    "113,-22;114,-28;115,-34;118,-35;124,-33;129,-32;132,-32;135,-35;138,-35;140,-38;145,-38;150,-37;153,-30;153,-26;151,-24;149,-20;146,-19;143,-15;142,-11;142,-14;141,-17;140,-18;136,-15;135,-12;132,-11;130,-13;126,-14;122,-17;118,-20;113,-22",
    "167,-46;171,-44;173,-42;175,-38;178,-37;176,-40;174,-41;172,-43;169,-46;167,-46",
]
CONTINENTS = [[tuple(float(v) for v in pt.split(",")) for pt in s.split(";")] for s in CONT_STR]


def region_counts():
    c = {r: 0 for r in REGIONS}
    for p in PANELS:
        c[p["region"]] += 1
    for _, r, _, _ in ALSO:
        c[r] += 1
    return c


# ------------------------------------------------------------------- art
# One dominant subject per panel (>=75% of art width), flat saturated vector
# on bright grounds. Detail lives inside the subject, not in extra groups.
def sky_ground(d, b, sky, ground, frac=0.78):
    x0, y0, x1, y1 = b
    d.rectangle([x0, y0, x1, y1], fill=sky)
    gy = y0 + (y1 - y0) * frac
    d.rectangle([x0, gy, x1, y1], fill=ground)
    return gy


def a_ukraine(d, b, rc):
    # v5.1: building sits on the 32px Thu/Wed number bar (drawn in draw_panel);
    # flame enlarged and roof scorch added so damage reads at 300px.
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    base = y1 - 32
    sky_ground(d, b, (255, 222, 175), (238, 205, 165), (base - y0) / h)
    bx0, bx1 = x0 + w * 0.07, x0 + w * 0.93
    by = y0 + h * 0.34
    d.rectangle([bx0, by, bx1, base], fill=(226, 205, 182))
    d.rectangle([bx0, by, bx1, by + 8], fill=(198, 172, 148))
    cols = max(6, int(w / 34))
    for r in range(2):
        for c in range(cols):
            wx = bx0 + 10 + c * ((bx1 - bx0 - 20) / cols)
            wy = by + 12 + r * 13
            if r == 0 and c in (5, 6):
                fill = (70, 58, 50)  # burnt-out windows under the flame
            elif (r * cols + c) % 3 != 0:
                fill = (255, 236, 170)
            else:
                fill = (120, 130, 150)
            d.rectangle([wx, wy, wx + 14, wy + 8], fill=fill)
    fx, fy = x0 + w * 0.62, by
    d.polygon([(fx - 34, by + 8), (fx - 18, by - 2), (fx + 6, by + 3),
               (fx + 22, by - 3), (fx + 36, by + 8)], fill=(92, 78, 70))
    d.polygon([(fx - 38, fy + 6), (fx - 16, fy - 30), (fx - 2, fy - 10),
               (fx + 14, fy - 34), (fx + 28, fy - 12), (fx + 40, fy + 6)], fill=(245, 120, 35))
    d.polygon([(fx - 18, fy + 5), (fx - 4, fy - 18), (fx + 8, fy - 6),
               (fx + 18, fy + 5)], fill=(255, 195, 60))
    d.polygon([(fx - 6, fy + 5), (fx + 2, fy - 9), (fx + 10, fy + 5)], fill=(255, 230, 150))
    d.ellipse([fx + 22, fy - 32, fx + 52, fy - 14], fill=(150, 148, 152))
    d.ellipse([fx - 52, fy - 26, fx - 26, fy - 10], fill=(165, 163, 168))
    d.polygon([(bx0 + 6, by + 4), (bx0 + w * 0.10, by - 3), (bx0 + w * 0.16, by + 4)], fill=(150, 130, 115))


def a_kim(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    sky_ground(d, b, (190, 226, 246), (214, 198, 164), 0.84)
    ty = y0 + h * 0.42
    th = h * 0.34
    d.rectangle([x0 + 6, ty, x1 - 6, ty + th], fill=(31, 78, 90))
    d.rectangle([x0 + 6, ty, x1 - 6, ty + th * 0.28], fill=(176, 30, 36))
    step = 26 if w > 250 else 20
    wx = x0 + 16
    while wx < x1 - 24:
        d.rectangle([wx, ty + th * 0.42, wx + 13, ty + th * 0.72], fill=(250, 240, 200))
        wx += step
    pf, _ = fit(d, "44", SANS_B, 26 if w > 250 else 20, 60)
    pw = tw(d, "44", pf) + 16
    px = x0 + w * 0.40
    d.rounded_rectangle([px, ty + th * 0.30, px + pw, ty + th * 0.30 + 30], radius=4, fill=(255, 255, 255))
    d.text((px + 8, ty + th * 0.30 + 2), "44", font=pf, fill=(176, 30, 36))
    fx, fy = x1 - 34, ty - 14
    d.line([fx, fy + 16, fx, fy], fill=(70, 60, 50), width=2)
    d.rectangle([fx + 1, fy, fx + 19, fy + 11], fill=(237, 28, 39))
    d.rectangle([fx + 1, fy + 1, fx + 19, fy + 3], fill=(2, 79, 165))
    d.rectangle([fx + 1, fy + 8, fx + 19, fy + 10], fill=(2, 79, 165))
    d.ellipse([fx + 3, fy + 3, fx + 8, fy + 8], fill=(255, 255, 255))
    wy = ty + th
    wx = x0 + 18
    while wx < x1 - 20:
        d.ellipse([wx, wy - 3, wx + 11, wy + 8], fill=(35, 35, 40))
        wx += 30
    d.line([x0 + 4, y1 - 7, x1 - 4, y1 - 7], fill=(80, 80, 80), width=3)
    tx = x0 + 10
    while tx < x1 - 8:
        d.line([tx, y1 - 10, tx, y1 - 4], fill=(120, 110, 95), width=2)
        tx += 15


def a_india(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0, y0, x1, y1], fill=(21, 40, 63))
    cx, cy = x0 + w / 2, y1 - h * 0.10
    R = min(w * 0.44, h * 0.92)
    for frac, col, rr in [(1.0, (255, 120, 40), 5.0), (0.78, (250, 200, 90), 4.5), (0.56, (80, 190, 90), 4.0)]:
        r = R * frac
        for i in range(27):
            ang = math.pi + (i / 26) * math.pi
            px, py = cx + r * math.cos(ang), cy + r * 0.88 * math.sin(ang)
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=col)
    nf, _ = fit(d, "850", SANS_B, 40 if w > 250 else 30, w * 0.4)
    d.text((cx - tw(d, "850", nf) / 2, cy - h * 0.52), "850", font=nf, fill=(255, 255, 255))
    cf = F(SANS_B, 11)
    cap = "543 \u2192 850"
    d.text((cx - tw(d, cap, cf) / 2, cy - h * 0.52 + 42), cap, font=cf, fill=(250, 200, 90))


def a_gaza(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    sky_ground(d, b, (255, 236, 205), (238, 220, 180), 0.72)
    d.rectangle([x0, y1 - h * 0.20, x1, y1], fill=(120, 180, 225))
    base = y1 - h * 0.20
    n = 4
    twd = w * 0.92 / n
    for i in range(n):
        tx = x0 + w * 0.04 + i * twd
        peak = y0 + h * (0.30 if i % 2 else 0.22)
        d.polygon([(tx, base), (tx + twd / 2, peak), (tx + twd * 0.96, base)], fill=(255, 255, 255))
        d.polygon([(tx + twd / 2 - 6, base), (tx + twd / 2, peak + h * 0.18), (tx + twd / 2 + 6, base)], fill=(70, 80, 100))
    for wx in range(int(x0 + 8), int(x1 - 14), 20):
        d.arc([wx, y1 - h * 0.13, wx + 13, y1 - h * 0.04], start=200, end=340, fill=(255, 255, 255), width=2)
    d.text((x0 + 30, y0 + 5), "67 sites \u00b7 20,000+ tents flooded Wed", font=F(SANS_B, 9), fill=INK)


def a_riyadh(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    sky_ground(d, b, (202, 231, 250), (242, 222, 186), 0.90)
    for dx, twd, th in [(0.04, 0.10, 0.30), (0.16, 0.08, 0.22), (0.78, 0.09, 0.26), (0.89, 0.07, 0.20)]:
        d.rectangle([x0 + w * dx, y1 - h * 0.10 - h * th, x0 + w * (dx + twd), y1 - h * 0.10], fill=(150, 175, 205))
    tx = x0 + w * 0.40
    twd = w * 0.20
    top = y0 + h * 0.16
    d.rectangle([tx, top + 8, tx + twd, y1 - h * 0.08], fill=(70, 100, 145))
    d.polygon([(tx + twd / 2, top), (tx + twd, top + 8), (tx, top + 8)], fill=(70, 100, 145))
    wy = top + 14
    while wy < y1 - h * 0.16:
        d.rectangle([tx + 6, wy, tx + 12, wy + 5], fill=(255, 240, 170))
        d.rectangle([tx + twd - 12, wy, tx + twd - 6, wy + 5], fill=(255, 240, 170))
        wy += 11
    d.arc([x0 + w * 0.06, y0 + h * 0.18, tx + twd * 0.7, y1 - h * 0.10], start=200, end=338, fill=(176, 30, 40), width=3)
    bx, by = tx - 6, top + 2
    d.polygon([(bx, by - 9), (bx + 4, by - 2), (bx + 11, by - 3), (bx + 5, by + 2), (bx + 8, by + 9),
               (bx, by + 4), (bx - 8, by + 9), (bx - 5, by + 2), (bx - 11, by - 3), (bx - 4, by - 2)], fill=(245, 140, 35))


def a_hormuz(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0, y0, x1, y1], fill=(205, 235, 250))
    d.rectangle([x0, y0 + h * 0.45, x1, y1], fill=(110, 175, 225))
    hy = y0 + h * 0.52
    hx0, hx1 = x0 + w * 0.06, x0 + w * 0.94
    d.polygon([(hx0, hy), (hx1, hy), (hx1 - w * 0.06, hy + h * 0.20), (hx0 + w * 0.05, hy + h * 0.20)], fill=(52, 58, 72))
    cols = [(220, 90, 60), (70, 150, 90), (70, 120, 200), (240, 180, 60), (220, 90, 60)]
    cw = w * 0.13
    for i, col in enumerate(cols):
        cx = hx0 + w * 0.04 + i * (cw + 4)
        d.rectangle([cx, hy - h * 0.16, cx + cw, hy], fill=col)
    d.rectangle([hx1 - w * 0.14, hy - h * 0.22, hx1 - w * 0.04, hy], fill=(240, 240, 235))
    d.rectangle([hx1 - w * 0.115, hy - h * 0.17, hx1 - w * 0.065, hy - h * 0.08], fill=(90, 150, 210))
    for mx, my in [(0.16, 0.82), (0.86, 0.84)]:
        cx, cy = x0 + w * mx, y0 + h * my
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(45, 48, 58))
        for ang in range(0, 360, 60):
            d.line([cx, cy, cx + 8 * math.cos(math.radians(ang)), cy + 8 * math.sin(math.radians(ang))], fill=(45, 48, 58), width=2)
    d.text((x0 + 30, y0 + 5), "\u22122.5% settle", font=F(SANS_B, 10), fill=INK)


def a_clipper(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0, y0, x1, y1], fill=(178, 218, 246))
    for sx, sy in [(0.08, 0.14), (0.30, 0.08), (0.55, 0.16), (0.80, 0.10), (0.92, 0.22)]:
        d.ellipse([x0 + w * sx, y0 + h * sy, x0 + w * sx + 3, y0 + h * sy + 3], fill=(255, 255, 255))
    ex, ey, er = x0 + w * 0.16, y0 + h * 0.72, h * 0.34
    d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(70, 150, 215))
    d.ellipse([ex - er * 0.5, ey - er * 0.3, ex + er * 0.2, ey + er * 0.4], fill=(90, 190, 110))
    d.ellipse([ex + er * 0.25, ey - er, ex + er * 1.15, ey + er * 0.8], fill=(178, 218, 246))
    sx, sy = x0 + w * 0.38, y0 + h * 0.30
    pw, ph = w * 0.24, h * 0.20
    d.rectangle([sx, sy, sx + pw, sy + ph], fill=(55, 95, 170))
    d.rectangle([sx + pw + w * 0.14, sy, sx + pw * 2 + w * 0.14, sy + ph], fill=(55, 95, 170))
    for gx in range(int(sx + 5), int(sx + pw - 3), 9):
        d.line([gx, sy + 2, gx, sy + ph - 2], fill=(170, 210, 250), width=1)
    for gx in range(int(sx + pw + w * 0.14 + 5), int(sx + pw * 2 + w * 0.14 - 3), 9):
        d.line([gx, sy + 2, gx, sy + ph - 2], fill=(170, 210, 250), width=1)
    bx = sx + pw + 2
    d.rectangle([bx, sy - h * 0.06, bx + w * 0.12, sy + ph + h * 0.06], fill=(225, 228, 235))
    d.ellipse([bx + 4, sy + 2, bx + w * 0.12 - 4, sy + ph - 2], fill=(250, 240, 200))


def a_mackay(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    sky_ground(d, b, (205, 235, 250), (230, 215, 175), 0.82)
    hx, hw = x0 + w * 0.06, w * 0.52
    hy = y0 + h * 0.38
    d.rectangle([hx, hy, hx + hw, y1 - h * 0.14], fill=(252, 248, 238))
    d.polygon([(hx - 4, hy), (hx + hw / 2, y0 + h * 0.14), (hx + hw + 4, hy)], fill=(190, 80, 60))
    d.rectangle([hx + hw * 0.12, hy + h * 0.14, hx + hw * 0.34, hy + h * 0.34], fill=(120, 170, 210))
    d.rectangle([hx + hw * 0.62, hy + h * 0.16, hx + hw * 0.82, y1 - h * 0.14], fill=(140, 95, 60))
    cx = hx + hw * 0.46
    d.line([cx, hy + 4, cx - 5, hy + h * 0.18, cx + 4, hy + h * 0.30, cx - 3, y1 - h * 0.16], fill=(90, 70, 60), width=2)
    sx, sy, sw, sh = x0 + w * 0.63, y0 + h * 0.24, w * 0.33, h * 0.46
    d.rectangle([sx, sy, sx + sw, sy + sh], fill=(255, 255, 255))
    d.rectangle([sx, sy, sx + sw, sy + sh], outline=(90, 90, 90), width=2)
    pts = []
    for i in range(25):
        px = sx + 5 + i * (sw - 10) / 24
        amp = (0.06 + 0.30 * abs(math.sin(i * 1.7))) * sh * (1 if i % 2 else -1)
        if i < 6:
            amp *= 0.25
        pts.append((px, sy + sh / 2 + amp))
    d.line(pts, fill=(193, 16, 46), width=2)


def a_huang(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    sky_ground(d, b, (226, 246, 240), (240, 232, 205), 0.88)
    cs = min(w * 0.52, h * 0.78)
    cx, cy = x0 + w / 2 - cs / 2, y0 + h / 2 - cs / 2
    for i in range(6):
        px = cx + cs * (0.10 + i * 0.16)
        d.line([px, cy - 7, px, cy], fill=(35, 55, 65), width=3)
        d.line([px, cy + cs, px, cy + cs + 7], fill=(35, 55, 65), width=3)
        py = cy + cs * (0.10 + i * 0.16)
        d.line([cx - 7, py, cx, py], fill=(35, 55, 65), width=3)
        d.line([cx + cs, py, cx + cs + 7, py], fill=(35, 55, 65), width=3)
    d.rectangle([cx, cy, cx + cs, cy + cs], fill=(35, 58, 68))
    d.rectangle([cx + cs * 0.28, cy + cs * 0.28, cx + cs * 0.72, cy + cs * 0.72], fill=(120, 205, 125))
    for tx, ty in [(0.14, 0.14), (0.50, 0.14), (0.86, 0.14), (0.14, 0.50), (0.86, 0.50), (0.50, 0.86)]:
        d.line([cx + cs / 2, cy + cs / 2, cx + cs * tx, cy + cs * ty], fill=(150, 220, 160), width=2)


def a_nepal(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    sky_ground(d, b, (211, 236, 250), (110, 175, 225), 0.80)
    base = y0 + h * 0.80
    for dx, pw, peak in [(0.02, 0.36, 0.22), (0.32, 0.40, 0.10), (0.66, 0.32, 0.28)]:
        px = x0 + w * dx
        d.polygon([(px, base), (px + w * pw / 2, y0 + h * peak), (px + w * pw, base)], fill=(150, 165, 185))
        d.polygon([(px + w * pw / 2 - 9, y0 + h * peak + h * 0.13), (px + w * pw / 2, y0 + h * peak),
                   (px + w * pw / 2 + 9, y0 + h * peak + h * 0.13)], fill=(255, 255, 255))
    for wx in range(int(x0 + 8), int(x1 - 14), 20):
        d.arc([wx, y1 - h * 0.11, wx + 13, y1 - h * 0.03], start=200, end=340, fill=(255, 255, 255), width=2)


def a_seoul(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    sky_ground(d, b, (232, 240, 250), (238, 228, 205), 0.88)
    bx0, bx1 = x0 + w * 0.05, x0 + w * 0.95
    d.polygon([(bx0, y0 + h * 0.30), (x0 + w / 2, y0 + h * 0.10), (bx1, y0 + h * 0.30)], fill=(238, 230, 212))
    d.rectangle([bx0, y0 + h * 0.30, bx1, y0 + h * 0.40], fill=(220, 210, 188))
    n = 7
    for i in range(n):
        cx = bx0 + w * 0.06 + i * (w * 0.80 / n)
        d.rectangle([cx, y0 + h * 0.40, cx + w * 0.055, y1 - h * 0.14], fill=(252, 250, 244))
    d.rectangle([bx0 - 2, y1 - h * 0.14, bx1 + 2, y1 - h * 0.08], fill=(220, 210, 188))
    gx, gy = x0 + w * 0.62, y0 + h * 0.44
    d.rectangle([gx, gy, gx + w * 0.20, gy + h * 0.14], fill=(130, 85, 45))
    d.line([gx + w * 0.16, gy + h * 0.12, gx + w * 0.30, gy + h * 0.34], fill=(130, 85, 45), width=5)
    d.rectangle([gx - w * 0.03, gy + h * 0.36, gx + w * 0.26, gy + h * 0.44], fill=(90, 60, 30))


def a_climate(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    sky_ground(d, b, (255, 232, 192), (110, 175, 225), 0.82)
    tx = x0 + w * 0.30
    twd = w * 0.10
    d.rounded_rectangle([tx, y0 + h * 0.06, tx + twd, y0 + h * 0.58], radius=7, fill=(255, 255, 255))
    d.rectangle([tx + twd * 0.32, y0 + h * 0.12, tx + twd * 0.68, y0 + h * 0.58], fill=(215, 35, 35))
    d.ellipse([tx - twd * 0.25, y0 + h * 0.52, tx + twd * 1.25, y0 + h * 0.52 + twd * 1.5], fill=(215, 35, 35))
    for i in range(4):
        ty = y0 + h * (0.16 + i * 0.10)
        d.line([tx + twd, ty, tx + twd + 7, ty], fill=INK, width=2)
    cx, cy = x0 + w * 0.68, y0 + h * 0.42
    for r, col in [(h * 0.26, (31, 120, 180)), (h * 0.17, (90, 170, 220)), (h * 0.09, (150, 205, 240))]:
        d.arc([cx - r, cy - r, cx + r, cy + r], start=40, end=330, fill=col, width=4)
    d.text((x0 + 8, y1 - 12), "persists to Mar 2027", font=F(SANS_B, 9), fill=(255, 255, 255),
           stroke_width=2, stroke_fill=(30, 70, 110))


def a_haiti(d, b, rc):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    sky_ground(d, b, (216, 240, 250), (232, 214, 180), 0.84)
    for dx in (0.06, 0.88):
        d.rectangle([x0 + w * dx, y0 + h * 0.30, x0 + w * dx + 10, y1 - h * 0.12], fill=(160, 165, 175))
    d.line([x0 + w * 0.06 + 10, y0 + h * 0.38, x0 + w * 0.88, y0 + h * 0.38], fill=(160, 165, 175), width=3)
    vx, vy = x0 + w * 0.14, y0 + h * 0.42
    vw, vh = w * 0.72, h * 0.34
    d.rectangle([vx, vy, vx + vw, vy + vh], fill=(70, 90, 70))
    d.rectangle([vx + vw * 0.30, vy - h * 0.14, vx + vw * 0.58, vy], fill=(70, 90, 70))
    d.rectangle([vx + vw * 0.34, vy - h * 0.11, vx + vw * 0.54, vy - h * 0.03], fill=(120, 170, 210))
    for wx in (0.16, 0.78):
        d.ellipse([vx + vw * wx, vy + vh - 6, vx + vw * wx + 16, vy + vh + 10], fill=(35, 35, 40))
        d.ellipse([vx + vw * wx + 4, vy + vh - 2, vx + vw * wx + 12, vy + vh + 6], fill=(150, 150, 150))
    d.text((x0 + 30, y0 + 5), "Salvadoran troops", font=F(SANS_B, 9), fill=INK)


ART = {"ukraine": a_ukraine, "kim": a_kim, "india": a_india, "gaza": a_gaza,
       "riyadh": a_riyadh, "hormuz": a_hormuz, "clipper": a_clipper, "mackay": a_mackay,
       "huang": a_huang, "nepal": a_nepal, "seoul": a_seoul, "climate": a_climate,
       "haiti": a_haiti}

LAYOUT = {"art": {}, "panels": {}, "pins": [], "map_box": None, "also": {}, "text": {}}


# ---------------------------------------------------------------- panels
def draw_panel(d, p, x, y, w, h):
    rc = REGIONS[p["region"]]
    hero = p["hero"]
    d.rectangle([x, y, x + w, y + h], fill=PANEL, outline=BORDER, width=1)
    art_h = 104 if hero else 64
    ab = (x + 1, y + 1, x + w - 1, y + 1 + art_h)
    ART[p["art"]](d, ab, rc)
    LAYOUT["art"][str(p["n"])] = list(ab)
    # badge overlay top-left
    bd = 22 if hero else 18
    bx, by = ab[0] + 5, ab[1] + 5
    d.ellipse([bx - 2, by - 2, bx + bd + 2, by + bd + 2], fill=(255, 255, 255))
    d.ellipse([bx, by, bx + bd, by + bd], fill=rc)
    ns = str(p["n"])
    nf = F(SANS_B, 12 if hero else 10)
    d.text((bx + bd / 2 - tw(d, ns, nf) / 2, by + bd / 2 - 7), ns, font=nf, fill=(255, 255, 255))
    # stat pill overlay bottom-right; hero 1 gets a split Thu/Wed number bar
    # (v5.1: both tolls legible at 300px, no micro-labels)
    if p["n"] == 1:
        bar_y0 = ab[3] - 32
        split_x = ab[0] + 144
        d.rectangle([ab[0], bar_y0, split_x, ab[3]], fill=RED)
        d.rectangle([split_x, bar_y0, ab[2], ab[3]], fill=NAVY)
        d.line([split_x, bar_y0, split_x, ab[3]], fill=(255, 255, 255), width=2)
        bf = F(SANS_B, 21)
        assert tw(d, "5 DEAD THU", bf) <= 144 - 12, "hero1 Thu bar text too wide"
        assert tw(d, "24+ DEAD WED", bf) <= (ab[2] - split_x) - 12, "hero1 Wed bar text too wide"
        d.text(((ab[0] + split_x) / 2, ab[3] - 16), "5 DEAD THU", font=bf,
               fill=(255, 255, 255), anchor="mm")
        d.text(((split_x + ab[2]) / 2, ab[3] - 16), "24+ DEAD WED", font=bf,
               fill=(255, 255, 255), anchor="mm")
    else:
        pf, _ = fit(d, p["pill"], SANS_B, 12 if hero else 11, w * 0.55, min_size=9)
        pw = tw(d, p["pill"], pf) + 14
        ph = 19 if hero else 17
        px1, py1 = ab[2] - 5, ab[3] - 5
        d.rounded_rectangle([px1 - pw, py1 - ph, px1, py1], radius=4, fill=RED)
        d.text((px1 - pw + 7, py1 - ph + 2), p["pill"], font=pf, fill=(255, 255, 255))
    # text zone
    pad = 7
    tx = x + pad
    twd = w - pad * 2
    ty = ab[3] + 4
    kick = SHORT[p["region"]] + " \u00b7 " + p["place"]
    kf, _ = fit(d, kick, SANS_B, 9, twd, min_size=7.5)
    d.text((tx, ty), kick, font=kf, fill=darken(rc, 0.8))
    ty += 10 if hero else 9
    hsize = 27 if hero else 18
    hf = F(SERIF_B, hsize)
    # v5.4: hero headlines +1.4px letter-spacing (Ora: panel 3 letters
    # stuck too close). Measured: panel 3 line 1 275.0 -> 305.8 of
    # 312px; heroes 1-2 also fit. Small headlines keep 0 tracking:
    # panels 4/7/9 sit within 1.1px of the 182px column, so any
    # tracking there would force a wrap and overflow the source row.
    htrack = 1.4 if hero else 0.0
    hlines = wrap_t(d, p["head"], hf, twd, htrack)
    assert len(hlines) <= 2, f"panel {p['n']} headline {len(hlines)} lines"
    for ln in hlines:
        assert tw_t(d, ln, hf, htrack) <= twd, f"panel {p['n']} headline too wide: {ln}"
    hpitch = 27 if hero else 19
    hline2_y = ty
    for ln in hlines:
        hline2_y = ty
        text_t(d, (tx, ty), ln, hf, INK, htrack)
        ty += hpitch
    dsize = 13 if hero else 12.5
    df = F(SANS, dsize)
    # v5.4: panel 3 dek/cons get a slight tracking lift too (dek line 1
    # fills 297.6 of 312px; +0.2px tracking -> 306.6px, inside budget).
    dtrack = 0.2 if p["n"] == 3 else 0.0
    dlines = wrap_t(d, p["dek"], df, twd, dtrack)
    assert len(dlines) <= 2, f"panel {p['n']} dek {len(dlines)} lines: {p['dek']}"
    # v5.5: descender clearance between headline line 2 and dek line 1.
    # Measured v5.4 gaps (glyph bbox): hero 1 -2px, hero 2 +4px,
    # hero 3 -2px ("parliament" p crowding "Rajya"). Heroes below the
    # 3px minimum gain +5px before the dek, absorbed by dek pitch
    # 19 -> 16.5px (2 lines x 2.5px) so cons/source stay put.
    hgap = 5 if (hero and p["n"] in (1, 3)) else 0
    ty += hgap
    dpitch = 16.5 if (hero and p["n"] in (1, 3)) else (19 if hero else 17)
    if hero:
        hb_bottom = hline2_y + d.textbbox((0, 0), hlines[-1], font=hf)[3]
        db_top = ty + d.textbbox((0, 0), dlines[0], font=df)[1]
        head_dek_gap = db_top - hb_bottom
        assert head_dek_gap >= 3, \
            f"panel {p['n']} headline descender gap {head_dek_gap}px < 3px"
    else:
        head_dek_gap = None
    for ln in dlines:
        text_t(d, (tx, ty), ln, df, (52, 52, 66), dtrack)
        ty += dpitch
    cf = F(SANS_B, 12 if hero else 11)
    ctrack = 0.4 if p["n"] == 3 else 0.0
    clines = wrap_t(d, p["cons"], cf, twd, ctrack)
    max_cons = 2 if (hero or len(hlines) == 1) else 1
    assert len(clines) <= max_cons, f"panel {p['n']} cons {len(clines)} lines: {p['cons']}"
    cpitch = 14 if hero else 13
    for ln in clines:
        text_t(d, (tx, ty), ln, cf, darken(rc, 0.75), ctrack)
        ty += cpitch
    # source + chip row anchored at bottom (6px air above enforced by budget)
    sy = y + h - 15
    assert ty <= sy - 2, f"panel {p['n']} text overflows source row: ty={ty} sy={sy}"
    sof, _ = fit(d, p["src"], SANS_B, 9, twd - 78, min_size=7)
    d.text((tx, sy), p["src"], font=sof, fill=GREY)
    chf = F(SANS_B, 8.5)
    cw = tw(d, p["chip"], chf) + 10
    d.rounded_rectangle([x + w - pad - cw, sy - 1, x + w - pad, sy + 12], radius=3, fill=CHIPS[p["chip"]])
    d.text((x + w - pad - cw + 5, sy + 1), p["chip"], font=chf, fill=(255, 255, 255))
    LAYOUT["panels"][str(p["n"])] = [x, y, x + w, y + h]
    LAYOUT["text"][str(p["n"])] = {"hlines": len(hlines), "dlines": len(dlines),
                                   "clines": len(clines), "hpitch": hpitch, "dpitch": dpitch,
                                   "hsize": hsize, "dsize": dsize, "text_end": round(ty, 1),
                                   "source_y": sy, "htrack": htrack, "dtrack": dtrack,
                                   "ctrack": ctrack, "hgap": hgap,
                                   "head_dek_gap": head_dek_gap,
                                   "hwidths": [round(tw_t(d, ln, hf, htrack), 1) for ln in hlines]}


def draw_map(d, img, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=PAPER, outline=BORDER, width=1)
    d.rectangle([x, y, x + w, y + 20], fill=NAVY)
    d.text((x + 7, y + 4), "WHERE IT HAPPENED", font=F(SANS_B, 10), fill=(255, 255, 255))
    mx0, my0, mx1 = x + 1, y + 21, x + w - 1
    map_h = h - 21 - 40
    my1 = my0 + map_h
    # draw land + pins on a clipped layer so polygons never bleed into header/legend
    layer = Image.new("RGB", (int(mx1 - mx0), int(map_h)), SEA)
    ld = ImageDraw.Draw(layer)
    lon0, lon1, lat0, lat1 = -175, 185, -40, 78
    sx = (mx1 - mx0) / (lon1 - lon0)
    sy = sx * 1.3
    need = (lat1 - lat0) * sy
    off = (map_h - need) / 2

    def proj(lon, lat):
        return ((lon - lon0) * sx, off + (lat1 - lat) * sy)

    for poly in CONTINENTS:
        ld.polygon([proj(lon, lat) for lon, lat in poly], fill=LAND, outline=(180, 165, 125))
    for n, lat, lon, region, dx, dy in PINS:
        px, py = proj(lon, lat)
        px, py = px + dx, py + dy
        r = 9
        assert r <= px <= (mx1 - mx0) - r and r <= py <= map_h - r, f"pin {n} outside map"
        ld.ellipse([px - r - 1, py - r - 1, px + r + 1, py + r + 1], fill=(255, 255, 255))
        ld.ellipse([px - r, py - r, px + r, py + r], fill=REGIONS[region])
        ns = str(n)
        nf = F(SANS_B, 10)
        ld.text((px - tw(ld, ns, nf) / 2, py - 6), ns, font=nf, fill=(255, 255, 255))
        LAYOUT["pins"].append({"n": n, "cx": round(mx0 + px, 1), "cy": round(my0 + py, 1), "r": r})
    img.paste(layer, (int(mx0), int(my0)))
    LAYOUT["map_box"] = [mx0, my0, mx1, my1]
    counts = region_counts()
    order = ["Europe", "Mid. East", "S. Asia", "E. Asia", "SE Asia", "Africa",
             "N. America", "Latin Am.", "Oceania", "Global"]
    ly = my1 + 3
    line1 = " \u00b7 ".join(f"{r} {counts[r]}" for r in order[:5])
    line2 = " \u00b7 ".join(f"{r} {counts[r]}" for r in order[5:])
    lf, _ = fit(d, line1, SANS, 8.5, w - 12, min_size=7)
    d.text((x + 6, ly), line1, font=lf, fill=INK)
    d.text((x + 6, ly + 9), line2, font=lf, fill=INK)
    pf = F(SANS, 8.5)
    d.text((x + 6, ly + 18), "1 Kyiv 2 Beijing 3 Delhi 4 Gaza 5 Riyadh 6 Hormuz", font=pf, fill=GREY)
    d.text((x + 6, ly + 27), "8 Mackay 9 Washington 10 Kathmandu 11 Seoul 13 Port-au-Prince", font=pf, fill=GREY)


def tracked_w(d, s, f, tracking):
    return sum(tw(d, ch, f) + tracking for ch in s) - tracking


def tracked_text(d, xy, s, f, fill, tracking):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill, anchor="ls")
        x += tw(d, ch, f) + tracking


def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    # kicker bar 0-22
    d.rectangle([0, 0, W, 22], fill=NAVY)
    d.text((MX, 5), "46 STORIES \u00b7 9 REGIONS \u00b7 13 SCENES", font=F(SANS_B, 10), fill=(255, 255, 255))
    rt = "THURSDAY 3 DECEMBER 2026"
    d.text((CR - tw(d, rt, F(SANS_B, 10)), 5), rt, font=F(SANS_B, 10), fill=(255, 255, 255))
    # kicker line 22-40 (Ora identity: small red tracked caps, flanking rules)
    kf = F(SANS_B, 15)
    kw_ = tracked_w(d, "THE WORLD IN ONE DAY", kf, 4)
    kx = W // 2 - kw_ / 2
    tracked_text(d, (kx, 38), "THE WORLD IN ONE DAY", kf, RED, 4)
    d.line([MX, 32, kx - 14, 32], fill=RED, width=2)
    d.line([kx + kw_ + 14, 32, CR, 32], fill=RED, width=2)
    # date title 40-104 (Ora identity: giant centred serif date)
    d.text((W // 2, 98), "Thursday 3 December 2026", font=F(SERIF_B, 62), fill=INK, anchor="ms")
    db = d.textbbox((W // 2, 98), "Thursday 3 December 2026", font=F(SERIF_B, 62), anchor="ms")
    LAYOUT["masthead"] = {"date_bbox": [db[0], db[1], db[2], db[3]]}
    # summary band 104-130 (Ora blue)
    d.rectangle([MX, 104, CR, 130], fill=BLUE)
    dek = ("Kyiv hit for a third straight day \u00b7 Kim ends 44-year-first state visit \u00b7 "
           "India votes 177\u201365 to grow parliament \u00b7 Bitcoin \u221210.4% close $52,761; low $50,785 (\u221213.7%)")
    df, _ = fit(d, dek, SANS_B, 13, CR - MX - 16, min_size=10)
    d.text((MX + 8, 110), dek, font=df, fill=(255, 255, 255))
    d.line([MX, 131, CR, 131], fill=NAVY, width=3)
    # KPI band 130-182: label cell + 6 cells, numerals 30px, no superscripts
    # (v5.1: specks removed; the Wed qualifier rides in the 24+ numeral itself)
    d.line([MX, 132, CR, 132], fill=RED, width=2)
    d.text((MX + 4, 140), "THURSDAY", font=F(SANS_B, 11), fill=RED)
    d.text((MX + 4, 154), "IN NUMBERS", font=F(SANS_B, 11), fill=RED)
    kpis = [("24+ WED", "WED BARRAGE", "DEAD \u00b7 FLOOR"), ("44", "YEARS SINCE", "LAST VISIT"),
            ("850", "INDIA SEAT", "CEILING"), ("\u221210.4%", "BITCOIN", "THU CLOSE"),
            ("20:14", "CLIPPER", "FLYBY UTC"), ("3,915", "NEPAL", "DECLARED DEAD")]
    cell0 = MX + 92
    cw = (CR - cell0) / 6
    for i, (num, lab1, lab2) in enumerate(kpis):
        cx = cell0 + i * cw
        if i:
            d.line([cx, 138, cx, 176], fill=BORDER, width=1)
        nf, _ = fit(d, num, SANS_B, 30, cw - 16, min_size=20)
        nw = tw(d, num, nf)
        nx = cx + (cw - nw) / 2
        d.text((nx, 136), num, font=nf, fill=RED if i in (0, 3) else INK)
        for j, lab in enumerate((lab1, lab2)):
            lf, _ = fit(d, lab, SANS_B, 8.5, cw - 6, min_size=7)
            d.text((cx + (cw - tw(d, lab, lf)) / 2, 164 + j * 9), lab, font=lf, fill=GREY)
    # UTC band 182-200 (all times UTC; Mackay 12:21 AEST = 02:21 UTC)
    d.rectangle([MX, 182, CR, 200], fill=BEIGE)
    utc = "UTC \u2014 02:00 Seoul ruling \u00b7 02:21 Mackay quake \u00b7 05:53 Kyiv alert \u00b7 14:00 yen talks \u00b7 20:00 Italy rail strike \u00b7 20:14 Clipper flyby"
    uf, _ = fit(d, utc, SANS_B, 10.5, CR - MX - 16, min_size=9)
    d.text((MX + 8, 186), utc, font=uf, fill=INK)
    # heroes 200-442
    for i, hx in enumerate((10, 349, 688)):
        draw_panel(d, PANELS[i], hx, 200, 326, 242)
    # smalls rows
    for row, yy in enumerate((449, 618)):
        for col in range(5):
            draw_panel(d, PANELS[3 + row * 5 + col], 10 + col * 203, yy, 196, 162)
    # map bottom-left + ALSO right, 787-983
    draw_map(d, img, 10, 787, 326, 196)
    ax0 = 343
    d.rectangle([ax0, 787, CR, 809], fill=RED)
    d.text((ax0 + 8, 792), "ALSO TODAY \u2014 33 MORE STORIES", font=F(SANS_B, 12), fill=(255, 255, 255))
    counts = region_counts()
    hdr = " \u00b7 ".join(f"{r} {counts[r]}" for r in ["Europe", "SE Asia", "Mid. East", "E. Asia", "Latin Am."])
    hf, _ = fit(d, hdr, SANS_B, 9.5, 330, min_size=8)
    d.text((CR - 8 - tw(d, hdr, hf), 793), hdr, font=hf, fill=(255, 255, 255))
    d.rectangle([ax0, 809, CR, 983], fill=PANEL, outline=BORDER, width=1)
    # v5.4 (Ora: ALSO in Arial bold): body + source tags in Liberation
    # Sans Bold (Arial-metric; Arial itself is not installed). Bold is
    # wider, so columns are rebalanced (221/223/215px, widest lines sit
    # in columns 1-2) and the number offset tightens 16 -> 15px
    # (two-digit numbers measure 11.1px). Every line then fits at the
    # full 10.5px; the 10.0px floor loop stays as a guard only.
    colws = [221, 223, 215]
    colx = [ax0 + 4, ax0 + 4 + colws[0] + 4, ax0 + 4 + colws[0] + colws[1] + 8]
    for i, (n, region, txt, src) in enumerate(ALSO):
        col, row = i // 11, i % 11
        colw = colws[col]
        ax = colx[col]
        ay = 813 + row * 15.4
        sf = F(SANS_B, 8)
        sw = tw(d, src, sf)
        avail = colw - 15 - sw - 8
        size = 10.5
        while size > 10.0 and tw(d, txt, F(SANS_B, size)) > avail:
            size -= 0.25
        assert tw(d, txt, F(SANS_B, size)) <= avail, f"ALSO {n} too wide: {txt}"
        d.text((ax, ay), str(n), font=F(SANS_B, 10.5), fill=REGIONS[region])
        d.text((ax + 15, ay), txt, font=F(SANS_B, size), fill=INK)
        d.text((ax + colw - 4 - sw, ay + 1.5), src, font=sf, fill=GREY)
        LAYOUT["also"][str(n)] = {"size": size, "src": src, "width": round(tw(d, txt, F(SANS_B, size)), 1),
                                  "avail": round(avail, 1), "src_w": round(sw, 1), "col": col}
    LAYOUT["also_count"] = len(ALSO)
    # DATE CHECK 985-1024: red box + HOW SURE chips + footer sentence
    d.rectangle([MX, 985, CR, 1023], fill=PANEL, outline=RED, width=2)
    d.rectangle([MX, 985, MX + 330, 997], fill=RED)
    d.text((MX + 7, 987), "DATE CHECK \u2014 THESE ARE NOT 3 DECEMBER", font=F(SANS_B, 9.5), fill=(255, 255, 255))
    lx = MX + 345
    d.text((lx, 987), "HOW SURE:", font=F(SANS_B, 8.5), fill=INK)
    lx += 58
    for name, col in CHIPS.items():
        d.rounded_rectangle([lx, 986, lx + 10, 996], radius=2, fill=col)
        d.text((lx + 12, 987), name, font=F(SANS_B, 8), fill=INK)
        lx += 12 + tw(d, name, F(SANS_B, 8)) + 10
    for j, line in enumerate((DATE_L1, DATE_L2)):
        lf3, _ = fit(d, line, SANS, 9.5, CR - MX - 14, min_size=8)
        d.text((MX + 7, 997 + j * 8.5), line, font=lf3, fill=(52, 52, 66))
    ff, _ = fit(d, FOOTER, SANS, 8.5, CR - MX - 14, min_size=7.5)
    d.text((MX + 7, 1013), FOOTER, font=ff, fill=GREY)
    out = HERE / "entry.png"
    img.save(out, "JPEG", quality=84, subsampling=2)
    Path("/tmp/layout_v5.json").write_text(json.dumps(LAYOUT))
    print(f"wrote bytes={out.stat().st_size}")


if __name__ == "__main__":
    main()
