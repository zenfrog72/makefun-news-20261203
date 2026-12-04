#!/usr/bin/env python3
"""Render the news-image-20261203 entry page (1024x1024 JPEG under entry.png).

Fresh implementation from TEMPLATE-SPEC.md + CURATION.md section 11.
Flat bright code-drawn panel art; key number as art; deterministic output.
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageStat

HERE = Path(__file__).resolve().parent
W = H = 1024
MARGIN = 35
CONTENT_R = 989

PAPER = (249, 244, 234)
INK = (26, 26, 46)
NAVY = (20, 33, 61)
RED_BAND = (176, 30, 40)
DEK_BLUE = (27, 58, 110)
BEIGE = (236, 224, 200)
LAND = (226, 212, 177)
SEA = (157, 185, 210)

REGIONS = {
    "Europe": (47, 90, 168),
    "Mid. East": (192, 127, 26),
    "S. Asia": (224, 123, 36),
    "E. Asia": (176, 30, 36),
    "SE Asia": (67, 170, 91),
    "Africa": (122, 90, 46),
    "N. America": (46, 125, 107),
    "Latin Am.": (123, 75, 166),
    "Oceania": (74, 144, 184),
    "Global": (107, 107, 107),
}
CHIPS = {
    "CONFIRMED": (31, 78, 121),
    "OFFICIAL": (90, 60, 140),
    "REPORTED": (198, 130, 0),
    "RESULT": (27, 94, 32),
    "CLAIM": (193, 16, 46),
}

SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def text_w(draw, s, f):
    return draw.textlength(s, font=f)


def fit_font(draw, s, path, size, max_w, min_size=8):
    while size > min_size and text_w(draw, s, font(path, size)) > max_w:
        size -= 1
    return font(path, size), size


def wrap(draw, s, f, max_w):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_w(draw, trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def wrap_fit(draw, s, path, size, max_w, max_lines, min_size=8):
    while size > min_size:
        f = font(path, size)
        lines = wrap(draw, s, f, max_w)
        if len(lines) <= max_lines and all(text_w(draw, ln, f) <= max_w for ln in lines):
            return f, size, lines
        size -= 1
    f = font(path, min_size)
    return f, min_size, wrap(draw, s, f, max_w)[:max_lines]


def pale(color, f=0.86):
    return tuple(int(c + (255 - c) * f) for c in color)


def darken(color, f=0.72):
    return tuple(int(c * f) for c in color)


# ---------------------------------------------------------------- rechecks
# Interim values; final re-pull before the final render updates this block.
RECHECK = {
    "brent": "$92.94",
    "brent_pct": "-2.5%",
    "clipper_headline": "Clipper slingshots past Earth",
    "clipper_chip": "CONFIRMED",
    "clipper_verb": "made closest approach",
    "us_closes": "US Thu: Dow -0.2% \u00b7 S&P +0.1% \u00b7 Nasdaq +0.3%",
    "tottenham": "PL: Tottenham 1-1 Fulham; Bergvall cancels Muniz opener",
    "juventus": "Coppa: Juventus 2-1 Sassuolo; Kolo Muani penalty wins it",
    "mexico": "INE Thu: opposition vacates hall; 359.94m-peso fines imposed",
    "ukraine_injured": "Kyiv Thu 5 dead, 36 injured (mayor, evening)",
}

# ---------------------------------------------------------------- content
PANELS = [
    dict(n=1, hero=True, region="Europe", place="KYIV", stat="THIRD DAY",
         headline="Kyiv hit for a third straight day",
         dek="Thu strikes kill 5 in Kyiv, 36 hurt (mayor), mall roof hit 08:50; Wed toll at least 24, 90+ hurt. Kyiv declares Fri mourning; Kharkiv mourns Thu.",
         stats="Wed Kyiv 10 dead \u00b7 Kharkiv 6 \u00b7 Zaporizhzhia 5\n88 drones Wed night, 76 shot down or suppressed",
         sources="Sources: Reuters \u00b7 AP \u00b7 AFP", chip="CONFIRMED", art="ukraine"),
    dict(n=2, hero=True, region="E. Asia", place="BEIJING", stat="44 YEARS",
         headline="Kim ends first state visit in 44 years",
         dek="Train left Beijing Wed for Tianjin; Kim toured Tianjin Thu, departed for home.",
         stats="7th China visit \u00b7 21-gun salute\nfirst since Kim Il Sung 1982",
         sources="Sources: Reuters \u00b7 Yonhap", chip="REPORTED", art="kim"),
    dict(n=3, hero=True, region="S. Asia", place="NEW DELHI", stat="177\u201365",
         headline="India votes to grow parliament to 850 seats",
         dek="Rajya Sabha passes amendment 177\u201365 Thu; ratification by 14 states still needed.",
         stats="Lok Sabha 363\u2013166 Tue\n543\u2192850 \u00b7 +50% per state\n33% women's reservation aimed for 2029",
         sources="Sources: ANI \u00b7 Hindu BusinessLine", chip="RESULT", art="india"),
    dict(n=4, hero=False, region="Mid. East", place="GAZA", stat="67 SITES",
         headline="Gaza boy drowns in pond; funeral Thu",
         dek="Samir al-Najjar drowned Wed in a pond at al-Qarara; funeral Thu.",
         stats="67 sites \u00b7 4,902 families\n20,000+ tents flooded Wed\nISF Thu: 500 troops to Rafah in 60 days \u2014 Jeffers",
         sources="Sources: BBC \u00b7 Reuters", chip="CONFIRMED", art="gaza"),
    dict(n=5, hero=False, region="Mid. East", place="RIYADH", stat="4 INJURED",
         headline="Houthi missile debris hits Riyadh tower",
         dek="Coalition intercepts cruise missile early Thu; debris on Olaya tower.",
         stats="4 injured \u2014 2 Saudi, 2 Egyptian",
         sources="Sources: Reuters \u00b7 SPA", chip="CONFIRMED", art="riyadh"),
    dict(n=6, hero=False, region="Mid. East", place="HORMUZ", stat="BRENT SLIPS",
         headline="Brent slips as Gulf tanker attacks mount",
         dek="JMIC Thu names MT Glasgow, hit Wed; IRGC mine claims Tue unconfirmed.",
         stats="Brent Thu " + RECHECK["brent"] + " " + RECHECK["brent_pct"],
         sources="Sources: Reuters \u00b7 UKMTO", chip="REPORTED", art="hormuz"),
    dict(n=7, hero=False, region="Global", place="EARTH FLYBY", stat="20:14 UTC",
         headline=RECHECK["clipper_headline"],
         dek="Closest approach 20:14 UTC Thu, ~3,200 km W of Africa; all 9 instruments active.",
         stats="49 Europa flybys \u00b7 Jupiter Apr 2030",
         sources="Sources: NASA \u00b7 AP", chip=RECHECK["clipper_chip"], art="clipper"),
    dict(n=8, hero=False, region="E. Asia", place="TOKYO", stat="BTC $51,956",
         headline="Bitcoin plunges 11.8% as Asia rallies",
         dek="BTC $51,956 Thu (UTC close); $1.8bn liquidations on quantum warnings.",
         stats="Low $50,855 \u00b7 Nikkei 61,610 \u00b7 Kospi 5,518\nNikkei +1.61% \u00b7 Kospi +3.17%",
         sources="Sources: Reuters", chip="RESULT", art="markets"),
    dict(n=9, hero=False, region="N. America", place="WASH. DC", stat="NVIDIA -0.8%",
         headline="Huang concedes Nvidia chips smuggled to China",
         dek="Senate Banking Thu; Scott orders records preserved, Nvidia to confirm by Dec 10.",
         stats="Nvidia -0.8% Thu \u00b7 CEO reinstated 23 Nov",
         sources="Sources: Reuters \u00b7 WSJ", chip="CONFIRMED", art="huang"),
    dict(n=10, hero=False, region="S. Asia", place="KATHMANDU", stat="3,915",
         headline="Nepal declares 3,915 flood missing dead",
         dek="Thu declaration: 3,292 Nepalis + 623 foreigners from Aug glacial flood.",
         stats="19 countries \u00b7 1,464 bodies recovered",
         sources="Sources: AP \u00b7 Reuters \u00b7 AFP", chip="OFFICIAL", art="nepal"),
    dict(n=11, hero=False, region="E. Asia", place="SEOUL", stat="9 YEARS TOTAL",
         headline="Ex-first lady's 5 years upheld",
         dek="Supreme Court Thu upholds 5 years on martial-law anniversary; 9 total.",
         stats="24.4m won forfeited \u00b7 2 trials pending",
         sources="Sources: Reuters \u00b7 Korea JoongAng Daily", chip="RESULT", art="seoul"),
    dict(n=12, hero=False, region="Global", place="CLIMATE", stat="SINCE 1950",
         headline="WMO warns El Ni\u00f1o could push heat higher",
         dek="WMO Thu: strongest El Ni\u00f1o since 1950; Nov 2.05\u00b0C (Copernicus, Wed).",
         stats="Near-100% to persist through Mar 2027\nPacific +3.6\u00b0C Dec\u2013Feb\n49m acute food insecurity by end-2027",
         sources="Sources: WMO \u00b7 Reuters \u00b7 AP", chip="REPORTED", art="climate"),
    dict(n=13, hero=False, region="Latin Am.", place="HAITI", stat="2,500 TROOPS",
         headline="Joint forces retake Haiti power plant",
         dek="Bukele Thu: Haitian\u2013Salvadoran forces secured Carrefour plant + coast guard HQ from gangs.",
         stats="~2,500 Salvadoran troops in Haiti by Nov\nBilateral deployment, separate from UN force\nOperation launched Wed by sea",
         sources="Sources: Reuters \u00b7 AP", chip="CLAIM", art="haiti"),
]

ALSO = [
    (14, "Africa", "Gambia campaign ends Thu; 7 candidates, election Sat"),
    (15, "Europe", "NICE backs Wegovy (fatty liver) 62.9% v 34.3%; mid-2027 rollout"),
    (16, "N. America", "Fort Hood execution off to Sat; SCOTUS plea pending Thu"),
    (17, "Europe", "Game 8 drawn in Geneva; Sindarov leads Gukesh 5\u20133"),
    (18, "Latin Am.", RECHECK["mexico"]),
    (19, "Mid. East", "Six partners break with Bennett Thu (Reuters)"),
    (20, "Latin Am.", "Mercosur: first EU trade council Thu; no Lula\u2013Milei meeting"),
    (21, "E. Asia", "Katayama\u2013Bessent pledge urgent coordination; yen ~160.9"),
    (22, "N. America", "ISM Services 55.8; jobless claims 181K, lowest since 1969"),
    (23, "Europe", "EU Thu: 8 steps to cut Russian tourist visas to minimum"),
    (24, "Mid. East", "Rafah ISF Thu: Morocco, Kosovo, Albania to send troops"),
    (25, "N. America", RECHECK["us_closes"]),
    (26, "E. Asia", "Japan Thu vows alert after China patrols; Wed H-6 scramble"),
    (27, "Europe", "UNESCO inscribes Estonia mumming Thu"),
    (28, "SE Asia", "Duterte trial: Ressa completes ICC testimony Thu"),
    (29, "Latin Am.", "Brazil: EC 142 enacted Thu; new security ministry"),
    (30, "Latin Am.", "Argentina Thu: $8.7bn Vicu\u00f1a Stage 1 approved (BHP/Lundin)"),
    (31, "Africa", "Sudan: CARE Nyala drone strike Thu; UNICEF Kivu flight watch"),
    (32, "Africa", "Cape Town Thu: forensic teams deploy; 122 bodies, 30 ID'd"),
    (33, "Oceania", "Bondi survivors recall attack Thu (15 killed); anniversary 14 Dec"),
    (34, "Europe", "Spain: PP+Vox negotiating team announced Thu"),
    (35, "Europe", "Paris Thu: Denmark signs French nuclear declaration"),
    (36, "Europe", "Italy rail strike begins 21:00 Thu"),
    (37, "SE Asia", "New Asia Forum opens in Bali; $30bn target"),
    (38, "Europe", "EU Thu: Meta prelim. in breach of DSA (scam ads); Meta rejects"),
    (39, "Global", "Disability Day: 1.3bn people, 1 in 6 (WHO)"),
    (40, "SE Asia", "Papua: Komnas HAM toll 11 Thu, urges restraint; AP Wed 17"),
    (41, "Oceania", "M5.3 quake off Mackay Thu; no injuries"),
    (42, "SE Asia", "Malaysia Thu: Muhyiddin acquitted of sedition (clemency)"),
    (43, "SE Asia", "Thailand Thu: pregnant woman shot dead, boy hurt; suspect held"),
    (44, "SE Asia", "Singapore Thu: UOB breach ~85,000 (found 30 Nov); MAS alert"),
    (45, "Europe", RECHECK["tottenham"]),
    (46, "S. Asia", "Hasina audio Thu defers 16 Dec return to by 31 Dec (unverified)"),
]

DATE_L1 = ("NOT 3 DEC: Asia \u20181,400 flood dead\u2019 = Nov\u2013Dec 2025 recirculating, not 2026 \u00b7 "
           "UN Lebanon report 1 Dec (3,798 killed) \u00b7 Mauritania boat arrived 28 Nov; IOM 2 Dec (>100 feared dead; 224 unconfirmed) \u00b7 "
           "November 2.05\u00b0C preliminary data published Wed \u00b7 West Bank church fires 30 Nov\u20131 Dec, Pope Wed")
DATE_L2 = ("Epstein votes 1\u20132 Dec, unsigned Thu \u00b7 Estonia border shut 1 Dec \u00b7 California storm 1\u20132 Dec \u00b7 "
           "Myanmar bus 29 Nov, 24 dead \u00b7 Cerebras deal 1 Dec \u00b7 Korea budget passed Wed \u00b7 "
           "China space-weapon test reported 1 Dec \u00b7 Bougainville vote Wed 81\u201325 \u00b7 Spain election 29 Nov \u00b7 SCOTUS AR-15 argued Wed")

PINS = [
    (1, 50.45, 30.52, "Europe", -2, -4),
    (2, 39.90, 116.40, "E. Asia", -9, -3),
    (3, 28.61, 77.21, "S. Asia", 0, 0),
    (4, 31.50, 34.45, "Mid. East", -10, -7),
    (5, 24.71, 46.68, "Mid. East", -2, 8),
    (6, 26.40, 56.30, "Mid. East", 0, 0),
    (8, 35.68, 139.69, "E. Asia", 8, -2),
    (9, 38.90, -77.04, "N. America", 0, 0),
    (10, 27.71, 85.32, "S. Asia", 10, 3),
    (11, 37.57, 126.98, "E. Asia", 1, 8),
    (13, 18.54, -72.34, "Latin Am.", 7, -2),
]

# Coarse continent outlines (lon, lat), authored for this page.
CONTINENTS = [
    # North America
    [(-168, 66), (-158, 71), (-140, 70), (-125, 70), (-110, 68), (-95, 69), (-85, 66),
     (-80, 62), (-78, 58), (-65, 50), (-55, 47), (-65, 44), (-70, 42), (-74, 39),
     (-76, 35), (-80, 32), (-81, 26), (-84, 30), (-89, 30), (-94, 29), (-97, 26),
     (-97, 22), (-94, 18), (-90, 15), (-83, 9), (-79, 9), (-83, 15), (-87, 16),
     (-88, 21), (-90, 21), (-91, 19), (-97, 16), (-102, 18), (-105, 20), (-110, 24),
     (-114, 29), (-117, 33), (-122, 37), (-124, 42), (-124, 47), (-130, 54),
     (-140, 60), (-152, 60), (-160, 58), (-165, 60), (-168, 66)],
    # Greenland
    [(-45, 60), (-40, 63), (-32, 68), (-22, 70), (-20, 76), (-28, 80), (-45, 80),
     (-55, 76), (-53, 70), (-50, 64), (-45, 60)],
    # South America
    [(-79, 9), (-72, 12), (-64, 10), (-55, 6), (-50, 0), (-44, -3), (-35, -8),
     (-39, -13), (-40, -21), (-48, -26), (-52, -33), (-58, -39), (-62, -41),
     (-65, -45), (-67, -50), (-68, -54), (-71, -54), (-73, -50), (-73, -44),
     (-72, -37), (-70, -30), (-70, -20), (-75, -15), (-77, -12), (-80, -5),
     (-80, 1), (-77, 4), (-79, 9)],
    # Africa
    [(-17, 15), (-16, 21), (-13, 27), (-9, 31), (-6, 35), (0, 36), (10, 37),
     (11, 34), (20, 32), (30, 31), (32, 31), (35, 28), (38, 22), (40, 15),
     (43, 12), (48, 11), (51, 12), (51, 10), (46, 4), (41, -2), (40, -10),
     (38, -18), (35, -24), (32, -28), (28, -33), (20, -35), (17, -32), (15, -27),
     (13, -18), (13, -12), (9, -1), (9, 4), (4, 6), (-3, 5), (-8, 4), (-13, 8),
     (-17, 12), (-17, 15)],
    # Madagascar
    [(44, -16), (49, -14), (50, -18), (47, -24), (45, -25), (44, -22), (43, -18), (44, -16)],
    # Europe + Asia (single Eurasian mass, coarse)
    [(-9, 43), (-2, 44), (-1, 46), (-5, 48), (-1, 50), (2, 51), (5, 53), (8, 55),
     (8, 57), (10, 59), (5, 60), (5, 62), (10, 65), (14, 67), (18, 69), (25, 71),
     (32, 70), (40, 68), (50, 69), (60, 69), (70, 72), (80, 73), (90, 75),
     (100, 77), (110, 74), (120, 73), (130, 72), (140, 72), (150, 70), (160, 70),
     (170, 67), (178, 65), (175, 62), (162, 60), (158, 52), (150, 45), (142, 42),
     (140, 35), (133, 34), (129, 33), (126, 38), (122, 38), (120, 34), (122, 30),
     (118, 25), (110, 20), (108, 15), (106, 9), (103, 2), (100, 6), (98, 10),
     (95, 16), (92, 21), (89, 22), (86, 20), (80, 13), (77, 8), (72, 20),
     (66, 25), (61, 25), (57, 27), (52, 28), (50, 29), (48, 30), (47, 29),
     (50, 26), (55, 26), (56, 27), (59, 22), (58, 20), (55, 17), (52, 15),
     (45, 12), (43, 12), (40, 15), (38, 20), (35, 28), (34, 28), (36, 36),
     (30, 36), (27, 37), (23, 36), (22, 37), (19, 40), (18, 40), (15, 38),
     (16, 40), (12, 44), (10, 44), (7, 44), (3, 43), (0, 39), (-2, 37),
     (-6, 36), (-9, 37), (-9, 43)],
    # Britain
    [(-5, 50), (-3, 53), (-5, 55), (-3, 58), (-1, 57), (0, 54), (1, 51), (-5, 50)],
    # Japan (coarse chain)
    [(130, 31), (133, 34), (137, 35), (140, 36), (141, 40), (142, 44), (140, 42),
     (139, 38), (135, 35), (131, 33), (130, 31)],
    # Indonesia / New Guinea (coarse blobs)
    [(95, 5), (100, 0), (105, -3), (110, -2), (113, 1), (117, 2), (120, -2),
     (125, -2), (131, -1), (136, -2), (141, -3), (146, -6), (150, -9), (147, -9),
     (142, -8), (136, -7), (131, -4), (125, -9), (120, -10), (114, -8), (107, -7),
     (100, -2), (96, 3), (95, 5)],
    # Australia
    [(113, -22), (114, -28), (115, -34), (118, -35), (124, -33), (129, -32),
     (132, -32), (135, -35), (138, -35), (140, -38), (145, -38), (150, -37),
     (153, -30), (153, -26), (151, -24), (149, -20), (146, -19), (143, -15),
     (142, -11), (142, -14), (141, -17), (140, -18), (136, -15), (135, -12),
     (132, -11), (130, -13), (126, -14), (122, -17), (118, -20), (113, -22)],
    # New Zealand
    [(167, -46), (171, -44), (173, -42), (175, -38), (178, -37), (176, -40),
     (174, -41), (172, -43), (169, -46), (167, -46)],
]


def region_counts():
    counts = {r: 0 for r in REGIONS}
    for p in PANELS:
        counts[p["region"]] += 1
    for _, r, _ in ALSO:
        counts[r] += 1
    return counts


# ---------------------------------------------------------------- art
def art_bg(draw, box, region):
    draw.rectangle(box, fill=pale(REGIONS[region], 0.88))


def big_num(draw, box, s, color, size=54, dx=8, dy=2):
    f, _ = fit_font(draw, s, SANS_B, size, box[2] - box[0] - dx - 70)
    draw.text((box[0] + dx, box[1] + dy), s, font=f, fill=color)
    return f


def art_ukraine(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    # pale dawn band
    d.rectangle([x0, y1 - 26, x1, y1], fill=(250, 225, 190))
    big_num(d, b, "24+", (176, 30, 40), size=62, dx=6, dy=0)
    # candles row (kept clear of the sub-toll bars on the right)
    cy = y1 - 22
    for i in range(7):
        cx = x0 + 12 + i * 22
        d.rectangle([cx - 4, cy - 8, cx + 4, cy + 8], fill=(255, 255, 255), outline=(150, 130, 90))
        d.ellipse([cx - 3, cy - 16, cx + 3, cy - 8], fill=(245, 170, 40))
    # sub-toll bars right: label above its own bar, clear of the numeral
    bx = x0 + 152
    for i, (lab, v, col) in enumerate([("KYIV 10", 10, REGIONS[region]), ("KHARKIV 6", 6, REGIONS[region]),
                                       ("ZAPOR. 5", 5, REGIONS[region]), ("OTHER 3+", 3, (150, 150, 150))]):
        ly = y0 + 22 + i * 17
        f = font(SANS_B, 8)
        d.text((bx, ly), lab, font=f, fill=INK)
        d.rectangle([bx, ly + 10, bx + v * 7, ly + 16], fill=col)


def art_kim(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, "44", REGIONS[region], size=62, dx=6, dy=0)
    d.text((x0 + 8, y0 + 66), "1982 \u2192 2026", font=font(SANS_B, 12), fill=INK)
    # track + train (ground band fills to the art bottom edge)
    ty = y1 - 30
    d.rectangle([x0, ty + 14, x1, y1], fill=(214, 196, 162))
    d.line([x0 + 4, ty + 14, x1 - 4, ty + 14], fill=(90, 90, 90), width=3)
    for tx in range(x0 + 8, x1 - 8, 14):
        d.line([tx, ty + 12, tx, ty + 17], fill=(120, 120, 120), width=2)
    d.rectangle([x0 + 96, ty - 12, x1 - 14, ty + 12], fill=(31, 78, 90))
    d.rectangle([x0 + 96, ty - 12, x1 - 14, ty - 4], fill=(176, 30, 36))
    for wx in range(x0 + 104, x1 - 22, 16):
        d.rectangle([wx, ty - 2, wx + 9, ty + 6], fill=(250, 240, 200))
    for wx in range(x0 + 104, x1 - 22, 24):
        d.ellipse([wx, ty + 8, wx + 9, ty + 17], fill=(40, 40, 40))


def art_india(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, "850", (224, 123, 36), size=56, dx=6, dy=0)
    cx, cy = x0 + 152, y1 - 6
    for i in range(30):
        ang = math.pi + (i / 29) * math.pi
        for r, col in ((44, (244, 140, 30)), (32, (90, 150, 70))):
            px = cx + r * math.cos(ang)
            py = cy + r * 0.72 * math.sin(ang)
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=col)
    d.text((x0 + 8, y0 + 62), "543 now \u00b7 850 ceiling", font=font(SANS_B, 10), fill=INK)


def art_gaza(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, "4,902", REGIONS[region], size=28, dx=6, dy=0)
    d.text((x0 + 8, y0 + 30), "families at 67 sites", font=font(SANS_B, 9), fill=INK)
    d.rectangle([x0, y1 - 12, x1, y1], fill=(120, 175, 220))
    tx, ty = x0 + 104, y1 - 10
    d.polygon([(tx, ty), (tx + 24, ty - 18), (tx + 48, ty)], fill=(255, 255, 255), outline=(120, 120, 120))
    d.polygon([(tx + 18, ty), (tx + 24, ty - 10), (tx + 30, ty)], fill=(90, 90, 90))


def art_riyadh(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, "4", REGIONS[region], size=48, dx=6, dy=0)
    d.text((x0 + 8, y0 + 38), "injured", font=font(SANS_B, 10), fill=INK)
    tx = x1 - 52
    d.rectangle([tx, y0 + 28, tx + 26, y1 - 4], fill=(70, 100, 140))
    d.polygon([(tx + 13, y0 + 22), (tx + 26, y0 + 28), (tx, y0 + 28)], fill=(70, 100, 140))
    for wy in range(y0 + 32, y1 - 12, 9):
        d.rectangle([tx + 5, wy, tx + 10, wy + 5], fill=(250, 240, 180))
        d.rectangle([tx + 16, wy, tx + 21, wy + 5], fill=(250, 240, 180))
    d.arc([x0 + 46, y0 + 26, tx + 28, y1 - 8], start=200, end=340, fill=(176, 30, 40), width=3)


def art_hormuz(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, RECHECK["brent"], REGIONS[region], size=30, dx=6, dy=0)
    d.text((x0 + 8, y0 + 34), "Brent " + RECHECK["brent_pct"] + " Thu", font=font(SANS_B, 10), fill=INK)
    d.rectangle([x0, y1 - 14, x1, y1], fill=(110, 165, 210))
    d.polygon([(x1 - 70, y1 - 14), (x1 - 6, y1 - 14), (x1 - 16, y1 - 24), (x1 - 62, y1 - 24)], fill=(60, 60, 70))
    d.rectangle([x1 - 30, y1 - 28, x1 - 22, y1 - 24], fill=(60, 60, 70))


def art_clipper(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, "20:14", (31, 78, 121), size=30, dx=6, dy=0)
    d.text((x0 + 8, y0 + 34), "UTC Thu", font=font(SANS_B, 10), fill=INK)
    ex, ey = x1 - 26, y1 - 14
    d.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill=(70, 140, 200))
    d.ellipse([ex - 7, ey - 15, ex + 15, ey + 13], fill=pale(REGIONS[region], 0.88))
    sx, sy = x0 + 100, y0 + 31
    d.rectangle([sx, sy, sx + 16, sy + 10], fill=(200, 200, 210), outline=(90, 90, 90))
    d.rectangle([sx - 26, sy + 2, sx - 2, sy + 8], fill=(60, 90, 160))
    d.rectangle([sx + 18, sy + 2, sx + 42, sy + 8], fill=(60, 90, 160))
    d.arc([sx - 16, sy + 2, ex + 18, ey + 10], start=120, end=250, fill=(176, 30, 40), width=2)


def art_markets(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, "-11.8%", (176, 30, 40), size=32, dx=6, dy=0)
    pts = [(x0 + 86, y0 + 20), (x0 + 104, y0 + 26), (x0 + 120, y0 + 23), (x0 + 138, y0 + 33), (x0 + 154, y0 + 40)]
    d.line(pts, fill=(176, 30, 40), width=3)
    d.polygon([(x0 + 154, y0 + 40), (x0 + 146, y0 + 36), (x0 + 152, y0 + 32)], fill=(176, 30, 40))
    d.text((x0 + 8, y0 + 33), "Bitcoin Thu", font=font(SANS_B, 10), fill=INK)


def art_huang(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    cx, cy = x0 + 16, y0 + 8
    d.rectangle([cx, cy, cx + 44, cy + 44], fill=(40, 60, 70))
    d.rectangle([cx + 12, cy + 12, cx + 32, cy + 32], fill=(120, 200, 120))
    for i in range(5):
        d.line([cx + 4 + i * 9, cy - 6, cx + 4 + i * 9, cy], fill=(40, 60, 70), width=2)
        d.line([cx + 4 + i * 9, cy + 44, cx + 4 + i * 9, cy + 50], fill=(40, 60, 70), width=2)
    d.text((x0 + 63, y0 + 3), "-0.8%", font=font(SANS_B, 17), fill=REGIONS[region])
    for i in range(3):
        colx = x0 + 116 + i * 16
        d.rectangle([colx, y0 + 24, colx + 8, y1 - 6], fill=(200, 200, 210), outline=(140, 140, 150))


def art_nepal(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, "3,915", REGIONS[region], size=30, dx=6, dy=0)
    d.polygon([(x0 + 104, y1 - 4), (x0 + 136, y0 + 24), (x0 + 168, y1 - 4)], fill=(150, 160, 175))
    d.polygon([(x0 + 128, y0 + 33), (x0 + 136, y0 + 24), (x0 + 144, y0 + 33)], fill=(255, 255, 255))
    d.text((x0 + 8, y0 + 34), "declared dead", font=font(SANS_B, 10), fill=INK)


def art_seoul(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, "5 YEARS", REGIONS[region], size=26, dx=6, dy=0)
    gx, gy = x0 + 118, y0 + 22
    d.rectangle([gx, gy, gx + 30, gy + 10], fill=(120, 80, 40))
    d.line([gx + 15, gy + 10, gx + 34, gy + 26], fill=(120, 80, 40), width=5)
    d.rectangle([gx - 4, gy + 30, gx + 36, gy + 36], fill=(90, 60, 30))
    d.text((x0 + 8, y0 + 32), "upheld Thu", font=font(SANS_B, 10), fill=INK)


def art_climate(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, "+3.6\u00b0C", (193, 16, 46), size=26, dx=6, dy=0)
    d.text((x0 + 8, y0 + 27), "Pacific Dec\u2013Feb", font=font(SANS_B, 8), fill=INK)
    tx = x1 - 20
    d.rectangle([tx, y0 + 22, tx + 10, y1 - 12], outline=(90, 90, 90), width=2)
    d.rectangle([tx + 2, y0 + 25, tx + 8, y1 - 12], fill=(193, 16, 46))
    d.ellipse([tx - 3, y1 - 16, tx + 13, y1 - 1], fill=(193, 16, 46))
    d.text((x0 + 84, y0 + 18), "2.05\u00b0C Nov", font=font(SANS_B, 10), fill=(31, 78, 121))
    d.text((x0 + 84, y0 + 29), "(Copernicus, Wed)", font=font(SANS, 7.5), fill=INK)


def art_haiti(d, b, region):
    art_bg(d, b, region)
    x0, y0, x1, y1 = b
    big_num(d, b, "2,500", REGIONS[region], size=28, dx=6, dy=-4)
    px = x0 + 102
    d.polygon([(px, y1 - 4), (px + 8, y0 + 24), (px + 26, y0 + 24), (px + 34, y1 - 4)], fill=(160, 165, 175))
    d.rectangle([px + 40, y0 + 24, px + 48, y1 - 4], fill=(140, 145, 155))
    d.rectangle([x0 + 8, y1 - 11, x0 + 34, y1 - 6], fill=(0, 32, 144))
    d.rectangle([x0 + 8, y1 - 6, x0 + 34, y1 - 1], fill=(210, 16, 52))
    d.rectangle([x0 + 7, y1 - 12, x0 + 35, y1 - 1], outline=(255, 255, 255), width=1)
    d.rectangle([x0 + 42, y1 - 11, x0 + 68, y1 - 8], fill=(0, 71, 171))
    d.rectangle([x0 + 42, y1 - 8, x0 + 68, y1 - 4], fill=(255, 255, 255))
    d.rectangle([x0 + 42, y1 - 4, x0 + 68, y1 - 1], fill=(0, 71, 171))
    d.rectangle([x0 + 41, y1 - 12, x0 + 69, y1 - 1], outline=(255, 255, 255), width=1)


# ---- v4 art (Ora 10:51: scenes clearer and more detailed; numbers integrated) ----
def scene_base(d, b, sky, ground, ground_top=0.72):
    x0, y0, x1, y1 = b
    h = y1 - y0
    d.rectangle([x0, y0, x1, y1], fill=sky)
    gy = y0 + h * ground_top
    d.rectangle([x0, gy, x1, y1], fill=ground)
    d.line([x0, gy, x1, gy], fill=darken(ground, 0.78), width=2)
    return gy


def num_plate(d, x, y, s, fill, size=16, fg=(255, 255, 255)):
    f, _ = fit_font(d, s, SANS_B, size, 120, min_size=9)
    tw = text_w(d, s, f)
    box = [x, y, x + tw + 14, y + size + 9]
    d.rounded_rectangle(box, radius=4, fill=fill, outline=(255, 255, 255), width=2)
    d.text((x + 7, y + 3), s, font=f, fill=fg)
    return box


def figure(d, cx, base_y, h, color=(38, 42, 64)):
    r = max(2.5, h * 0.16)
    d.ellipse([cx - r, base_y - h, cx + r, base_y - h + 2 * r], fill=color)
    top = base_y - h + 2 * r - 1
    d.polygon([(cx - h * 0.20, base_y), (cx - h * 0.11, top), (cx + h * 0.11, top),
               (cx + h * 0.20, base_y)], fill=color)
    d.line([cx - h * 0.08, base_y - h * 0.28, cx - h * 0.16, base_y], fill=color, width=2)
    d.line([cx + h * 0.08, base_y - h * 0.28, cx + h * 0.16, base_y], fill=color, width=2)


def mini_flag(d, x, y, w, h, kind):
    d.line([x, y + h + 5, x, y], fill=(70, 60, 50), width=2)
    fx = x + 1
    d.rectangle([fx, y, fx + w, y + h], outline=INK, width=1)
    if kind == "ukraine":
        d.rectangle([fx, y, fx + w, y + h / 2], fill=(0, 91, 187))
        d.rectangle([fx, y + h / 2, fx + w, y + h], fill=(255, 213, 0))
    elif kind == "china":
        d.rectangle([fx, y, fx + w, y + h], fill=(222, 41, 16))
        d.ellipse([fx + 2, y + 2, fx + 6, y + 6], fill=(255, 222, 0))
    elif kind == "nk":
        d.rectangle([fx, y, fx + w, y + h], fill=(255, 255, 255))
        d.rectangle([fx, y + 1, fx + w, y + 3], fill=(2, 79, 165))
        d.rectangle([fx, y + h - 3, fx + w, y + h - 1], fill=(2, 79, 165))
        d.rectangle([fx, y + 3, fx + w, y + h - 3], fill=(237, 28, 39))
        d.ellipse([fx + 2, y + h / 2 - 2, fx + 6, y + h / 2 + 2], fill=(255, 255, 255))
    elif kind == "india":
        d.rectangle([fx, y, fx + w, y + h / 3], fill=(255, 153, 51))
        d.rectangle([fx, y + h / 3, fx + w, y + 2 * h / 3], fill=(255, 255, 255))
        d.rectangle([fx, y + 2 * h / 3, fx + w, y + h], fill=(19, 136, 8))
        d.ellipse([fx + w / 2 - 2, y + h / 2 - 2, fx + w / 2 + 2, y + h / 2 + 2], outline=(0, 0, 128))
    elif kind == "haiti":
        d.rectangle([fx, y, fx + w, y + h / 2], fill=(0, 32, 144))
        d.rectangle([fx, y + h / 2, fx + w, y + h], fill=(210, 16, 52))


def wave_row(d, x0, x1, y, color=(255, 255, 255), amp=3, step=18):
    for wx in range(int(x0), int(x1) - 8, step):
        d.arc([wx, y - amp, wx + 12, y + amp], start=200, end=340, fill=color, width=2)


def v4_ukraine(d, b, region):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    base = scene_base(d, b, (255, 219, 170), (233, 199, 160), 0.74)
    d.ellipse([x0 + 8, y0 + 8, x0 + 34, y0 + 30], fill=(255, 190, 90))
    blocks = [(4, 34, 44, (214, 196, 178)), (42, 30, 56, (226, 205, 182)),
              (76, 38, 50, (204, 184, 166)), (118, 30, 60, (220, 200, 180)),
              (152, 34, 44, (210, 190, 170)), (190, 30, 42, (224, 204, 182))]
    for dx, bw, bh, col in blocks:
        bx, by = x0 + dx, base - bh
        d.rectangle([bx, by, bx + bw, base], fill=col, outline=INK, width=2)
        for wy in range(int(by) + 7, int(base) - 8, 11):
            for wx in range(int(bx) + 5, int(bx + bw) - 6, 10):
                d.rectangle([wx, wy, wx + 5, wy + 6], fill=(255, 236, 170))
    mx, my = x0 + 82, base - 50
    d.polygon([(mx, my), (mx + 10, my - 7), (mx + 18, my), (mx + 27, my - 5), (mx + 38, my)],
              fill=(120, 100, 92), outline=INK)
    d.ellipse([mx + 8, my - 8, mx + 30, my + 4], fill=(245, 120, 35))
    d.ellipse([mx + 14, my - 12, mx + 26, my - 2], fill=(255, 190, 60))
    for i, (sx, sy, sr) in enumerate([(104, 34, 9), (112, 27, 11), (122, 21, 12)]):
        d.ellipse([x0 + sx - sr, y0 + sy - sr, x0 + sx + sr, y0 + sy + sr], fill=(150, 148, 152))
    d.line([x0 + 16, y0 + 16, mx + 14, my - 6], fill=(176, 30, 40), width=3)
    d.line([x0 + 30, y0 + 10, mx + 22, my - 8], fill=(90, 90, 110), width=2)
    d.rectangle([x0 + 12, y0 + 12, x0 + 24, y0 + 18], fill=(60, 64, 84))
    d.line([x0 + 10, y0 + 11, x0 + 26, y0 + 11], fill=(60, 64, 84), width=2)
    num_plate(d, x0 + 6, y1 - 32, "24+", (176, 30, 40), size=24)
    d.line([x0 + 22, y1 - 5, x0 + 22, y1 - 2], fill=INK, width=3)
    for i, cx in enumerate((86, 104, 122)):
        d.rectangle([x0 + cx - 5, y1 - 24, x0 + cx + 5, y1 - 2], fill=(255, 255, 255), outline=(150, 125, 85), width=1)
        d.ellipse([x0 + cx - 3, y1 - 34, x0 + cx + 3, y1 - 24], fill=(245, 170, 40))
    for cx in (154, 180, 206):
        figure(d, x0 + cx, y1 - 1, 31)
    for fx, col in [(142, (220, 60, 80)), (166, (245, 190, 60)), (194, (220, 60, 80)), (220, (245, 190, 60))]:
        d.ellipse([x0 + fx, y1 - 7, x0 + fx + 6, y1 - 2], fill=col)


def v4_kim(d, b, region):
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    scene_base(d, b, (190, 226, 246), (214, 198, 164), 0.84)
    d.polygon([(x0, y0 + 52), (x0 + 44, y0 + 24), (x0 + 92, y0 + 52)], fill=(110, 175, 110), outline=INK)
    d.polygon([(x0 + 70, y0 + 52), (x0 + 118, y0 + 28), (x0 + 164, y0 + 52)], fill=(90, 160, 100), outline=INK)
    d.rectangle([x0 + 126, y0 + 30, x1 - 8, y0 + 58], fill=(238, 226, 204), outline=INK, width=2)
    d.polygon([(x0 + 122, y0 + 31), (x0 + 164, y0 + 24), (x1 - 4, y0 + 31)], fill=(150, 60, 50), outline=INK)
    for wx in range(int(x0 + 134), int(x1 - 16), 14):
        d.rectangle([wx, y0 + 38, wx + 8, y0 + 50], fill=(120, 170, 210))
    for px, py, pr in [(104, 26, 7), (114, 22, 9), (125, 25, 7)]:
        d.ellipse([x0 + px - pr, y0 + py - pr, x0 + px + pr, y0 + py + pr], fill=(255, 255, 255), outline=(170, 180, 190))
    ty = y0 + 44
    d.rectangle([x0 + 6, ty, x1 - 6, ty + 30], fill=(31, 78, 90), outline=INK, width=2)
    d.rectangle([x0 + 6, ty, x1 - 6, ty + 8], fill=(176, 30, 36))
    for wx in range(int(x0 + 14), int(x1 - 18), 17):
        d.rectangle([wx, ty + 12, wx + 10, ty + 22], fill=(250, 240, 200))
    num_plate(d, x0 + 82, ty + 5, "44", (255, 255, 255), size=22, fg=(176, 30, 36))
    mini_flag(d, x0 + 22, y0 + 30, 16, 10, "china")
    mini_flag(d, x0 + 48, y0 + 30, 16, 10, "nk")
    for wx in range(int(x0 + 16), int(x1 - 14), 26):
        d.ellipse([wx, ty + 27, wx + 11, ty + 38], fill=(35, 35, 40))
    d.line([x0 + 4, y1 - 8, x1 - 4, y1 - 8], fill=(80, 80, 80), width=3)
    for tx in range(int(x0 + 8), int(x1 - 8), 13):
        d.line([tx, y1 - 11, tx, y1 - 5], fill=(120, 110, 95), width=2)
    d.text((x0 + 8, y1 - 22), "1982", font=font(SANS_B, 9), fill=INK)
    d.text((x1 - 34, y1 - 22), "2026", font=font(SANS_B, 9), fill=INK)


def v4_india(d, b, region):
    x0, y0, x1, y1 = b
    scene_base(d, b, (255, 238, 205), (246, 221, 180), 0.82)
    bx, by = x0 + 10, y0 + 36
    d.rectangle([bx, by + 14, bx + 82, y1 - 12], fill=(240, 226, 196), outline=INK, width=2)
    d.pieslice([bx + 18, by - 8, bx + 64, by + 28], start=180, end=360, fill=(214, 164, 92), outline=INK, width=2)
    d.rectangle([bx + 38, by - 14, bx + 44, by - 4], fill=(214, 164, 92), outline=INK)
    mini_flag(d, bx + 44, by - 24, 15, 9, "india")
    for cx in range(int(bx + 8), int(bx + 78), 12):
        d.rectangle([cx, by + 20, cx + 5, y1 - 16], fill=(255, 252, 244), outline=(160, 140, 110))
    cx, cy = x0 + 156, y1 - 10
    for r, col, rr in [(58, (244, 140, 30), 4.5), (44, (90, 160, 70), 4), (30, (165, 165, 165), 3.5)]:
        for i in range(25):
            ang = math.pi + (i / 24) * math.pi
            px, py = cx + r * math.cos(ang), cy + r * 0.86 * math.sin(ang)
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=col, outline=INK)
    num_plate(d, cx - 27, cy - 36, "850", (224, 123, 36), size=22)
    d.text((cx - 30, cy - 8), "543 \u2192 850", font=font(SANS_B, 10), fill=INK)
    d.rectangle([x0 + 16, y1 - 18, x0 + 52, y1 - 3], fill=(90, 120, 170), outline=INK, width=2)
    d.rectangle([x0 + 26, y1 - 27, x0 + 42, y1 - 17], fill=(255, 255, 255), outline=INK)
    d.line([x0 + 29, y1 - 21, x0 + 33, y1 - 18], fill=(27, 94, 32), width=2)
    d.line([x0 + 33, y1 - 18, x0 + 40, y1 - 25], fill=(27, 94, 32), width=2)


def v4_gaza(d, b, region):
    x0, y0, x1, y1 = b
    scene_base(d, b, (255, 232, 200), (120, 180, 225), 0.70)
    tents = [(4, 66, 8, 30), (72, 58, 13, 30), (132, 46, 22, 30)]
    for dx, tw, peak, basey in tents:
        tx = x0 + dx
        d.polygon([(tx, y0 + basey), (tx + tw / 2, y0 + peak), (tx + tw, y0 + basey)],
                  fill=(255, 255, 255), outline=INK, width=2)
        d.polygon([(tx + tw / 2 - 7, y0 + basey), (tx + tw / 2, y0 + peak + 9), (tx + tw / 2 + 7, y0 + basey)],
                  fill=(70, 80, 100))
    num_plate(d, x0 + 10, y0 + 15, "4,902", REGIONS[region], size=13)
    wave_row(d, x0 + 4, x1 - 4, y1 - 5, (255, 255, 255), 2, 16)
    wave_row(d, x0 + 12, x1 - 10, y1 - 10, (210, 240, 255), 2, 20)
    for cx in (104, 126, 150):
        figure(d, x0 + cx, y1 - 1, 18)


def v4_riyadh(d, b, region):
    x0, y0, x1, y1 = b
    scene_base(d, b, (202, 231, 250), (242, 222, 186), 0.88)
    towers = [(8, 20, 26), (34, 24, 34), (64, 18, 24), (146, 22, 24), (168, 14, 22)]
    for dx, tw, th in towers:
        d.rectangle([x0 + dx, y1 - 5 - th, x0 + dx + tw, y1 - 5], fill=(150, 175, 205), outline=INK, width=1)
    tx = x0 + 112
    d.rectangle([tx, y0 + 28, tx + 27, y1 - 4], fill=(70, 100, 145), outline=INK, width=2)
    d.polygon([(tx + 13, y0 + 22), (tx + 27, y0 + 28), (tx, y0 + 28)], fill=(70, 100, 145), outline=INK)
    for wy in range(int(y0 + 32), int(y1 - 10), 8):
        d.rectangle([tx + 5, wy, tx + 10, wy + 4], fill=(255, 240, 170))
        d.rectangle([tx + 17, wy, tx + 22, wy + 4], fill=(255, 240, 170))
    d.arc([x0 + 24, y0 + 20, x0 + 120, y1 - 10], start=205, end=335, fill=(176, 30, 40), width=3)
    bx, by = x0 + 100, y0 + 24
    d.polygon([(bx, by - 8), (bx + 4, by - 2), (bx + 10, by - 3), (bx + 5, by + 2), (bx + 8, by + 8),
               (bx, by + 4), (bx - 8, by + 8), (bx - 5, by + 2), (bx - 10, by - 3), (bx - 4, by - 2)],
              fill=(245, 140, 35), outline=(176, 30, 40))
    for fx, fy in [(112, 30), (120, 36), (108, 38), (126, 30)]:
        d.polygon([(x0 + fx, y0 + fy), (x0 + fx + 5, y0 + fy + 2), (x0 + fx + 2, y0 + fy + 6)], fill=(90, 90, 100))
    d.ellipse([x0 + 8, y1 - 24, x0 + 34, y1 - 2], fill=(255, 255, 255), outline=(193, 16, 46), width=2)
    d.rectangle([x0 + 18, y1 - 20, x0 + 24, y1 - 6], fill=(193, 16, 46))
    d.rectangle([x0 + 12, y1 - 15, x0 + 30, y1 - 11], fill=(193, 16, 46))
    d.text((x0 + 38, y1 - 20), "4", font=font(SANS_B, 19), fill=(193, 16, 46))


def v4_hormuz(d, b, region):
    x0, y0, x1, y1 = b
    d.rectangle([x0, y0, x1, y1], fill=(205, 235, 250))
    d.rectangle([x0, y0 + 20, x1, y1], fill=(110, 175, 225))
    d.polygon([(x0, y0 + 8), (x0 + 52, y0 + 20), (x0, y0 + 30)], fill=(232, 205, 160), outline=INK)
    d.polygon([(x1, y0 + 22), (x1 - 44, y0 + 24), (x1, y0 + 32)], fill=(232, 205, 160), outline=INK)
    hx0, hy = x0 + 36, y0 + 32
    d.polygon([(hx0, hy), (hx0 + 116, hy), (hx0 + 104, hy + 13), (hx0 + 10, hy + 13)], fill=(52, 58, 72), outline=INK, width=2)
    for i, col in enumerate([(220, 90, 60), (70, 150, 90), (70, 120, 200), (240, 180, 60)]):
        d.rectangle([hx0 + 12 + i * 20, hy - 9, hx0 + 29 + i * 20, hy], fill=col, outline=INK)
    d.rectangle([hx0 + 94, hy - 11, hx0 + 110, hy], fill=(240, 240, 235), outline=INK, width=2)
    d.rectangle([hx0 + 98, hy - 8, hx0 + 106, hy - 3], fill=(90, 150, 210))
    for mx, my in [(22, 40), (160, 42)]:
        d.ellipse([x0 + mx - 5, y0 + my - 5, x0 + mx + 5, y0 + my + 5], fill=(45, 48, 58))
        for ang in range(0, 360, 60):
            ex = x0 + mx + 8 * math.cos(math.radians(ang))
            ey = y0 + my + 8 * math.sin(math.radians(ang))
            d.line([x0 + mx, y0 + my, ex, ey], fill=(45, 48, 58), width=2)
    d.polygon([(x0 + 140, y0 + 34), (x0 + 148, y0 + 34), (x0 + 144, y0 + 27)], fill=(220, 60, 50), outline=INK)
    wave_row(d, x0 + 6, x1 - 6, y1 - 5, (255, 255, 255), 2, 18)
    num_plate(d, x0 + 6, y0 + 5, RECHECK["brent"], REGIONS[region], size=14)


def v4_clipper(d, b, region):
    x0, y0, x1, y1 = b
    d.rectangle([x0, y0, x1, y0 + 18], fill=(178, 218, 246))
    d.rectangle([x0, y0 + 18, x1, y0 + 34], fill=(148, 198, 238))
    d.rectangle([x0, y0 + 34, x1, y1], fill=(122, 178, 230))
    for sx, sy in [(18, 8), (44, 14), (70, 7), (96, 12), (128, 8), (160, 14), (30, 24), (170, 26)]:
        d.ellipse([x0 + sx, y0 + sy, x0 + sx + 3, y0 + sy + 3], fill=(255, 255, 255))
    ex, ey = x0 + 28, y0 + 32
    d.ellipse([ex - 18, ey - 18, ex + 18, ey + 18], fill=(70, 150, 215), outline=INK, width=2)
    d.ellipse([ex - 11, ey - 6, ex + 1, ey + 7], fill=(90, 190, 110))
    d.ellipse([ex + 1, ey - 14, ex + 12, ey - 4], fill=(90, 190, 110))
    d.ellipse([ex + 6, ey - 18, ex + 26, ey + 16], fill=(122, 178, 230))
    jx, jy = x0 + 154, y0 + 38
    d.ellipse([jx - 15, jy - 15, jx + 15, jy + 15], fill=(232, 170, 105), outline=INK, width=2)
    d.arc([jx - 15, jy - 9, jx + 15, jy + 3], start=0, end=180, fill=(200, 120, 70), width=3)
    d.arc([jx - 15, jy - 2, jx + 15, jy + 10], start=0, end=180, fill=(250, 220, 180), width=3)
    d.ellipse([jx + 2, jy + 3, jx + 9, jy + 9], fill=(220, 90, 60))
    for i in range(9):
        t = i / 8
        px = ex + 14 + t * (jx - ex - 26)
        py = ey - 14 - math.sin(t * math.pi) * 10 + t * 10
        d.ellipse([px - 1.5, py - 1.5, px + 1.5, py + 1.5], fill=(176, 30, 40))
    sx, sy = x0 + 76, y0 + 18
    d.rectangle([sx - 36, sy + 3, sx - 4, sy + 13], fill=(55, 95, 170), outline=INK, width=2)
    d.rectangle([sx + 22, sy + 3, sx + 54, sy + 13], fill=(55, 95, 170), outline=INK, width=2)
    for gx in range(int(sx - 32), int(sx - 6), 8):
        d.line([gx, sy + 3, gx, sy + 13], fill=(170, 210, 250), width=1)
    for gx in range(int(sx + 26), int(sx + 52), 8):
        d.line([gx, sy + 3, gx, sy + 13], fill=(170, 210, 250), width=1)
    d.rectangle([sx, sy, sx + 18, sy + 16], fill=(225, 228, 235), outline=INK, width=2)
    d.ellipse([sx + 3, sy + 3, sx + 15, sy + 13], fill=(250, 240, 200), outline=INK)
    num_plate(d, x0 + 56, y1 - 19, "20:14", (31, 78, 121), size=14)


def v4_markets(d, b, region):
    x0, y0, x1, y1 = b
    d.rectangle([x0, y0, x1, y1], fill=(255, 250, 240))
    for gy in range(int(y0 + 30), int(y1 - 4), 10):
        d.line([x0 + 4, gy, x1 - 4, gy], fill=(230, 222, 205), width=1)
    candles = [(88, 10, 21), (104, 15, 26), (120, 23, 33), (136, 27, 37), (152, 30, 40)]
    for dx, top, bot in candles:
        d.line([x0 + dx + 5, y0 + top - 3, x0 + dx + 5, y0 + bot + 3], fill=(150, 40, 40), width=2)
        d.rectangle([x0 + dx, y0 + top, x0 + dx + 10, y0 + bot], fill=(205, 45, 45), outline=INK, width=1)
    d.line([x0 + 86, y0 + 10, x0 + 162, y0 + 36], fill=(176, 30, 40), width=3)
    d.polygon([(x0 + 162, y0 + 36), (x0 + 152, y0 + 34), (x0 + 158, y0 + 28)], fill=(176, 30, 40))
    cx, cy = x0 + 42, y0 + 26
    d.ellipse([cx - 17, cy - 17, cx + 17, cy + 17], fill=(245, 180, 45), outline=INK, width=2)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], outline=(190, 130, 25), width=2)
    d.text((cx - 6, cy - 11), "B", font=font(SANS_B, 20), fill=(120, 75, 10))
    for i, bh in enumerate([7, 10, 13, 16]):
        bx = x0 + 122 + i * 13
        d.rectangle([bx, y1 - 4 - bh, bx + 9, y1 - 4], fill=(60, 165, 90), outline=INK)
    for bx, bh in [(66, 12), (76, 18), (86, 10)]:
        d.rectangle([x0 + bx, y1 - 4 - bh, x0 + bx + 8, y1 - 4], fill=(70, 90, 130))
    num_plate(d, x0 + 6, y0 + 4, "-11.8%", (176, 30, 40), size=15)


def v4_huang(d, b, region):
    x0, y0, x1, y1 = b
    scene_base(d, b, (226, 246, 240), (240, 232, 205), 0.86)
    for cx in range(int(x0 + 126), int(x1 - 8), 13):
        d.rectangle([cx, y0 + 25, cx + 6, y1 - 8], fill=(245, 242, 232), outline=(170, 160, 140))
    d.polygon([(x0 + 120, y0 + 25), (x0 + 150, y0 + 22), (x1 - 4, y0 + 25)], fill=(235, 226, 205), outline=(170, 160, 140))
    cx, cy = x0 + 16, y0 + 5
    for i in range(6):
        px = cx + 4 + i * 8
        d.line([px, cy - 3, px, cy], fill=(35, 55, 65), width=2)
        d.line([px, cy + 42, px, cy + 46], fill=(35, 55, 65), width=2)
    d.rectangle([cx, cy, cx + 46, cy + 42], fill=(35, 58, 68), outline=INK, width=2)
    d.rectangle([cx + 12, cy + 11, cx + 34, cy + 31], fill=(120, 205, 125), outline=INK, width=2)
    for tx, ty in [(6, 6), (22, 6), (38, 6), (6, 24), (38, 24), (22, 36)]:
        d.line([cx + 23, cy + 21, cx + tx, cy + ty], fill=(150, 220, 160), width=2)
    d.ellipse([cx + 34, cy + 18, cx + 58, cy + 42], outline=(90, 60, 140), width=3)
    d.line([cx + 54, cy + 38, cx + 63, cy + 44], fill=(90, 60, 140), width=4)
    for i in range(5):
        px = cx + 58 + i * 9
        py = cy + 18 + (i % 2) * 5
        d.ellipse([px - 1.5, py - 1.5, px + 1.5, py + 1.5], fill=(193, 16, 46))
    d.ellipse([cx + 102, cy + 18, cx + 108, cy + 24], fill=(193, 16, 46))
    mx = x0 + 104
    d.ellipse([mx, y0 + 22, mx + 12, y0 + 34], fill=(60, 60, 70), outline=INK)
    d.line([mx + 6, y0 + 34, mx + 6, y1 - 8], fill=(60, 60, 70), width=3)
    d.rectangle([x0 + 128, y1 - 16, x0 + 150, y1 - 8], fill=(130, 85, 45), outline=INK, width=2)
    d.line([x0 + 139, y1 - 16, x0 + 158, y1 - 26], fill=(130, 85, 45), width=4)
    num_plate(d, x0 + 66, y1 - 19, "-0.8%", REGIONS[region], size=14)


def v4_nepal(d, b, region):
    x0, y0, x1, y1 = b
    scene_base(d, b, (211, 236, 250), (110, 175, 225), 0.74)
    peaks = [(2, 58, 8), (52, 66, 5), (108, 58, 22), (150, 34, 24)]
    for dx, pw, peak in peaks:
        px = x0 + dx
        d.polygon([(px, y0 + 38), (px + pw / 2, y0 + peak), (px + pw, y0 + 38)],
                  fill=(150, 165, 185), outline=INK, width=2)
        d.polygon([(px + pw / 2 - 8, y0 + peak + 9), (px + pw / 2, y0 + peak), (px + pw / 2 + 8, y0 + peak + 9)],
                  fill=(255, 255, 255))
    hx, hy = x0 + 58, y0 + 10
    d.ellipse([hx, hy, hx + 20, hy + 9], fill=(220, 90, 50), outline=INK, width=1)
    d.line([hx - 8, hy - 3, hx + 28, hy - 3], fill=INK, width=2)
    d.line([hx + 20, hy + 4, hx + 32, hy + 1], fill=INK, width=2)
    d.line([hx + 10, hy + 9, hx + 10, hy + 16], fill=INK, width=1)
    d.polygon([(x0 + 78, y1 - 12), (x0 + 112, y1 - 12), (x0 + 104, y1 - 4), (x0 + 86, y1 - 4)],
              fill=(240, 150, 55), outline=INK, width=2)
    figure(d, x0 + 95, y1 - 8, 13)
    for hx2 in (140, 158):
        d.rectangle([x0 + hx2, y0 + 34, x0 + hx2 + 14, y0 + 42], fill=(250, 240, 220), outline=INK)
        d.polygon([(x0 + hx2 - 2, y0 + 34), (x0 + hx2 + 7, y0 + 29), (x0 + hx2 + 16, y0 + 34)], fill=(180, 80, 60))
    wave_row(d, x0 + 4, x1 - 4, y1 - 4, (255, 255, 255), 2, 18)
    num_plate(d, x0 + 6, y1 - 20, "3,915", REGIONS[region], size=14)


def v4_seoul(d, b, region):
    x0, y0, x1, y1 = b
    scene_base(d, b, (232, 240, 250), (238, 228, 205), 0.86)
    d.polygon([(x0 + 20, y0 + 20), (x0 + 70, y0 + 8), (x0 + 120, y0 + 20)], fill=(238, 230, 212), outline=INK, width=2)
    d.rectangle([x0 + 20, y0 + 20, x0 + 120, y0 + 26], fill=(220, 210, 188), outline=INK)
    for cx in range(int(x0 + 28), int(x0 + 116), 15):
        d.rectangle([cx, y0 + 26, cx + 8, y0 + 42], fill=(252, 250, 244), outline=(160, 150, 130), width=1)
    d.rectangle([x0 + 16, y0 + 42, x0 + 124, y0 + 46], fill=(220, 210, 188), outline=INK)
    d.arc([x0 + 10, y0 + 14, x0 + 38, y0 + 34], start=20, end=160, fill=(190, 145, 35), width=3)
    d.ellipse([x0 + 20, y0 + 30, x0 + 29, y0 + 39], fill=(245, 200, 70), outline=INK)
    d.rectangle([x0 + 76, y0 + 28, x0 + 106, y0 + 38], fill=(130, 85, 45), outline=INK, width=2)
    d.line([x0 + 100, y0 + 37, x0 + 122, y1 - 8], fill=(130, 85, 45), width=5)
    d.rectangle([x0 + 70, y1 - 8, x0 + 112, y1 - 3], fill=(90, 60, 30), outline=INK)
    for gx in range(int(x0 + 156), int(x1 - 6), 7):
        d.line([gx, y0 + 26, gx, y1 - 6], fill=(90, 95, 110), width=2)
    d.line([x0 + 154, y0 + 26, x1 - 6, y0 + 26], fill=(90, 95, 110), width=2)
    num_plate(d, x0 + 116, y1 - 20, "5 YEARS", REGIONS[region], size=13)


def v4_climate(d, b, region):
    x0, y0, x1, y1 = b
    scene_base(d, b, (255, 232, 192), (238, 214, 170), 0.76)
    sx, sy = x0 + 20, y0 + 16
    for ang in range(0, 360, 45):
        ex = sx + 13 * math.cos(math.radians(ang))
        ey = sy + 13 * math.sin(math.radians(ang))
        d.line([sx, sy, ex, ey], fill=(245, 170, 40), width=3)
    d.ellipse([sx - 9, sy - 9, sx + 9, sy + 9], fill=(255, 190, 50), outline=INK, width=2)
    tx = x0 + 66
    d.rounded_rectangle([tx, y0 + 3, tx + 13, y0 + 30], radius=6, fill=(255, 255, 255), outline=INK, width=2)
    d.rectangle([tx + 4, y0 + 7, tx + 9, y0 + 30], fill=(215, 35, 35))
    d.ellipse([tx - 3, y0 + 27, tx + 16, y0 + 39], fill=(215, 35, 35), outline=INK, width=2)
    for ty in range(int(y0 + 8), int(y0 + 28), 5):
        d.line([tx + 13, ty, tx + 19, ty], fill=INK, width=1)
    d.polygon([(x0 + 4, y1 - 9), (x0 + 58, y1 - 12), (x0 + 70, y1), (x0 + 4, y1)], fill=(214, 178, 128), outline=INK)
    d.line([x0 + 14, y1 - 8, x0 + 28, y1 - 3], fill=(120, 85, 50), width=2)
    d.line([x0 + 34, y1 - 10, x0 + 46, y1 - 4], fill=(120, 85, 50), width=2)
    d.rectangle([x0 + 104, y1 - 13, x1 - 2, y1], fill=(110, 175, 225))
    wave_row(d, x0 + 106, x1 - 4, y1 - 7, (255, 255, 255), 2, 16)
    d.arc([x0 + 116, y0 + 21, x0 + 146, y0 + 37], start=40, end=330, fill=(31, 120, 180), width=3)
    d.arc([x0 + 124, y0 + 25, x0 + 139, y0 + 33], start=40, end=330, fill=(90, 170, 220), width=2)
    num_plate(d, x0 + 34, y0 + 3, "+3.6\u00b0C", (193, 16, 46), size=13)


def v4_haiti(d, b, region):
    x0, y0, x1, y1 = b
    scene_base(d, b, (216, 240, 250), (232, 214, 180), 0.80)
    for dx, tw, top in [(62, 30, 9), (98, 26, 15), (140, 24, 23)]:
        tx = x0 + dx
        d.polygon([(tx, y1 - 9), (tx + 5, y0 + top), (tx + tw - 5, y0 + top), (tx + tw, y1 - 9)],
                  fill=(168, 176, 188), outline=INK, width=2)
        d.ellipse([tx + 4, y0 + top - 3, tx + tw - 4, y0 + top + 3], fill=(240, 245, 248), outline=INK)
    d.rectangle([x0 + 88, y0 + 24, x0 + 138, y1 - 9], fill=(205, 212, 220), outline=INK, width=2)
    for wx in range(int(x0 + 94), int(x0 + 132), 10):
        d.rectangle([wx, y0 + 28, wx + 6, y0 + 33], fill=(120, 170, 210))
    mini_flag(d, x0 + 12, y0 + 8, 20, 12, "haiti")
    d.rectangle([x0 + 102, y1 - 15, x0 + 144, y1 - 4], fill=(70, 90, 70), outline=INK, width=2)
    d.rectangle([x0 + 112, y1 - 19, x0 + 130, y1 - 15], fill=(70, 90, 70), outline=INK)
    for wx in (110, 132):
        d.ellipse([x0 + wx, y1 - 7, x0 + wx + 7, y1 - 1], fill=(35, 35, 40))
    d.line([x0 + 42, y1 - 16, x0 + 42, y1 - 2], fill=INK, width=3)
    d.line([x0 + 42, y1 - 14, x0 + 100, y1 - 14], fill=(220, 60, 50), width=3)
    for cx in (52, 68, 84):
        figure(d, x0 + cx, y1 - 1, 18)
    num_plate(d, x0 + 6, y1 - 18, "2,500", REGIONS[region], size=13)


ART = {"ukraine": v4_ukraine, "kim": v4_kim, "india": v4_india, "gaza": v4_gaza,
       "riyadh": v4_riyadh, "hormuz": v4_hormuz, "clipper": v4_clipper,
       "markets": v4_markets, "huang": v4_huang, "nepal": v4_nepal,
       "seoul": v4_seoul, "climate": v4_climate, "haiti": v4_haiti}

LAYOUT = {"art": {}, "chips": {}, "chip_art_std": {}, "pins": [], "map_box": None, "panels": {}, "also_count": len(ALSO)}
IMG_REF = {}


def draw_panel(d, p, x, y, w, h):
    region = p["region"]
    rc = REGIONS[region]
    d.rectangle([x, y, x + w, y + h], fill=(255, 253, 248), outline=(205, 195, 175), width=1)
    pad = 7
    # header
    hy = y + 5
    d.ellipse([x + pad, hy, x + pad + 15, hy + 15], fill=rc)
    nf = font(SANS_B, 10)
    ns = str(p["n"])
    d.text((x + pad + 7.5 - text_w(d, ns, nf) / 2, hy + 1.5), ns, font=nf, fill=(255, 255, 255))
    sf, _ = fit_font(d, p["stat"], SANS_B, 9.5, 70, min_size=8)
    sw = text_w(d, p["stat"], sf)
    short = {"Europe": "EUROPE", "Mid. East": "MID EAST", "S. Asia": "S. ASIA", "E. Asia": "E. ASIA",
             "SE Asia": "SE ASIA", "Africa": "AFRICA", "N. America": "N. AMERICA", "Latin Am.": "LATIN AM",
             "Oceania": "OCEANIA", "Global": "GLOBAL"}[region]
    lab = short + " \u00b7 " + p["place"]
    lf, _ = fit_font(d, lab, SANS_B, 10, w - pad * 2 - 19 - sw - 14, min_size=7)
    d.text((x + pad + 19, hy + 2), lab, font=lf, fill=darken(rc, 0.8))
    d.rounded_rectangle([x + w - pad - sw - 8, hy, x + w - pad, hy + 15], radius=3, fill=rc)
    d.text((x + w - pad - sw - 4, hy + 2), p["stat"], font=sf, fill=(255, 255, 255))
    # art (panels carrying extra stats lines trade a little art height for text room)
    n_stats = len(p["stats"].split("\n"))
    if p["hero"]:
        art_h = 92
    elif n_stats >= 3:
        art_h = 40
    elif n_stats == 2:
        art_h = 44
    else:
        art_h = 50
    ab = (x + 1, y + 24, x + w - 1, y + 24 + art_h)
    ART[p["art"]](d, ab, region)
    LAYOUT["art"][str(p["n"])] = list(ab)
    # confidence chip on flat art zone (top-right); panel 5 lifted clear of the roof apex
    cf = font(SANS_B, 9)
    cw = text_w(d, p["chip"], cf) + 10
    cx1, cy0 = ab[2] - 5, ab[1] + (2 if p["n"] == 5 else 5)
    crop = IMG_REF["img"].crop((int(cx1 - cw), int(cy0), int(cx1), int(cy0 + 15))).convert("L")
    LAYOUT["chip_art_std"][str(p["n"])] = round(ImageStat.Stat(crop).stddev[0], 2)
    d.rounded_rectangle([cx1 - cw, cy0, cx1, cy0 + 15], radius=3, fill=CHIPS[p["chip"]])
    d.text((cx1 - cw + 5, cy0 + 2), p["chip"], font=cf, fill=(255, 255, 255))
    LAYOUT["chips"][str(p["n"])] = [cx1 - cw, cy0, cx1, cy0 + 15]
    # text zone (multi-stats-line smalls use tighter leading so nothing reaches the source line)
    ty = ab[3] + 5
    tw = w - pad * 2
    tight = (not p["hero"]) and n_stats >= 2
    hf, hs, hlines = wrap_fit(d, p["headline"], SANS_B, 20 if p["hero"] else (12 if tight else 13), tw, 2, min_size=10)
    for ln in hlines:
        d.text((x + pad, ty), ln, font=hf, fill=INK)
        ty += hs + (1 if tight else 2)
    ty += 1
    df, ds, dlines = wrap_fit(d, p["dek"], SANS, 10.5 if p["hero"] else (8.5 if tight else 9.5), tw, 3 if p["hero"] else 2, min_size=8)
    for ln in dlines:
        d.text((x + pad, ty), ln, font=df, fill=(52, 52, 66))
        ty += ds + (1 if tight else 1.5)
    ty += 1
    for ln in p["stats"].split("\n"):
        lf2, _ = fit_font(d, ln, SANS_B, 10 if p["hero"] else 9, tw, min_size=7)
        d.text((x + pad, ty), ln, font=lf2, fill=darken(rc, 0.75))
        ty += 9.5 if tight else 11.5
    LAYOUT.setdefault("text_end", {})[str(p["n"])] = round(ty, 1)
    # source line anchored at bottom
    sof, _ = fit_font(d, p["sources"], SANS, 9, tw)
    d.text((x + pad, y + h - 15), p["sources"], font=sof, fill=(110, 100, 84))
    LAYOUT["panels"][str(p["n"])] = [x, y, x + w, y + h]


def draw_map(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=PAPER, outline=(205, 195, 175), width=1)
    d.rectangle([x, y, x + w, y + 18], fill=NAVY)
    d.text((x + 7, y + 4), "WHERE IT HAPPENED", font=font(SANS_B, 10), fill=(255, 255, 255))
    mx0, my0, mx1 = x + 1, y + 19, x + w - 1
    map_h = 148
    my1 = my0 + map_h
    d.rectangle([mx0, my0, mx1, my1], fill=SEA)
    lon0, lon1, lat0, lat1 = -175, 185, -58, 82
    sx = (mx1 - mx0) / (lon1 - lon0)
    sy = sx * 1.3
    need = (lat1 - lat0) * sy
    off = (map_h - need) / 2

    def proj(lon, lat):
        return (mx0 + (lon - lon0) * sx, my0 + off + (lat1 - lat) * sy)

    for poly in CONTINENTS:
        pts = [proj(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=(180, 165, 125))
    for n, lat, lon, region, dx, dy in PINS:
        px, py = proj(lon, lat)
        px, py = px + dx, py + dy
        r = 7
        d.ellipse([px - r, py - r, px + r, py + r], fill=REGIONS[region], outline=(255, 255, 255), width=1)
        nf = font(SANS_B, 8)
        ns = str(n)
        d.text((px - text_w(d, ns, nf) / 2, py - 4.5), ns, font=nf, fill=(255, 255, 255))
        LAYOUT["pins"].append({"n": n, "cx": px, "cy": py, "r": r})
    LAYOUT["map_box"] = [mx0, my0, mx1, my1]
    counts = region_counts()
    order = ["Europe", "Mid. East", "S. Asia", "E. Asia", "SE Asia", "Africa", "N. America", "Latin Am.", "Oceania", "Global"]
    ly = my1 + 5
    colw = (w - 12) // 2
    for i, rname in enumerate(order):
        cx = x + 6 + (i % 2) * colw
        cy = ly + (i // 2) * 13
        d.ellipse([cx, cy + 2, cx + 8, cy + 10], fill=REGIONS[rname])
        d.text((cx + 11, cy), f"{rname} {counts[rname]}", font=font(SANS, 9), fill=INK)
    d.text((x + 6, ly + 5 * 13 + 1), "Pin = story number \u00b7 Global: no pin", font=font(SANS, 8), fill=(110, 100, 84))


def tracked_w(d, s, f, tracking):
    return sum(text_w(d, ch, f) + tracking for ch in s) - tracking


def tracked_text(d, xy, s, f, fill, tracking):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill, anchor="ls")
        x += text_w(d, ch, f) + tracking


def main():
    img = Image.new("RGB", (W, H), PAPER)
    IMG_REF["img"] = img
    d = ImageDraw.Draw(img)
    # masthead (Ora: date dominant, title small; our centered identity): navy kicker bar,
    # small red tracked title kicker with flanking rules, giant centered date line
    d.rectangle([0, 0, W, 26], fill=NAVY)
    d.text((MARGIN, 7), "46 STORIES \u00b7 9 REGIONS \u00b7 13 SCENES", font=font(SANS_B, 11), fill=(255, 255, 255))
    rt = "THURSDAY 3 DECEMBER 2026"
    d.text((CONTENT_R - text_w(d, rt, font(SANS_B, 11)), 7), rt, font=font(SANS_B, 11), fill=(255, 255, 255))
    kf = font(SANS_B, 16)
    kw_ = tracked_w(d, "THE WORLD IN ONE DAY", kf, 4)
    kx = W // 2 - kw_ / 2
    tracked_text(d, (kx, 43), "THE WORLD IN ONE DAY", kf, RED_BAND, 4)
    d.line([MARGIN, 37, kx - 14, 37], fill=RED_BAND, width=2)
    d.line([kx + kw_ + 14, 37, CONTENT_R, 37], fill=RED_BAND, width=2)
    d.text((W // 2, 89), "Thursday 3 December 2026", font=font(SERIF_B, 62), fill=INK, anchor="ms")
    # masthead geometry for QA probes (date bbox must clear the dek band at y=104)
    db = d.textbbox((W // 2, 89), "Thursday 3 December 2026", font=font(SERIF_B, 62), anchor="ms")
    LAYOUT["masthead"] = {"kicker_baseline": 43, "kicker_width": round(kw_, 1),
                          "date_bbox": [db[0], db[1], db[2], db[3]], "dek_top": 104}
    # dek band
    d.rectangle([MARGIN, 104, CONTENT_R, 128], fill=DEK_BLUE)
    dek = "Kyiv hit for a third straight day \u00b7 Kim ends 44-year-first state visit \u00b7 India votes 177\u201365 to grow parliament \u00b7 Bitcoin plunges 11.8%"
    df, _ = fit_font(d, dek, SANS_B, 15, CONTENT_R - MARGIN - 16)
    d.text((MARGIN + 8, 109), dek, font=df, fill=(255, 255, 255))
    # KPI band
    kpis = [("24+", "UKRAINE DEAD WED"), ("44", "YEARS"), ("850", "SEATS"),
            ("-11.8%", "BITCOIN"), ("20:14 UTC", "CLIPPER"), ("3,915", "NEPAL DECLARED DEAD")]
    kw = (CONTENT_R - MARGIN) / 6
    for i, (num, lab) in enumerate(kpis):
        kx = MARGIN + i * kw
        if i:
            d.line([kx, 134, kx, 166], fill=(205, 195, 175), width=1)
        nf, _ = fit_font(d, num, SANS_B, 26, kw - 8)
        d.text((kx + (kw - text_w(d, num, nf)) / 2, 133), num, font=nf, fill=RED_BAND if i in (0, 3) else INK)
        lf, _ = fit_font(d, lab, SANS_B, 9, kw - 6)
        d.text((kx + (kw - text_w(d, lab, lf)) / 2, 159), lab, font=lf, fill=(110, 100, 84))
    # UTC band
    d.rectangle([MARGIN, 168, CONTENT_R, 190], fill=BEIGE)
    utc = "UTC \u2014 02:00 Seoul ruling \u00b7 05:53 Kyiv alert \u00b7 14:00 yen talks \u00b7 20:00 Italy rail strike \u00b7 20:14 Clipper flyby"
    uf, _ = fit_font(d, utc, SANS_B, 12, CONTENT_R - MARGIN - 16)
    d.text((MARGIN + 8, 173), utc, font=uf, fill=INK)
    # heroes + map
    draw_panel(d, PANELS[0], 35, 190, 241, 240)
    draw_panel(d, PANELS[1], 285, 190, 218, 240)
    draw_panel(d, PANELS[2], 520, 190, 219, 240)
    draw_map(d, 755, 190, 233, 240)
    # smalls
    for row, yy in enumerate((430, 590)):
        for col in range(5):
            p = PANELS[3 + row * 5 + col]
            draw_panel(d, p, 35 + col * 192.5, yy, 184, 160)
    # ALSO header
    d.rectangle([MARGIN, 750, CONTENT_R, 772], fill=RED_BAND)
    d.text((MARGIN + 8, 755), "ALSO TODAY \u2014 33 MORE STORIES", font=font(SANS_B, 12), fill=(255, 255, 255))
    counts = region_counts()
    hdr = " \u00b7 ".join(f"{r} {counts[r]}" for r in ["Europe", "SE Asia", "Mid. East", "E. Asia", "Latin Am."])
    hf, _ = fit_font(d, hdr, SANS, 10, 430)
    d.text((CONTENT_R - 8 - text_w(d, hdr, hf), 756), hdr, font=hf, fill=(255, 255, 255))
    # ALSO rows (column-major: 14-24, 25-35, 36-46); first-version type size restored:
    # 10.5px nominal per line (Ora: recheck's uniform 7.75px read too small), fitted
    # per line in 0.25 steps with a 9.5 floor; columns widened (gap 6, text offset 17)
    colw = (CONTENT_R - MARGIN - 12) / 3
    also_sizes = {}
    for i, (n, region, txt) in enumerate(ALSO):
        col, row = i // 11, i % 11
        ax = MARGIN + col * (colw + 6)
        ay = 776 + row * 15.5
        asize = 10.5
        while asize > 9.5 and text_w(d, txt, font(SANS, asize)) > colw - 19:
            asize -= 0.25
        also_sizes[str(n)] = asize
        d.text((ax, ay), str(n), font=font(SANS_B, 10), fill=REGIONS[region])
        d.text((ax + 17, ay), txt, font=font(SANS, asize), fill=INK)
    LAYOUT["also_font_sizes"] = also_sizes
    # DATE CHECK
    d.rectangle([MARGIN, 942, CONTENT_R, 1010], fill=(255, 253, 248), outline=(205, 195, 175), width=1)
    d.rounded_rectangle([MARGIN + 7, 947, MARGIN + 97, 962], radius=3, fill=(193, 16, 46))
    d.text((MARGIN + 14, 949), "DATE CHECK", font=font(SANS_B, 10), fill=(255, 255, 255))
    d.text((MARGIN + 104, 949), "Adjacent-day stories named here, never pictured as 3 Dec", font=font(SANS, 10), fill=INK)
    for j, line in enumerate((DATE_L1, DATE_L2)):
        lf3, _ = fit_font(d, line, SANS, 9.5, CONTENT_R - MARGIN - 14, min_size=7)
        d.text((MARGIN + 7, 965 + j * 12), line, font=lf3, fill=(52, 52, 66))
    # HOW SURE legend
    lx = MARGIN + 7
    d.text((lx, 992), "HOW SURE:", font=font(SANS_B, 9), fill=INK)
    lx += 62
    for name, col in CHIPS.items():
        d.rounded_rectangle([lx, 991, lx + 12, 1003], radius=2, fill=col)
        d.text((lx + 15, 992), name, font=font(SANS_B, 9), fill=INK)
        lx += 15 + text_w(d, name, font(SANS_B, 9)) + 14
    d.text((lx + 2, 992), "\u00b7 Sources on every panel", font=font(SANS, 9), fill=(110, 100, 84))
    out = HERE / "entry.png"
    img.save(out, "JPEG", quality=82, subsampling=2)
    img.save("/tmp/entry_full.jpg", "JPEG", quality=90)
    img.resize((300, 300), Image.LANCZOS).save("/tmp/entry_300.jpg", "JPEG", quality=90)
    Path("/tmp/layout.json").write_text(json.dumps(LAYOUT))
    print(f"wrote {out} bytes={out.stat().st_size}")


if __name__ == "__main__":
    main()
