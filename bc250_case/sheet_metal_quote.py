# Sheet-metal version of the case, only to get quotes (JLCCNC, meviy): two bent A5052 parts with the same inside as
# the printed case. Body: floor + both side walls + 10 mm inward flanges along the top. Lid: top + both end walls, each
# end with an inward foot that sits on the floor. The printed rails, clamps and PSU cradles would screw inside.
# Writes quote/sheet_body.step and quote/sheet_lid.step next to this file. Run in FreeCAD.
import math
import os

import FreeCAD as App
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))

T = 1.2                     # A5052 sheet
R = 1.2                     # inside bend radius (about the thickness)
FLANGE = 10.0
FOOT = 15.0
GAP = 0.3                   # lid end to body clearance

ix0, ix1, iy0, iy1, iz1 = 0.0, 480.0, -37.5, 52.6, 187.0
psu = (340.0, 480.0, -35.5, 50.5, 5.0, 155.0)
FAN_OPEN, FAN_PITCH, FAN_HOLE = 117.0, 105.0, 4.5


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(c, d, h, axis):
    return Part.makeCylinder(d / 2, h, V(*c), V(*axis))


def round_bends(solid, axis, corners):
    """Fillet the bend edges running along `axis` at each (u, v) corner: outside R + T, inside R."""
    edges = {}
    for e in solid.Edges:
        if not isinstance(e.Curve, Part.Line):
            continue
        d = e.Curve.Direction
        if abs(abs(d[axis]) - 1) > 1e-6:
            continue
        p = e.Vertexes[0].Point
        uv = [p[i] for i in range(3) if i != axis]
        for (u, v), r in corners:
            if abs(uv[0] - u) < 1e-6 and abs(uv[1] - v) < 1e-6:
                edges[e.hashCode()] = (e, r)
    return _fillet(solid, edges.values())


def _fillet(solid, edge_r):
    f = solid
    by_r = {}
    for e, r in edge_r:
        by_r.setdefault(r, []).append(e)
    for r, es in by_r.items():
        # refind the edges on the current solid (earlier fillets renumber them)
        keys = {(round(e.Vertexes[0].Point.x, 4), round(e.Vertexes[0].Point.y, 4), round(e.Vertexes[0].Point.z, 4),
                 round(e.Vertexes[-1].Point.x, 4), round(e.Vertexes[-1].Point.y, 4), round(e.Vertexes[-1].Point.z, 4)) for e in es}
        cur = [e for e in f.Edges if isinstance(e.Curve, Part.Line) and
               (round(e.Vertexes[0].Point.x, 4), round(e.Vertexes[0].Point.y, 4), round(e.Vertexes[0].Point.z, 4),
                round(e.Vertexes[-1].Point.x, 4), round(e.Vertexes[-1].Point.y, 4), round(e.Vertexes[-1].Point.z, 4)) in keys]
        f = f.makeFillet(r, cur)
    return f


def hex_grille(xc, zc, y0, normal_y):
    """Honeycomb of 10 mm (across flats) holes in a 117 mm circle, for a wall facing +-Y."""
    cell, rib = 10.0, 1.8
    pitch = cell + rib
    rc = cell / math.sqrt(3)
    holes = []
    n = int(FAN_OPEN / 2 / pitch) + 2
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            cx = xc + j * pitch * math.sqrt(3) / 2
            cz = zc + (i + (0.5 if j % 2 else 0.0)) * pitch
            if math.hypot(cx - xc, cz - zc) > FAN_OPEN / 2 - rc:
                continue
            pts = [V(cx + rc * math.cos(math.radians(a)), y0 - 1, cz + rc * math.sin(math.radians(a))) for a in range(0, 361, 60)]
            holes.append(Part.Face(Part.makePolygon(pts)).extrude(V(0, T + 2, 0)))
    s = FAN_PITCH / 2
    holes += [cyl((xc + dx, y0 - 1, zc + dz), FAN_HOLE, T + 2, (0, 1, 0)) for dx in (-s, s) for dz in (-s, s)]
    return holes


def body():
    b = box(ix0, iy0 - T, -T, ix1, iy1 + T, 0.0)                                   # floor
    b = b.fuse([box(ix0, iy0 - T, -T, ix1, iy0, iz1),                              # back wall (-Y)
                box(ix0, iy1, -T, ix1, iy1 + T, iz1),                              # fan wall (+Y)
                box(ix0, iy0, iz1 - T, ix1, iy0 + FLANGE, iz1),                    # top flanges
                box(ix0, iy1 - FLANGE, iz1 - T, ix1, iy1, iz1)]).removeSplitter()
    b = round_bends(b, 0, [((iy0 - T, -T), R + T), ((iy0, 0.0), R), ((iy1 + T, -T), R + T), ((iy1, 0.0), R),
                           ((iy0 - T, iz1), R + T), ((iy0, iz1 - T), R), ((iy1 + T, iz1), R + T), ((iy1, iz1 - T), R)])
    # the flanges stop 3 mm short of the ends, clear of the lid's inside bend radius
    b = b.cut([box(ix0 - 1, iy0, iz1 - T - 0.1, ix0 + 3.0, iy1, iz1 + 1), box(ix1 - 3.0, iy0, iz1 - T - 0.1, ix1 + 1, iy1, iz1 + 1)])
    cuts = []
    fz = 125.0 - 60.5
    cuts += hex_grille(107.0, fz, iy1, 1) + hex_grille(227.0, fz, iy1, 1)                 # heatsink fans
    cuts += hex_grille(225.0, 125.0 - 61.0, iy0 - T, 1)                                  # backplate fan
    cuts += hex_grille(psu[1] - 75.0, 155.0 - 75.0, iy0 - T, 1)                          # PSU intake
    # M3 PEM nuts (4.2 mm mounting holes): top flanges for the lid, floor at the ends for the lid feet
    for x in (30.0, 170.0, 310.0, 450.0):
        cuts += [cyl((x, iy0 + FLANGE / 2, iz1 - T - 1), 4.2, T + 2, (0, 0, 1)), cyl((x, iy1 - FLANGE / 2, iz1 - T - 1), 4.2, T + 2, (0, 0, 1))]
    for x in (ix0 + FOOT / 2, ix1 - FOOT / 2):
        cuts += [cyl((x, y, -T - 1), 4.2, T + 2, (0, 0, 1)) for y in (iy0 + 15.0, iy1 - 15.0)]
    # mounting holes for the printed inner parts (rail, cradles, clamps): M3 PEM nuts in the floor
    for x in (40.0, 160.0, 280.0, 360.0, 460.0):
        cuts += [cyl((x, y, -T - 1), 4.2, T + 2, (0, 0, 1)) for y in (-20.0, 30.0)]
    return b.cut(cuts)


def lid():
    xa, xb = ix0 - GAP - T, ix1 + GAP + T
    l = box(xa, iy0 - T, iz1, xb, iy1 + T, iz1 + T)                                  # top
    l = l.fuse([box(xa, iy0 - T, 0.0, xa + T, iy1 + T, iz1 + T),                     # I/O end
                box(xb - T, iy0 - T, 0.0, xb, iy1 + T, iz1 + T),                     # PSU end
                box(xa, iy0 + 5.0, 0.0, xa + T + FOOT, iy1 - 5.0, T),                 # feet on the floor
                box(xb - T - FOOT, iy0 + 5.0, 0.0, xb, iy1 - 5.0, T)]).removeSplitter()
    l = round_bends(l, 1, [((xa, iz1 + T), R + T), ((xa + T, iz1), R), ((xb, iz1 + T), R + T), ((xb - T, iz1), R),
                           ((xa, 0.0), R + T), ((xa + T, T), R), ((xb, 0.0), R + T), ((xb - T, T), R)])
    cuts = []
    # I/O: slot open at the bottom so the lid drops over the bracket (same window as the printed end plate)
    cuts.append(box(xa - 1, -1.5, -1.0, xa + T + FOOT + 1, 27.0, 120.0))
    # PSU rear opening and the four #6-32 holes
    px0, px1, py0, py1, pz0, pz1 = psu
    cuts.append(box(xb - T - 1, py0 + 9.0, pz0 + 9.0, xb + 1, py1 - 9.0, pz1 - 9.0))
    cuts += [cyl((xb - T - 1, y, z), 3.8, T + 2, (1, 0, 0)) for y in (py1 - 6.0, py0 + 6.0) for z in (pz1 - 6.0, pz0 + 6.0)]
    # intake slots over the heatsink side
    cuts += [box(50.0 + k * 15.0, 8.0, iz1 - 1, 58.0 + k * 15.0, 46.0, iz1 + T + 1) for k in range(16)]
    # screws: top into the body's flanges, feet into the floor
    for x in (30.0, 170.0, 310.0, 450.0):
        cuts += [cyl((x, y, iz1 - 1), 3.4, T + 2, (0, 0, 1)) for y in (iy0 + FLANGE / 2, iy1 - FLANGE / 2)]
    for x in (ix0 + FOOT / 2, ix1 - FOOT / 2):
        cuts += [cyl((x, y, -1), 3.4, T + 2, (0, 0, 1)) for y in (iy0 + 15.0, iy1 - 15.0)]
    return l.cut(cuts)


def build(out_dir=os.path.join(HERE, "quote")):
    os.makedirs(out_dir, exist_ok=True)
    res = {}
    for name, fn in (("sheet_body", body), ("sheet_lid", lid)):
        s = fn()
        s.exportStep(os.path.join(out_dir, name + ".step"))
        res[name] = s
    return res


if __name__ == "__main__":
    build()
