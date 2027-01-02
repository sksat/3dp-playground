# v2 case walls and top (DESIGN.md, v2): everything above the tray (floor_v2.py), split for the A1 mini's bed (print/)
# and the P3C's (print_p3c/).
#   - one honeycomb band runs round all four walls at the same height (Z 20..122) on one grid: it is the guard in front
#     of both fans and the PSU's fan, and the vents everywhere else. 10 mm cells (under the 12 mm test finger) on
#     1.8 mm ribs, flat-topped, so wherever a wall prints upright the cell sides lean at 60 deg and their tops are
#     short bridges. Cells keep off the screws, the seams and the I/O end's openings.
#   - side walls (+Y: the heatsink side with the intake fan; -Y: the PSU's intake side): flat panels from the tray's
#     edge (Z 8) to the top's (Z 184), three pieces each on the A1 mini and two on the P3C, printed outer face down. They slide over the tray rim and the
#     top rim (as v1) and screw into heat-set inserts in both rims (floor_v2.SCREWS).
#   - the end walls hang from the top, split where it has a seam along X (Y 40 on the A1 mini), and print with it
#     upside down. The I/O
#     end's PSU window is then open at the free end, so nothing bridges it; the PSU's rear screws go through the I/O
#     end, the end fan's through the other.
#   - the top: v1's clamps over the board's top edge and its filler in the I/O bracket slot, the top rim, six pieces
#     (two on the P3C) joined by v1's dovetails (the plate thickened around each joint)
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
    top_rim=(7.0, 16.0),                # Z 168..184: the walls' top screws (Z 174) and their nuts below the top's lip
    band_z=178.0, seam_gap=0.2,          # the top plate thickened 6 mm round each joint
    dovetail_clr=0.15,                  # tapered like the floor's (floor_v2.SPLIT), narrow end up
    clamps=((33.0, 38.5, 125.0), (207.5, 223.5, 147.0)),   # v1: X range and the edge height under each clamp
    # the honeycomb band: above the screws into the tray rim (Z 13) so its lower edge runs straight, up to the fans'
    # openings' top (Z 122.5); only the fans' upper screws (Z 117) stand in it, on small solid pads. It leaves the
    # bottom 13.5 mm of the fans' openings and the top 17 mm of the PSU's fan (Z 21..139) behind solid wall.
    band=(20.0, 122.0), band_end=8.0,    # Z range; margin from the walls' ends
    cell=10.0, rib=1.8,
    keep_screw=4.5, keep_seam=3.0, keep_open=5.0,       # solid round screws, along seams, round openings
)


# seams per printer (floor_v2.PROFILES names the printers and where each one's parts go). Side wall seams keep clear of
# the fans' screws and the screws into the rims; the top's seams across X are staggered from the floor's, and a seam
# along X keeps clear of the board clamps (Y -5..5). The end walls split where the top does.
PROFILES = {
    "a1mini": dict(
        py_seams=(130.0, 265.0), ny_seams=(170.0, 300.0),   # off the floor's seams (150, 285): see floor_v2's screws
        top_x=(140.0, 280.0), top_y=40.0,                   # floor: 150, 285 and Y -3.7
        top_x_joints=((-80.0, -45.0), (60.0, 85.0)),        # per row: Y of the joints across the X seams
        top_y_joints=((50.0, 110.0), (180.0, 240.0), (320.0, 380.0)),   # per column: X of the joints across the Y seam
    ),
    "p3c": dict(
        py_seams=(230.0,), ny_seams=(235.0,),               # past the floor's seam (200) with a screw either side (floor_v2)
        top_x=(180.0,), top_y=None,                         # floor: 200; the whole width fits, end walls in one piece
        top_x_joints=((-80.0, -40.0, 40.0, 80.0),),
        top_y_joints=(),
    ),
}


def band_holes(u0, u1, circles, rects, place, normal):
    """Hexagonal through-holes on the case-wide grid (u along the wall, v = Z), in the band between u0 and u1, keeping
    off circles (u, v, r) and rectangles (u0, u1, v0, v1). place(u, v) is the point on the wall's outer side, 1 mm
    out; normal points into the case. Holes are w + 2 deep."""
    cell, rib = W["cell"], W["rib"]
    pitch, rc = cell + rib, cell / math.sqrt(3)
    du = pitch * math.sqrt(3) / 2
    v0, v1 = W["band"]
    holes = []
    for j in range(int(u0 // du) - 1, int(u1 // du) + 2):
        cu = j * du
        if cu - rc < u0 or cu + rc > u1:
            continue
        for i in range(-1, int((v1 - v0) / pitch) + 2):
            cv = v0 + cell / 2 + (i + (0.5 if j % 2 else 0.0)) * pitch
            if cv - cell / 2 < v0 or cv + cell / 2 > v1:
                continue
            if any(math.hypot(cu - a, cv - b) < r + rc for a, b, r in circles):
                continue
            if any(a - rc < cu < b + rc and c - cell / 2 < cv < d + cell / 2 for a, b, c, d in rects):
                continue
            pts = [place(cu + rc * math.cos(math.radians(a)), cv + rc * math.sin(math.radians(a))) for a in range(0, 361, 60)]
            holes.append(Part.Face(Part.makePolygon(pts)).extrude(normal * (P["wall"] + 2.0)))
    return holes


def build(profile="a1mini"):
    w, th, g = P["wall"], P["tray_h"], P["rim_gap"]
    (ix0, ix1), (iy0, iy1), iz1 = P["ix"], P["iy"], P["iz1"]
    px0, px1, py0, py1, pz0, pz1 = P["psu"]
    m3, ins_d, ins_l = P["m3_clear"], P["insert_d"], P["insert_l"]
    big = 2000.0
    Q = PROFILES[profile]
    sg = W["seam_gap"] / 2
    ks, kseam, ko, me = W["keep_screw"], W["keep_seam"], W["keep_open"], W["band_end"]

    outer = box(ix0 - w, iy0 - w, -w, ix1 + w, iy1 + w, iz1 + w)
    outer = outer.makeFillet(P["corner_r"], outer.Edges)
    shell = outer.cut(box(ix0, iy0, 0.0, ix1, iy1, iz1))
    lt, lh = P["lip"]
    reg = {
        "top": box(-big, -big, iz1, big, big, big),
        "end_io": box(-big, iy0 - w - 1, th, ix0, iy1 + w + 1, iz1),
        "end_fan": box(ix1, iy0 - w - 1, th, big, iy1 + w + 1, iz1),
        "py": box(ix0, iy1, th, ix1, big, iz1),
        "ny": box(ix0, -big, th, ix1, iy0, iz1),
    }
    parts = {k: shell.common(r) for k, r in reg.items()}
    # the top is the grown skin with a lip hanging down outside the walls (floor_v2.lip_shell, as the tray's)
    parts["top"] = F.lip_shell(iz1 - lh, big).cut(box(ix0, iy0, -big, ix1, iy1, iz1)).cut(F.channel(-big, iz1))

    s = P["fan_pitch"] / 2
    fxc = sum(P["intake_fan_x"]) / 2
    fzc, eyc = P["fan_zc"], P["end_fan_yc"]
    zb, zt = SCREWS["z_bot"], SCREWS["z_top"]
    sc = F.PROFILES[profile]["screws"]
    ty = Q["top_y"]
    end_seam = [(ty - kseam, ty + kseam, -big, big)] if ty is not None else []
    sy0, sy1 = -1.0 - P["io_slot_clr"], 26.5 + P["io_slot_clr"]
    psu_screws = [(y, z) for y in (py0 + 6.0, py1 - 6.0) for z in (pz0 + 6.0, pz1 - 6.0)]

    # ---- screw and fan holes ----
    def thru(c, axis):
        return cyl(c, m3, w + 1.01, axis)
    parts["py"] = parts["py"].cut([cyl((fxc + dx, iy1 - 1, fzc + dz), P["fan_hole"], w + 2, (0, 1, 0)) for dx in (-s, s) for dz in (-s, s)])
    parts["end_fan"] = parts["end_fan"].cut([cyl((ix1 - 1, eyc + dy, fzc + dz), P["fan_hole"], w + 2, (1, 0, 0))
                                             for dy in (-s, s) for dz in (-s, s)])
    for key, side, bot, topx in (("py", 1, sc["py_bot"], sc["py_top"]), ("ny", -1, sc["ny_bot"], sc["ny_top"])):
        y_out = iy1 + w + 1 if side > 0 else iy0 - w - 1
        parts[key] = parts[key].cut([thru((x, y_out, z), (0, -side, 0)) for x, z in [(x, zb) for x in bot] + [(x, zt) for x in topx]])
    parts["end_fan"] = parts["end_fan"].cut([thru((ix1 + w + 1, y, zb), (-1, 0, 0)) for y in SCREWS["end_bot"]] +
                                            [thru((ix1 + w + 1, y, zt), (-1, 0, 0)) for y in SCREWS["end_top"]])
    # I/O end: bracket slot, PSU rear window. The window runs down to the wall's bottom edge, so where the wall prints
    # upside down with the top it is open at the free end; its four screws (#6-32 clearance) are in the strips
    # beside it and the bar above it
    win = (py0 + 9.0, py1 - 9.0, th - 1.0, pz1 - 9.0)
    parts["end_io"] = parts["end_io"].cut([box(-w - 1, sy0, th - 1, 1.0, sy1, iz1 + 1.0),
                                           box(-w - 1, win[0], win[2], 1.0, win[1], win[3])] +
                                          [cyl((-w - 1, y, z), 3.8, w + 2, (1, 0, 0)) for y, z in psu_screws] +
                                          [thru((ix0 - w - 1, y, zb), (1, 0, 0)) for y in SCREWS["io_bot"]] +
                                          [thru((ix0 - w - 1, y, zt), (1, 0, 0)) for y in SCREWS["io_top"]])

    # ---- the honeycomb band ----
    u_side = (ix0 + me, ix1 - me)
    u_end = (iy0 + me, iy1 - me)
    seams_x = lambda xs_: [(x - kseam, x + kseam, -big, big) for x in xs_]
    parts["py"] = parts["py"].cut(band_holes(
        *u_side, [(fxc + dx, fzc + dz, ks) for dx in (-s, s) for dz in (-s, s)] + [(x, zb, ks) for x in sc["py_bot"]],
        seams_x(Q["py_seams"]), lambda u, v: V(u, iy1 + w + 1, v), V(0, -1, 0)))
    parts["ny"] = parts["ny"].cut(band_holes(
        *u_side, [(x, zb, ks) for x in sc["ny_bot"]],
        seams_x(Q["ny_seams"]), lambda u, v: V(u, iy0 - w - 1, v), V(0, 1, 0)))
    parts["end_fan"] = parts["end_fan"].cut(band_holes(
        *u_end, [(eyc + dy, fzc + dz, ks) for dy in (-s, s) for dz in (-s, s)] + [(y, zb, ks) for y in SCREWS["end_bot"]],
        end_seam, lambda u, v: V(ix1 + w + 1, u, v), V(-1, 0, 0)))
    parts["end_io"] = parts["end_io"].cut(band_holes(
        *u_end, [(y, z, ks) for y, z in psu_screws] + [(y, zb, ks) for y in SCREWS["io_bot"]],
        end_seam + [(sy0 - ko, sy1 + ko, -big, big),
         (win[0] - ko, win[1] + ko, -big, win[3] + ko)],
        lambda u, v: V(ix0 - w - 1, u, v), V(1, 0, 0)))

    # ---- top: rim, clamps over the board's top edge, filler in the bracket slot, inserts ----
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
    # the walls' top screws: a hole through the rim, and a slot from the top's outer face down the middle of the rim
    # that the nut drops into once the top is on (held by its weight; on the inner face it fell out while the top went on)
    spots = []
    for side, topx in ((1, sc["py_top"]), (-1, sc["ny_top"])):
        spots += [((x, iy1 - g if side > 0 else iy0 + g, zt), (0, -side, 0)) for x in topx]
    spots += [((ix1 - g, y, zt), (-1, 0, 0)) for y in SCREWS["end_top"]]
    spots += [((ix0 + g, y, zt), (1, 0, 0)) for y in SCREWS["io_top"]]
    for c, n in spots:
        cv, nv = V(*c), V(*n)
        nut_c = cv + nv * ((tt - g) / 2 + P["nut_t"] / 2 + 0.25)
        top = top.cut([cyl(tuple(cv - nv * 1.0), m3, tt + 2.0, n),
                       F.nut_pocket(tuple(nut_c), n, P["nut_t"] + 0.5, drop=iz1 + w + 1.0 - zt)])
    # the end walls hang from the top (split with it by split_top where the top has a seam along X)
    parts["top"] = top.fuse([parts["end_io"], parts["end_fan"]])

    # ---- split ----
    out = {}
    for key, seams in (("py", Q["py_seams"]), ("ny", Q["ny_seams"])):
        xs = (-big,) + seams + (big,)
        n = len(xs) - 1
        for i in range(n):
            x0 = xs[i] + (sg if i else 0.0); x1 = xs[i + 1] - (sg if i < n - 1 else 0.0)
            out[f"walls_v2_{key}_{i + 1}"] = parts[key].common(box(x0, -big, -big, x1, big, big)).removeSplitter()
    out.update(split_top(parts["top"], Q))
    return out


def split_top(top, Q):
    """Pieces joined by v1's dovetails (tongues +X across the X seams, -Y across a Y seam), the plate thickened down to
    band_z round each joint: the floor_v2 split, upside down."""
    w, big = P["wall"], 2000.0
    sg, bz, dc = W["seam_gap"] / 2, W["band_z"], W["dovetail_clr"]
    iz1 = P["iz1"]
    xs = (-big,) + Q["top_x"] + (big,)
    ys = (-big, Q["top_y"], big) if Q["top_y"] is not None else (-big, big)
    ncol, nrow = len(xs) - 1, len(ys) - 1
    pieces = {}
    for r in range(nrow):
        for c in range(ncol):
            x0 = xs[c] + (sg if c else 0.0); x1 = xs[c + 1] - (sg if c < ncol - 1 else 0.0)
            y0 = ys[r] + (sg if r else 0.0); y1 = ys[r + 1] - (sg if r < nrow - 1 else 0.0)
            pieces[(r, c)] = top.common(box(x0, y0, -big, x1, y1, big))
    h = iz1 + w - bz
    for c, sx in enumerate(Q["top_x"]):
        for r in range(nrow):
            L, R = pieces[(r, c)], pieces[(r, c + 1)]
            for yc in Q["top_x_joints"][r]:
                L = L.fuse([box(sx - 20.0, yc - 12.0, bz, sx - sg, yc + 12.0, iz1 + 0.01), F._dovetail((sx, yc), 0, bz, h)])
                R = R.fuse(box(sx + sg, yc - 12.0, bz, sx + 16.0, yc + 12.0, iz1 + 0.01)).cut(
                    F._dovetail((sx, yc), 0, bz, h, dc, 1.0))
            pieces[(r, c)], pieces[(r, c + 1)] = L, R
    if Q["top_y"] is not None:
        sy = Q["top_y"]
        for c in range(ncol):
            U, D = pieces[(1, c)], pieces[(0, c)]
            for xc in Q["top_y_joints"][c]:
                U = U.fuse([box(xc - 12.0, sy + sg, bz, xc + 12.0, sy + 4.0, iz1 + 0.01), F._dovetail((xc, sy), -90, bz, h)])
                D = D.fuse(box(xc - 12.0, sy - 16.0, bz, xc + 12.0, sy - sg, iz1 + 0.01)).cut(
                    F._dovetail((xc, sy), -90, bz, h, dc, 1.0))
            pieces[(1, c)], pieces[(0, c)] = U, D
    return {f"top_v2_{r * ncol + c + 1}": sh.removeSplitter() for (r, c), sh in pieces.items()}


def write(profiles=tuple(PROFILES)):
    for prof in profiles:
        out = os.path.join(HERE, F.PROFILES[prof]["out"])
        os.makedirs(out, exist_ok=True)
        for name, sh in build(prof).items():
            ducts_v2._save(out, name, sh)
            F.report(prof, name, sh)


if __name__ == "__main__":
    write()
