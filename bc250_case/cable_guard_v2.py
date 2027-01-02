# v2 cable guard: a wall between the PSU's cables and the board's backplate, which runs warm and would have the cable
# bundle lying on it (the cables fill the -Y half past the PSU). It stands some 40 mm off the backplate, between the
# PSU's columns of sockets (floor_v2.GUARD). It stands on the floor alone: the top stays open for the 8-pin lead that
# climbs over the board's top edge (to its sockets at Z 147..175 on the component side), so the wall stops at Z 128,
# 4 mm above the backplate. A lip along its top and three ribs on the cable side stiffen it; its foot is screwed
# (M3 x 10, from above) into nuts in bosses on the floor. No holes.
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

G = F.GUARD
RIB = dict(x=(185.0, 240.0, 290.0), t=2.4, depth=5.8, lip_t=3.0)   # on the cable side


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def build():
    (x0, x1), (y0, y1), (z0, z1) = G["x"], G["y"], G["z"]
    bz0, bz1 = G["base_z"]
    sx0, sx1, sz = G["stop"]
    plate = box(x0, y0, z0, x1, y1, z1).cut(box(sx0, y0 - 1.0, z0 - 1.0, sx1, y1 + 1.0, sz))
    ry0 = y0 - RIB["depth"]
    foot = box(G["base_x0"], G["base_y0"], bz0, x1, y0 + 0.01, bz1)
    lip = box(x0, ry0, z1 - RIB["lip_t"], x1, y0 + 0.01, z1)
    ribs = [box(x - RIB["t"] / 2, ry0, bz1 - 0.01, x + RIB["t"] / 2, y0 + 0.01, z1) for x in RIB["x"]]
    g = plate.fuse([foot, lip] + ribs)
    g = g.cut([F.cyl((x, G["screw_y"], bz0 - 1.0), F.P["m3_clear"], bz1 - bz0 + 2.0, (0, 0, 1)) for x in G["screws"]])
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
