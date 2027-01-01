# v2 airflow parts that can be printed and tried on the board before the case exists (DESIGN.md, v2).
#
# exhaust duct: from the heatsink's fin outlet (X 287, the fins' far end) to a 120 mm end fan that pulls the air out.
#   - X 281..307.5: straight, on the heatsink side of the board; the board's own face is its fourth wall, since the
#     PCB, the backplate and the board's parts carry on 20 mm past the fins. Its three walls reach 6 mm back over the
#     heatsink's end (its closed top and the fins' top and bottom edges, 0.5 mm off), so the duct's mouth sits on the
#     fins by itself and draws no air from around them
#   - X 307.5..397.5: widening from the fin outlet (26.4 x 119 mm) to the fan (120 x 120 mm) along a smooth curve
#     (smoothstep: no kink where it leaves the straight part or meets the fan), with corners rounded more and more
#     toward the fan; the steepest wall leans 39 deg off the axis
#   - a fan flange at X 387.5 with the fan's four holes (105 mm pitch)
#   - held at the flange by the fan (the fan's screws, driven from the duct side through the flange's corners, which
#     are outside the duct; the case wall holds the fan) and at the mouth by the heatsink it slides over. Earlier
#     mounts, the board's rear-bracket holes and then a tab screwed down into an insert in a floor boss, left no room
#     for the screw or held the duct at one point only (2026-12-29)
#   Prints standing on the fan flange: the widening walls lean at 59 deg or steeper, the rest is vertical.
#
# Case coordinates as in layout_v2.py. Run in FreeCAD (GUI or freecadcmd); writes print/duct_exhaust_v2.FCStd.
import math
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
    overlap=6.0,           # how far the straight part's walls reach back over the heatsink's end
    rail_lip=(286.0, 4.0, 5.3),   # the floor's board-rail lip on the heatsink side: its end X, top Y, top Z (floor_v2)
    wall=2.0,
    widen=90.0,            # length of the widening part
    sections=11,           # loft sections along it
    flare=(2.0, 1.0, 0.6), # widening part: ease() sharpness and bias along X; how far (in ease) the corners round off
    r_in=(1.0, 12.0),      # inside corner radius at the fin outlet and at the fan
    fan=120.0, fan_t=25.0, fan_pitch=105.0,
    corner_r=5.0,          # the fan flanges' outside corners
    # behind each flange the corners outside the fan's round opening were dead pockets (air stalls there), and the
    # fan's screws, driven from the duct side through the flange into the fan, could not be reached past the duct's
    # walls (2026-12-29). Next to the flange the duct is now a round neck (r 66: the fan's opening, r 58, rounded off
    # short of the corner holes at r 74 less a driver's 3.5 mm), until the duct's own walls have moved inside the
    # holes' lines; the corners behind the flange are outside the duct, open for the screws and a driver.
    fan_hole=4.4,
    fan_open=116.0,
    fan_zc=64.5,           # the end fan's centre height (the fins' middle)
    flange_t=3.0,
    # the headers on the power-tab edge just past the fins, from ASRock's board layout (GenCAD, bc-250.com/cad): J4003
    # (2x8) has its base down to Z 122.8 at X 296.5..301.6, CPU_FAN1 (1x4, a fan plug on it) from Z 128.2. Past
    # the fins' end the straight part's roof ramps down below J4003 (roof top header_roof), so both stay outside
    header_roof=120.5,
    # the board's rear bracket (bc250.FCStd Rear_bracket): its foot lies on the component face at X 290.5..305.5;
    # its tab, bent off the face at the foot's lower end, lies flat along the board from X 288.6 to 323, out to
    # Y 13.4, and past the board's end also 4.2 behind it (round a notch the board's end sits in), with a hole at
    # (315.4, 0.8), in the board's plane 8.4 mm past its end. Measured on a cutting mat (10 mm grid; a homography
    # from 34 crossings fits them to 0.1 mm), relative to the PCB's end; the floor-photo fit had put the hole 5.6 mm
    # too far out. Its height is the least sure (Z 5..8 by the photos); the duct clears it to Z 7.5 and the screw
    # pulls the tab up to it if it sits lower. An M3 x 8 from under the tab into a nut in a slot along Y (+-2 mm)
    # and a hole along X (+-0.5 mm)
    # the heatsink base plate's screw ear at the fins' end by J4003, and its strip past the top fin (bc250.FCStd
    # Heatsink_ear, fitted to photos 2027-01-01): case X 273..296.58 (the ear from 287), case Z 110.63..125.58, front
    # corners r 2.01 / r 9.36, the plate at case Y 3.37..4.63, an M3 pan head (r 2.75, top Y 6.63) at (290.5, 117.5).
    # The duct's edges along the board stand clear of it
    ear=dict(x=(273.0, 296.58), z=(110.63, 125.58), r=(2.01, 9.36), y=(3.37, 4.63), head=(290.5, 117.5, 2.75, 6.63),
             gap=0.3, cap_wall=1.2),
    # the board's small parts along the duct's edges (bc250.FCStd SMD_parts: up to 1.4 tall, PQX26, CPD60, PQ70 ...):
    # the edges on the board stand this far off it
    parts_clear=3.2,
    # under the fins' lower part (case Z below notch_z) the fins stop at X 242 for the battery, so their air comes
    # out into an open notch before the duct's mouth at X 281: the duct's heatsink-side wall and its bottom run back
    # over it to the fins there, overlapping them by the usual overlap
    notch_x=242.0, notch_z=32.0,
    bracket=dict(foot_x=(290.5, 305.5), x=(288.6, 323.0), y1=13.4, y_back=-4.2, z=(5.0, 6.0), z_under=7.5,
                 hole=(315.4, 0.8), slot=2.0),
)


def round_edges(box, r, axis, keep=lambda e: True):
    """box with its edges along axis (a unit V) rounded to r: the sharp outside corners of flanges and plates."""
    es = [e for e in box.Edges if abs(abs((e.Vertexes[1].Point - e.Vertexes[0].Point).normalize().dot(axis)) - 1) < 1e-6
          and keep(e)]
    return box.makeFillet(r, es) if es else box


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
    # the top starts at the low roof under J4003 (the straight part's roof ramps down to it past the fins) and eases
    # up from there, so the roof leaves J4003 on a curve instead of a step (2027-01-01)
    zt = P["header_roof"] - P["wall"]
    ya, yb_, za, zb = y0 + (ey0 - y0) * u, y1 + (ey1 - y1) * u, z0 + (ez0 - z0) * u, zt + (ez1 - zt) * u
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
    # straight part: three walls (heatsink side and top and bottom); the board is the fourth. They start overlap back
    # over the heatsink's end, so the mouth slides onto it
    xs = P["fin_x1"] - P["overlap"]
    straight = Part.makeBox(xb - xs, y1 + w - y0, z1 - z0 + 2 * w, V(xs, y0, z0 - w)).cut(
        Part.makeBox(xb - xs + 2, y1 - y0 + 1, z1 - z0, V(xs - 1, y0 - 1, z0)))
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
    flange = round_edges(Part.makeBox(t, P["fan"], P["fan"], V(xf - t, fy0, fz0)), P["corner_r"], V(1, 0, 0)).cut(
        Part.makeCylinder(P["fan_open"] / 2, t + 2, V(xf - t - 1, yc, P["fan_zc"]), V(1, 0, 0)))
    s = P["fan_pitch"] / 2
    flange = flange.cut([Part.makeCylinder(P["fan_hole"] / 2, t + 2, V(xf - t - 1, yc + dy, P["fan_zc"] + dz), V(1, 0, 0))
                         for dy in (-s, s) for dz in (-s, s)])
    duct = straight.fuse([widen, flange]).removeSplitter()
    # over the notch in the fins' lower part: the heatsink-side wall and the bottom run back to the fins' outlet there
    xn = P["notch_x"] - P["overlap"]
    duct = duct.fuse([Part.makeBox(xs - xn + 0.01, w, P["notch_z"] + P["overlap"] - (z0 - w), V(xn, y1, z0 - w)),
                      Part.makeBox(xs - xn + 0.01, y1 + w - y0, w, V(xn, y0, z0 - w))]).removeSplitter()
    # the floor's board-rail lip (floor_v2: up to X 286, Y 4, Z 5.3) runs under the part that reaches over the heatsink
    lx, ly, lz = P["rail_lip"]
    duct = duct.cut(Part.makeBox(lx + 0.3 - (xn - 1), ly + 0.3 - (y0 - 1), lz + 0.3, V(xn - 1, y0 - 1, 0)))
    # the roof past the fins steps down under J4003, on a 45 deg ramp from the fins' end (a ledge would hang 5.5 mm
    # out as the duct prints on its flange); the widening part's top then rises from that low roof on a curve. The duct
    # goes onto the board from the heatsink side: slid on along X, the ramp would meet J4003
    hr = P["header_roof"]
    x0r, zi = P["fin_x1"] + g, z1                       # the ramp starts at the fins' end, from the roof's inside
    def xz(pts, y_from, y_to):
        return Part.Face(Part.makePolygon([V(x, y_from, z) for x, z in pts + [pts[0]]])).extrude(V(0, y_to - y_from, 0))
    zl = hr - w                                          # the low roof's inside
    # the drop is an S (smoothstep) rather than a flat 45 deg ramp, tangent to the roof at the fins' end and to the
    # low roof before J4003 (2027-01-01): long enough that it nowhere leans past 45 deg, which the print (on the
    # flange, the roof rising towards the top) needs
    drop = zi - zl
    lr = 1.5 * drop + 0.05                               # smoothstep's steepest slope is 1.5 x the mean
    def roof_in(x):
        t = min(1.0, max(0.0, (x - x0r) / lr))
        return zi - drop * t * t * (3 - 2 * t)
    xs_ = [x0r + lr * i / 24 for i in range(25)]
    inner_c = [(x, roof_in(x)) for x in xs_]
    def normal_off(i):
        x, z = inner_c[i]
        xa, za = inner_c[max(i - 1, 0)]; xb_, zb_ = inner_c[min(i + 1, len(inner_c) - 1)]
        tx, tz = xb_ - xa, zb_ - za; n = math.hypot(tx, tz)
        return (x - tz / n * w, z + tx / n * w)          # outwards: up, and forward where the roof falls
    outer_c = [normal_off(i) for i in range(len(inner_c))]
    cut = xz(inner_c + [(xb + 0.01, zl), (xb + 0.01, z1 + w + 5), (x0r, z1 + w + 5)], y0 - 1, y1 + w + 1)
    slab = xz(inner_c + [(xb, zl), (xb, hr)] + outer_c[::-1] + [(x0r, z1 + w)], y0, y1 + w)
    duct = duct.cut(cut).fuse(slab).removeSplitter()
    # the bracket's tab lies at the passage's floor, so it gets a pocket of its own: a box round its footprint (its
    # far side and end walls down to the duct's underside on the floor, its top over the tab), open below (onto the
    # floor) and towards the foot, so the passage is raised only over the tab's width. The side behind the board's
    # back face stays open: the duct slides on from the heatsink side and a wall there would sweep through the tab;
    # the floor closes the pocket from below. A boss on the pocket's top
    # holds an M3 nut in a slot along Y; the screw comes up from under the tab
    br = P["bracket"]
    bx0, bx1 = br["x"][0] - 1.0, br["x"][1] + 1.0
    zb = br["z_under"]                                     # the pocket's top, underside
    hx_, hy_ = br["hole"]
    sl = br["slot"]
    yf = P["pcb_face_y"] + 1.0 + 0.3                     # off the foot (1 mm on the component face)
    yt = br["y1"] + 1.0                                  # the pocket's far side, inside
    yn = br["y_back"] - 1.0                              # its side behind the board's back face, past the board's end
    zu = z0 - w                                          # the duct's underside
    walls = [Part.makeBox(bx1 + w - bx0, w, zb + w - zu, V(bx0, yt, zu)),             # far side
             Part.makeBox(w, yt + w - (yn - w), zb + w - zu, V(bx1, yn - w, zu)),     # end
             Part.makeBox(xb - bx0, yt - yf, w, V(bx0, yf, zb)),                       # top, over the board (off the foot)
             Part.makeBox(bx1 - xb, yt - yn, w, V(xb, yn, zb))]                        # top, past the board's end
    duct = duct.fuse(walls).cut([Part.makeBox(xb - bx0, yt - (y0 - 1), zb - (zu - 1), V(bx0, y0 - 1, zu - 1)),
                                 Part.makeBox(bx1 - xb, yt - yn, zb - (zu - 1), V(xb, yn, zu - 1))]).removeSplitter()
    nut_af, nut_t, boss_h = 6.0, 2.8, 3.6                  # M3 nut 5.5 AF x 2.4, printed clearance
    boss = Part.makeBox(nut_af + 4.0, nut_af / 3 ** 0.5 * 2 + 2 * sl + 4.0, boss_h,
                        V(hx_ - nut_af / 2 - 2.0, hy_ - nut_af / 3 ** 0.5 - sl - 2.0, zb + w))
    duct = duct.fuse(boss)
    # a hex socket drawn out along Y by the slot: the nut's flats bear on its sides, its corners sit in the ends
    rc = nut_af / 3 ** 0.5                               # the socket's corner radius
    zp = zb + w + boss_h - nut_t
    pts = [(nut_af / 2, sl + rc / 2), (0, sl + rc), (-nut_af / 2, sl + rc / 2),
           (-nut_af / 2, -sl - rc / 2), (0, -sl - rc), (nut_af / 2, -sl - rc / 2)]
    pocket = Part.Face(Part.makePolygon([V(hx_ + x, hy_ + y, zp) for x, y in pts + [pts[0]]])).extrude(V(0, 0, nut_t + 0.01))
    # the hole is in the board's plane, so past the board's end the duct's side wall stands right over the socket and
    # a nut could not be dropped in from above (2027-01-01). It slides in instead from behind the board's back face,
    # through a slot the nut's width along -Y out of the boss; the screw, pulling it down onto the socket's floor,
    # keeps it there
    pocket = pocket.fuse(Part.makeBox(nut_af, hy_ + 0.01 - (-30.0), nut_t + 0.01, V(hx_ - nut_af / 2, -30.0, zp)))
    screw = Part.makeBox(4.4, 3.4 + 2 * sl, w + boss_h, V(hx_ - 2.2, hy_ - 1.7 - sl, zb - 0.01))
    duct = duct.cut([pocket, screw]).removeSplitter()
    # the edges that run on the board along the top stand clear of the small parts there; the heatsink's ear, which
    # reaches out past the roof there, gets a cap of its own: walls round its outline (clear of it by gap) from just
    # over the small parts up to a lid over the ear and its screw head, so the passage stays closed round it but for
    # the slit over the parts along the board
    e = P["ear"]; gp = e["gap"]; pc = P["parts_clear"]
    def ear_prof(off):
        (ex0, ex1), (ez0_, ez1_), (era, erb) = e["x"], e["z"], e["r"]
        ea, eb = era + off, erb + off
        ex0, ex1, ez0_, ez1_ = ex0 - off, ex1 + off, ez0_ - off, ez1_ + off
        prof = [(ex0, ez1_), (ex1 - eb, ez1_)] + [(ex1 - eb + eb * math.cos(a), ez1_ - eb + eb * math.sin(a))
                                                  for a in [math.pi / 2 - i * math.pi / 32 for i in range(1, 17)]]
        prof += [(ex1 - ea + ea * math.cos(a), ez0_ + ea + ea * math.sin(a)) for a in [-i * math.pi / 16 for i in range(1, 9)]]
        return prof + [(ex0, ez0_)]
    def ear_body(off, y_from, y_to, head_extra):
        prof = ear_prof(off)
        body = Part.Face(Part.makePolygon([V(x, y_from, z) for x, z in prof + [prof[0]]])).extrude(V(0, y_to - y_from, 0))
        hx, hz, hr_, hy = e["head"]
        return body.fuse(Part.makeCylinder(hr_ + off + 0.3, hy + head_extra - y_from, V(hx, y_from, hz), V(0, 1, 0)))
    yt = e["y"][1] + gp                                  # over the ear
    inner = ear_body(gp, y0 - 1, yt, gp)
    cw = e["cap_wall"]                                   # thinner than the duct's walls: CPU_FAN1 and J4003 stand close
    outer = ear_body(gp + cw, pc, yt + cw, gp + cw)
    # only where it stands outside the passage: past the roof (the sleeve's over the fins, the ramp, the low roof)
    past_roof = xz([(x0r - P["overlap"] - 20, z1)] + inner_c + [(xb + 0.01, zl),
                    (xb + 0.01, z1 + w + 10), (x0r - P["overlap"] - 20, z1 + w + 10)], y0 - 1, y1 + w + 1)
    cap = outer.cut(inner).common(past_roof)
    # the roof over the fins runs back with the cap to its end, so the strip's cap closes into it instead of
    # standing off the heatsink on its own
    xr = e["x"][0] - gp - cw
    roof_back = Part.makeBox(xs - xr + 0.01, y1 + w - y0, w, V(xr, y0, z1))
    duct = duct.fuse([cap, roof_back])
    duct = duct.cut(Part.makeBox(xb - (xr - 1) + 1, pc - (y0 - 1), (z1 + w + 1) - (zl - 1), V(xr - 1, y0 - 1, zl - 1)))
    duct = duct.cut(inner).removeSplitter()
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
#   Printed whole, with supports (2026-12-29): split in two at the fan's axis it printed without any, but took four M3s
#   and inserts and lips to join; a support or two is the cheaper side. Two pins on the floor locate it.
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
    pins=((35.0, 20.0), (80.0, 60.0)), pin_d=4.0, pin_hole_d=4.3,   # floor pins into its bottom plate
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
    shell = outer.cut(inner)
    # flange: the fan's square, its round opening, four corner holes
    xc = q["fan_xc"]
    # (down to the bottom face and up to the top face: the funnel's full height)
    flange = round_edges(Part.makeBox(q["fan_x"][1] - q["fan_x"][0] - 1.0, ft, z1 - z0 + 2 * tp, V(q["fan_x"][0] + 0.5, y_f, z0 - tp)),
                         P["corner_r"], V(0, 1, 0)).cut(
        Part.makeCylinder(P["fan_open"] / 2, ft + 2, V(xc, y_f - 1, zc), V(0, 1, 0)))
    sp = P["fan_pitch"] / 2
    flange = flange.cut([Part.makeCylinder(P["fan_hole"] / 2, ft + 2, V(xc + dx, y_f - 1, zc + dz), V(0, 1, 0))
                         for dx in (-sp, sp) for dz in (-sp, sp)])
    # below the slot: the wall down the connectors' face and the top and bottom plates
    xa = q["x_io"]
    wall_io = Part.makeBox(w, y_s - q["y_wall_end"] + 0.5, z1 - z0 + 2 * tp, V(xa - w / 2, q["y_wall_end"], z0 - tp))
    # their free corners (at the low end, Y y_low) rounded
    plates = [round_edges(Part.makeBox(q["x_hs"] - xa + w / 2, y_s - q["y_low"] + 0.5, tp, V(xa - w / 2, q["y_low"], zz)), 2.0,
                          V(0, 0, 1), lambda e: abs(e.Vertexes[0].Point.y - q["y_low"]) < 1e-6)
              for zz in (z0 - tp, z1)]
    whole = shell.fuse(flange).fuse(wall_io).fuse(plates[0]).fuse(plates[1])
    whole = whole.cut([Part.makeCylinder(q["pin_hole_d"] / 2, 3.0, V(x, y, z0 - tp - 0.01)) for x, y in q["pins"]])
    x0, x1, ym, tz0, tz1 = q["tpm"]
    tpm = Part.makeBox(x1 - x0, ym + 2.0, tz1 - tz0, V(x0, -2.0, tz0))
    fins = Part.makeBox(240.0, 27.6 + 0.4 - 2.0, 122.0, V(47.0, 2.0, 3.0))
    fan = Part.makeBox(q["fan_x"][1] - q["fan_x"][0] + 4, 30.0, z1 - z0 + 10, V(q["fan_x"][0] - 2, q["fan_in_y"], z0 - 5))
    outside = Part.makeBox(50.0, 200.0, 200.0, V(-49.7, -50.0, -20.0))              # 0.3 mm off the I/O end wall (X 0)
    keep_out = [tpm, fins, fan, outside]
    return whole.cut(keep_out).removeSplitter()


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
    _save(out_dir, "duct_intake_v2", intake_funnel())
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
