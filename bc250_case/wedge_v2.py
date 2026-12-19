# Rough concept for the v2 case shell: slanted faces that each come from the airflow (DESIGN.md, v2).
#   - intake scoop: the intake fan is turned so its air heads toward the fin inlet at the I/O end, and the heatsink
#     side wall follows the fan's face as a slanted scoop
#   - exhaust nozzle: the end fan is tilted up, so the warm air leaves upward, away from the desk
#   - wedge profile: the top is highest over the board's power plugs and falls to the tilted end fan
# Builds wedge_v2.FCStd from layout_v2.FCStd (open it first, or let this open it). Run in the FreeCAD GUI.
import math
import os
import uuid

import FreeCAD as App
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))

TILT_INTAKE = 25.0      # deg about Z: the intake air gains a component toward the I/O end, where the fin inlet is
TILT_END = 0.0          # deg about Y: the end fan's axis tilts up (kept straight: no real need)
TOP_RIDGE = 183.0       # over the board's power plugs (plugs reach Z 175) and the PCIe cable
# The sides are kept to as few faces as possible: the PSU side is one flat wall, the heatsink side is the scoop and
# then one flat wall out to the end fan's edge.


def rect(x, y0, y1, z0, z1):
    return [V(x, y0, z0), V(x, y1, z0), V(x, y1, z1), V(x, y0, z1)]


def poly(pts):
    return Part.makePolygon(pts + [pts[0]])


def build(doc_name="wedge_v2"):
    lay_path = os.path.join(HERE, "layout_v2.FCStd")
    src = next((d for d in App.listDocuments().values() if os.path.abspath(d.FileName) == lay_path), None) \
        or App.openDocument(lay_path, hidden=True)
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    doc.Uid = str(uuid.uuid4())   # FreeCAD 26.3 gives every new document the same Uid; two open at once loop forever
    doc.saveAs(os.path.join(HERE, doc_name + ".FCStd"))

    def link(name, srcname, extra=App.Placement()):
        s = src.getObject(srcname)
        lk = doc.addObject("App::Link", name)
        lk.LinkedObject = s.LinkedObject
        lk.Placement = extra.multiply(s.Placement)
        return lk

    fi = src.getObject("Fan_intake").Shape.BoundBox
    rot_i = App.Placement(V(), App.Rotation(V(0, 0, 1), -TILT_INTAKE), fi.Center)
    fe = src.getObject("Fan_end").Shape.BoundBox
    rot_e = App.Placement(V(), App.Rotation(V(0, 1, 0), -TILT_END), V(fe.XMin, fe.Center.y, fe.Center.z))
    link("BC250", "BC250")
    psu = link("ATX_PSU", "ATX_PSU")
    fan_i = link("Fan_intake", "Fan_intake", rot_i)
    fan_e = link("Fan_end", "Fan_end", rot_e)
    doc.recompute()

    # exhaust duct: straight along the board to its end, then widening onto the tilted end fan
    w = 2.0
    face = lambda grow, dx=0.0: [rot_e.multVec(p) for p in rect(fe.XMin + dx, fe.YMin - grow, fe.YMax + grow, fe.ZMin - grow, fe.ZMax + grow)]
    dout = Part.makeLoft([poly(rect(287.5, -0.3, 30.1, 3.0, 126.0)), poly(rect(307.5, -0.3, 30.1, 3.0, 126.0)), poly(face(w))], True, True)
    din = Part.makeLoft([poly(rect(287.4, 1.7, 28.1, 5.0, 124.0)), poly(rect(307.5, 1.7, 28.1, 5.0, 124.0)), poly(face(0.0, 0.05))], True, True)
    duct = doc.addObject("Part::Feature", "exhaust_duct")
    duct.Shape = dout.cut(din)

    # case inside = side profile (wedge) x plan (scoop, then taper onto the nozzle)
    pb = psu.Shape.BoundBox
    fan_face_x = min(p.x for p in face(0.0))
    out_face = [rot_e.multVec(p) for p in rect(fe.XMax + 1, fe.YMin, fe.YMax, fe.ZMin - 3, fe.ZMax + 3)]
    prof = [V(-1, 0, -2), V(out_face[0].x, 0, -2), V(out_face[0].x, 0, out_face[0].z), V(out_face[3].x, 0, out_face[3].z),
            V(290, 0, TOP_RIDGE), V(215, 0, TOP_RIDGE), V(-1, 0, pb.ZMax + 10)]
    side = Part.Face(poly([V(p.x, -400, p.z) for p in prof])).extrude(V(0, 800, 0))
    oi = [rot_i.multVec(V(fi.XMin - 2, fi.YMax + 1, 0)), rot_i.multVec(V(fi.XMax + 2, fi.YMax + 1, 0))]
    k = (oi[1].y - oi[0].y) / (oi[1].x - oi[0].x)
    y_scoop = lambda x: oi[0].y + k * (x - oi[0].x)
    x_end = fan_e.Shape.BoundBox.XMax + 1
    y_psu_side = pb.YMin - 12.0                      # the PSU fan's breathing gap
    y_hs_side = fe.YMax + 4.0                        # the end fan's edge
    x_scoop_end = oi[0].x + (y_hs_side - oi[0].y) / k
    plan = [V(-1, y_psu_side, 0), V(x_end, y_psu_side, 0), V(x_end, y_hs_side, 0), V(x_scoop_end, y_hs_side, 0), V(-1, y_scoop(-1), 0)]
    top = Part.Face(poly([V(p.x, p.y, -10) for p in plan])).extrude(V(0, 0, 400))
    inside = doc.addObject("Part::Feature", "case_inside")
    inside.Shape = side.common(top)

    # airflow
    def arrow(name, p, d):
        o = doc.addObject("Part::Feature", name)
        o.Shape = Part.makeCylinder(3, d.Length * 0.7, p, d).fuse(Part.makeCone(9, 0, d.Length * 0.3, p + d * 0.7, d))
        return o
    air_i = rot_i.Rotation.multVec(V(0, -1, 0))
    arrow("air_in", fi.Center + V(0, 60, 0) - air_i * 0, air_i * 50)
    arrow("air_out", rot_e.multVec(V(fe.XMax + 5, fe.Center.y, fe.Center.z)), rot_e.Rotation.multVec(V(1, 0, 0)) * 50)
    doc.recompute()
    if App.GuiUp:
        style(doc)
    doc.save()
    return doc


def style(doc):
    colours = {"exhaust_duct": ((0.95, 0.6, 0.15), 30), "case_inside": ((0.6, 0.85, 0.95), 60),
               "air_in": ((0.2, 0.5, 0.95), 0), "air_out": ((0.9, 0.15, 0.1), 0)}
    for n, (c, t) in colours.items():
        o = doc.getObject(n)
        o.ViewObject.ShapeColor, o.ViewObject.Transparency = c, t


if __name__ == "__main__":
    build()
