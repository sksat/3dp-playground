# v2 case floor (the tray): the floor and the walls' lowest 8 mm, with what holds the parts that stand on it
# (DESIGN.md, v2), split for the A1 mini's bed (print/) and the P3C's (print_p3c/). The tray's edge stays low, so the
# walls' honeycomb band (walls_v2.py) lies wholly in the walls and no cell crosses the joint; at Z 8 it keeps the A1
# mini's top pieces, with the end walls hanging from them (176 mm + the 3 mm plate), within its 180 mm.
#   - the board: its straight bottom edge in a rail (as v1), its I/O bracket's fold screwed to a ledge outside the I/O
#     end (as v1). Its far end is held by the exhaust duct, which takes the board's rear-bracket holes (ducts_v2.py),
#     so v1's rear-hole block is gone and the rail's lips stop where the duct's bottom wall takes over.
#   - the ducts: pads 0.1 mm under the intake funnel's bottom plate and the exhaust duct's bottom
#   - the fans: pads 0.1 mm under their frames, with the frame's cable-exit bump relieved (as v1)
#   - the PSU: two cross bars it stands on with a lip on its outer side, a stop at its socket face below the sockets
#   - the channel the walls drop into (a rim inside, a lip outside), cut away where the fans and the PSU reach the
#     walls, and the nuts for the walls' screws in bosses on the rim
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
    ix=(0.0, 424.0), iy=(-103.4, 100.6), iz1=184.0,     # layout_v2's case_inside: outside 430 x 210 x 190 mm
    tray_h=8.0, tray_rim=(4.0, 12.0), rim_gap=0.3,
    # the channel the walls drop into (2027-01-02): the rim inside, and outside a lip standing up from the tray's edge
    # (thickness, height), so a wall is held both ways before it is screwed; the top has the same round the walls' top
    lip=(2.0, 5.0),
    pcb_t=1.6, clr=0.4, io_slot_clr=0.3,
    m3_clear=3.4, insert_d=4.2, insert_l=6.0,
    # the walls' screws go through into M3 nuts in the rims (no heat-set inserts): hex pockets opening on the rim's
    # inner face, the nut pushed in from inside before the wall goes on; where the rim is thin a boss thickens it
    nut_af=5.5, nut_t=2.4, nut_clr=0.3, nut_boss=(12.0, 6.0),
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


def nut_pocket(c, inward, depth=None, drop=0.0):
    """An M3 nut's hex pocket on the axis through c along inward (a unit axis vector), opening at c and going
    depth back against inward (the screw, coming from outside, pulls the nut into it). With drop, the pocket is a
    slot from above instead, drop mm up from the axis, the hex standing on a corner so its flats guide it down."""
    import math
    af = P["nut_af"] + P["nut_clr"]
    d = P["nut_t"] + 0.5 if depth is None else depth
    rc = af / math.sqrt(3)
    ax = V(*inward)
    # two axes across the pocket: any perpendicular pair
    u = V(0, 0, 1) if abs(ax.z) < 0.9 else V(1, 0, 0)
    u = u - ax * u.dot(ax); u.normalize(); v = ax.cross(u)
    a0 = 0 if drop else 30
    pts = [V(*c) + u * (rc * math.cos(math.radians(a))) + v * (rc * math.sin(math.radians(a))) for a in range(a0, a0 + 361, 60)]
    pocket = Part.Face(Part.makePolygon(pts)).extrude(ax * -d)
    if drop:
        h = af / 2
        p0, p1 = V(*c) - v * h, V(*c) + v * h - ax * d
        pocket = pocket.fuse(box(min(p0.x, p1.x), min(p0.y, p1.y), c[2], max(p0.x, p1.x), max(p0.y, p1.y), c[2] + drop))
    return pocket


IO_RIM_Y = -93.0                      # the tray rim at the I/O end stops here (the PSU starts at Y -91.5)
# screws that hold the walls (walls_v2.py), shared so the inserts in the tray and the top line up with the holes:
# side walls into the tray rim (bottom) and the top rim (top), at X positions per printer (PROFILES: they depend on the
# seams); the end walls into the rims across X
SCREWS = dict(
    z_bot=16.0, z_top=174.0,      # in the rims above the tray's lip (Z 8..13) and below the top's (Z 179..184)
    end_bot=(-80.0, 90.0), end_top=(-80.0, -20.0, 50.0, 90.0),   # end-fan wall, clear of the fan (Y -46..76)
    # I/O end: the rim corner beyond the PSU, and a block of rim at Y 44 for the +Y half (its corner is the intake
    # fan's; Y 41..47 is clear of the funnel's wall, X 19, and of its lid boss, from Y 48.7); the +Y half's top
    io_bot=(-98.0, 44.0), io_top=(50.0, 90.0),
)


# mounting points for whatever stands in the floor's free space (the cable guard, cable_guard_v2.py, is the first),
# on both sides of the board:
# a 25 mm grid of M3 nuts pressed into hex pockets in the floor's underside, under round pads that thicken the floor to
# 6 mm. A part screws down into any of them from above (M3 x 10 through a 4 mm foot). Points are dropped where a pad
# would meet anything already on the floor, a seam or a dovetail of either profile, or where anything in the case (the
# board, the ducts, the fans, the PSU) comes within free_h of the pad's top, so the grid, written to floor_grid.json,
# is the same for every printer
GRID = dict(
    pitch=25.0, origin=(12.5, -12.5),        # off the seams across X (150, 200, 285) but for one point at 287.5
    x=(0.0, 424.0), y=(-103.4, 100.6),       # the whole inside; what is in the way drops points
    pad_d=11.0, pad_h=3.0, keep=1.0, free_h=10.0,
    nut_clr=0.15,                             # pressed in, so a nut stays when its screw is out
)
GRID_FILE = os.path.join(HERE, "floor_grid.json")


def grid_candidates():
    p, (ox, oy) = GRID["pitch"], GRID["origin"]
    (x0, x1), (y0, y1) = GRID["x"], GRID["y"]
    import math
    xs = [ox + p * k for k in range(math.ceil((x0 - ox) / p), math.floor((x1 - ox) / p) + 1)]
    ys = [oy + p * k for k in range(math.ceil((y0 - oy) / p), math.floor((y1 - oy) / p) + 1)]
    return [(x, y) for y in ys for x in xs]


def grid_points(bases, obstacles=()):
    """The candidates whose pad, grown by keep, stays clear of what stands on each floor in bases (profile -> shape,
    without the grid) and of every profile's seams and dovetails, with free_h above it clear of obstacles."""
    r = GRID["pad_d"] / 2 + GRID["keep"]
    blockers = []
    for prof in bases:
        Q = PROFILES[prof]
        for sx in Q["x"]:
            for row in Q["x_joints"][sx]:
                blockers += [_dovetail((sx, yc), 0, -P["wall"], SPLIT["band_z"] + P["wall"], SPLIT["dovetail_clr"], 1.0) for yc in row]
        if Q["y"] is not None:
            for col in Q["y_joints"]:
                blockers += [_dovetail((xc, Q["y"]), -90, -P["wall"], SPLIT["band_z"] + P["wall"], SPLIT["dovetail_clr"], 1.0) for xc in col]
    pts = []
    for x, y in grid_candidates():
        if any(abs(x - sx) < r for prof in bases for sx in PROFILES[prof]["x"]):
            continue
        if any(PROFILES[prof]["y"] is not None and abs(y - PROFILES[prof]["y"]) < r for prof in bases):
            continue
        pad = cyl((x, y, 0.01), 2 * r, GRID["pad_h"] + GRID["keep"], (0, 0, 1))
        if any(sh.common(pad).Volume > 1e-3 for sh in bases.values()) or any(b.common(pad).Volume > 1e-3 for b in blockers):
            continue
        room = cyl((x, y, 0.01), 2 * r, GRID["pad_h"] + GRID["free_h"], (0, 0, 1))
        if any(o.BoundBox.intersect(room.BoundBox) and o.common(room).Volume > 1e-3 for o in obstacles):
            continue
        pts.append((x, y))
    return pts


def _case_contents():
    """The board's parts, the fans and the PSU, placed as in layout_v2.FCStd."""
    lay = App.openDocument(os.path.join(HERE, "layout_v2.FCStd"), hidden=True)
    out = [lay.getObject(n).Shape.copy() for n in ("Fan_intake", "Fan_end", "ATX_PSU")]
    board = lay.getObject("BC250")
    for o in board.LinkedObject.Document.Objects:
        if o.TypeId.startswith("Part::") and not o.Shape.isNull():
            s = o.Shape.copy()
            s.transformShape(board.Placement.toMatrix())
            if s.BoundBox.XLength < 1000:
                out.append(s)
    return out


def add_grid(floor, pts):
    """Pads, nut pockets and holes at those of pts that are on floor (a piece or the whole). Added after the split:
    the floor is thickened round the joints there, which would fill the pockets."""
    import math
    pts = [(x, y) for x, y in pts if floor.common(cyl((x, y, -P["wall"] + 0.5), 1.0, 1.0, (0, 0, 1))).Volume > 1e-3]
    af = P["nut_af"] + GRID["nut_clr"]
    rc = af / math.sqrt(3)
    w, h = P["wall"], P["nut_t"] + 0.2
    pads, cuts = [], []
    for x, y in pts:
        pads.append(cyl((x, y, -0.01), GRID["pad_d"], GRID["pad_h"] + 0.01, (0, 0, 1)))
        hexf = Part.Face(Part.makePolygon([V(x + rc * math.cos(math.radians(a)), y + rc * math.sin(math.radians(a)), -w - 0.01)
                                           for a in range(30, 391, 60)]))
        cuts += [hexf.extrude(V(0, 0, h + 0.01)), cyl((x, y, -w), P["m3_clear"], w + GRID["pad_h"] + 1.0, (0, 0, 1))]
    return floor.fuse(pads).cut(cuts).removeSplitter()


def load_grid():
    import json
    with open(GRID_FILE) as f:
        return [tuple(p) for p in json.load(f)["points"]]


def _pad_under(shape, z_cut, z_top):
    """A pad from the floor to z_top under the footprint of shape's lowest part, read off a cut at z_cut."""
    faces = [Part.Face(w) for w in shape.slice(V(0, 0, 1), z_cut)]
    for f in faces:
        f.translate(V(0, 0, -z_cut - 0.01))
    # the whole height: until 2027-01-02 this extruded 1 mm, and the pads stopped at Z 1, well short of the ducts
    pad = faces[0].extrude(V(0, 0, z_top + 0.01))
    for f in faces[1:]:
        pad = pad.fuse(f.extrude(V(0, 0, z_top + 0.01)))
    return pad


def lip_shell(z0, z1):
    """The case's outer skin grown by the channel (rim gap and lip), between z0 and z1: the floor and the top are
    this wide, the walls stand in the channel inside it."""
    w, g, (lt, _) = P["wall"], P["rim_gap"], P["lip"]
    (ix0, ix1), (iy0, iy1) = P["ix"], P["iy"]
    e = w + g + lt
    o = box(ix0 - e, iy0 - e, -w, ix1 + e, iy1 + e, P["iz1"] + w)
    o = o.makeFillet(P["corner_r"] + g + lt, o.Edges)
    return o.common(box(-2000, -2000, z0, 2000, 2000, z1))


def channel(z0, z1):
    """What the walls take from the floor or the top: their outer outline plus the gap, between z0 and z1."""
    w, g = P["wall"], P["rim_gap"]
    (ix0, ix1), (iy0, iy1) = P["ix"], P["iy"]
    c = box(ix0 - w - g, iy0 - w - g, z0, ix1 + w + g, iy1 + w + g, z1)
    return c.makeFillet(P["corner_r"] + g, [e for e in c.Edges if abs(e.BoundBox.ZLength - (z1 - z0)) < 1e-6])


def tray(ducts=None, profile="a1mini"):
    w, th, t, clr = P["wall"], P["tray_h"], P["pcb_t"], P["clr"]
    (ix0, ix1), (iy0, iy1) = P["ix"], P["iy"]
    px0, px1, py0, py1, pz0, pz1 = P["psu"]
    big = 2000.0

    rt, rh = P["tray_rim"]; g = P["rim_gap"]
    lt, lh = P["lip"]
    shell = lip_shell(-big, th + lh).cut(box(ix0, iy0, 0.0, ix1, iy1, P["iz1"]))
    shell = shell.cut(channel(th, big))
    # at the I/O end the lip gives way to the bracket's slot and ledge and the PSU's rear window (Y -82.5..-14.5)
    shell = shell.cut(box(ix0 - w - g - lt - 1.0, -90.0, th - 0.01, ix0 - w + 0.01, 30.0, th + lh + 1.0))
    rim = box(ix0, iy0, 0.0, ix1, iy1, th).fuse(box(ix0 + g, iy0 + g, th - 0.01, ix1 - g, iy1 - g, th + rh))
    rim = rim.cut(box(ix0 + rt, iy0 + rt, -1.0, ix1 - rt, iy1 - rt, th + rh + 1))
    fx0, fx1 = P["intake_fan_x"]
    eyc, half = P["end_fan_yc"], P["fan"] / 2
    # I/O end: PSU, bracket, funnel; a corner of rim stays beyond the PSU (Y < -91.5) for the end wall's screw
    rim = rim.cut([box(ix0 - 1, IO_RIM_Y, -1.0, ix0 + rt + 1, iy1 + 1, th + rh + 1),
                   box(fx0 - 1, iy1 - rt - 1, -1.0, fx1 + 1, iy1 + 1, th + rh + 1),           # intake fan
                   box(ix1 - rt - 1, eyc - half - 1, -1.0, ix1 + 1, eyc + half + 1, th + rh + 1)])   # end fan
    io_block = box(ix0, 41.0, 0.0, ix0 + rt, 47.0, th).fuse(box(ix0 + g, 41.0, th - 0.01, ix0 + rt, 47.0, th + rh))
    floor = shell.fuse([rim, io_block])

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
    xo = -w - g - P["lip"][0] - 1.0                      # out through the skin grown for the channel
    floor = floor.cut([box(xo, sy0, 7.0, 1.0, sy1, big), box(xo, 1.5, 6.5, 1.0, 26.5, 8.5)]).fuse(ledge)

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
    # the walls' bottom screws (walls_v2.py): a boss on the rim's inner face round each, a hole through, and a slot
    # the nut drops into from the rim's top (pushed in sideways it would meet the PSU, its cross bars and the funnel)
    bw, bt = P["nut_boss"]
    zb = SCREWS["z_bot"]
    sc = PROFILES[profile]["screws"]
    spots = []                                           # (point on the rim's outer face, inward unit vector)
    for side, xs_ in ((1, sc["py_bot"]), (-1, sc["ny_bot"])):
        spots += [((x, iy1 - g if side > 0 else iy0 + g, zb), (0, -side, 0)) for x in xs_]
    spots += [((ix1 - g, y, zb), (-1, 0, 0)) for y in SCREWS["end_bot"]]
    spots += [((ix0 + g, y, zb), (1, 0, 0)) for y in SCREWS["io_bot"]]
    bosses, cuts = [], []
    for c, n in spots:
        c, nv = V(*c), V(*n)
        across = V(-nv.y, nv.x, 0)
        p0 = c - across * (bw / 2)
        p1 = c + across * (bw / 2) + nv * (bt - g)
        bosses.append(box(min(p0.x, p1.x), min(p0.y, p1.y), th, max(p0.x, p1.x), max(p0.y, p1.y), th + rh))
        nut_c = c + nv * ((bt - g) / 2 + P["nut_t"] / 2 + 0.25)      # mid-boss, the slot centred on it
        cuts += [cyl(tuple(c - nv * 1.0), P["m3_clear"], bt + 2.0, n),
                 nut_pocket(tuple(nut_c), n, P["nut_t"] + 0.5, drop=th + rh + 1.0 - zb)]
    inside = box(ix0 + g, iy0 + g, -1.0, ix1 - g, iy1 - g, big)      # a boss at a corner stops short of the other wall
    floor = floor.fuse([b.common(inside) for b in bosses]).cut(cuts)

    # ducts: pads under the funnel's bottom plate (Z 2.5..4.5) and the exhaust duct's bottom (Z 2.5..3), and the pins
    # that locate the funnel (into holes in its bottom plate, ducts_v2.PI)
    if ducts:
        body, exhaust = ducts
        top = body.BoundBox.ZMin - P["pad_gap"]
        floor = floor.fuse([_pad_under(body, 3.5, top),
                            _pad_under(exhaust, exhaust.BoundBox.ZMin + 0.05, exhaust.BoundBox.ZMin - P["pad_gap"])] +
                           [cyl((x, y, -0.01), ducts_v2.PI["pin_d"], 4.5 - 0.1, (0, 0, 1)) for x, y in ducts_v2.PI["pins"]] +
                           [cyl((x, y, -0.01), 8.0, top, (0, 0, 1)) for x, y in ducts_v2.PI["pins"]])   # fills the pad's hole
    return floor.removeSplitter()


# ---- split for the printer's bed ----
# PROFILES says, per printer, where the seams go; SPLIT holds what every profile shares. Joints are v1's dovetails,
# through the floor (Z -3) up to Z 2.4, the top of the duct pads: around each joint the floor is thickened to that
# height, which clears everything that stands on the floor (the lowest, the ducts, sit at 2.5). Tongues point +X across
# the X seams and -Y across a Y seam (the +Y pieces carry them, so the sockets are cut in the plain floor under the PSU
# and not through the rail). The side walls hold the X seams shut from outside (screws either side, PROFILES); v1's
# ears with an M3 across the seam left no room for the bolt's head by the rim nor for a driver past the PSU's cradle.
SPLIT = dict(
    seam_gap=0.2, band_z=2.4,
    # the dovetails taper 2 deg a flank, narrow end up: the socket's piece is lowered over the tongue, wide end first,
    # and seated, the tongue's piece cannot rise out of it. Straight ones (v1) left the seam free to shift up and down
    # until screwed; narrow end down (tried first, test print 2026-12-27) was better but left the tongue's piece the
    # free one, the wrong way round. The clearance is v1's tested 0.15 (0.084 mm square to the flanks), the same all
    # the way up
    dovetail_clr=0.15, taper_deg=2.0,
)
PROFILES = {
    # A1 mini (180 mm bed): 3 x 2 pieces. Seams across X at 150 (past the PSU's stop, X 148.5) and 285 (short of the
    # exhaust duct, X 287.5); one along X at Y -3.7, between the PSU (Y -5.5) and the board rail (from Y -1.9)
    "a1mini": dict(
        bed=180.0, out="print", x=(150.0, 285.0), y=-3.7,
        # joint centres: per X seam, Y positions for each row (-Y first); per column, X positions along the Y seam
        x_joints={150.0: ((-75.0, -30.0), (25.0, 70.0)), 285.0: ((-75.0, -30.0), (20.0, 75.0))},
        y_joints=((55.0, 100.0), (185.0, 250.0), (300.0, 350.0)),   # 12 mm thickened round each: clear of the X seams
        # the side walls' screws into the rims. A screw 10 mm either side of each floor seam, both in the same wall
        # piece (walls_v2.PROFILES puts the wall seams elsewhere), lets the wall hold the seam shut from outside
        screws=dict(py_bot=(140.0, 160.0, 275.0, 295.0, 360.0, 410.0),          # no rim under the intake fan (X < 122)
                    ny_bot=(30.0, 90.0, 140.0, 160.0, 230.0, 275.0, 295.0, 360.0, 410.0),
                    py_top=(20.0, 100.0, 155.0, 200.0, 250.0, 300.0, 350.0, 410.0),
                    ny_top=(20.0, 100.0, 155.0, 220.0, 260.0, 330.0, 410.0)),
    ),
    # P3C (256 x 256 x 260 mm): the whole width fits, so 2 pieces with one seam across X at 200 (each piece within
    # 256 mm with the I/O ledge and the tongues). Joints at Y +-25 and +-60, off the rail
    "p3c": dict(
        bed=256.0, out="print_p3c", x=(200.0,), y=None,
        x_joints={200.0: ((-60.0, -25.0, 25.0, 60.0),)},
        y_joints=(),
        # the walls drop into the channel and screw into nuts in the rims (2027-01-02; the floors printed on 2026-12-28
        # had inserts and no channel, and are not kept). The wall pieces reach past the floor's seam (X 200; wall seams
        # at 230 and 235, walls_v2) with a screw 15 mm either side of it, so a wall holds the seam shut from outside and,
        # in both halves' channels, lines the halves up. +Y: no rim under the intake fan (X < 122); -Y: clear of the
        # PSU's cross bars (X 2.5..17.5, 126..141)
        screws=dict(py_bot=(140.0, 185.0, 215.0, 280.0, 345.0, 410.0),
                    ny_bot=(60.0, 100.0, 185.0, 215.0, 280.0, 345.0, 410.0),
                    py_top=(20.0, 100.0, 160.0, 200.0, 260.0, 320.0, 370.0, 410.0),
                    ny_top=(20.0, 100.0, 160.0, 200.0, 260.0, 320.0, 370.0, 410.0)),
    ),
}


def _tongue(grow=0.0):
    """The v1 dovetail, root on the seam at the origin, pointing +X: flanks flare about 22 deg."""
    pts = [V(-0.5, -3.5 - grow, 0), V(12.0 + grow, -8.5 - grow, 0), V(12.0 + grow, 8.5 + grow, 0), V(-0.5, 3.5 + grow, 0)]
    return Part.Face(Part.makePolygon(pts + [pts[0]]))


def _dovetail(origin, angle, z0, h, clr=0.0, ext=0.0):
    """A tapered dovetail from z0 to z0 + h: at the bottom it is _tongue(clr), and every flank leans in by taper_deg
    going up. ext lengthens it at both ends along the same flanks (for the socket's cut)."""
    import math
    k = math.tan(math.radians(SPLIT["taper_deg"]))
    wires = []
    for z in (z0 - ext, z0 + h + ext):
        wr = _tongue(clr - (z - z0) * k).OuterWire.copy()
        wr.translate(V(0, 0, z))
        wires.append(wr)
    sh = Part.makeLoft(wires, True, True)
    sh.rotate(V(0, 0, 0), V(0, 0, 1), angle)
    sh.translate(V(origin[0], origin[1], 0))
    return sh


def split(floor, profile="a1mini"):
    import math
    S, Q = SPLIT, PROFILES[profile]
    w, big = P["wall"], 2000.0
    sg, bz, dc = S["seam_gap"] / 2, S["band_z"], S["dovetail_clr"]
    m3 = P["m3_clear"]
    (ix0, ix1), (iy0, iy1) = P["ix"], P["iy"]
    xs = (-big,) + Q["x"] + (big,)
    ys = (-big, Q["y"], big) if Q["y"] is not None else (-big, big)
    ncol, nrow = len(xs) - 1, len(ys) - 1
    pieces = {}
    for r in range(nrow):
        for c in range(ncol):
            x0 = xs[c] + (sg if c > 0 else 0.0); x1 = xs[c + 1] - (sg if c < ncol - 1 else 0.0)
            y0 = ys[r] + (sg if r > 0 else 0.0); y1 = ys[r + 1] - (sg if r < nrow - 1 else 0.0)
            pieces[(r, c)] = floor.common(box(x0, y0, -big, x1, y1, big))
    # X seams: tongue on the left piece, socket in the right
    for c, sx in enumerate(Q["x"]):
        for r in range(nrow):
            L, R = pieces[(r, c)], pieces[(r, c + 1)]
            for yc in Q["x_joints"][sx][r]:
                L = L.fuse([box(sx - 20.0, yc - 12.0, -w, sx - sg, yc + 12.0, bz), _dovetail((sx, yc), 0, -w, bz + w)])
                R = R.fuse(box(sx + sg, yc - 12.0, -w, sx + 16.0, yc + 12.0, bz)).cut(
                    _dovetail((sx, yc), 0, -w, bz + w, dc, 1.0))
            pieces[(r, c)], pieces[(r, c + 1)] = L, R
    # Y seam: tongue on the +Y piece pointing -Y, socket in the -Y piece
    if Q["y"] is not None:
        sy = Q["y"]
        for c in range(ncol):
            U, D = pieces[(1, c)], pieces[(0, c)]
            for xc in Q["y_joints"][c]:
                U = U.fuse([box(xc - 12.0, sy + sg, -w, xc + 12.0, sy + 4.0, bz), _dovetail((xc, sy), -90, -w, bz + w)])
                D = D.fuse(box(xc - 12.0, sy - 16.0, -w, xc + 12.0, sy - sg, bz)).cut(
                    _dovetail((xc, sy), -90, -w, bz + w, dc, 1.0))
            pieces[(1, c)], pieces[(0, c)] = U, D
    return {f"floor_v2_{r * ncol + c + 1}": sh.removeSplitter() for (r, c), sh in pieces.items()}


def write(path=os.path.join(HERE, "floor_v2.FCStd"), profiles=tuple(PROFILES)):
    def part(name):
        p = os.path.join(HERE, "print", name + ".FCStd")
        d = next((d for d in App.listDocuments().values() if os.path.abspath(d.FileName) == p), None) or \
            App.openDocument(p, hidden=True)
        return d.getObject("Body").Shape
    ducts = (part("duct_intake_v2"), part("duct_exhaust_v2"))
    bases = {prof: tray(ducts, prof) for prof in PROFILES}   # the screws into the rims sit where that printer's walls put them
    pts = grid_points(bases, list(ducts) + _case_contents())
    import json
    with open(GRID_FILE, "w") as f:
        json.dump({"pitch": GRID["pitch"], "points": pts}, f, indent=1)
    print("grid points", len(pts), "of", len(grid_candidates()))
    wholes = {prof: add_grid(sh, pts) for prof, sh in bases.items()}
    shape = wholes["a1mini"]                               # the whole floor, with the A1 mini's screw positions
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
    for prof in profiles:
        out = os.path.join(HERE, PROFILES[prof]["out"])
        os.makedirs(out, exist_ok=True)
        for name, sh in split(bases[prof], prof).items():
            sh = add_grid(sh, pts)
            ducts_v2._save(out, name, sh)
            report(prof, name, sh)
    return doc


def report(prof, name, sh):
    """Prints whether a piece fits the profile's bed (its two longest sides; the build height is at least as large)."""
    import MeshPart
    bed = PROFILES[prof]["bed"]
    b = MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.05, AngularDeflection=0.2).BoundBox   # the shape's own box
    d = sorted((b.XLength, b.YLength, b.ZLength))                                                  # runs large on lofts
    print(prof, name, f"fits {bed:.0f}" if d[1] <= bed and d[2] <= bed else "TOO BIG", [round(v, 1) for v in d])


if __name__ == "__main__":
    write()
