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
    flare=(2.0, 1.0, 0.6), # widening part: ease() sharpness and bias along X; how far (in ease) the corners round off
    r_in=(1.0, 12.0),      # inside corner radius at the fin outlet and at the fan
    fan=120.0, fan_t=25.0, fan_pitch=105.0,
    # behind each flange the corners outside the fan's round opening were dead pockets (air stalls there), and the
    # fan's screws, driven from the duct side through the flange into the fan, could not be reached past the duct's
    # walls (2026-12-29). Next to the flange the duct is now a round neck (r 66: the fan's opening, r 58, rounded off
    # short of the corner holes at r 74 less a driver's 3.5 mm), until the duct's own walls have moved inside the
    # holes' lines; the corners behind the flange are outside the duct, open for the screws and a driver.
    fan_hole=4.4,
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


def ease(t, a=2.0, b=1.0):
    """0 at t = 0 to 1 at t = 1 along an S: a sets how sharp the S is (1: straight, larger: steeper in the middle and
    flatter at the ends), b where its middle falls (t ** b: below 1 earlier, above 1 later). The ducts' shapes are
    parametrised by these (P and PI), so the CFD study (cfd/) can vary them."""
    t = min(1.0, max(0.0, t)) ** b
    return t ** a / (t ** a + (1.0 - t) ** a) if 0.0 < t < 1.0 else t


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


def exhaust_section(t):
    """The widening part's passage at t (0 at the board's end, 1 at the flange): X and its Y and Z ranges and corner
    radius, from the fin outlet's rectangle onto the fan's round opening."""
    g = P["gap"]
    xb = P["board_end_x"] + g
    xf = xb + P["widen"]
    y0, y1 = P["pcb_face_y"] + 0.1, P["fin_y1"] + g
    z0, z1 = P["fin_z"][0] - g, P["fin_z"][1] + g
    yc = (P["pcb_face_y"] + P["fin_y1"]) / 2
    ro = P["fan_open"] / 2
    ey0, ey1, ez0, ez1 = yc - ro, yc + ro, P["fan_zc"] - ro, P["fan_zc"] + ro
    a, b, ru = P["flare"]
    u = ease(t, a, b)
    ya, yb_, za, zb = y0 + (ey0 - y0) * u, y1 + (ey1 - y1) * u, z0 + (ez0 - z0) * u, z1 + (ez1 - z1) * u
    half = min(yb_ - ya, zb - za) / 2
    r = P["r_in"][0] + (half - P["r_in"][0]) * smooth(min(1.0, u / ru))
    return xb + (xf - xb) * t, ya, yb_, za, zb, r


def exhaust_passage():
    """The air in the exhaust duct, for the CFD study: from the fin outlet (inlet face at X 287.5) through the straight
    part and the widening part to the fan's face (outlet, X 397.5)."""
    g = P["gap"]
    xa, xb = P["fin_x1"] + g, P["board_end_x"] + g
    xf = xb + P["widen"]
    y0, y1 = P["pcb_face_y"] + 0.1, P["fin_y1"] + g
    z0, z1 = P["fin_z"][0] - g, P["fin_z"][1] + g
    yc = (P["pcb_face_y"] + P["fin_y1"]) / 2
    n = P["sections"]
    secs = [exhaust_section(k / (n - 1)) for k in range(n)]
    loft = Part.makeLoft([rounded_rect(x, ya, yb_, za, zb, r) for x, ya, yb_, za, zb, r in secs], True, False)
    straight = Part.makeBox(xb - xa + 0.5, y1 - y0, z1 - z0, V(xa, y0, z0))
    return straight.fuse(loft).removeSplitter()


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
        x, ya, yb_, za, zb, r = exhaust_section(k / (n - 1))
        return rounded_rect(x + dx, ya - grow, yb_ + grow, za - grow, zb + grow, r + grow)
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
# down to the space in front of the fin inlet, as one loft like the exhaust duct.
#   - from the fan's round opening (r 58) at the flange to the slot in front of the fins at Y 28.4 (X 23.4..47.5, the
#     I/O connectors' face to the heatsink's leading corner, Z 4.5..124.5): the sections' centre moves along an S
#     (smoothstep) from X 60.5 to 35.5; they go from the circle through tall shapes with round short ends (so the
#     fan's corner screw lines, with a driver's 3.5 mm and the wall, stay outside the funnel all the way) to a slot with
#     small corner radii
#   - below the slot: a wall down the connectors' face to y_wall_end, a little above the pin headers there, and the
#     top and bottom plates on to y_low, clear of the M.2 SSD (a wall carried on down over the SSD hit a real one,
#     2026-12-29); the fins' side is open
#   - the fan is screwed on from the funnel's side through the flange's corners, before the funnel goes in the case
#   Printed as two halves split at the fan's axis (Z 64.5): the right wall moves 71 mm in over 44 mm, too steep to print
#   the funnel whole either way up. Each half prints as a trough on its flat outer face (the lower on its bottom, the
#   upper upside down on its top); where the round ends lift off the bed, a band under the middle (where the outer
#   face is flatter than 45 deg) carries them down to it, clear of the corner screw lines. The halves meet on outer
#   lips with 45 deg gussets under them, held by M3s into inserts in the lower half; at the flange the fan's screws
#   hold them, two in each half. Two pins on the floor locate the lower half.
PI = dict(
    fan_x=(0.0, 121.0), fan_in_y=75.0, z=(4.5, 124.5),
    x_io=22.6,             # wall centre line: the wall's air-side face at X 23.4, clear of the connectors (X 21, Y 24.6)
    # the plates reach down to here, well clear of the M.2 SSD: the board model's SSD is a bare 0.9 mm board
    # (Y 4.4..5.3), but a real 2280 carries up to 1.5 mm of chips and a label on its 0.8 mm board
    y_low=12.0,
    y_wall_end=16.0,       # the I/O-side wall stops a few mm over the pin headers' tips (TPM header to Y 10.6)
    x_hs=47.5, y_hs=28.4,  # the heatsink's leading top corner (fins from X 47, top Y 27.6), just clear of it
    wall=1.6, plate=2.0, sections=13,
    # the passage's shape (funnel_section): ease() sharpness and bias of the centre's S and of the width and height,
    # and how far (in the latter) the short ends stay round
    centre=(2.0, 1.0), shape=(2.0, 1.0), round_until=0.6,
    tpm=(14.0, 34.0, 10.6, 115.0, 122.0),                  # 2x7 TPM header on the board: X0, X1, Ymax, Z0, Z1
    fan_xc=60.5, flange_t=3.0,
    pins=((35.0, 20.0), (80.0, 60.0)), pin_d=4.0, pin_hole_d=4.3,   # floor pins into the lower half
    lip_w=7.0, lip_t=(6.0, 4.0),       # seam lips: reach, thickness (lower half, with the inserts; upper half)
    lip_screws=(("l", 42.0), ("l", 62.0), ("r", 40.0), ("r", 56.0)),   # side and Y; the left from Y 30 (connectors)
)


def _xz_rounded(y, x0, x1, z0, z1, r):
    """Closed wire in the plane Y = y: a rectangle with corner radius r (four lines and four arcs). The lines are at
    least 1 mm long, so no vertex sits next to the funnel's split plane (Z at the centre)."""
    r = max(0.05, min(r, (x1 - x0) / 2 - 0.5, (z1 - z0) / 2 - 0.5))
    k = 1 - 0.7071067811865476
    def p(x, z): return V(x, y, z)
    def arc(a, m, b): return Part.Arc(p(*a), p(*m), p(*b)).toShape()
    def line(a, b): return Part.LineSegment(p(*a), p(*b)).toShape()
    e = [line((x0 + r, z0), (x1 - r, z0)), arc((x1 - r, z0), (x1 - r * k, z0 + r * k), (x1, z0 + r)),
         line((x1, z0 + r), (x1, z1 - r)), arc((x1, z1 - r), (x1 - r * k, z1 - r * k), (x1 - r, z1)),
         line((x1 - r, z1), (x0 + r, z1)), arc((x0 + r, z1), (x0 + r * k, z1 - r * k), (x0, z1 - r)),
         line((x0, z1 - r), (x0, z0 + r)), arc((x0, z0 + r), (x0 + r * k, z0 + r * k), (x0 + r, z0))]
    return Part.Wire(e)


def funnel_section(t):
    """The funnel's passage at t (0 at the flange, 1 at the slot): centre X, centre Z, half widths, corner radius. Its
    centre follows an S (PI centre: ease sharpness and bias), its width and height go from the opening to the slot
    along another (PI shape), and its short ends stay round (r = the half width, keeping the fan's corner screw lines
    outside) until PI round_until of that, then go down to a 1 mm corner at the slot."""
    q = PI
    ro = P["fan_open"] / 2
    zc = (q["z"][0] + q["z"][1]) / 2
    xa, xb = q["x_io"] + q["wall"] / 2, q["x_hs"]
    uc = ease(t, *q["centre"])
    uw = ease(t, *q["shape"])
    cx = q["fan_xc"] + ((xa + xb) / 2 - q["fan_xc"]) * uc
    hx = ro + ((xb - xa) / 2 - ro) * uw
    hz = ro + ((q["z"][1] - q["z"][0]) / 2 - ro) * uw
    k = smooth(min(1.0, max(0.0, (uw - q["round_until"]) / (1.0 - q["round_until"]))))
    r = hx * (1 - k) + 1.0 * k
    return cx, zc, hx, hz, r


def funnel_passage():
    """The air in the funnel, for the CFD study: from the fan's face (inlet, Y 75) through the loft to the slot, and on
    into the space in front of the fins (outlet: the fin inlet face, X 47)."""
    q = PI
    z0, z1 = q["z"]
    zc = (z0 + z1) / 2
    y_f = q["fan_in_y"] - q["flange_t"]
    y_0, y_s, n = y_f + 0.5, q["y_hs"], q["sections"]
    def wire(k):
        t = k / (n - 1)
        cx, _, hx, hz, r = funnel_section(t)
        return _xz_rounded(y_0 + (y_s - y_0) * t, cx - hx, cx + hx, zc - hz, zc + hz, r)
    loft = Part.makeLoft([wire(k) for k in range(n)], True, False)
    neck = Part.makeCylinder(P["fan_open"] / 2, q["fan_in_y"] - y_0, V(q["fan_xc"], y_0, zc), V(0, 1, 0))
    xa = q["x_io"] + q["wall"] / 2
    front = Part.makeBox(47.0 - xa, y_s + 0.5 - 5.5, z1 - z0, V(xa, 5.5, z0))
    return loft.fuse([neck, front]).removeSplitter()


def intake_funnel():
    import math
    q = PI
    w, tp, ft = q["wall"], q["plate"], q["flange_t"]
    z0, z1 = q["z"]
    zc = (z0 + z1) / 2
    y_f = q["fan_in_y"] - ft                    # the flange's inner face
    y_s = q["y_hs"]                             # the slot
    n = q["sections"]
    y_0 = y_f + 0.5                             # the loft starts inside the flange: faces flush with it break the fuse
    def at(k):
        t = k / (n - 1)
        return y_0 + (y_s - y_0) * t, funnel_section(t)
    def wire(k, grow, dy=0.0):
        y, (cx, _, hx, hz, r) = at(k)
        return _xz_rounded(y + dy, cx - hx - grow, cx + hx + grow, zc - hz - grow, zc + hz + grow, r + grow)
    outer = Part.makeLoft([wire(k, w) for k in range(n)], True, False)
    inner = Part.makeLoft([wire(0, 0.0, 0.01)] + [wire(k, 0.0) for k in range(1, n - 1)] + [wire(n - 1, 0.0, -0.01)], True, False)
    # the bands that carry the round ends down to the bed (lower) and up to the top face (upper): as wide as the outer
    # face is flatter than 45 deg
    def band(k, lower):
        y, (cx, _, hx, hz, r) = at(k)
        b = (hx - r) + (r + w) * math.sin(math.radians(45))
        za, zb = (z0 - tp, zc) if lower else (zc, z1 + tp)
        return Part.makePolygon([V(cx - b, y, za), V(cx + b, y, za), V(cx + b, y, zb), V(cx - b, y, zb), V(cx - b, y, za)])
    fills = [Part.makeLoft([band(k, low) for k in range(n)], True, True).cut(outer) for low in (True, False)]
    shell = outer.cut(inner)
    # flange: the fan's square, its round opening, four corner holes
    xc = q["fan_xc"]
    # (down to the bottom face and up to the top face, so each half's flange stands on the bed)
    flange = Part.makeBox(q["fan_x"][1] - q["fan_x"][0] - 1.0, ft, z1 - z0 + 2 * tp, V(q["fan_x"][0] + 0.5, y_f, z0 - tp)).cut(
        Part.makeCylinder(P["fan_open"] / 2, ft + 2, V(xc, y_f - 1, zc), V(0, 1, 0)))
    sp = P["fan_pitch"] / 2
    flange = flange.cut([Part.makeCylinder(P["fan_hole"] / 2, ft + 2, V(xc + dx, y_f - 1, zc + dz), V(0, 1, 0))
                         for dx in (-sp, sp) for dz in (-sp, sp)])
    # below the slot: the wall down the connectors' face and the top and bottom plates
    xa = q["x_io"]
    wall_io = Part.makeBox(w, y_s - q["y_wall_end"] + 0.5, z1 - z0 + 2 * tp, V(xa - w / 2, q["y_wall_end"], z0 - tp))
    plates = [Part.makeBox(q["x_hs"] - xa + w / 2, y_s - q["y_low"] + 0.5, tp, V(xa - w / 2, q["y_low"], zz))
              for zz in (z0 - tp, z1)]
    whole = shell.fuse(flange).fuse(wall_io).fuse(plates[0]).fuse(plates[1])
    lower = whole.common(Part.makeBox(400, 400, zc + 100, V(-100, -100, -100))).fuse(fills[0])
    upper = whole.common(Part.makeBox(400, 400, 200, V(-100, -100, zc))).fuse(fills[1])
    # seam lips with 45 deg gussets (lower: under it; upper: over it, i.e. under it as it prints upside down), along
    # the outer face's sides at Z zc
    def side_x(y, side):
        tt = (y - y_0) / (y_s - y_0)
        cx, _, hx, _, _ = funnel_section(min(1.0, max(0.0, tt)))
        return cx - hx - w if side == "l" else cx + hx + w
    def lip(side, lower_half):
        y_lo = 30.0 if side == "l" else y_s
        ys = [y_lo + (y_f - y_lo) * i / 12 for i in range(13)]
        sgn = -1 if side == "l" else 1
        th = q["lip_t"][0] if lower_half else q["lip_t"][1]
        za, zb = (zc - th, zc) if lower_half else (zc, zc + th)
        g = q["lip_w"]                               # gusset drop equal to the reach (45 deg)
        zg = za - g if lower_half else zb + g
        def prof(y):
            x = side_x(y, side) - sgn * 0.5          # overlap the wall
            if lower_half:
                pts = [(x, za - g), (x + sgn * (q["lip_w"] + 0.5), za), (x + sgn * (q["lip_w"] + 0.5), zb), (x, zb)]
            else:
                pts = [(x, za), (x + sgn * (q["lip_w"] + 0.5), za), (x + sgn * (q["lip_w"] + 0.5), zb), (x, zb + g)]
            return Part.makePolygon([V(px, y, pz) for px, pz in pts + [pts[0]]])
        return Part.makeLoft([prof(y) for y in ys], True, True)
    lower = lower.fuse([lip("l", True), lip("r", True)])
    upper = upper.fuse([lip("l", False), lip("r", False)])
    for side, y in q["lip_screws"]:
        sgn = -1 if side == "l" else 1
        x = side_x(y, side) + sgn * (q["lip_w"] / 2 + 0.5)
        upper = upper.cut(Part.makeCylinder(P["m3_clear"] / 2, 20, V(x, y, zc - 1)))
        lower = lower.cut(Part.makeCylinder(P["insert_d"] / 2, 5.6, V(x, y, zc - 5.5)))
    lower = lower.cut([Part.makeCylinder(q["pin_hole_d"] / 2, 3.0, V(x, y, z0 - tp - 0.01)) for x, y in q["pins"]])
    x0, x1, ym, tz0, tz1 = q["tpm"]
    tpm = Part.makeBox(x1 - x0, ym + 2.0, tz1 - tz0, V(x0, -2.0, tz0))
    fins = Part.makeBox(240.0, 27.6 + 0.4 - 2.0, 122.0, V(47.0, 2.0, 3.0))
    fan = Part.makeBox(q["fan_x"][1] - q["fan_x"][0] + 4, 30.0, z1 - z0 + 10, V(q["fan_x"][0] - 2, q["fan_in_y"], z0 - 5))
    outside = Part.makeBox(50.0, 200.0, 200.0, V(-49.7, -50.0, -20.0))              # 0.3 mm off the I/O end wall (X 0)
    keep_out = [tpm, fins, fan, outside]
    return lower.cut(keep_out).removeSplitter(), upper.cut(keep_out).removeSplitter()


def _rr_distance(px, pz, cx, cz, hx, hz, r):
    """Signed distance from (px, pz) to a rounded rectangle (centre, half widths, corner radius): > 0 outside."""
    qx, qz = abs(px - cx) - (hx - r), abs(pz - cz) - (hz - r)
    return ((max(qx, 0) ** 2 + max(qz, 0) ** 2) ** 0.5) + min(max(qx, qz), 0.0) - r


def corner_clearance(part, n=60):
    """How far the fan's corner screw lines stay outside the duct's outer face (mm, smallest along the duct): a driver
    (3.5 mm) needs this to be at least 3.5. part: "funnel" or "exhaust"."""
    s = P["fan_pitch"] / 2
    w = PI["wall"] if part == "funnel" else P["wall"]
    worst = 1e9
    for i in range(n + 1):
        t = i / n
        if part == "funnel":
            cx, cz, hx, hz, r = funnel_section(t)
            pts = [(PI["fan_xc"] + dx, cz + dz) for dx in (-s, s) for dz in (-s, s)]
            for px, pz in pts:
                worst = min(worst, _rr_distance(px, pz, cx, cz, hx + w, hz + w, r + w))
        else:
            _, ya, yb_, za, zb, r = exhaust_section(t)
            yc = (P["pcb_face_y"] + P["fin_y1"]) / 2
            for py in (yc - s, yc + s):
                for pz in (P["fan_zc"] - s, P["fan_zc"] + s):
                    worst = min(worst, _rr_distance(py, pz, (ya + yb_) / 2, (za + zb) / 2, (yb_ - ya) / 2 + w,
                                                    (zb - za) / 2 + w, r + w))
    return worst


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
