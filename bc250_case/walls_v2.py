# v2 case walls and top (DESIGN.md, v2): everything above the tray (floor_v2.py), split for the A1 mini bed.
#   - side walls (+Y: the heatsink side with the intake fan; -Y: the PSU's intake side): flat panels from the tray's top
#     edge (Z 20) to the top's (Z 180), three pieces each, printed outer face down. They slide over the tray rim and the
#     top rim (as v1) and screw into heat-set inserts in both rims (floor_v2.SCREWS).
#   - the end walls are split along X in two halves each, as v1 split its end plates, and each half rides on a part
#     that prints it standing up:
#       I/O end, +Y half (plain): on the +Y wall's first piece
#       I/O end, -Y half (the PSU's rear window): on the top's I/O-end piece, hanging. Printed upside down the window is
#         open at the free end, so nothing bridges it; the PSU's upper rear screws go through its bar
#       end-fan wall, both halves (split at the fan's centre): on the side walls' last pieces
#   - fan openings with honeycomb guards (the intake fan in the +Y wall, the end fan in the end wall), a honeycomb
#     grille over the PSU's fan in the -Y wall, and vents over the board's backplate side in the top
#   - the top: v1's clamps over the board's top edge and its filler in the I/O bracket slot, the top rim, six pieces
#     joined by v1's dovetails (the plate thickened around each joint)
#
# Case coordinates as in layout_v2.py. Run in FreeCAD (GUI or freecadcmd); writes print/walls_v2_*.FCStd and
# print/top_v2_*.FCStd.
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ducts_v2  # noqa: E402
import floor_v2 as F  # noqa: E402

V = App.Vector
P, SCREWS, box, cyl = F.P, F.SCREWS, F.box, F.cyl

W = dict(
    top_rim=(7.0, 10.0),
    # side wall seams: clear of the intake fan's opening (X 2..119), the PSU grille (X 18..136) and the screws
    py_seams=(135.0, 275.0), ny_seams=(160.0, 290.0),
    # top: seams across X staggered from the floor's (150, 285), along X at Y 40 (clear of the board clamps, Y -6..5,
    # and of the I/O end's -Y half, which hangs from the -Y row)
    top_x=(140.0, 280.0), top_y=40.0, band_z=174.0, dovetail_clr=0.15, seam_gap=0.2,
    top_x_joints=((-80.0, -45.0), (60.0, 85.0)),        # per row: Y of the joints across the X seams
    top_y_joints=((50.0, 110.0), (180.0, 240.0), (320.0, 380.0)),   # per column: X of the joints across the Y seam
    psu_fan=(77.0, 80.0, 118.0),                        # PSU fan on its -Y face: X, Z, diameter (from its model)
    clamps=((33.0, 38.5, 125.0), (207.5, 223.5, 147.0)),   # v1: X range and the edge height under each clamp
)


def vent(u0, u1, v0, v1, place):
    """Plain hexagon through-holes (10 mm cells, 1.8 mm ribs) over a rectangle; place(u, v) -> 3D point on the outer
    side, the holes are cut along the wall normal by the caller's extrusion."""
    cell, rib = 10.0, 1.8
    pitch, rc = cell + rib, cell / math.sqrt(3)
    pts_all = []
    j, cu = 0, u0 + rc
    while cu + rc <= u1:
        cv = v0 + cell / 2 + (pitch / 2 if j % 2 else 0.0)
        while cv + cell / 2 <= v1:
            pts_all.append([place(cu + rc * math.cos(math.radians(a)), cv + rc * math.sin(math.radians(a))) for a in range(0, 361, 60)])
            cv += pitch
        cu += pitch * math.sqrt(3) / 2
        j += 1
    return pts_all


def build():
    w, th, g = P["wall"], P["tray_h"], P["rim_gap"]
    (ix0, ix1), (iy0, iy1), iz1 = P["ix"], P["iy"], P["iz1"]
    px0, px1, py0, py1, pz0, pz1 = P["psu"]
    m3, ins_d, ins_l = P["m3_clear"], P["insert_d"], P["insert_l"]
    big = 2000.0
    sg = W["seam_gap"] / 2

    outer = box(ix0 - w, iy0 - w, -w, ix1 + w, iy1 + w, iz1 + w)
    outer = outer.makeFillet(P["corner_r"], outer.Edges)
    shell = outer.cut(box(ix0, iy0, 0.0, ix1, iy1, iz1))
    reg = {
        "top": box(-big, -big, iz1, big, big, big),
        "end_io": box(-big, iy0 - w - 1, th, ix0, iy1 + w + 1, iz1),
        "end_fan": box(ix1, iy0 - w - 1, th, big, iy1 + w + 1, iz1),
        "py": box(ix0, iy1, th, ix1, big, iz1),
        "ny": box(ix0, -big, th, ix1, iy0, iz1),
    }
    parts = {k: shell.common(r) for k, r in reg.items()}
    low = box(-big, -big, -big, big, big, th)

    # ---- fans and the PSU's intake ----
    s = P["fan_pitch"] / 2
    fxc = sum(P["intake_fan_x"]) / 2
    fzc, eyc = P["fan_zc"], P["end_fan_yc"]
    parts["py"] = parts["py"].cut([cyl((fxc, iy1 - 1, fzc), P["fan_open"], w + 2, (0, 1, 0))] +
                                  [cyl((fxc + dx, iy1 - 1, fzc + dz), P["fan_hole"], w + 2, (0, 1, 0))
                                   for dx in (-s, s) for dz in (-s, s)])
    parts["py"] = parts["py"].fuse(F.honeycomb_disc((fxc, iy1 + w, fzc), "y", -1, "x").cut(low))
    parts["end_fan"] = parts["end_fan"].cut([cyl((ix1 - 1, eyc, fzc), P["fan_open"], w + 2, (1, 0, 0))] +
                                            [cyl((ix1 - 1, eyc + dy, fzc + dz), P["fan_hole"], w + 2, (1, 0, 0))
                                             for dy in (-s, s) for dz in (-s, s)])
    # the end-fan wall's halves print standing on the side walls (Y up): flat-topped along Y, corners along Z
    parts["end_fan"] = parts["end_fan"].fuse(F.honeycomb_disc((ix1 + w, eyc, fzc), "x", -1, "z").cut(low))
    pfx, pfz, pfd = W["psu_fan"]
    parts["ny"] = parts["ny"].cut(cyl((pfx, iy0 - w - 1, pfz), pfd, w + 2, (0, 1, 0))).fuse(
        F.honeycomb_disc((pfx, iy0 - w, pfz), "y", 1, "x", d=pfd - 1.6))
    # vents along the board's backplate side (no fan there yet: DESIGN.md), kept off the screws and seams
    def y_holes(pts_all, y_out, inward):
        return [Part.Face(Part.makePolygon(pts)).extrude(V(0, inward * (w + 2), 0)) for pts in pts_all]
    parts["ny"] = parts["ny"].cut(y_holes(vent(168.0, 282.0, 40.0, 160.0, lambda u, v: V(u, iy0 - w - 1, v)), iy0 - w - 1, 1) +
                                  y_holes(vent(298.0, 392.0, 40.0, 160.0, lambda u, v: V(u, iy0 - w - 1, v)), iy0 - w - 1, 1))

    # ---- I/O end: bracket slot, PSU rear window and its upper screws ----
    sy0, sy1 = -1.0 - P["io_slot_clr"], 26.5 + P["io_slot_clr"]
    parts["end_io"] = parts["end_io"].cut([box(-w - 1, sy0, 7.0, 1.0, sy1, iz1 + 1.0),
                                           box(-w - 1, py0 + 9.0, pz0 + 9.0, 1.0, py1 - 9.0, pz1 - 9.0)] +
                                          [cyl((-w - 1, y, pz1 - 6.0), 3.8, w + 2, (1, 0, 0)) for y in (py0 + 6.0, py1 - 6.0)])

    # ---- top: rim, clamps over the board's top edge, filler in the bracket slot, vents ----
    tt, trh = W["top_rim"]
    top_rim = box(ix0 + g, iy0 + g, iz1 - trh, ix1 - g, iy1 - g, iz1 + 0.01).cut(
        box(ix0 + tt, iy0 + tt, iz1 - trh - 1, ix1 - tt, iy1 - tt, iz1 + 1))
    t, clr = P["pcb_t"], P["clr"]
    def clamp(x0, x1, z_edge):
        # back jaw only in the 2 mm gap between PCB and backplate (Y -2..0); above the backplate it stops 0.5 mm short
        # of the PSU, which stands against the backplate in v2 (Y -5.5)
        c = box(x0, -1.8, z_edge - 3.0, x1, 5.0, iz1 + 0.01).fuse(box(x0, -5.0, z_edge + 2.0, x1, 5.0, iz1 + 0.01))
        return c.cut(box(x0 - 1, -clr, z_edge - 3.1, x1 + 1, t + clr, z_edge + clr))
    # the bracket fills the I/O slot only up to Z 120 (the PCB's top edge is at Z 125)
    slot_filler = box(-w, sy0 + clr, 120.3, 0.0, sy1 - clr, iz1 + 0.01)
    top = parts["top"].fuse([top_rim, slot_filler] + [clamp(*c) for c in W["clamps"]])
    top = top.cut([Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, w + 2))
                   for pts in vent(165.0, 255.0, -62.0, -12.0, lambda u, v: V(u, v, iz1 - 1))])
    parts["top"] = top

    # ---- screws (floor_v2.SCREWS): walls into the rims, inserts in the top rim ----
    zb, zt = SCREWS["z_bot"], SCREWS["z_top"]
    def thru(c, axis):
        return cyl(c, m3, w + 1.01, axis)
    for key, side, bot, topx in (("py", 1, SCREWS["py_bot"], SCREWS["py_top"]), ("ny", -1, SCREWS["ny_bot"], SCREWS["ny_top"])):
        y_out = iy1 + w + 1 if side > 0 else iy0 - w - 1
        parts[key] = parts[key].cut([thru((x, y_out, z), (0, -side, 0)) for x, z in [(x, zb) for x in bot] + [(x, zt) for x in topx]])
        y_in = iy1 + 0.01 if side > 0 else iy0 - 0.01
        parts["top"] = parts["top"].cut([cyl((x, y_in, zt), ins_d, ins_l, (0, -side, 0)) for x in topx])
    parts["end_fan"] = parts["end_fan"].cut([thru((ix1 + w + 1, y, zb), (-1, 0, 0)) for y in SCREWS["end_bot"]] +
                                            [thru((ix1 + w + 1, y, zt), (-1, 0, 0)) for y in SCREWS["end_top"]])
    parts["top"] = parts["top"].cut([cyl((ix1 + 0.01, y, zt), ins_d, ins_l, (-1, 0, 0)) for y in SCREWS["end_top"]] +
                                    [cyl((ix0 - 0.01, y, zt), ins_d, ins_l, (1, 0, 0)) for y in SCREWS["io_top"]])
    parts["end_io"] = parts["end_io"].cut([thru((ix0 - w - 1, y, zb), (1, 0, 0)) for y in SCREWS["io_bot"]] +
                                          [thru((ix0 - w - 1, y, zt), (1, 0, 0)) for y in SCREWS["io_top"]])

    # ---- the end walls' halves join the parts that print them standing ----
    io_ny = parts["end_io"].common(box(-big, -big, -big, big, sy0, big))
    io_py = parts["end_io"].common(box(-big, sy1, -big, big, big, big))
    fan_ny = parts["end_fan"].common(box(-big, -big, -big, big, eyc - sg, big))
    fan_py = parts["end_fan"].common(box(-big, eyc + sg, -big, big, big, big))
    parts["top"] = parts["top"].fuse(io_ny)
    parts["py"] = parts["py"].fuse([io_py, fan_py])
    parts["ny"] = parts["ny"].fuse(fan_ny)

    # ---- split ----
    out = {}
    for key, seams in (("py", W["py_seams"]), ("ny", W["ny_seams"])):
        xs = (-big,) + seams + (big,)
        for i in range(3):
            x0 = xs[i] + (sg if i else 0.0); x1 = xs[i + 1] - (sg if i < 2 else 0.0)
            out[f"walls_v2_{key}_{i + 1}"] = parts[key].common(box(x0, -big, -big, x1, big, big)).removeSplitter()
    out.update(split_top(parts["top"]))
    return out


def split_top(top):
    """Six pieces joined by v1's dovetails (tongues +X across the X seams, -Y across the Y seam), the plate thickened
    down to band_z round each joint: the floor_v2 split, upside down."""
    w, big = P["wall"], 2000.0
    sg, bz, dc = W["seam_gap"] / 2, W["band_z"], W["dovetail_clr"]
    iz1 = P["iz1"]
    xs = (-big,) + W["top_x"] + (big,)
    ys = (-big, W["top_y"], big)
    pieces = {}
    for r in range(2):
        for c in range(3):
            x0 = xs[c] + (sg if c else 0.0); x1 = xs[c + 1] - (sg if c < 2 else 0.0)
            y0 = ys[r] + (sg if r else 0.0); y1 = ys[r + 1] - (sg if r < 1 else 0.0)
            pieces[(r, c)] = top.common(box(x0, y0, -big, x1, y1, big))
    h = iz1 + w - bz
    for c, sx in enumerate(W["top_x"]):
        for r in range(2):
            L, R = pieces[(r, c)], pieces[(r, c + 1)]
            for yc in W["top_x_joints"][r]:
                L = L.fuse([box(sx - 20.0, yc - 12.0, bz, sx - sg, yc + 12.0, iz1 + 0.01), F._placed(F._tongue, (sx, yc), 0, bz, h)])
                R = R.fuse(box(sx + sg, yc - 12.0, bz, sx + 16.0, yc + 12.0, iz1 + 0.01)).cut(
                    F._placed(lambda: F._tongue(dc), (sx, yc), 0, bz - 1, h + 2))
            pieces[(r, c)], pieces[(r, c + 1)] = L, R
    sy = W["top_y"]
    for c in range(3):
        U, D = pieces[(1, c)], pieces[(0, c)]
        for xc in W["top_y_joints"][c]:
            U = U.fuse([box(xc - 12.0, sy + sg, bz, xc + 12.0, sy + 4.0, iz1 + 0.01), F._placed(F._tongue, (xc, sy), -90, bz, h)])
            D = D.fuse(box(xc - 12.0, sy - 16.0, bz, xc + 12.0, sy - sg, iz1 + 0.01)).cut(
                F._placed(lambda: F._tongue(dc), (xc, sy), -90, bz - 1, h + 2))
        pieces[(1, c)], pieces[(0, c)] = U, D
    return {f"top_v2_{r * 3 + c + 1}": sh.removeSplitter() for (r, c), sh in pieces.items()}


def write(out_dir=os.path.join(HERE, "print")):
    for name, sh in build().items():
        ducts_v2._save(out_dir, name, sh)
        d = sorted((sh.BoundBox.XLength, sh.BoundBox.YLength, sh.BoundBox.ZLength))
        print(name, "fits 180" if d[1] <= 180.0 and d[2] <= 180.0 else "TOO BIG", [round(v, 1) for v in d])


if __name__ == "__main__":
    write()
