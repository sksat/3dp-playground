# v2 cable guard: a wall between the PSU's cables and the board's backplate, which runs warm and would have the cable
# bundle lying on it (the cables fill the -Y half past the PSU). It stands some 40 mm off the backplate, between the
# PSU's columns of sockets (floor_v2.GUARD). It stands on the floor alone: the top stays open for the 8-pin lead that
# climbs over the board's top edge (to its sockets at Z 147..175 on the component side), so the wall stops at Z 128,
# 4 mm above the backplate. A lip along its top (leaning at 45 deg: it prints standing on its feet) and three ribs on the cable side stiffen it; its feet, either side of it, lie
# on the floor's mounting grid (floor_v2.GRID) and is screwed (M3 x 10, from above) into the grid's points under it. No holes.
#
# Case coordinates as in layout_v2.py. Run in FreeCAD (GUI or freecadcmd); writes the part into print/ and print_p3c/.
import os
import sys

import FreeCAD as App
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ducts_v2  # noqa: E402
import floor_v2 as F  # noqa: E402

# the plate stands between the PSU's two columns of sockets (Y -62.5..-51.5 and -42.5..-31.5), some 40 mm off the
# backplate: 3.7 mm (the first try) left the plate against the hot face. The inner column's leads, the 8-pin to the
# board among them, run behind it
G = dict(
    x=(144.0, 305.0), y=(-47.0, -44.0), z=(3.0, 128.0),  # the plate, on the floor's pads and bands (Z 3, 2.4)
    stop=(143.0, 149.0, 15.5),                           # notched over the PSU's stop (X 143.5..148.5, to Z 15)
    foot_y=(-68.5, -31.0), foot_t=4.0,                   # a foot either side, over the grid's rows at Y -62.5 and -37.5
)
RIB = dict(x=(185.0, 240.0, 290.0), t=2.4, depth=5.8, lip_t=3.0)   # on the cable side


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def build():
    (x0, x1), (y0, y1), (z0, z1) = G["x"], G["y"], G["z"]
    fy0, fy1 = G["foot_y"]
    pts = [(x, y) for x, y in F.load_grid() if fy0 + 5.0 < y < fy1 - 5.0 and x0 + 5.0 < x < x1 - 5.0]
    assert len(pts) >= 4, pts
    fz0, fz1 = z0, z0 + G["foot_t"]
    sx0, sx1, sz = G["stop"]
    plate = box(x0, y0, z0, x1, y1, z1).cut(box(sx0, y0 - 1.0, z0 - 1.0, sx1, y1 + 1.0, sz))
    fx0 = min(x for x, _ in pts) - 8.0
    foot = box(fx0, fy0, fz0, x1, fy1, fz1)
    ry0 = y0 - RIB["depth"]
    # the lip leans out at 45 deg from the plate: the part prints standing on its feet
    d = RIB["depth"]
    sec = Part.Face(Part.makePolygon([V(x0, y0 + 0.01, z1 - RIB["lip_t"] - d), V(x0, y0 + 0.01, z1), V(x0, ry0, z1),
                                      V(x0, ry0, z1 - RIB["lip_t"]), V(x0, y0 + 0.01, z1 - RIB["lip_t"] - d)]))
    lip = sec.extrude(V(x1 - x0, 0, 0))
    ribs = [box(x - RIB["t"] / 2, ry0, fz1 - 0.01, x + RIB["t"] / 2, y0 + 0.01, z1) for x in RIB["x"]]
    g = plate.fuse([foot, lip] + ribs)
    g = g.cut([F.cyl((x, y, fz0 - 1.0), F.P["m3_clear"], G["foot_t"] + 2.0, (0, 0, 1)) for x, y in pts])
    print("cable_guard_v2 screws", pts)
    return g.removeSplitter()


def write():
    g = build()
    for prof in F.PROFILES:
        out = os.path.join(HERE, F.PROFILES[prof]["out"])
        ducts_v2._save(out, "cable_guard_v2", g)
        F.report(prof, "cable_guard_v2", g)
    return g


if __name__ == "__main__":
    write()
