# Build the component-side parts the board model lacks from ASRock's GenCAD layout (bc-250.com/public/cad):
# pin positions give each part's place and orientation, the DEVICES section's part text its package, and the
# package its body (standard sizes; heights are the packages' nominal maxima).
import FreeCAD as App, Part, math, re, json
V = App.Vector
import os, sys
# ASRock_AMD_BC-250_ISL_X5R_r1.00.cad from bc-250.com/public/cad (GenCAD, mil), its path in BC250_GENCAD
CAD = os.environ["BC250_GENCAD"]
# run it as a macro in FreeCAD's GUI: a headless save (freecadcmd) drops the file's view data, every colour with it
BOARD = os.environ.get("BC250_FCSTD") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "bc250.FCStd")
if not App.GuiUp:
    print("warning: without the GUI the save drops bc250.FCStd's colours")
MIL = 0.0254
Y_OFF = 19.35        # board model Y = GenCAD Y - 19.35 (X is the same)
FACE = 1.6           # component face

L = open(CAD, errors="ignore").read().split("\n")
def section(name):
    return L[L.index("$" + name) + 1:L.index("$END" + name)]
pins = {}; outline = {}; cur = None
for ln in section("SHAPES"):
    p = ln.split()
    if not p: continue
    if p[0] == "SHAPE": cur = p[1]; pins[cur] = []; outline[cur] = []
    elif cur and p[0] == "PIN": pins[cur].append((float(p[3]) * MIL, float(p[4]) * MIL - Y_OFF))
    elif cur and p[0] in ("LINE", "ARC"):
        v = [float(x) * MIL for x in p[1:5]]; outline[cur] += [(v[0], v[1] - Y_OFF), (v[2], v[3] - Y_OFF)]
layer = {}; cur = None
for ln in section("COMPONENTS"):
    p = ln.split()
    if p and p[0] == "COMPONENT": cur = p[1]
    elif p and p[0] == "LAYER" and cur: layer[cur] = p[1]
part = {}; cur = None
for ln in section("DEVICES"):
    if ln.startswith("DEVICE "): cur = ln.split()[1]
    elif ln.startswith("PART") and cur: part[cur] = ln[4:].strip()

CHIP = {"0201": (0.6, 0.3, 0.33), "0402": (1.0, 0.5, 0.55), "1005": (1.0, 0.5, 0.55), "0603": (1.6, 0.8, 0.9),
        "1608": (1.6, 0.8, 0.9), "0805": (2.0, 1.25, 1.4), "2012": (2.0, 1.25, 1.4), "1206": (3.2, 1.6, 1.7),
        "3216": (3.2, 1.6, 1.7), "1210": (3.2, 2.5, 2.0)}
def rule(ref, text):
    """(kind, L, W, H): 'axis' = L along the pins' main axis, 'bbox' = round the pins with margin L, 'cyl' = standing
    cylinder of diameter L; None to skip."""
    t = text.upper()
    if re.match(r"(TP|NS|PJP|H\d|CT\d)", ref) or "NET_SHORT" in t or "SHORTPIN" in t: return None
    if "BGA" in t and "GCAP" not in t: return ("bbox", 0.5, 0, 1.5)
    m = re.search(r"GCAP(\d{4})_(\d+)_(\d+)H", t)
    if m:
        l, w, _ = CHIP[m.group(1)]; return ("axis", l, w, float(m.group(2) + "." + m.group(3)))
    for k, (l, w, h) in CHIP.items():
        if k in t and not any(s in t for s in ("SOT", "SOD", "DFN", "QFN", "SOP", "SOIC")):
            m = re.search(r"C\d{4}_H(\d+)", t)
            return ("axis", l, w, int(m.group(1)) / 100 if m else h)
    if "SOT-23" in t or "SOT23" in t: return ("sot23", 2.9, 2.5, 1.12)
    if any(k in t for k in ("SOT363", "SOT-363", "SOT-323", "SC70", "SC-88")): return ("bbox", 0.4, 0, 1.0)
    if "SOD-123" in t or "SOD123" in t: return ("axis", 3.7, 1.6, 1.35)
    if "SOT457" in t or "SOT-457" in t: return ("bbox", 0.4, 0, 1.1)
    if "SOD-523" in t: return ("axis", 1.6, 0.8, 0.7)
    if "SOD-323" in t: return ("axis", 2.5, 1.3, 1.1)
    m = re.search(r"DFN\d+P(\d+)X(\d+)X(\d+)", t)
    if m: return ("bbox", 0.2, 0, int(m.group(3)) / 100)
    if "DFN" in t: return ("bbox", 0.3, 0, 1.1)              # DFN5*6 power MOSFETs and the like: 1.0..1.1
    if "QFN" in t or "HVQF" in t: return ("bbox", 0.6, 0, 1.0)
    if "LQFP" in t: return ("bbox", 0.0, 0, 1.6)
    m = re.search(r"SO8_1_(\d+)H", t)
    if m: return ("bbox", 0.2, 0, 1 + int(m.group(1)) / 100)
    if "200MIL" in t: return ("bbox", 0.2, 0, 2.16)
    if any(k in t for k in ("SOP", "SOIC", "SO-8", "S-8")): return ("bbox", 0.2, 0, 1.75)
    if "4R8P" in t: return ("bbox", 0.3, 0, 0.6)
    if "CAP PL" in t: return ("cyl", 6.3, 0, 8.3)            # 6.3 x 8 polymer, on its 0.3 mm base
    if "PCMC063T" in t or "PCMB063T" in t: return ("box", 7.0, 6.6, 3.0)
    if "PCMB042T" in t: return ("box", 4.4, 4.2, 2.0)
    if "INDUCTOR" in t: return ("bbox", 2.0, 0, 5.0)         # TRIO EM series: no datasheet height found, 5 assumed
    if "3.2*2.5" in t: return ("box", 3.2, 2.5, 0.8)
    if "HC-49S" in t: return ("box", 11.0, 4.7, 3.6)
    if "XTAL" in t and "DIP" in t: return ("box", 8.2, 3.1, 3.1)   # 32.768 kHz can, lying down
    if "LED" in t and "SIDE" in t: return ("axis", 3.2, 1.0, 1.5)
    return None

d = App.openDocument(BOARD)
have = {o.Label.split()[0] for o in d.Objects}
fins = [o for o in d.Objects if o.Label == "Fin_stack"][0].Shape.BoundBox
solids = []; tall = []; skipped = []; made = []
for ref, ps in pins.items():
    if layer.get(ref) != "TOP" or ref in have or not ps: continue
    r = rule(ref, part.get(ref, ""))
    if r is None: skipped.append(ref); continue
    kind, a, b, h = r
    xs = [p[0] for p in ps]; ys = [p[1] for p in ps]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    # parts wholly under the heatsink (modelled as a solid block down to the board) are left out; ones reaching
    # out past its outline are kept
    if (fins.XMin < min(xs) - 1 and max(xs) + 1 < fins.XMax and fins.YMin < min(ys) - 1 and max(ys) + 1 < fins.YMax
            and h < 9):
        skipped.append(ref + "(under heatsink)"); continue
    if kind in ("axis", "sot23") and len(ps) >= 2:
        if kind == "sot23" and len(ps) == 3:
            ux, uy = ps[1][0] - ps[0][0], ps[1][1] - ps[0][1]
            cx = (ps[0][0] + ps[1][0] + 2 * ps[2][0]) / 4; cy = (ps[0][1] + ps[1][1] + 2 * ps[2][1]) / 4
        else:
            ux, uy = ps[-1][0] - ps[0][0], ps[-1][1] - ps[0][1]
        ang = math.degrees(math.atan2(uy, ux))
        s = Part.makeBox(a, b, h, V(-a / 2, -b / 2, FACE))
        s.rotate(V(0, 0, 0), V(0, 0, 1), ang); s.translate(V(cx, cy, 0))
    elif kind == "cyl":
        s = Part.makeCylinder(a / 2, h, V(cx, cy, FACE))
    elif kind == "box":
        ox, oy = (a, b) if (max(xs) - min(xs)) >= (max(ys) - min(ys)) else (b, a)
        s = Part.makeBox(ox, oy, h, V(cx - ox / 2, cy - oy / 2, FACE))
    else:
        w = max(max(xs) - min(xs), 0.3) + 2 * a; l = max(max(ys) - min(ys), 0.3) + 2 * a
        s = Part.makeBox(w, l, h, V(cx - w / 2, cy - l / 2, FACE))
    (tall if h >= 2.5 else solids).append(s); made.append(ref)
for name, group, col in (("SMD_parts", solids, (0.18, 0.18, 0.2)), ("SMD_tall_parts", tall, (0.35, 0.3, 0.25))):
    o = d.getObject(name) or d.addObject("Part::Feature", name)
    o.Label = name; o.Shape = Part.makeCompound(group)
    if App.GuiUp: o.ViewObject.ShapeColor = col
# inside the board's App::Part, so a document linking the board (layout_v2) loads them with it
grp = d.getObject("BC250")
for name in ("SMD_parts", "SMD_tall_parts"):
    o = d.getObject(name)
    if not o.Shape.Solids: d.removeObject(name)
    elif o not in grp.Group: grp.addObject(o)
d.recompute(); d.saveAs(BOARD)
print("SMD made", len(made), "small", len(solids), "tall", len(tall), "skipped", len(skipped))
print("SMD skipped", [s for s in skipped if "under" not in s][:60])
App.closeDocument(d.Name)
