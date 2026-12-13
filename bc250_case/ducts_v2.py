# v2 airflow parts that can be printed and tried on the board before the case exists (DESIGN.md, v2).
#
# exhaust duct: from the heatsink's fin outlet (X 287, the fins' far end) to a 120 mm end fan that pulls the air out.
#   - X 287.5..307.5: straight, on the heatsink side of the board; the board's own face is its fourth wall, since the
#     PCB, the backplate and the board's parts carry on 20 mm past the fins
#   - X 307.5..397.5: widening from the fin outlet (26.4 x 119 mm) to the fan (120 x 120 mm) along a smooth curve
#     (smoothstep: no kink where it leaves the straight part or meets the fan), with corners rounded more and more
#     toward the fan; the steepest wall leans 39 deg off the axis
#   - a fan flange at X 387.5 with the fan's four holes (105 mm pitch)
#   - held on the board by the two holes of the board's original rear bracket (X 298.5, Z 21.5 and 31.5): M3 screws from
#     the backplate side through the PCB into heat-set inserts in a rib on the duct's bottom wall
#   Prints standing on the fan flange: the widening walls lean at 59 deg or steeper, the rest is vertical.
#
# Case coordinates as in layout_v2.py. Run in FreeCAD (GUI or freecadcmd); writes print/duct_exhaust_v2.FCStd.
import os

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
    fan=120.0, fan_t=25.0, fan_pitch=105.0, fan_hole=4.4,   # #6 fan screws through, nut or self-tapping into the fan
    fan_open=116.0,
    fan_zc=64.5,           # the end fan's centre height (the fins' middle)
    flange_t=3.0,
    rear_holes=((298.5, 21.5), (298.5, 31.5)),             # the board's original rear-bracket holes (X, Z)
    insert_d=4.2, insert_l=6.0,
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


def smooth(t):
    return t * t * (3.0 - 2.0 * t)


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
    # widening part: a closed ring from the fin outlet onto the fan
    n = P["sections"]
    def section(k, grow, dx=0.0):
        t = k / (n - 1)
        u = smooth(t)
        x = xb + (xf - xb) * t + dx
        r = P["r_in"][0] + (P["r_in"][1] - P["r_in"][0]) * u + grow
        return rounded_rect(x, y0 + (fy0 - y0) * u - grow, y1 + (fy1 - y1) * u + grow,
                            z0 + (fz0 - z0) * u - grow, z1 + (fz1 - z1) * u + grow, r)
    outer = Part.makeLoft([section(k, w) for k in range(n)], True, False)
    inner = Part.makeLoft([section(0, 0.0, -0.01)] + [section(k, 0.0) for k in range(1, n - 1)] + [section(n - 1, 0.0, 0.01)], True, False)
    widen = outer.cut(inner)
    # fan flange: square plate with the fan's opening and four holes
    t = P["flange_t"]
    flange = Part.makeBox(t, P["fan"], P["fan"], V(xf - t, fy0, fz0)).cut(
        Part.makeCylinder(P["fan_open"] / 2, t + 2, V(xf - t - 1, yc, P["fan_zc"]), V(1, 0, 0)))
    s = P["fan_pitch"] / 2
    for dy in (-s, s):
        for dz in (-s, s):
            flange = flange.cut(Part.makeCylinder(P["fan_hole"] / 2, t + 2, V(xf - t - 1, yc + dy, P["fan_zc"] + dz), V(1, 0, 0)))
    # rib on the bottom wall along the PCB, carrying the inserts for the board's rear-bracket holes
    (hx, hz_lo), (_, hz_hi) = P["rear_holes"]
    rib_h = hz_hi + 6.0 - (z0 - w)
    rib = Part.makeBox(9.0, 7.0, rib_h, V(hx - 4.5, y0, z0 - w))
    # its end toward the fan slopes at 45 deg, so it needs no support when the duct stands on its flange
    xr = hx + 4.5
    tail = Part.Face(Part.makePolygon([V(xr, y0, z0 - w), V(xr + 7.0, y0, z0 - w), V(xr, y0 + 7.0, z0 - w), V(xr, y0, z0 - w)])).extrude(V(0, 0, rib_h))
    rib = rib.fuse(tail)
    for _, hz in P["rear_holes"]:
        rib = rib.cut(Part.makeCylinder(P["insert_d"] / 2, P["insert_l"] + 0.5, V(hx, y0 - 0.5, hz), V(0, 1, 0)))
    duct = straight.fuse([widen, flange, rib]).removeSplitter()
    jx0, jx1, jz = P["j4003"]
    duct = duct.cut(Part.makeBox(jx1 - jx0, 14.0, 30.0, V(jx0, -2.0, jz)))         # clear of the 2x8 header
    return duct


def write(out_dir=os.path.join(HERE, "print")):
    shape = exhaust_duct()
    path = os.path.join(out_dir, "duct_exhaust_v2.FCStd")
    name = "duct_exhaust_v2"
    doc = next((d for d in App.listDocuments().values() if os.path.abspath(d.FileName) == path), None)
    if doc is None:
        doc = App.newDocument(name)
        body = doc.addObject("Part::Feature", "Body")
    else:
        body = doc.getObject("Body")
    body.Shape = shape
    doc.recompute()
    doc.saveAs(path) if os.path.abspath(doc.FileName or "") != path else doc.save()
    b = shape.BoundBox
    print("duct_exhaust_v2", shape.isValid(), len(shape.Solids), [round(v, 1) for v in (b.XLength, b.YLength, b.ZLength)],
          "volume cm3", round(shape.Volume / 1000, 1))
    return doc


if __name__ == "__main__":
    write()
