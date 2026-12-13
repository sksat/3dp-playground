# Floor seam joint variants for the comparison page (joints/index.html): a 60 mm strip of the floor across a seam,
# with a stub of the side wall, built the way bc250_case.py builds the real seam. Writes one STL per part and a
# metrics.json (play, overhangs, parts). Run with freecadcmd.
import json
import math
import os

import FreeCAD as App
import Mesh
import MeshPart
import Part

V = App.Vector
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "joints")

W, T0, T1 = 25.0, -3.0, 3.5          # half width of the strip, floor bottom and top (thickened band)
WALL_Y, WALL_H = 25.0, 20.0          # wall inner face and height
L = 30.0                             # length of each piece from the seam
SG = 0.1                             # half the seam gap
DC = 0.25                            # flank clearance


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(c, d, h, axis):
    return Part.makeCylinder(d / 2, h, V(*c), V(*axis))


def prism(pts, z0, z1):
    f = Part.Face(Part.makePolygon([V(x, y, z0) for x, y in pts] + [V(pts[0][0], pts[0][1], z0)]))
    return f.extrude(V(0, 0, z1 - z0))


def piece(side):
    x0, x1 = (-L, -SG) if side < 0 else (SG, L)
    return box(x0, -W, T0, x1, WALL_Y, T1).fuse(box(x0, WALL_Y, T0, x1, WALL_Y + 3.0, WALL_H))


def tongue_pts(grow=0.0, flip=1):
    # neck 7 mm wide at the seam, 17 mm at the end, 12.5 mm long (the case's dovetail)
    p = [(-0.5, -3.5 - grow), (12.0 + grow, -8.5 - grow), (12.0 + grow, 8.5 + grow), (-0.5, 3.5 + grow)]
    return [(flip * x, y) for x, y in p]


def ears(left, right, nut=True):
    # vertical plates on the wall's inside face either side of the seam, pulled together by an M3 x 16 and a nut
    ye0, ye1, zc = 15.0, WALL_Y, 11.0
    le = box(-8.0, ye0, T1 - 0.01, -SG, ye1 + 0.01, WALL_H)
    re = box(SG, ye0, T1 - 0.01, 8.0, ye1 + 0.01, WALL_H)
    hole = cyl((-9.0, 20.0, zc), 3.4, 18.0, (1, 0, 0))
    # teardrop top so the horizontal hole prints without a flat roof
    tear = Part.Face(Part.makePolygon([V(-9.0, 20.0 - 1.2, zc + 1.2), V(-9.0, 20.0, zc + 2.4), V(-9.0, 20.0 + 1.2, zc + 1.2), V(-9.0, 20.0 - 1.2, zc + 1.2)])).extrude(V(18.0, 0, 0))
    left = left.fuse(le).cut([hole, tear])
    right = right.fuse(re).cut([hole, tear])
    if nut:
        # M3 nut pocket from the right ear's outer face, 5.5 mm across flats + 0.3
        r = 3.35
        nutp = Part.Face(Part.makePolygon([V(5.6, 20.0 + r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in range(30, 391, 60)])).extrude(V(3.0, 0, 0))
        right = right.cut(nutp)
    bolt = cyl((-11.0, 20.0, zc), 5.5, 2.0, (1, 0, 0)).fuse(cyl((-9.0, 20.0, zc), 3.0, 16.0, (1, 0, 0)))
    r = 3.175
    nutm = Part.Face(Part.makePolygon([V(5.6, 20.0 + r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a))) for a in range(30, 391, 60)])).extrude(V(2.4, 0, 0))
    nutm = nutm.cut(cyl((5.0, 20.0, zc), 3.0, 4.0, (1, 0, 0)))
    return left, right, {"bolt": bolt, "nut": nutm}


def v_through_dovetail():
    l, r = piece(-1), piece(1)
    l = l.fuse(prism(tongue_pts(), T0, T1))
    r = r.cut(prism(tongue_pts(DC), T0 - 1, T1 + 1))
    return {"left": l, "right": r}, {"move": {"right": [0, 0, 28]}}


def v_dovetail_ears():
    p, _ = v_through_dovetail()
    l, r, extra = ears(p["left"], p["right"])
    return {"left": l, "right": r, **extra}, {"move": {"right": [0, 0, 28], "bolt": [-26, 0, 0], "nut": [16, 0, 0]}}


def v_jigsaw():
    l, r = piece(-1), piece(1)
    tk = box(-0.5, -3.0, T0, 4.0, 3.0, T1).fuse(Part.makeCylinder(6.0, T1 - T0, V(9.0, 0, T0)))
    sk = box(-1.0, -3.0 - DC, T0 - 1, 4.0, 3.0 + DC, T1 + 1).fuse(Part.makeCylinder(6.0 + DC, T1 - T0 + 2, V(9.0, 0, T0 - 1)))
    return {"left": l.fuse(tk), "right": r.cut(sk)}, {"move": {"right": [0, 0, 28]}}


def v_ears_only():
    l, r = piece(-1), piece(1)
    l, r, extra = ears(l, r)
    return {"left": l, "right": r, **extra}, {"move": {"right": [0, 0, 28], "bolt": [-26, 0, 0], "nut": [16, 0, 0]}}


def v_lap_dovetail():
    # the earlier joint: tongue in the lower 3.5 mm, the right piece's floor roofs over it (prints as a bridge)
    l, r = piece(-1), piece(1)
    lap = 0.5
    l = l.fuse(prism(tongue_pts(), T0, lap))
    r = r.cut(prism(tongue_pts(DC), T0 - 1, lap + DC))
    return {"left": l, "right": r}, {"move": {"right": [0, 0, 28]}}


def screw_nut(x, y):
    # vertical M3 x 8 countersunk from the top, nut in a pocket open to the bed (no roof)
    head = Part.makeCone(1.5, 3.0, 1.5, V(x, y, T1 - 1.5), V(0, 0, 1))
    shank = cyl((x, y, T1 - 8.0), 3.0, 8.0, (0, 0, 1))
    r = 3.175
    nut = Part.Face(Part.makePolygon([V(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), T0) for a in range(0, 361, 60)])).extrude(V(0, 0, 2.4))
    nut = nut.cut(cyl((x, y, T0 - 1), 3.0, 5.0, (0, 0, 1)))
    hole = cyl((x, y, T0 - 1), 3.4, T1 - T0 + 2, (0, 0, 1))
    cone = Part.makeCone(1.7, 3.2, 1.5, V(x, y, T1 - 1.5), V(0, 0, 1))
    r2 = 3.35
    pocket = Part.Face(Part.makePolygon([V(x + r2 * math.cos(math.radians(a)), y + r2 * math.sin(math.radians(a)), T0 - 0.01) for a in range(0, 361, 60)])).extrude(V(0, 0, 2.6))
    return head.fuse(shank), nut, [hole, cone, pocket]


def v_tenon():
    # a tenon from the left floor's end, slid in along X: flat bottom on the bed, 45 deg flanks, a short flat top
    # (5.4 mm bridge); one vertical screw through the right piece and the tenon stops it pulling out
    l, r = piece(-1), piece(1)
    sec = [(-3.0, T0), (3.0, T0), (6.0, 0.0), (2.7, 3.0), (-2.7, 3.0), (-6.0, 0.0)]
    def ten(grow):
        # the socket grows by the clearance and runs 1 mm below the bed so it opens cleanly at the bottom
        pts = [(y + math.copysign(grow, y), z + grow if z > T0 else (z - 1.0 if grow else z)) for y, z in sec]
        f = Part.Face(Part.makePolygon([V(-0.5 - grow, y, z) for y, z in pts] + [V(-0.5 - grow, pts[0][0], pts[0][1])]))
        return f.extrude(V(15.5 + 2 * grow, 0, 0))
    l = l.fuse(ten(0.0))
    r = r.cut(ten(DC))
    screw, nut, cuts = screw_nut(8.0, 0.0)
    l = l.cut(cuts[0])
    r = r.cut(cuts)
    return {"left": l, "right": r, "screw": screw, "nut": nut}, {"move": {"right": [26, 0, 0], "screw": [0, 0, 30], "nut": [0, 0, -14]}}


def v_slide_rail():
    # a rail along the seam slid in along Y: flat on the bed, its top a 45 deg ramp rising away from the seam, so the
    # groove's roof in the right piece is a 45 deg slope instead of a bridge (the undercut is on the top only)
    l, r = piece(-1), piece(1)
    def rail(g):
        pts = [(-0.5, T0 - (1.0 if g else 0.0)), (4.0 + g, T0 - (1.0 if g else 0.0)), (4.0 + g, 3.0 + g), (-0.5, -1.5 + g)]
        f = Part.Face(Part.makePolygon([V(x, -W - 1, z) for x, z in pts] + [V(pts[0][0], -W - 1, pts[0][1])]))
        return f.extrude(V(0, 2 * W + 2, 0))
    l = l.fuse(rail(0.0).common(box(-1, -W, T0, 7, WALL_Y, T1)))
    r = r.cut(rail(DC))
    return {"left": l, "right": r}, {"move": {"right": [0, -60, 0]}}


def v_dowels_ears():
    # two M3 screw shanks as dowels across the seam (teardrop holes), the wall ears pull it shut
    l, r = piece(-1), piece(1)
    pins, holes = [], []
    for y in (-15.0, 5.0):
        pins.append(cyl((-8.0, y, 0.25), 3.0, 16.0, (1, 0, 0)))
        holes.append(cyl((-9.0, y, 0.25), 3.2, 18.0, (1, 0, 0)).fuse(
            Part.Face(Part.makePolygon([V(-9.0, y - 1.13, 0.25 + 1.13), V(-9.0, y, 0.25 + 2.26), V(-9.0, y + 1.13, 0.25 + 1.13), V(-9.0, y - 1.13, 0.25 + 1.13)])).extrude(V(18.0, 0, 0))))
    l, r = l.cut(holes), r.cut(holes)
    l, r, extra = ears(l, r)
    return {"left": l, "right": r, "pins": pins[0].fuse(pins[1]), **extra}, {"move": {"right": [26, 0, 0], "pins": [8, 0, 0], "bolt": [-26, 0, 0], "nut": [16, 0, 0]}}


def v_snap():
    # a 2 mm arm in the floor that bends sideways, pushed in along X: its hook rides up a ramp, the arm bends into
    # the slot's spare width, and the hook drops into a notch whose back face stops it backing out
    l, r = piece(-1), piece(1)
    arm = box(-0.5, 2.0, T0, 12.0, 4.0, T1).fuse(prism([(9.0, 4.0), (12.0, 4.0), (9.0, 5.2)], T0, T1))
    slot = box(-1.0, 0.5, T0 - 1, 12.6, 4.3, T1 + 1)                   # 1.5 mm spare on the -Y side to bend into
    notch = box(8.8, 4.0, T0 - 1, 12.6, 5.5, T1 + 1)
    return {"left": l.fuse(arm), "right": r.cut([slot, notch])}, {"move": {"right": [26, 0, 0]}}


VARIANTS = [
    ("through_ears", "貫通あり継ぎ＋壁の耳ボルト", v_dovetail_ears),
    ("tenon", "ほぞ差し＋縦ネジ", v_tenon),
    ("dowels_ears", "ダボ＋壁の耳ボルト", v_dowels_ears),
    ("through", "貫通あり継ぎ", v_through_dovetail),
    ("slide", "蟻溝の差し込み", v_slide_rail),
    ("snap", "スナップの爪", v_snap),
    ("jigsaw", "ジグソー（丸いこぶ）", v_jigsaw),
    ("ears", "壁の耳ボルトだけ", v_ears_only),
    ("lap", "重ねあり継ぎ（以前の形）", v_lap_dovetail),
]


def overhang_area(s, zmin):
    a = 0.0
    for f in s.Faces:
        try:
            u0, u1, v0, v1 = f.ParameterRange
            n = f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
        except Exception:
            continue
        if n.z < -0.75 and f.BoundBox.ZMin > zmin + 0.3:      # 45 deg (n.z = -0.71) prints without support
            a += f.Area
    return a


def play(fixed, moving, d):
    for k in range(1, 61):
        m = moving.copy()
        m.translate(V(*(c * k * 0.05 for c in d)))
        if fixed.common(m).Volume > 0.05:
            return round(k * 0.05, 2)
    return None


def run():
    os.makedirs(OUT, exist_ok=True)
    metrics = {}
    for key, name, fn in VARIANTS:
        parts, info = fn()
        # how far the right piece can be pulled away before something bears
        # pins and screws count with the left piece (they sit in its holes); the nut clamps, it is not counted
        extra = [p for n, p in parts.items() if n in ("pins", "screw")]
        fixed = parts["left"].fuse(extra) if extra else parts["left"]
        lockx = play(fixed, parts["right"], (1, 0, 0))
        locky = play(fixed, parts["right"], (0, 1, 0))
        # with ears and a bolt the seam is clamped: no free play
        if "bolt" in parts:
            lockx = 0.0
            locky = locky if locky is not None else 0.2      # the bolt in its 3.4 mm holes
        m = {"name": name, "parts": {}, "play_x": lockx, "play_y": locky, "move": info["move"]}
        for n, s in parts.items():
            mesh = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.25)
            fn_ = f"{key}_{n}.stl"
            mesh.write(os.path.join(OUT, fn_))
            m["parts"][n] = {"file": fn_, "overhang_mm2": round(overhang_area(s, s.BoundBox.ZMin), 1) if n in ("left", "right") else None,
                             "valid": s.isValid(), "solids": len(s.Solids)}
        metrics[key] = m
        print(key, m["play_x"], m["play_y"], {n: v["overhang_mm2"] for n, v in m["parts"].items()})
    with open(os.path.join(OUT, "metrics.json"), "w") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=1)
    # the page reads every part's triangles from one JSON file (artifacts do not serve .stl)
    models = {}
    for m in metrics.values():
        for p in m["parts"].values():
            mesh = Mesh.Mesh(os.path.join(OUT, p["file"]))
            models[p["file"]] = [round(c, 2) for f in mesh.Facets for pt in f.Points for c in pt]
    with open(os.path.join(OUT, "models.json"), "w") as f:
        json.dump(models, f, separators=(",", ":"))


run()
