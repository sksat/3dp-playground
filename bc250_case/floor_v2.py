# v2 case floor (the tray): the floor and the walls' lowest 20 mm, with what holds the parts that stand on it
# (DESIGN.md, v2). First draft, not yet split for the A1 mini bed.
#   - the board: its straight bottom edge in a rail (as v1), its I/O bracket's fold screwed to a ledge outside the I/O
#     end (as v1). Its far end is held by the exhaust duct, which takes the board's rear-bracket holes (ducts_v2.py),
#     so v1's rear-hole block is gone and the rail's lips stop where the duct's bottom wall takes over.
#   - the ducts: pads 0.1 mm under the intake funnel's bottom plate and the exhaust duct's bottom
#   - the fans: pads 0.1 mm under their frames, with the frame's cable-exit bump relieved (as v1); openings and screw
#     holes where the fans reach down into the tray's walls
#   - the PSU: two cross bars it stands on with a lip on its outer side, a stop at its socket face below the sockets,
#     its rear window and two lower screws in the I/O end wall
#   - the rim the walls and the end plates slide over (as v1), cut away where the fans and the PSU reach the walls
#
# Case coordinates as in layout_v2.py. Run in FreeCAD (GUI or freecadcmd); writes floor_v2.FCStd.
import os
import uuid

import sys

import FreeCAD as App
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ducts_v2  # noqa: E402

P = dict(
    wall=3.0, corner_r=4.0,
    ix=(0.0, 423.1), iy=(-103.5, 100.6), iz1=180.0,     # layout_v2's case_inside
    tray_h=20.0, tray_rim=(4.0, 10.0), rim_gap=0.3,
    pcb_t=1.6, clr=0.4, io_slot_clr=0.3,
    m3_clear=3.4, insert_d=4.2, insert_l=6.0,
    fan=120.0, fan_hole=5.0, fan_pitch=105.0, fan_open=117.0, fan_zc=64.5,
    intake_fan_x=(0.0, 121.0),            # on the heatsink-side wall, flush with the I/O end
    end_fan_x=(397.5, 422.5), end_fan_yc=14.6,
    psu=(0.5, 143.0, -91.5, -5.5, 5.0, 155.0), psu_clr=0.8, psu_stop_clr=0.5,
    psu_sockets_z=19.0,                   # the modular sockets on its front face start here
    rail_lip_x1=286.0,                    # the exhaust duct's bottom wall runs along the PCB from X 287.5
    pad_gap=0.1,
)


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(c, d, h, axis):
    return Part.makeCylinder(d / 2, h, V(*c), V(*axis))


IO_RIM_Y = -93.0                      # the tray rim at the I/O end stops here (the PSU starts at Y -91.5)
# screws that hold the walls (walls_v2.py), shared so the inserts in the tray and the top line up with the holes:
# side walls into the tray rim (bottom, Z 25) and the top rim (top, Z 175); the end walls into the rims across X
SCREWS = dict(
    z_bot=25.0, z_top=175.0,
    py_bot=(170.0, 250.0, 310.0, 400.0),             # no tray rim under the intake fan (X 0..122)
    ny_bot=(50.0, 110.0, 200.0, 250.0, 320.0, 400.0),
    py_top=(20.0, 100.0, 170.0, 250.0, 310.0, 400.0),
    ny_top=(20.0, 100.0, 200.0, 250.0, 320.0, 400.0),
    end_bot=(-80.0, 90.0), end_top=(-80.0, -20.0, 50.0, 90.0),   # end-fan wall, clear of the fan (Y -46..76)
    io_bot=(-98.0,), io_top=(50.0, 90.0),            # I/O end: the rim corner beyond the PSU; the +Y half's top
)


def honeycomb_disc(centre, normal, inward, u_axis, d=None):
    """A finger guard filling a fan opening: a disc of 10 mm hexagons (under the 12 mm test finger) on 1.8 mm ribs,
    2.4 mm thick from the outer face (centre is on it) inwards, reaching 0.8 mm into the wall round the opening.
    normal: 'x' or 'y', the wall's normal axis; inward: the sign of the inside along it. u_axis: the in-plane axis
    the hexagons' corners point along, so they stand flat-topped along the other in-plane axis (the one that is up when
    the part prints: their sides then lean at 60 deg and their tops are short bridges)."""
    import math
    cell, rib, gt = 10.0, 1.8, 2.4
    r_out = (d or P["fan_open"]) / 2 + 0.8
    ax = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}
    nv = ax[normal] * inward
    uv = ax[u_axis]
    vv = nv.cross(uv); vv.normalize()
    c0 = V(*centre)
    plate = Part.makeCylinder(r_out, gt, c0, nv)
    pitch, rc = cell + rib, cell / math.sqrt(3)
    n = int(r_out / pitch) + 2
    holes = []
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            cu = j * pitch * math.sqrt(3) / 2
            cv = (i + (0.5 if j % 2 else 0.0)) * pitch
            if math.hypot(cu, cv) > r_out + rc:
                continue
            pts = [c0 - nv + uv * (cu + rc * math.cos(math.radians(a))) + vv * (cv + rc * math.sin(math.radians(a)))
                   for a in range(0, 361, 60)]
            holes.append(Part.Face(Part.makePolygon(pts)).extrude(nv * (gt + 2.0)))
    return plate.cut(Part.makeCompound(holes))


def _pad_under(shape, z_cut, z_top):
    """A pad from the floor to z_top under the footprint of shape's lowest part, read off a cut at z_cut."""
    faces = [Part.Face(w) for w in shape.slice(V(0, 0, 1), z_cut)]
    pad = faces[0].extrude(V(0, 0, 1))
    for f in faces[1:]:
        pad = pad.fuse(f.extrude(V(0, 0, 1)))
    pad.translate(V(0, 0, -z_cut))
    pad = pad.common(box(-1000, -1000, -0.01, 1000, 1000, z_top))
    return pad


def tray(ducts=None):
    w, th, t, clr = P["wall"], P["tray_h"], P["pcb_t"], P["clr"]
    (ix0, ix1), (iy0, iy1) = P["ix"], P["iy"]
    px0, px1, py0, py1, pz0, pz1 = P["psu"]
    big = 2000.0

    outer = box(ix0 - w, iy0 - w, -w, ix1 + w, iy1 + w, P["iz1"] + w)
    outer = outer.makeFillet(P["corner_r"], outer.Edges)
    shell = outer.cut(box(ix0, iy0, 0.0, ix1, iy1, P["iz1"])).common(box(-big, -big, -big, big, big, th))

    rt, rh = P["tray_rim"]; g = P["rim_gap"]
    rim = box(ix0, iy0, 0.0, ix1, iy1, th).fuse(box(ix0 + g, iy0 + g, th - 0.01, ix1 - g, iy1 - g, th + rh))
    rim = rim.cut(box(ix0 + rt, iy0 + rt, -1.0, ix1 - rt, iy1 - rt, th + rh + 1))
    fx0, fx1 = P["intake_fan_x"]
    eyc, half = P["end_fan_yc"], P["fan"] / 2
    # I/O end: PSU, bracket, funnel; a corner of rim stays beyond the PSU (Y < -91.5) for the end wall's screw
    rim = rim.cut([box(ix0 - 1, IO_RIM_Y, -1.0, ix0 + rt + 1, iy1 + 1, th + rh + 1),
                   box(fx0 - 1, iy1 - rt - 1, -1.0, fx1 + 1, iy1 + 1, th + rh + 1),           # intake fan
                   box(ix1 - rt - 1, eyc - half - 1, -1.0, ix1 + 1, eyc + half + 1, th + rh + 1)])   # end fan
    floor = shell.fuse(rim)

    # board rail: PCB edge sits at Z 3; lips 2.3 mm up on the heatsink side (heatsink starts Z 5.5) and in the 2 mm gap
    # between PCB and backplate on the other side
    lx1 = P["rail_lip_x1"]
    rail = box(ix0, -1.9, 0.0, 307.0, 4.0, 3.0).fuse([box(ix0, t + clr, 2.9, lx1, 4.0, 5.3),
                                                       box(ix0, -1.8, 2.9, lx1, -clr, 5.3)])
    floor = floor.fuse(rail)

    # I/O end: slot for the bracket, notch for its tab, ledge outside with an insert for the screw through its fold
    ins_d, ins_l = P["insert_d"], P["insert_l"]
    sy0, sy1 = -1.0 - P["io_slot_clr"], 26.5 + P["io_slot_clr"]
    io_hole = (-12.3, 6.7)
    ledge = box(-w - 13.5, 1.5, -w, -w + 0.01, 26.5, 6.5).cut(cyl((*io_hole, 6.5 - ins_l), ins_d, ins_l + 1, (0, 0, 1)))
    floor = floor.cut([box(-w - 1, sy0, 7.0, 1.0, sy1, big), box(-w - 1, 1.5, 6.5, 1.0, 26.5, 8.5)]).fuse(ledge)

    # PSU: rear window (a border is left for the screws) and the two lower rear screws, #6-32 clearance
    floor = floor.cut([box(-w - 1, py0 + 9.0, pz0 + 9.0, 1.0, py1 - 9.0, pz1 - 9.0)] +
                      [cyl((-w - 1, y, pz0 + 6.0), 3.8, w + 2, (1, 0, 0)) for y in (py0 + 6.0, py1 - 6.0)])
    for x0 in (px0 + 2.0, px1 - 17.0):
        floor = floor.fuse([box(x0, iy0, 0.0, x0 + 15.0, py1, pz0),
                            box(x0, iy0, pz0 - 0.01, x0 + 15.0, py0 - P["psu_clr"], pz0 + 12.0)])
    floor = floor.fuse(box(px1 + P["psu_stop_clr"], py0 + 6.0, 0.0, px1 + P["psu_stop_clr"] + 5.0, py1 - 6.0,
                           P["psu_sockets_z"] - 4.0))

    # fans: pads under the frames, cable-exit bump relieved
    fz0 = P["fan_zc"] - half
    pad_top = fz0 - P["pad_gap"]
    pads = [box(fx0, iy1 - 25.6, -0.01, fx1, iy1, pad_top),
            box(P["end_fan_x"][0] + 0.1, eyc - half, -0.01, P["end_fan_x"][1], eyc + half, pad_top)]
    pads = [p.cut(box(p.BoundBox.Center.x - 8.0, p.BoundBox.Center.y - 8.0, pad_top - 0.6, p.BoundBox.Center.x + 8.0,
                      p.BoundBox.Center.y + 8.0, big)) if i == 0 else
            p.cut(box(-big, p.BoundBox.Center.y - 8.0, pad_top - 0.6, big, p.BoundBox.Center.y + 8.0, big))
            for i, p in enumerate(pads)]
    floor = floor.fuse(pads)
    # fan openings and the lower screw holes where the fans reach into the tray's walls
    s = P["fan_pitch"] / 2
    fxc = (fx0 + fx1) / 2
    cuts = [cyl((fxc, iy1 - 1, P["fan_zc"]), P["fan_open"], w + 2, (0, 1, 0)),
            cyl((ix1 - 1, eyc, P["fan_zc"]), P["fan_open"], w + 2, (1, 0, 0))]
    cuts += [cyl((fxc + d, iy1 - 1, P["fan_zc"] - s), P["fan_hole"], w + 2, (0, 1, 0)) for d in (-s, s)]
    cuts += [cyl((ix1 - 1, eyc + d, P["fan_zc"] - s), P["fan_hole"], w + 2, (1, 0, 0)) for d in (-s, s)]
    floor = floor.cut(cuts)
    # the guards' lowest part: the fans reach below the walls' bottom edge (Z 20). Cells stand flat-topped (Z up)
    low = box(-big, -big, -big, big, big, th)
    floor = floor.fuse([honeycomb_disc((fxc, iy1 + w, P["fan_zc"]), "y", -1, "x").common(low),
                        honeycomb_disc((ix1 + w, eyc, P["fan_zc"]), "x", -1, "y").common(low)])
    # inserts for the walls' bottom screws (walls_v2.py), into the rim from its outer face
    ins = []
    for side, xs_ in ((1, SCREWS["py_bot"]), (-1, SCREWS["ny_bot"])):
        y = iy1 + 0.01 if side > 0 else iy0 - 0.01
        ins += [cyl((x, y, SCREWS["z_bot"]), P["insert_d"], P["insert_l"], (0, -side, 0)) for x in xs_]
    ins += [cyl((ix1 + 0.01, y, SCREWS["z_bot"]), P["insert_d"], P["insert_l"], (-1, 0, 0)) for y in SCREWS["end_bot"]]
    ins += [cyl((ix0 - 0.01, y, SCREWS["z_bot"]), P["insert_d"], P["insert_l"], (1, 0, 0)) for y in SCREWS["io_bot"]]
    floor = floor.cut(ins)

    # ducts: pads under the funnel's bottom plate (Z 2.5..4.5) and the exhaust duct's bottom (Z 2.5..3), and the pins
    # that locate the funnel (into holes in its bottom plate, ducts_v2.PI)
    if ducts:
        body, exhaust = ducts
        top = 2.5 - P["pad_gap"]
        floor = floor.fuse([_pad_under(body, 3.5, top), _pad_under(exhaust, 3.05, top)] +
                           [cyl((x, y, -0.01), ducts_v2.PI["pin_d"], 4.5 - 0.1, (0, 0, 1)) for x, y in ducts_v2.PI["pins"]] +
                           [cyl((x, y, -0.01), 8.0, top, (0, 0, 1)) for x, y in ducts_v2.PI["pins"]])   # fills the pad's hole
    return floor.removeSplitter()


# ---- split for the A1 mini bed: 3 x 2 pieces ----
# Seams across X at 150 (past the PSU's stop, X 148.5) and 285 (short of the exhaust duct, X 287.5); one seam along X at
# Y -3.7, in the strip between the PSU (Y -5.5) and the board rail (from Y -1.9), so no seam runs through the rail.
# Joints are v1's dovetails, through the floor (Z -3) up to Z 2.4, the top of the duct pads: around each joint the
# floor is thickened to that height, which clears everything that stands on the floor (the lowest, the ducts, sit at
# 2.5). Tongues point +X across the X seams and -Y across the Y seam (the +Y pieces carry them, so the sockets are cut
# in the plain floor under the PSU and not through the rail). Across the X seams an M3 x 16 through ears on each wall
# pulls the seam shut (as v1); the Y seam has no room for ears (the PSU and the bracket at the I/O end, the end fan at
# the other), the end walls bridge it.
SPLIT = dict(
    x=(150.0, 285.0), y=-3.7, seam_gap=0.2, band_z=2.4, dovetail_clr=0.15,
    # joint centres along each seam: per X seam, Y positions for the -Y row and the +Y row; per column, X positions
    x_joints={150.0: ((-75.0, -30.0), (25.0, 70.0)), 285.0: ((-75.0, -30.0), (45.0, 80.0))},
    y_joints=((55.0, 100.0), (185.0, 250.0), (300.0, 350.0)),   # 12 mm thickened round each: clear of the X seams
    ear_depth=10.0,
)


def _tongue(grow=0.0):
    """The v1 dovetail, root on the seam at the origin, pointing +X: flanks flare about 22 deg."""
    pts = [V(-0.5, -3.5 - grow, 0), V(12.0 + grow, -8.5 - grow, 0), V(12.0 + grow, 8.5 + grow, 0), V(-0.5, 3.5 + grow, 0)]
    return Part.Face(Part.makePolygon(pts + [pts[0]]))


def _placed(face_fn, origin, angle, z0, h):
    sh = face_fn().extrude(V(0, 0, h))
    sh.rotate(V(0, 0, 0), V(0, 0, 1), angle)
    sh.translate(V(origin[0], origin[1], z0))
    return sh


def split(floor):
    import math
    S = SPLIT
    w, big = P["wall"], 2000.0
    sg, bz, dc = S["seam_gap"] / 2, S["band_z"], S["dovetail_clr"]
    m3 = P["m3_clear"]
    (ix0, ix1), (iy0, iy1) = P["ix"], P["iy"]
    xs = (-big,) + S["x"] + (big,)
    ys = (-big, S["y"], big)
    pieces = {}
    for r in range(2):
        for c in range(3):
            x0 = xs[c] + (sg if c > 0 else 0.0); x1 = xs[c + 1] - (sg if c < 2 else 0.0)
            y0 = ys[r] + (sg if r > 0 else 0.0); y1 = ys[r + 1] - (sg if r < 1 else 0.0)
            pieces[(r, c)] = floor.common(box(x0, y0, -big, x1, y1, big))
    # X seams: tongue on the left piece, socket in the right
    for c, sx in enumerate(S["x"]):
        for r in range(2):
            L, R = pieces[(r, c)], pieces[(r, c + 1)]
            for yc in S["x_joints"][sx][r]:
                L = L.fuse([box(sx - 20.0, yc - 12.0, -w, sx - sg, yc + 12.0, bz), _placed(_tongue, (sx, yc), 0, -w, bz + w)])
                R = R.fuse(box(sx + sg, yc - 12.0, -w, sx + 16.0, yc + 12.0, bz)).cut(
                    _placed(lambda: _tongue(dc), (sx, yc), 0, -w - 1, bz + w + 2))
            # ears on the wall's inside face with an M3 x 16 across the seam (teardrop top: no bridge), nut on the right
            y_wall, side = (iy0, -1) if r == 0 else (iy1, 1)
            yb, zb = y_wall - side * 6.0, 11.0
            hole = cyl((sx - 9.0, yb, zb), m3, 18.0, (1, 0, 0)).fuse(
                Part.Face(Part.makePolygon([V(sx - 9.0, yb - 1.2, zb + 1.2), V(sx - 9.0, yb, zb + 2.4),
                                            V(sx - 9.0, yb + 1.2, zb + 1.2), V(sx - 9.0, yb - 1.2, zb + 1.2)])).extrude(V(18.0, 0, 0)))
            ey0, ey1 = sorted((y_wall, y_wall - side * S["ear_depth"]))
            rn = 3.35
            nut = Part.Face(Part.makePolygon([V(sx + 5.6, yb + rn * math.cos(math.radians(a)), zb + rn * math.sin(math.radians(a)))
                                              for a in range(30, 391, 60)])).extrude(V(3.0, 0, 0))
            L = L.fuse(box(sx - 8.0, ey0, -0.01, sx - sg, ey1, 18.0)).cut(hole)
            R = R.fuse(box(sx + sg, ey0, -0.01, sx + 8.0, ey1, 18.0)).cut([hole, nut])
            pieces[(r, c)], pieces[(r, c + 1)] = L, R
    # Y seam: tongue on the +Y piece pointing -Y, socket in the -Y piece
    sy = S["y"]
    for c in range(3):
        U, D = pieces[(1, c)], pieces[(0, c)]
        for xc in S["y_joints"][c]:
            U = U.fuse([box(xc - 12.0, sy + sg, -w, xc + 12.0, sy + 4.0, bz), _placed(_tongue, (xc, sy), -90, -w, bz + w)])
            D = D.fuse(box(xc - 12.0, sy - 16.0, -w, xc + 12.0, sy - sg, bz)).cut(
                _placed(lambda: _tongue(dc), (xc, sy), -90, -w - 1, bz + w + 2))
        pieces[(1, c)], pieces[(0, c)] = U, D
    return {f"floor_v2_{r * 3 + c + 1}": sh.removeSplitter() for (r, c), sh in pieces.items()}


def write(path=os.path.join(HERE, "floor_v2.FCStd")):
    def part(name):
        p = os.path.join(HERE, "print", name + ".FCStd")
        d = next((d for d in App.listDocuments().values() if os.path.abspath(d.FileName) == p), None) or \
            App.openDocument(p, hidden=True)
        return d.getObject("Body").Shape
    shape = tray((part("duct_intake_v2_body"), part("duct_exhaust_v2")))
    doc = next((d for d in App.listDocuments().values() if os.path.abspath(d.FileName) == path), None)
    if doc is None:
        doc = App.newDocument("floor_v2")
        doc.Uid = str(uuid.uuid4())   # FreeCAD 26.3 gives every new document the same Uid; two open at once loop forever
        body = doc.addObject("Part::Feature", "Body")
    else:
        body = doc.getObject("Body")
    body.Shape = shape
    doc.recompute()
    doc.saveAs(path) if os.path.abspath(doc.FileName or "") != path else doc.save()
    b = shape.BoundBox
    print("floor_v2", shape.isValid(), len(shape.Solids), [round(v, 1) for v in (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)],
          "volume cm3", round(shape.Volume / 1000, 1))
    for name, sh in split(shape).items():
        ducts_v2._save(os.path.join(HERE, "print"), name, sh)
        d = sorted((sh.BoundBox.XLength, sh.BoundBox.YLength))
        print(name, "fits 180" if d[1] <= 180.0 else "TOO BIG", [round(v, 1) for v in d])
    return doc


if __name__ == "__main__":
    write()
