# v2 airflow parts that can be printed and tried on the board before the case exists (DESIGN.md, v2).
#
# exhaust duct: from the heatsink's fin outlet (X 287, the fins' far end) to a 120 mm end fan that pulls the air out.
#   - X 287.5..307.5: straight, on the heatsink side of the board; the board's own face is its fourth wall, since the
#     PCB, the backplate and the board's parts carry on 20 mm past the fins
#   - X 307.5..397.5: widening from the fin outlet (26.4 x 119 mm) to the fan (120 x 120 mm) along a smooth curve
#     (smoothstep: no kink where it leaves the straight part or meets the fan), with corners rounded more and more
#     toward the fan; the steepest wall leans 39 deg off the axis
#   - a fan flange at X 387.5 with the fan's four holes (105 mm pitch)
#   - held at the flange by the fan (the fan's screws, driven from the duct side through the flange's corners, which
#     are outside the duct; the case wall holds the fan) and by a tab on its bottom screwed down into a heat-set insert
#     in the floor (M3 from above, before the top goes on), off the straight part's heatsink side just past the fins. The board's original rear-bracket holes (an earlier mount, M3 from the backplate side
#     into the duct) left no room to place the screw or bring a driver in
#   Prints standing on the fan flange: the widening walls lean at 59 deg or steeper, the rest is vertical.
#
# Case coordinates as in layout_v2.py. Run in FreeCAD (GUI or freecadcmd); writes print/duct_exhaust_v2.FCStd.
import os
import uuid

import FreeCAD as App
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))

P = dict(
    fin_x1=287.0,          # the fins' far end (outlet face)
    board_end_x=307.0,     # the PCB and the backplate end here
    pcb_face_y=1.6,        # the PCB's component face
    fin_y1=27.6,           # the heatsink's closed top
    fin_z=(5.5, 123.5),
    gap=0.5,               # off the fins' end, the heatsink top and the fins' top and bottom
    wall=2.0,
    widen=90.0,            # length of the widening part
    sections=11,           # loft sections along it
    r_in=(1.0, 12.0),      # inside corner radius at the fin outlet and at the fan
    fan=120.0, fan_t=25.0, fan_pitch=105.0,
    # behind each flange the corners outside the fan's round opening were dead pockets (air stalls there), and the
    # fan's screws, driven from the duct side through the flange into the fan, could not be reached past the duct's
    # walls (2026-12-29). Next to the flange the duct is now a round neck (r 66: the fan's opening, r 58, rounded off
    # short of the corner holes at r 74 less a driver's 3.5 mm), until the duct's own walls have moved inside the
    # holes' lines; the corners behind the flange are outside the duct, open for the screws and a driver.
    fan_hole=4.4,
    # funnel corner chamfers: inner plane at |dx| + |dz| = 97.5 about the fan's axis (r 68.9 square to it: the opening
    # is r 58, the corner holes' lines r 74.2 less 3.5 for a driver and the wall)
    chamfer_d=97.5, chamfer_t=1.6,
    fan_open=116.0,
    fan_zc=64.5,           # the end fan's centre height (the fins' middle)
    flange_t=3.0,
    tab_t=4.0, tab_hole=3.4,                               # floor tabs: thickness, M3 clearance
    insert_d=4.2, insert_l=6.0, m3_clear=3.4,
    j4003=(295.5, 301.5, 123.7),                           # 2x8 header on the board's top edge, above the fins
)


def rect(x, y0, y1, z0, z1):
    return Part.makePolygon([V(x, y0, z0), V(x, y1, z0), V(x, y1, z1), V(x, y0, z1), V(x, y0, z0)])


def rounded_rect(x, y0, y1, z0, z1, r):
    """Closed wire in the plane X = x: a rectangle with corner radius r (four lines and four arcs, so every section
    of a loft has the same edges)."""
    r = max(0.05, min(r, (y1 - y0) / 2 - 0.05, (z1 - z0) / 2 - 0.05))
    k = 1 - 0.7071067811865476
    def arc(p0, mid, p1): return Part.Arc(V(x, *p0), V(x, *mid), V(x, *p1)).toShape()
    def line(p0, p1): return Part.LineSegment(V(x, *p0), V(x, *p1)).toShape()
    e = [line((y0 + r, z0), (y1 - r, z0)), arc((y1 - r, z0), (y1 - r * k, z0 + r * k), (y1, z0 + r)),
         line((y1, z0 + r), (y1, z1 - r)), arc((y1, z1 - r), (y1 - r * k, z1 - r * k), (y1 - r, z1)),
         line((y1 - r, z1), (y0 + r, z1)), arc((y0 + r, z1), (y0 + r * k, z1 - r * k), (y0, z1 - r)),
         line((y0, z1 - r), (y0, z0 + r)), arc((y0, z0 + r), (y0 + r * k, z0 + r * k), (y0 + r, z0))]
    return Part.Wire(e)


def _chamfer(part, centre_xz, signs, y_lo, y_hi, envelope):
    """One 45 deg corner chamfer of the funnel (Y from y_lo to y_hi): everything beyond the chamfer's inner plane
    (|dx| + |dz| = chamfer_d about the fan's axis, in that corner) goes and a wall of chamfer_t on the plane, kept
    inside envelope, takes its place. Returns the part and the region to take off the lid as well."""
    cx, cz = centre_xz
    sx, sz = signs
    d, t = P["chamfer_d"], P["chamfer_t"] * 2 ** 0.5
    def beyond(dd):   # the corner side of the plane sx*dx + sz*dz = dd, as a prism along Y
        far = 300.0
        pts = [(cx + sx * dd, cz), (cx + sx * (dd + far), cz), (cx + sx * (dd + far), cz + sz * (dd + far)),
               (cx, cz + sz * (dd + far)), (cx, cz + sz * dd)]
        f = Part.Face(Part.makePolygon([V(x, y_lo, z) for x, z in pts + [pts[0]]]))
        return f.extrude(V(0, y_hi - y_lo, 0))
    inner_side, outer_side = beyond(d), beyond(d + t)
    return part.cut(inner_side).fuse(inner_side.cut(outer_side).common(envelope)), inner_side


def smooth(t):
    return t * t * (3.0 - 2.0 * t)


def exhaust_tabs():
    """The duct's floor tab: (outline in XY, (hole X, Y, tab bottom Z)), off the straight part's heatsink side just past
    the fins. A right triangle whose long side faces the fan, so standing on the flange it prints without support; its
    hole is 19 mm off the duct's wall, so a screwdriver's handle clears the wall (126 mm tall). The flange end is held
    by the fan, which the case wall holds."""
    w, g = P["wall"], P["gap"]
    xa = P["fin_x1"] + g
    yo = P["fin_y1"] + g + w - 0.5                        # the straight part's heatsink-side face (overlapped)
    z_st = P["fin_z"][0] - g - w                           # its bottom
    return [([(xa + 2.5, yo), (xa + 32.5, yo), (xa + 2.5, yo + 30.0)], (xa + 7.0, yo + 19.0, z_st))]


def exhaust_duct():
    w, g = P["wall"], P["gap"]
    xa = P["fin_x1"] + g
    xb = P["board_end_x"] + g
    xf = xb + P["widen"]                                   # fan flange face
    y0 = P["pcb_face_y"] + 0.1
    y1 = P["fin_y1"] + g
    z0, z1 = P["fin_z"][0] - g, P["fin_z"][1] + g
    yc = (P["pcb_face_y"] + P["fin_y1"]) / 2
    fy0, fy1 = yc - P["fan"] / 2, yc + P["fan"] / 2
    fz0, fz1 = P["fan_zc"] - P["fan"] / 2, P["fan_zc"] + P["fan"] / 2
    # straight part: three walls (heatsink side and top and bottom); the board is the fourth
    straight = Part.makeBox(xb - xa, y1 + w - y0, z1 - z0 + 2 * w, V(xa, y0, z0 - w)).cut(
        Part.makeBox(xb - xa + 2, y1 - y0 + 1, z1 - z0, V(xa - 1, y0 - 1, z0)))
    # widening part: a closed ring from the fin outlet onto the fan's round opening (r 58). The sections round off
    # as they grow, reaching a circle at the flange: the fan only draws through that circle, and the flange's corners,
    # where the fan's screws go in from this side, stay outside the duct all the way (their lines, with a driver's
    # 3.5 mm and the wall, clear every section)
    n = P["sections"]
    ro = P["fan_open"] / 2
    ey0, ey1, ez0, ez1 = yc - ro, yc + ro, P["fan_zc"] - ro, P["fan_zc"] + ro
    def section(k, grow, dx=0.0):
        t = k / (n - 1)
        u = smooth(t)
        x = xb + (xf - xb) * t + dx
        ya, yb_, za, zb = y0 + (ey0 - y0) * u, y1 + (ey1 - y1) * u, z0 + (ez0 - z0) * u, z1 + (ez1 - z1) * u
        half = min(yb_ - ya, zb - za) / 2
        r = P["r_in"][0] + (half - P["r_in"][0]) * smooth(min(1.0, u / 0.6)) + grow
        return rounded_rect(x, ya - grow, yb_ + grow, za - grow, zb + grow, r)
    outer = Part.makeLoft([section(k, w) for k in range(n)], True, False)
    inner = Part.makeLoft([section(0, 0.0, -0.01)] + [section(k, 0.0) for k in range(1, n - 1)] + [section(n - 1, 0.0, 0.01)], True, False)
    widen = outer.cut(inner)
    # fan flange: square plate with the fan's opening and four holes
    t = P["flange_t"]
    flange = Part.makeBox(t, P["fan"], P["fan"], V(xf - t, fy0, fz0)).cut(
        Part.makeCylinder(P["fan_open"] / 2, t + 2, V(xf - t - 1, yc, P["fan_zc"]), V(1, 0, 0)))
    s = P["fan_pitch"] / 2
    flange = flange.cut([Part.makeCylinder(P["fan_hole"] / 2, t + 2, V(xf - t - 1, yc + dy, P["fan_zc"] + dz), V(1, 0, 0))
                         for dy in (-s, s) for dz in (-s, s)])
    # floor tabs (exhaust_tabs()): kept out of the air passage
    tabs = []
    for shape_pts, (hx, hy, hz) in exhaust_tabs():
        tab = Part.Face(Part.makePolygon([V(x, y, hz) for x, y in shape_pts + [shape_pts[0]]])).extrude(V(0, 0, P["tab_t"]))
        tabs.append(tab.cut(Part.makeCylinder(P["tab_hole"] / 2, P["tab_t"] + 2, V(hx, hy, hz - 1))))
    tabs = Part.makeCompound(tabs).cut(inner)
    duct = straight.fuse([widen, flange, tabs]).removeSplitter()
    jx0, jx1, jz = P["j4003"]
    duct = duct.cut(Part.makeBox(jx1 - jx0, 14.0, 30.0, V(jx0, -2.0, jz)))         # clear of the 2x8 header
    return duct


# intake funnel: from the intake fan (on the heatsink-side wall at the I/O end, X 0..121, inner face Y 75, blowing -Y)
# down to the space in front of the fin inlet.
#   - I/O-side wall: an S-curve from the fan's front edge (X 0) to the I/O connectors' face (X 21.8), leaving and
#     arriving vertical, then straight down the connectors' face to y_wall_end, a little above the pin headers there,
#     well clear of the M.2 SSD (a wall carried on down over the SSD, with a fillet onto it, hit a real one: 2026-12-29)
#   - far wall: an S-curve from the fan's rear edge (X 121) to the heatsink's leading corner (X 47.5), leaving and
#     arriving vertical, so the air arrives at the fin inlet heading down and turns +X there
#   - flat top and bottom plates at the fan's height; the board and the SSD are its floor
#   - held like the exhaust duct: the fan is screwed to the flange from the funnel side, through the flange's corners
#     (outside the funnel, next to the flange it follows the fan's round opening), before it goes in the case. Its opening is open to the top above where the circle would overhang more than
#     45 deg, since the flange stands upright when the body prints. Two pins on the floor locate the bottom plate.
#   - the lid is screwed into two bosses outside the walls (heat-set inserts from the top)
#   Printed in two pieces with no support: the body (bottom plate and walls, standing on the plate) and the lid (the top
#   plate, laid on the walls' top edges).
PI = dict(
    fan_x=(0.0, 121.0), fan_in_y=75.0, z=(4.5, 124.5),
    x_io=22.6,             # wall centre line: the wall's air-side face at X 21.8, clear of the connectors (X 21, Y 24.6)
    y_io_end=36.0,         # where the I/O-side S-curve reaches the connectors' face
    # the plates reach down to here, well clear of the M.2 SSD: the board model's SSD is a bare 0.9 mm board
    # (Y 4.4..5.3), but a real 2280 carries up to 1.5 mm of chips and a label on its 0.8 mm board
    y_low=12.0,
    y_wall_end=16.0,       # the I/O-side wall stops a few mm over the pin headers' tips (TPM header to Y 10.6)
    x_hs=47.5, y_hs=28.4,  # the heatsink's leading top corner (fins from X 47, top Y 27.6), just clear of it
    wall=1.6, plate=2.0,
    tpm=(14.0, 34.0, 10.6, 115.0, 122.0),                  # 2x7 TPM header on the board: X0, X1, Ymax, Z0, Z1
    fan_xc=60.5, flange_t=3.0,
    pins=((35.0, 20.0), (80.0, 60.0)), pin_d=4.0, pin_hole_d=4.3,   # floor pins into the bottom plate
    boss_d=8.0, boss_at=(None, 0.5),  # lid bosses: the left one on the straight part of its wall, at Y 30 (the S-curve
                                      # part is chamfered near the top and bottom), the right one halfway along its S
)


def _s_curve(p0, p1, n=24):
    """Points from p0 to p1 (x, y) along a curve that leaves and arrives parallel to Y (smoothstep in x over y)."""
    return [(p0[0] + (p1[0] - p0[0]) * smooth(k / n), p0[1] + (p1[1] - p0[1]) * k / n) for k in range(n + 1)]


def _spline(pts):
    bs = Part.BSplineCurve()
    bs.interpolate([V(x, y, 0) for x, y in pts])
    return bs.toShape()


def intake_funnel():
    import math
    q = PI
    z0, z1, w, tp = q["z"][0], q["z"][1], q["wall"], q["plate"]
    left_pts = _s_curve((q["fan_x"][0], q["fan_in_y"]), (q["x_io"], q["y_io_end"]))
    left_pts += [(q["x_io"], y) for y in (q["y_io_end"] - 8.0, q["y_wall_end"] + 6.0, q["y_wall_end"])]
    right_pts = _s_curve((q["fan_x"][1], q["fan_in_y"]), (q["x_hs"], q["y_hs"]))
    left, right = _spline(left_pts), _spline(right_pts)
    def sheet(edge):
        f = Part.Wire(edge).makeOffset2D(w / 2, 0, True, False, False)
        f.translate(V(0, 0, z0))
        return f.extrude(V(0, 0, z1 - z0))
    # plates: the region between the walls, down along the connectors' face to y_low and over to the fin inlet
    pa, pb = left.Vertexes[-1].Point, right.Vertexes[-1].Point
    pc, pd = right.Vertexes[0].Point, left.Vertexes[0].Point
    low_io, corner = V(q["x_io"], q["y_low"], 0), V(q["x_hs"] - 0.5, q["y_low"], 0)
    edges = [left, Part.LineSegment(pa, low_io).toShape(), Part.LineSegment(low_io, corner).toShape(),
             Part.LineSegment(corner, pb).toShape(), right.reversed(), Part.LineSegment(pc, pd).toShape()]
    plate_face = Part.Face(Part.Wire(Part.__sortEdges__(edges)))
    bottom = plate_face.extrude(V(0, 0, tp)); bottom.translate(V(0, 0, z0 - tp))
    lid = plate_face.extrude(V(0, 0, tp)); lid.translate(V(0, 0, z1))
    body = bottom.fuse([sheet(left), sheet(right)])
    # flange at the fan face, opening open to the top where the circle would overhang more than 45 deg
    xc, zc, ft = q["fan_xc"], (z0 + z1) / 2, q["flange_t"]
    y_f = q["fan_in_y"] - ft
    ro = P["fan_open"] / 2
    flange = Part.makeBox(q["fan_x"][1] - q["fan_x"][0] - 1.0, ft, z1 - z0, V(q["fan_x"][0] + 0.5, y_f, z0))
    hw, zh = ro * math.sin(math.radians(45)), zc + ro * math.cos(math.radians(45))
    flange = flange.cut([Part.makeCylinder(ro, ft + 2, V(xc, y_f - 1, zc), V(0, 1, 0)),
                         Part.makeBox(2 * hw, ft + 2, z1 - zh + 1, V(xc - hw, y_f - 1, zh))])
    sp = P["fan_pitch"] / 2
    flange = flange.cut([Part.makeCylinder(P["fan_hole"] / 2, ft + 2, V(xc + dx, y_f - 1, zc + dz), V(0, 1, 0))
                         for dx in (-sp, sp) for dz in (-sp, sp)])
    # lid bosses: outside each wall, tangent to it, from the bottom plate's underside to the walls' top
    bosses, lid_holes = [], []
    for edge, frac in zip((left, right), q["boss_at"]):
        if frac is None:   # on the straight part down the connectors' face, outward is -X
            pt, n = V(q["x_io"], 30.0, 0), V(-1, 0, 0)
        else:
            u = edge.FirstParameter + (edge.LastParameter - edge.FirstParameter) * frac
            pt, tg = edge.valueAt(u), edge.tangentAt(u)
            n = V(-tg.y, tg.x, 0)
            if plate_face.isInside(pt + n * 3.0, 0.01, True):
                n = n * -1
        c = pt + n * (w / 2 + q["boss_d"] / 2 - 0.5)
        bosses.append(Part.makeCylinder(q["boss_d"] / 2, z1 - z0 + tp, V(c.x, c.y, z0 - tp)).cut(
            Part.makeCylinder(P["insert_d"] / 2, P["insert_l"] + 0.5, V(c.x, c.y, z1 - P["insert_l"]))))
        # the lid reaches out over the boss: a disc joined to the plate by a strip across the wall
        rb = q["boss_d"] / 2
        side = V(-n.y, n.x, 0) * rb
        strip = Part.Face(Part.makePolygon([V(p_.x, p_.y, z1) for p_ in (pt - n * 2 + side, c + side, c - side, pt - n * 2 - side,
                                                                           pt - n * 2 + side)])).extrude(V(0, 0, tp))
        lid = lid.fuse([Part.makeCylinder(rb, tp, V(c.x, c.y, z1)), strip.common(Part.makeCylinder(60, tp, V(c.x, c.y, z1)))])
        lid_holes.append(Part.makeCylinder(P["m3_clear"] / 2, tp + 2, V(c.x, c.y, z1 - 1)))
    lid = lid.cut(lid_holes)
    body = body.fuse([flange] + bosses)
    # the corners next to the flange: 45 deg chamfers, between the fan's opening (r 58) and the corner holes' lines
    # (r 74, less a driver's 3.5 mm and the wall), from the flange until the S-walls have moved inside them, where the
    # chamfer narrows to nothing. Near the fan the section is then an octagon round the opening, with no dead corners,
    # and the flange's corners are outside the funnel, open for the fan's screws from this side. At 45 deg they print
    # without support standing up.
    env = plate_face.makeOffset2D(w, 0, True, False, False).extrude(V(0, 0, z1 - z0 + tp))
    env.translate(V(0, 0, z0 - tp))
    cut_lid = []
    for sx in (-1, 1):
        y_lo = q["y_io_end"] - 1.0 if sx < 0 else 55.0     # the S-walls are inside the chamfer below these
        for sz in (-1, 1):
            body, lid_cut = _chamfer(body, (xc, zc), (sx, sz), y_lo, y_f, env)
            cut_lid.append(lid_cut)
    lid = lid.cut(cut_lid)
    body = body.cut([Part.makeCylinder(q["pin_hole_d"] / 2, tp + 2, V(x, y, z0 - tp - 1)) for x, y in q["pins"]])
    body = body.removeSplitter()
    x0, x1, ym, tz0, tz1 = q["tpm"]
    tpm = Part.makeBox(x1 - x0, ym + 2.0, tz1 - tz0, V(x0, -2.0, tz0))
    fins = Part.makeBox(240.0, 27.6 + 0.4 - 2.0, 122.0, V(47.0, 2.0, 3.0))
    fan = Part.makeBox(q["fan_x"][1] - q["fan_x"][0] + 4, 30.0, z1 - z0 + 10, V(q["fan_x"][0] - 2, q["fan_in_y"], z0 - 5))
    outside = Part.makeBox(50.0, 200.0, 200.0, V(-49.7, -50.0, -20.0))              # 0.3 mm off the I/O end wall (X 0)
    return body.cut([tpm, fins, fan, outside]), lid.cut([tpm, fins, fan, outside])


def write(out_dir=os.path.join(HERE, "print")):
    body, lid = intake_funnel()
    for n, sh in (("duct_intake_v2_body", body), ("duct_intake_v2_lid", lid)):
        _save(out_dir, n, sh)
    return _save(out_dir, "duct_exhaust_v2", exhaust_duct())


def _save(out_dir, name, shape):
    path = os.path.join(out_dir, name + ".FCStd")
    doc = next((d for d in App.listDocuments().values() if os.path.abspath(d.FileName) == path), None)
    if doc is None:
        doc = App.newDocument(name)
        doc.Uid = str(uuid.uuid4())   # FreeCAD 26.3 gives every new document the same Uid; two open at once loop forever
        body = doc.addObject("Part::Feature", "Body")
    else:
        body = doc.getObject("Body")
    body.Shape = shape
    doc.recompute()
    doc.saveAs(path) if os.path.abspath(doc.FileName or "") != path else doc.save()
    b = shape.BoundBox
    print(name, shape.isValid(), len(shape.Solids), [round(v, 1) for v in (b.XLength, b.YLength, b.ZLength)],
          "volume cm3", round(shape.Volume / 1000, 1))
    return doc


if __name__ == "__main__":
    write()
