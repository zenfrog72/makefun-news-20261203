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


ART = {"ukraine": art_ukraine, "kim": art_kim, "india": art_india, "gaza": art_gaza,
       "riyadh": art_riyadh, "hormuz": art_hormuz, "clipper": art_clipper,
       "markets": art_markets, "huang": art_huang, "nepal": art_nepal,
       "seoul": art_seoul, "climate": art_climate, "haiti": art_haiti}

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
    d.rectangle([MARGIN, 104, CONTENT_R, 128], fill=RED_BAND)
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
    d.rectangle([MARGIN, 750, CONTENT_R, 772], fill=NAVY)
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
