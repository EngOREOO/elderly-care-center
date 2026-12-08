#!/usr/bin/env python3
"""Generate docs/ERD.svg — Chen-notation ER diagram of the Elderly Care Center.

Notation:
  rectangle            = strong entity        double rectangle = weak entity
  diamond              = relationship         double diamond   = identifying relationship
  ellipse              = attribute            underlined       = key attribute
  dashed underline     = partial key          double ellipse   = multivalued attribute
  dashed ellipse       = derived attribute    ellipse->ellipse = composite attribute
  single line          = partial participation   double line   = total participation
"""
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 2460, 2120
import math


def polar(deg, r, cx=1200, cy=1060):
    a = math.radians(deg)
    return round(cx + r * math.cos(a)), round(cy + r * math.sin(a))

INK = "#1f2933"
ENT_FILL, REL_FILL, ATT_FILL = "#dbeafe", "#fef3c7", "#ffffff"
FONT = "font-family='Helvetica, Arial, sans-serif'"

shapes, lines, labels = [], [], []

# ---------------------------------------------------------------- model
ENT = {   # name: (x, y, weak)
    "STAFF":             (1200, 330, False),
    "RESIDENT":          (1200, 1060, False),
    "CHECKUP":           (330, 690, False),
    "ACTIVITY":          (2080, 690, False),
    "ROOM":              (420, 1800, False),
    "EMERGENCY_CONTACT": (960, 1800, True),
    "MEDICATION":        (1480, 1800, False),
    "VISIT":             (1990, 1800, False),
}
REL = {   # name: (x, y, identifying)
    "SUPERVISES":     (1720, 330, False),
    "CARES_FOR":      (1200, 700, False),
    "PERFORMS":       (740, 500, False),
    "UNDERGOES":      (740, 880, False),
    "LEADS":          (1660, 500, False),
    "JOINS":          (1660, 880, False),
    "OCCUPIES":       (520, 1500, False),
    "HAS_CONTACT":    (960, 1500, True),
    "TAKES":          (1440, 1500, False),
    "RECEIVES_VISIT": (1900, 1500, False),
}
# (relationship, entity, cardinality, total participation?, role/anchor offset)
LINKS = [
    ("SUPERVISES", "STAFF", "1", False, (75, -16), "supervisor"),
    ("SUPERVISES", "STAFF", "N", False, (75, 16), "supervisee"),
    ("CARES_FOR", "STAFF", "M", False, None, None),
    ("CARES_FOR", "RESIDENT", "N", False, None, None),
    ("PERFORMS", "STAFF", "1", False, None, None),
    ("PERFORMS", "CHECKUP", "N", True, None, None),
    ("UNDERGOES", "RESIDENT", "1", False, None, None),
    ("UNDERGOES", "CHECKUP", "N", True, None, None),
    ("LEADS", "STAFF", "1", False, None, None),
    ("LEADS", "ACTIVITY", "N", True, None, None),
    ("JOINS", "RESIDENT", "M", False, None, None),
    ("JOINS", "ACTIVITY", "N", False, None, None),
    ("OCCUPIES", "RESIDENT", "N", True, None, None),
    ("OCCUPIES", "ROOM", "1", False, None, None),
    ("HAS_CONTACT", "RESIDENT", "1", False, None, None),
    ("HAS_CONTACT", "EMERGENCY_CONTACT", "N", True, None, None),
    ("TAKES", "RESIDENT", "M", False, None, None),
    ("TAKES", "MEDICATION", "N", False, None, None),
    ("RECEIVES_VISIT", "RESIDENT", "1", False, None, None),
    ("RECEIVES_VISIT", "VISIT", "N", True, None, None),
]
# label position along a link (fraction from diamond, side of line) where the default collides
LABEL_TWEAK = {("UNDERGOES", "RESIDENT"): (0.3, -1), ("HAS_CONTACT", "RESIDENT"): (0.35, 1)}
# attributes: owner -> list of (label, x, y, kind, children)
# kind: key | partial | multi | derived | plain
ATTR = {
    "STAFF": [
        ("Staff_ID", 870, 150, "key", []),
        ("Name", 1050, 110, "plain", [("First_Name", 910, 40), ("Last_Name", 1190, 40)]),
        ("Role", 1330, 120, "plain", []),
        ("Hire_Date", 840, 235, "plain", []),
        ("Salary", 1450, 215, "plain", []),
        ("Phone", 850, 320, "multi", []),
    ],
    "RESIDENT": [
        ("Resident_ID", *polar(195, 270), "key", []),
        ("National_ID", *polar(180, 280), "plain", []),
        ("Name", *polar(160, 230), "plain", [("First_Name", *polar(173, 430)), ("Last_Name", *polar(158, 420))]),
        ("Birth_Date", *polar(-13, 260), "plain", []),
        ("Age", *polar(0, 440), "derived", []),
        ("Gender", *polar(13, 250), "plain", []),
        ("Status", *polar(44, 250), "plain", []),
        ("Admission_Date", *polar(96, 300), "plain", []),
        ("Allergy", *polar(76, 210), "multi", []),
    ],
    "CHECKUP": [
        ("Checkup_ID", 120, 560, "key", []),
        ("Checkup_Date", 110, 640, "plain", []),
        ("Blood_Pressure", 110, 720, "plain", []),
        ("Heart_Rate", 130, 800, "plain", []),
        ("Notes", 330, 820, "plain", []),
    ],
    "ACTIVITY": [
        ("Activity_ID", 2300, 560, "key", []),
        ("Title", 2330, 630, "plain", []),
        ("Activity_Date", 2310, 700, "plain", []),
        ("Start_Time", 2310, 770, "plain", []),
        ("Location", 2140, 830, "plain", []),
    ],
    "ROOM": [
        ("Room_No", 170, 1680, "key", []),
        ("Floor", 150, 1770, "plain", []),
        ("Room_Type", 160, 1860, "plain", []),
        ("Capacity", 300, 1950, "plain", []),
        ("Daily_Rate", 530, 1960, "plain", []),
    ],
    "EMERGENCY_CONTACT": [
        ("Contact_Name", 720, 1920, "partial", []),
        ("Relationship", 930, 1980, "plain", []),
        ("Phone", 1110, 1930, "plain", []),
        ("Address", 1170, 1700, "plain", [("Street", 1190, 1600), ("City", 1320, 1690)]),
    ],
    "MEDICATION": [
        ("Med_ID", 1330, 1950, "key", []),
        ("Med_Name", 1520, 1980, "plain", []),
        ("Form", 1680, 1930, "plain", []),
        ("Strength", 1690, 1720, "plain", []),
    ],
    "VISIT": [
        ("Visit_ID", 1830, 1960, "key", []),
        ("Visitor_Name", 2030, 2000, "plain", []),
        ("Visit_Date", 2240, 1950, "plain", []),
        ("Time_In", 2290, 1860, "plain", []),
        ("Time_Out", 2300, 1770, "plain", []),
        ("Purpose", 2250, 1680, "plain", []),
    ],
    # relationship attributes
    "CARES_FOR": [("Shift", 1000, 700, "plain", [])],
    "TAKES": [
        ("Dosage", 1650, 1440, "plain", []),
        ("Frequency", 1680, 1530, "plain", []),
        ("Start_Date", 1640, 1620, "plain", []),
    ],
}


# ---------------------------------------------------------------- helpers
def pos(name):
    if name in ENT:
        return ENT[name][:2]
    if name in REL:
        return REL[name][:2]
    raise KeyError(name)


def text(x, y, s, size=14, weight="normal", deco=None, color=INK):
    t = escape(s)
    lines_out = [f"<text x='{x}' y='{y + size * 0.35:.1f}' text-anchor='middle' {FONT} "
                 f"font-size='{size}' font-weight='{weight}' fill='{color}'>{t}</text>"]
    if deco:
        w = len(s) * size * 0.56
        dash = " stroke-dasharray='5,3'" if deco == "dashed" else ""
        lines_out.append(f"<line x1='{x - w / 2:.1f}' y1='{y + size * 0.55:.1f}' x2='{x + w / 2:.1f}' "
                         f"y2='{y + size * 0.55:.1f}' stroke='{INK}' stroke-width='1.3'{dash}/>")
    return "".join(lines_out)


def ellipse(x, y, label, kind):
    rx = max(44, len(label) * 4.3 + 18)
    ry = 21
    dash = " stroke-dasharray='6,4'" if kind == "derived" else ""
    s = f"<ellipse cx='{x}' cy='{y}' rx='{rx:.1f}' ry='{ry}' fill='{ATT_FILL}' stroke='{INK}' stroke-width='1.5'{dash}/>"
    if kind == "multi":
        s += f"<ellipse cx='{x}' cy='{y}' rx='{rx - 5:.1f}' ry='{ry - 5}' fill='none' stroke='{INK}' stroke-width='1.2'/>"
    deco = {"key": "solid", "partial": "dashed"}.get(kind)
    s += text(x, y, label, 13, deco=deco)
    shapes.append(s)


def line(a, b, double=False):
    (x1, y1), (x2, y2) = a, b
    if not double:
        lines.append(f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{INK}' stroke-width='1.5'/>")
        return
    dx, dy = x2 - x1, y2 - y1
    n = (dx * dx + dy * dy) ** 0.5 or 1
    ox, oy = -dy / n * 3, dx / n * 3
    for k in (1, -1):
        lines.append(f"<line x1='{x1 + k * ox:.1f}' y1='{y1 + k * oy:.1f}' x2='{x2 + k * ox:.1f}' "
                     f"y2='{y2 + k * oy:.1f}' stroke='{INK}' stroke-width='1.5'/>")


def entity(name, x, y, weak):
    w = max(150, len(name) * 10.5 + 30)
    h = 54
    s = f"<rect x='{x - w / 2:.1f}' y='{y - h / 2}' width='{w:.1f}' height='{h}' fill='{ENT_FILL}' stroke='{INK}' stroke-width='2'/>"
    if weak:
        s += f"<rect x='{x - w / 2 + 6:.1f}' y='{y - h / 2 + 6}' width='{w - 12:.1f}' height='{h - 12}' fill='none' stroke='{INK}' stroke-width='1.5'/>"
    s += text(x, y, name, 15, "bold")
    shapes.append(s)


def diamond(name, x, y, ident):
    hw = max(78, len(name) * 6.2 + 26)
    hh = 40
    pts = f"{x},{y - hh} {x + hw},{y} {x},{y + hh} {x - hw},{y}"
    s = f"<polygon points='{pts}' fill='{REL_FILL}' stroke='{INK}' stroke-width='2'/>"
    if ident:
        k = 8
        pts2 = f"{x},{y - hh + k * .6} {x + hw - k},{y} {x},{y + hh - k * .6} {x - hw + k},{y}"
        s += f"<polygon points='{pts2}' fill='none' stroke='{INK}' stroke-width='1.5'/>"
    s += text(x, y, name, 12, "bold")
    shapes.append(s)


def card_label(x, y, s, role=None):
    labels.append(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='12' fill='#ffffff' stroke='#9a3412' stroke-width='1.3'/>"
                  + text(round(x, 1), round(y, 1), s, 13, "bold", color="#9a3412"))
    if role:
        labels.append(text(round(x, 1), round(y - 22, 1), role, 11, color="#475569"))


# ---------------------------------------------------------------- draw
# attributes (lines first)
for owner, attrs in ATTR.items():
    ox, oy = pos(owner)
    for label, x, y, kind, kids in attrs:
        line((ox, oy), (x, y))
        ellipse(x, y, label, kind)
        for kl, kx, ky in kids:
            line((x, y), (kx, ky))
            ellipse(kx, ky, kl, "plain")

# relationship links
for rel, ent, card, total, anchor, role in LINKS:
    rx, ry = pos(rel)
    ex, ey = pos(ent)
    if anchor:  # recursive relationship: two lines from the entity's side to the diamond's tip
        ax, ay = ex + anchor[0], ey + anchor[1]
        tip = (rx - (max(78, len(rel) * 6.2 + 26)), ry)
        line(tip, (ax, ay), total)
        mx, my = (ax + tip[0]) / 2, (ay + tip[1]) / 2
        card_label(mx, my + (-16 if anchor[1] < 0 else 16), card, role if anchor[1] < 0 else None)
        if anchor[1] > 0:
            labels.append(text(round(mx), round(my + 40), role, 11, color="#475569"))
        continue
    line((rx, ry), (ex, ey), total)
    t, side = LABEL_TWEAK.get((rel, ent), (0.5, 1))
    cx, cy = rx + (ex - rx) * t, ry + (ey - ry) * t
    dx, dy = ex - rx, ey - ry
    n = (dx * dx + dy * dy) ** 0.5 or 1
    card_label(cx + side * (-dy / n) * 18, cy + side * (dx / n) * 18, card)

for name, (x, y, weak) in ENT.items():
    entity(name, x, y, weak)
for name, (x, y, ident) in REL.items():
    diamond(name, x, y, ident)

legend = [
    "Legend",
    "Rectangle = entity · Double rectangle = weak entity",
    "Diamond = relationship · Double diamond = identifying relationship",
    "Underlined = key · Dashed underline = partial key",
    "Double ellipse = multivalued · Dashed ellipse = derived",
    "Double line = total participation · 1 / N / M = cardinality",
]
lg = [f"<rect x='1760' y='24' width='680' height='{len(legend) * 24 + 16}' rx='8' fill='#f8fafc' stroke='#cbd5e1'/>"]
for i, s in enumerate(legend):
    lg.append(f"<text x='1778' y='{50 + i * 24}' {FONT} font-size='{14 if i == 0 else 13}' "
              f"font-weight='{'bold' if i == 0 else 'normal'}' fill='{INK}'>{escape(s)}</text>")

title = (f"<text x='40' y='{H - 30}' {FONT} font-size='26' font-weight='bold' fill='{INK}'>"
         "Elderly Care Center — ER Diagram (Chen notation)</text>")

svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' viewBox='0 0 {W} {H}'>"
       f"<rect width='100%' height='100%' fill='#ffffff'/>"
       + "".join(lines) + "".join(shapes) + "".join(labels) + "".join(lg) + title + "</svg>")

out = Path(__file__).resolve().parent.parent / "docs" / "ERD.svg"
out.write_text(svg, encoding="utf-8")
print(f"wrote {out}")
