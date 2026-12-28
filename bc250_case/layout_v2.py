# Rough layout for the v2 case (DESIGN.md, "作り直し（v2）の要件"): the real BC-250, fan and PSU models linked into an
# Assembly, placed for the front-to-back airflow, plus stand-in shapes for what is not designed yet (the intake plenum,
# the exhaust duct, the PCIe cable) and keep-out zones. No case parts yet: the case outline is derived from this.
# Run in the FreeCAD GUI (Assembly and Fasteners workbenches); writes layout_v2.FCStd next to this file.
#
# Case coordinates are the same as v1 (bc250_case.py): X along the board from the I/O end, Y across (heatsink side +Y),
# Z up from the floor.
import math
import os
import uuid

import FreeCAD as App
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))

# v1 placements, reused so the board sits in the same coordinates
BOARD_PL = App.Placement(V(0, 0, 125), App.Rotation(0, 0, -90))
FAN_ROT_Y = App.Rotation(0, 0, 90)          # fan axis along Y (as v1's heatsink fans)
PSU_ROT_V1 = App.Rotation(180, 0, -90)      # v1: rear (AC inlet) toward +X, fan toward -Y

# heatsink fin block and its open ends (from the board model)
HS = dict(x0=47.0, x1=287.0, y0=5.5, y1=27.6, z0=5.5, z1=123.5)
BOARD_END_X = 307.0                          # the PCB and the backplate end here, 20 mm past the fins
FAN = 120.0
FAN_T = 25.0
FAN_ZC = (HS["z0"] + HS["z1"]) / 2          # fans centred on the fins' height

# intake: fan on the heatsink side at the I/O end, blowing in (-Y); the plenum turns the air into the fin inlet
# The intake fan sits on the heatsink-side wall at the I/O end, flush with the end wall (sticking it out past the I/O
# end, as option A of intake_codex_v2.FCStd did, looked out of place), and blows -Y into a funnel that narrows onto
# the space in front of the fins
INTAKE_X0 = 0.0
INTAKE_Y_OUT = 100.0                         # outer face of the fan (the case wall goes here)
X_IO, Y_SSD = 21.8, 12.0                     # face of the I/O connectors; the funnel plates stop here, clear of the SSD
# exhaust: duct from the fin outlet to the end fan, then straight out
DUCT_L = 90.0                                # widening length past the board's end (as ducts_v2.py)
# PSU: back side, rear (AC inlet, switch, exhaust) at the I/O end, its fan facing the outer wall
PSU_Y_IN = -5.5                              # the PSU's metal side against the backplate (Y -4.5), 1 mm apart
PSU_T = 86.0
PSU_Y_OUT = PSU_Y_IN - PSU_T                  # outer (fan) face
PSU_REAR_X = 0.5


def placed_bbox_offset(link, target_min):
    b = link.Shape.BoundBox
    return V(target_min[0] - b.XMin, target_min[1] - b.YMin, target_min[2] - b.ZMin)


def rect(x, y0, y1, z0, z1):
    return Part.makePolygon([V(x, y0, z0), V(x, y1, z0), V(x, y1, z1), V(x, y0, z1), V(x, y0, z0)])


def build(doc_name="layout_v2"):
    import JointObject
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    doc.Uid = str(uuid.uuid4())   # FreeCAD 26.3 gives every new document the same Uid; two open at once loop forever
    path = os.path.join(HERE, doc_name + ".FCStd")
    doc.saveAs(path)                         # relative links need the document's own path
    # Linked documents are opened hidden: in the GUI every visible document gets its own 3D (OpenGL) view, and
    # creating dozens of them at once has crashed FreeCAD here (Qt fatal while making a view's GL context).
    def open_doc(rel):
        path_ = os.path.abspath(os.path.join(HERE, rel))
        for d in App.listDocuments().values():
            if os.path.abspath(d.FileName) == path_:
                return d
        return App.openDocument(path_, hidden=True)
    src = {n: open_doc(p) for n, p in
           (("board", "../bc250/bc250.FCStd"), ("fan", "parts/Fan_120x25.FCStd"), ("psu", "parts/Power_ATX.FCStd"))}
    App.setActiveDocument(doc_name)
    asm = doc.addObject("Assembly::AssemblyObject", "Assembly")
    joints = asm.newObject("Assembly::JointGroup", "Joints")

    def link(name, target, pl):
        lk = doc.addObject("App::Link", name)
        lk.LinkedObject = target
        lk.Placement = pl
        asm.addObject(lk)
        return lk

    board = link("BC250", src["board"].getObject("BC250"), BOARD_PL)
    fan_t = src["fan"].getObject("Fan_120x25")
    intake = link("Fan_intake", fan_t, App.Placement(V(0, 0, 0), FAN_ROT_Y))
    intake.Placement.Base = placed_bbox_offset(intake, (INTAKE_X0, INTAKE_Y_OUT - FAN_T, FAN_ZC - FAN / 2))
    end_rot = App.Rotation(V(0, 0, 1), -90).multiply(FAN_ROT_Y)        # axis along X
    end = link("Fan_end", fan_t, App.Placement(V(0, 0, 0), end_rot))
    yc = (1.6 + HS["y1"]) / 2                   # on the duct's flange (ducts_v2.py): its channel starts at the PCB face
    end.Placement.Base = placed_bbox_offset(end, (BOARD_END_X + 0.5 + DUCT_L, yc - FAN / 2, FAN_ZC - FAN / 2))
    psu_rot = App.Rotation(V(0, 1, 0), 180).multiply(PSU_ROT_V1)       # rear toward -X, fan still toward -Y
    psu = link("ATX_PSU", src["psu"].getObject("Power_ATX"), App.Placement(V(0, 0, 0), psu_rot))
    psu.Placement.Base = placed_bbox_offset(psu, (PSU_REAR_X, PSU_Y_OUT, 5.0))
    doc.recompute()
    for lk in (board, intake, end, psu):
        g = joints.newObject("App::FeaturePython", "Ground_" + lk.Name)
        JointObject.GroundedJoint(g, lk)

    # stand-ins for what is not designed yet
    stand = doc.addObject("App::DocumentObjectGroup", "Stand_ins")
    def put(name, shape, colour, transparency=0):
        o = doc.addObject("Part::Feature", name)
        o.Shape = shape
        stand.addObject(o)
        if App.GuiUp:
            o.ViewObject.ShapeColor = colour
            o.ViewObject.Transparency = transparency
        return o
    w = 2.0
    ib = intake.Shape.BoundBox
    z0, z1 = FAN_ZC - FAN / 2, FAN_ZC + FAN / 2
    # Funnel (inside, in plan): from the fan's face down to the fins. The I/O-side wall runs down to the connectors'
    # face and then along it to just above the M.2 SSD, so the lowest air sweeps the SSD into the bottom of the fin
    # inlet; the other wall runs to the heatsink's leading top corner. Top and bottom plates close it; the board and
    # the SSD are its floor, and it opens only onto the fin inlet.
    funnel_in = [V(ib.XMin, ib.YMin, 0), V(ib.XMax, ib.YMin, 0), V(HS["x0"] + 0.5, HS["y1"] + 0.8, 0),
                 V(HS["x0"], HS["y1"] + 0.8, 0), V(HS["x0"], Y_SSD, 0), V(X_IO, Y_SSD, 0), V(X_IO, 36.0, 0)]
    walls = []
    # the I/O-side walls are thickened on the air side (off the connectors and inside the end wall at X 0), the other
    # one away from the air
    for p_, q_ in ((funnel_in[0], funnel_in[6]), (funnel_in[6], funnel_in[5]), (funnel_in[1], funnel_in[2])):
        dv = q_ - p_
        n = V(-dv.y, dv.x, 0).normalize() * w                         # outward of the funnel
        f = Part.Face(Part.makePolygon([p_, q_, q_ + n, p_ + n, p_])).extrude(V(0, 0, z1 - z0 + 2 * w))
        f.translate(V(0, 0, z0 - w))
        walls.append(f)
    plate = Part.Face(Part.makePolygon(funnel_in + [funnel_in[0]]))
    for zp in (z0 - w, z1):
        pl_ = plate.extrude(V(0, 0, w))
        pl_.translate(V(0, 0, zp))
        walls.append(pl_)
    fins_box = Part.makeBox(HS["x1"] - HS["x0"], HS["y1"] + 0.4 - 2.0, 122.0, V(HS["x0"], 2.0, 3.0))
    fan_box = Part.makeBox(ib.XLength, ib.YLength, ib.ZLength, V(ib.XMin, ib.YMin, ib.ZMin))
    funnel = Part.makeCompound(walls).cut([Part.makeBox(30, 8, 8, V(14, 3, 115.0)), fins_box, fan_box])    # clear of the TPM header, the fins, the fan
    # (the funnel above is the outline the real parts follow; the parts themselves come from ducts_v2.py, linked below)
    # The PCB, the backplate and the board's parts carry on for 20 mm past the fins (to X 307), so the duct runs
    # straight there on the heatsink side, with the board itself as its fourth wall, and only widens past the board.
    eb = end.Shape.BoundBox
    c = 0.5
    xa, xb = HS["x1"] + 0.5, BOARD_END_X + 0.5
    yb = 1.7                                                             # the PCB's component face
    def ring(x, y0, y1, zlo, zhi, t):
        return rect(x, y0 - t, y1 + t, zlo - t, zhi + t)
    straight_o = Part.makeBox(xb - xa, HS["y1"] + c + w - yb, HS["z1"] - HS["z0"] + 2 * (c + w), V(xa, yb, HS["z0"] - c - w))
    straight_i = Part.makeBox(xb - xa + 2, HS["y1"] + c - yb + 1, HS["z1"] - HS["z0"] + 2 * c, V(xa - 1, yb - 1, HS["z0"] - c))
    diff_o = Part.makeLoft([ring(xb, yb, HS["y1"] + c, HS["z0"] - c, HS["z1"] + c, w), ring(eb.XMin, eb.YMin, eb.YMax, eb.ZMin, eb.ZMax, w)], True, True)
    diff_i = Part.makeLoft([rect(xb - 0.1, yb, HS["y1"] + c, HS["z0"] - c, HS["z1"] + c), rect(eb.XMin + 0.1, eb.YMin, eb.YMax, eb.ZMin, eb.ZMax)], True, True)
    # the 2x8 header J4003 stands on the board's top edge at X 296..301, just above the fins: notch the top wall
    j4003 = Part.makeBox(6.0, 12.5, 21.0, V(295.5, -1.9, 123.7))
    # the real ducts (ducts_v2.py, in case coordinates) replace the stand-ins
    for part, colour in (("duct_intake_v2_body", (0.2, 0.5, 0.95)), ("duct_intake_v2_lid", (0.5, 0.75, 1.0)),
                         ("duct_exhaust_v2", (0.95, 0.6, 0.15))) + tuple((f"floor_v2_{i}", None) for i in range(1, 7)) + \
            tuple((f"walls_v2_{k}_{i}", None) for k in ("py", "ny") for i in range(1, 4)) + tuple((f"top_v2_{i}", None) for i in range(1, 7)):
        rel = os.path.join("print", part + ".FCStd")
        if not os.path.exists(os.path.join(HERE, rel)):
            continue
        pd = open_doc(rel)
        lk = link(part, pd.getObject("Body"), App.Placement())
        g_ = joints.newObject("App::FeaturePython", "Ground_" + part)
        JointObject.GroundedJoint(g_, lk)
    # PCIe 8-pin from the PSU front over the board's top edge into J1000 (X 225..243), plugged from above
    pb = psu.Shape.BoundBox
    pts = [V(pb.XMax + 5, (pb.YMin + pb.YMax) / 2, 40), V(pb.XMax + 25, (pb.YMin + pb.YMax) / 2, 40),
           V(pb.XMax + 25, (pb.YMin + pb.YMax) / 2, 165), V(pb.XMax + 25, 11, 165), V(234, 11, 165), V(234, 11, 150)]   # clear of the top's clamps (to Y 5)
    put("pcie_cable", Part.Wire(Part.makePolygon(pts)).makePipeShell([Part.Wire(Part.makeCircle(5.0, pts[0], pts[1] - pts[0]))], True, True),
        (0.95, 0.85, 0.1))

    # keep-out zones (space that must stay free)
    zones = doc.addObject("App::DocumentObjectGroup", "Keep_out")
    def zone(name, x0, x1, y0, y1, z0, z1):
        o = doc.addObject("Part::Feature", name)
        o.Shape = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
        zones.addObject(o)
        if App.GuiUp:
            o.ViewObject.ShapeColor = (0.9, 0.2, 0.2)
            o.ViewObject.Transparency = 80
    zone("io_plugs_outside", -58.0, -18.0, -5.0, 30.0, 7.0, 120.0)                 # plugs and cable bends at the I/O
    zone("board_power_plugs", 225.0, 285.5, 0.0, 20.0, 147.0, 175.0)              # J1000/J2000/J2001, plugged from above
    zone("psu_rear_outside", -40.0, pb.XMin, pb.YMin, pb.YMax, pb.ZMin, pb.ZMax)  # AC plug, switch, exhaust
    zone("psu_cables", pb.XMax, pb.XMax + 50.0, pb.YMin, pb.YMax, pb.ZMin, pb.ZMax)  # 25 mm straight + R20 bend
    zone("psu_intake", pb.XMin, pb.XMax, pb.YMin - 12.0, pb.YMin, pb.ZMin, pb.ZMax)  # in front of the PSU fan
    zone("spare_cable_storage", pb.XMax + 55.0, BOARD_END_X, pb.YMin, -34.0, 5.0, 115.0)       # clear of the optional back fan
    zone("back_fan_optional", pb.XMax + 5.0, pb.XMax + 125.0, -31.5, -6.5, 4.0, 124.0)  # left free for a GDDR6 fan later, past the PSU
    # case inside, derived from the parts and the keep-out zones: a plain box, flat on every side (a slant behind the
    # intake fan and a jog at the I/O end made the sides look uneven)
    outl = doc.addObject("App::DocumentObjectGroup", "Case_inside")
    # the outside is rounded to 430 x 210 x 190 mm (3 mm walls): the end fan 1.5 mm off the end wall, the intake fan
    # 0.5 mm off the heatsink-side wall, 11.9 mm in front of the PSU's fan, 9 mm over the board's plugs (Z 175)
    y_fan = ib.YMax + 0.5
    y_psu = y_fan - 204.0                                                # the PSU fan's breathing gap to the wall
    x_end = 424.0
    assert x_end > eb.XMax and pb.YMin - y_psu > 11.0
    plan = [V(0, y_psu, 0), V(x_end, y_psu, 0), V(x_end, y_fan, 0), V(0, y_fan, 0)]
    top = 184.0                                                          # board power plugs (Z 175) and the PCIe cable
    shell = Part.Face(Part.makePolygon(plan + [plan[0]])).extrude(V(0, 0, top))
    o = doc.addObject("Part::Feature", "case_inside")
    o.Shape = shell
    outl.addObject(o)
    print("case inside", [round(v, 1) for v in (shell.BoundBox.XMin, shell.BoundBox.XMax, shell.BoundBox.YMin, shell.BoundBox.YMax)],
          "volume L", round(shell.Volume / 1e6, 1))

    # airflow arrows: BC-250 air (blue in, orange through the fins, red out), PSU air (light blue in, purple out)
    air = doc.addObject("App::DocumentObjectGroup", "Airflow")
    def arrow(name, p, d, colour):
        sh = Part.makeCylinder(3.0, d.Length * 0.7, p, d).fuse(Part.makeCone(9.0, 0.0, d.Length * 0.3, p + d * 0.7, d))
        o = doc.addObject("Part::Feature", name)
        o.Shape = sh
        air.addObject(o)
        if App.GuiUp:
            o.ViewObject.ShapeColor = colour
    zc = FAN_ZC
    arrow("bc250_in", V(ib.XMin + 60, ib.YMax + 50, zc), V(0, -45, 0), (0.2, 0.5, 0.95))
    arrow("bc250_to_fins", V(34.0, 50.0, zc), V(0, -(50.0 - 14.0), 0), (0.2, 0.5, 0.95))
    arrow("bc250_fins", V(28.0, 11.0, zc), V(HS["x1"] - 60.0, 0, 0), (0.95, 0.55, 0.1))
    arrow("bc250_out", V(eb.XMax + 3, yc, zc), V(50, 0, 0), (0.9, 0.15, 0.1))
    arrow("psu_in", V((pb.XMin + pb.XMax) / 2, pb.YMin - 55, 80), V(0, 50, 0), (0.4, 0.65, 1.0))
    arrow("psu_out", V(pb.XMin - 2, (pb.YMin + pb.YMax) / 2, 80), V(-50, 0, 0), (0.6, 0.3, 0.9))
    doc.recompute()
    doc.save()
    return doc


STYLE = {  # name prefix -> (colour, transparency); applied in the GUI (a freecadcmd build saves no view properties)
    "pcie_cable": ((0.95, 0.85, 0.1), 0),
    "case_inside": ((0.95, 0.55, 0.2), 85),
    "bc250_in": ((0.2, 0.5, 0.95), 0), "bc250_to_fins": ((0.2, 0.5, 0.95), 0), "bc250_fins": ((0.95, 0.55, 0.1), 0),
    "bc250_out": ((0.9, 0.15, 0.1), 0), "psu_in": ((0.4, 0.65, 1.0), 0), "psu_out": ((0.6, 0.3, 0.9), 0),
}


def style(doc):
    """Colours, transparency and which outline option shows; run in the GUI after a headless build, then save."""
    for o in doc.Objects:
        vo = getattr(o, "ViewObject", None)
        if vo is None:
            continue
        if o in doc.getObject("Keep_out").Group:
            vo.ShapeColor, vo.Transparency = (0.9, 0.2, 0.2), 80
            continue
        for k, (c, t) in STYLE.items():
            if o.Name.startswith(k):
                vo.ShapeColor, vo.Transparency = c, t
    duct_colours = {"duct_intake_v2_body": ((0.2, 0.5, 0.95), 30), "duct_intake_v2_lid": ((0.5, 0.75, 1.0), 60),
                    "duct_exhaust_v2": ((0.95, 0.6, 0.15), 30)}
    duct_colours.update({f"floor_v2_{i}": (((0.85, 0.85, 0.8), (0.7, 0.75, 0.85))[i % 2], 0) for i in range(1, 7)})
    duct_colours.update({f"walls_v2_{k}_{i}": (((0.85, 0.85, 0.8), (0.7, 0.75, 0.85))[i % 2], 0) for k in ("py", "ny") for i in range(1, 4)})
    duct_colours.update({f"top_v2_{i}": (((0.85, 0.85, 0.8), (0.7, 0.75, 0.85))[(i + 1) % 2], 40) for i in range(1, 7)})
    for lk in doc.getObject("Assembly").OutList:
        if lk.TypeId == "App::Link":
            lk.ViewObject.Visibility = True
            if lk.Name in duct_colours:                                     # display only: the part files are not saved
                tvo = lk.LinkedObject.ViewObject
                tvo.ShapeColor, tvo.Transparency = duct_colours[lk.Name]
    doc.getObject("Assembly").Group[0].ViewObject.Visibility = False      # the joints group


if __name__ == "__main__":
    build()
