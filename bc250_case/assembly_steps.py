# Screenshots for ASSEMBLY.md: one image per step. Each shows what is installed so far plus the parts of that step,
# lifted out along the way they go in, with red arrows drawn over the image for the motion. Run in the FreeCAD GUI with bc250_case.FCStd
# open; the document is left as it was.
import os

import FreeCAD as App
import FreeCADGui as Gui

V = App.Vector
RENDER_W = 3200      # render width in pixels whatever the size of the FreeCAD view


# fastener filters: groups as place_fasteners() names them, positions in case coordinates
def g(name, cond=lambda p: True):
    return lambda groups: [f for f in groups.get(name, []) if cond(f.Placement.Base)]


def both(*fs):
    return lambda groups: [x for f in fs for x in f(groups)]


HS_FAN = lambda p: p.y > 0          # heatsink side (+Y)
BACK = lambda p: p.y < 0
LOW = lambda p: p.z < 100
SEAM1 = lambda p: p.x < 220
SEAM2 = lambda p: p.x >= 220
LIFT_FAN_SIDE = {n: V(0, 80, 0) for n in ("side_fan_1", "side_fan_2", "side_fan_3", "side_fan_4", "Fan_1", "Fan_2")}
LIFT_BACK_SIDE = {n: V(0, -80, 0) for n in ("side_back_1", "side_back_2", "side_back_3", "side_back_4", "Fan_backplate")}

# (image, links added, fasteners added, lift of the new links, how far the new fasteners stand back along their
#  axis, arrows drawn over the image [(start, vector) in case coordinates],
#  view, links shown only in this step (None: everything installed so far))
STEPS = [
    ("01_tray12.png", ["tray_1", "tray_2"], None, {"tray_2": V(0, 0, 45)}, None,
     [(V(230, -60, 80), V(0, 0, -40))], "iso", None),
    ("02_seam1.png", [], g("floor seams", SEAM1), {}, 18.0,
     [(V(104, -30, 11), V(24, 0, 0)), (V(172, -30, 11), V(-20, 0, 0))], "top_tilt_in", None),
    ("03_tray34.png", ["tray_3", "tray_4"], g("floor seams", SEAM2), {"tray_3": V(0, 0, 45), "tray_4": V(0, 0, 90)}, 18.0,
     [(V(325, -60, 80), V(0, 0, -40)), (V(440, -60, 125), V(0, 0, -40))], "iso", None),
    ("04_board.png", ["BC250"], None, {"BC250": V(0, 0, 90)}, None,
     [(V(-22, 8, 240), V(0, 0, -50))], "iso", None),
    ("05_board_screws.png", [], both(g("board"), g("I/O bracket")), {}, 25.0,
     [(V(-32, 6.7, 45), V(0, 0, -28)), (V(298.5, 32, 48), V(0, -24, 0))], "iso", None),
    ("06_psu.png", ["ATX_PSU"], None, {"ATX_PSU": V(0, 0, 80)}, None,
     [(V(542, 8, 250), V(0, 0, -50))], "iso", None),
    ("07_psu_screws.png", [], g("PSU", LOW), {}, 25.0,
     [(V(557, -45, 11), V(-30, 0, 0))], "iso", None),
    ("08_fans_on_panel.png", ["side_fan_1", "side_fan_2", "side_fan_3", "side_fan_4", "Fan_1", "Fan_2"], g("fans", lambda p: HS_FAN(p) and not LOW(p)),
     {}, 25.0,
     [(V(54.5, 150, 117), V(0, -60, 0)), (V(279.5, 150, 117), V(0, -60, 0))], "fan_side",
     ["side_fan_1", "side_fan_2", "side_fan_3", "side_fan_4", "Fan_1", "Fan_2"]),
    ("09_fan_side.png", [], both(g("panels", lambda p: HS_FAN(p) and LOW(p)), g("fans", lambda p: HS_FAN(p) and LOW(p))), LIFT_FAN_SIDE, 20.0,
     [(V(-22, 150, 205), V(0, -50, 0))], "fan_side", None),
    ("10_pcie.png", ["Harness"], None, {}, None, [], "iso", None),
    # the heatsink side panels are left out so the fan frames, with the leads folded on top, can be seen
    ("11_fan_leads.png", [], None, {}, None, [], "fan_side",
     ["tray_1", "tray_2", "tray_3", "tray_4", "BC250", "ATX_PSU", "Fan_1", "Fan_2", "Harness"]),
    ("12_top.png", ["top_1", "top_2", "top_3", "top_4"], both(g("panels", lambda p: HS_FAN(p) and not LOW(p)), g("PSU", lambda p: not LOW(p))),
     {"top_1": V(0, 0, 70), "top_2": V(0, 0, 70), "top_3": V(0, 0, 70), "top_4": V(0, 0, 70)}, 20.0,
     [(V(-22, 8, 255), V(0, 0, -45))], "iso", None),
    ("13_backplate_fan.png", ["side_back_1", "side_back_2", "side_back_3", "side_back_4", "Fan_backplate"], g("fans", BACK),
     {"Fan_backplate": V(0, 45, 0)}, 20.0,
     [(V(225, 30, 140), V(0, -35, 0))], "inside_back", ["side_back_1", "side_back_2", "side_back_3", "side_back_4", "Fan_backplate"]),
    ("14_back_side.png", [], both(g("panels", BACK), g("end plates", BACK)), LIFT_BACK_SIDE,
     20.0, [(V(-22, -150, 205), V(0, 50, 0))], "iso", None),
]
# steps that zoom in on a region: (centre, height of the view in mm)
FOCUS = {"02_seam1.png": (V(138, -28, 10), 110.0), "11_fan_leads.png": (V(170, 30, 105), 230.0)}
# harness pieces shown in steps 10 and 11 (objects of parts/harness.FCStd, by name prefix)
# (step 11 leaves out the PCIe cable: its shelves are on the side panel, which that view leaves out)
HARNESS_STEPS = {"10_pcie.png": ("PCIe_",), "11_fan_leads.png": ("Fan", "Backplate_fan", "Splitter")}


def draw_arrows(path, segs):
    """Draw arrows over the saved image: segs are (x0, y0, x1, y1) in image pixels. Red with a white outline, so
    they read on any part and never hide behind one."""
    import math
    from PySide import QtCore, QtGui
    img = QtGui.QImage(path)
    p = QtGui.QPainter(img)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    w = max(5.0, img.width() / 320.0)
    for x0, y0, x1, y1 in segs:
        ang = math.atan2(y1 - y0, x1 - x0)
        head = w * 3.2
        # keep a visible shaft however small the parts are in the frame
        if math.hypot(x1 - x0, y1 - y0) < head * 3.5:
            x0, y0 = x1 - head * 3.5 * math.cos(ang), y1 - head * 3.5 * math.sin(ang)
        bx, by = x1 - head * math.cos(ang), y1 - head * math.sin(ang)
        tri = QtGui.QPolygonF([QtCore.QPointF(x1, y1),
                               QtCore.QPointF(bx + head * 0.6 * math.sin(ang), by - head * 0.6 * math.cos(ang)),
                               QtCore.QPointF(bx - head * 0.6 * math.sin(ang), by + head * 0.6 * math.cos(ang))])
        for colour, extra in ((QtGui.QColor(255, 255, 255), w * 0.8), (QtGui.QColor(227, 18, 11), 0.0)):
            pen = QtGui.QPen(colour, w + extra, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap, QtCore.Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(QtGui.QBrush(colour))
            p.drawLine(QtCore.QPointF(x0, y0), QtCore.QPointF(bx, by))
            p.drawPolygon(tri)
    p.end()
    img.save(path)


def set_view(view, name, focus=None):
    if name == "top":
        view.viewTop()
        name = None
    elif name in ("top_tilt", "top_tilt_in"):
        # tilted 35 deg off straight down, from -Y (top_tilt) or from +Y, looking at the -Y wall's inside face
        view.viewTop()
        view.setCameraOrientation(App.Rotation(V(1, 0, 0), 35 if name == "top_tilt" else -35).multiply(view.getCameraOrientation()))
        name = None
    else:
        view.viewIsometric()
    rot = {"iso_low": App.Rotation(V(1, 0, 0), 12), "iso_high": App.Rotation(V(1, 0, 0), -12),
           "fan_side": App.Rotation(V(0, 0, 1), 90), "iso_rear": App.Rotation(V(0, 0, 1), 180), "inside_back": App.Rotation(V(0, 0, 1), 90)}.get(name)
    if rot is not None:
        view.setCameraOrientation(rot.multiply(view.getCameraOrientation()))
    view.fitAll()
    if focus is not None:
        from pivy import coin
        cam = view.getCameraNode()
        look = cam.orientation.getValue().multVec(coin.SbVec3f(0, 0, -1))
        c, h = focus
        d = cam.focalDistance.getValue()          # keep fitAll's distance: the clipping planes were set for it
        cam.position.setValue(coin.SbVec3f(c.x, c.y, c.z) - look * d)
        if hasattr(cam, "height"):
            cam.height.setValue(h)


def run(doc_name="bc250_case", out_dir=None):
    doc = App.getDocument(doc_name)
    asm = doc.getObject("Assembly")
    out_dir = out_dir or os.path.join(os.path.dirname(doc.FileName), "images", "steps")
    os.makedirs(out_dir, exist_ok=True)
    links = {o.Name: o for o in asm.OutList if o.TypeId == "App::Link"}
    groups = {g_.Label: g_.Group for g_ in doc.getObject("Fasteners").Group}
    fasts = [f for gl in groups.values() for f in gl]
    hobjs = [o for o in links["Harness"].LinkedObject.Document.Objects if o.TypeId.startswith("Part::Feature")]
    extras = [doc.getObject(n) for n in ("Joints", "Exploded_Views") if doc.getObject(n)]
    saved = {o.Name: (App.Placement(o.Placement), o.Visibility) for o in list(links.values()) + fasts}
    evis = {o.Name: o.Visibility for o in extras}
    hvis = {o.Name: o.ViewObject.Visibility for o in hobjs}
    for o in extras:
        o.Visibility = False
    view = Gui.getDocument(doc_name).ActiveView
    shown, shown_f = set(), []
    try:
        for img, add, fsel, lift, flift, arrows, vname, only in STEPS:
            new_f = fsel(groups) if fsel else []
            for o in list(links.values()) + fasts:
                o.Placement = App.Placement(saved[o.Name][0])
            visible = set(only) if only else shown | set(add)
            for n, o in links.items():
                o.Visibility = n in visible
            for f in fasts:
                f.Visibility = f in new_f or (not only and f in shown_f)
            if img in HARNESS_STEPS:
                for o in hobjs:
                    o.ViewObject.Visibility = o.Name.startswith(HARNESS_STEPS[img])
            for n, d in lift.items():
                links[n].Placement = App.Placement(saved[n][0].Base + d, saved[n][0].Rotation)
            if flift:
                # a screw, nut or insert stands back out of its hole along its own axis (shank direction -Z local)
                for f in new_f:
                    pl = saved[f.Name][0]
                    f.Placement = App.Placement(pl.Base - pl.Rotation.multVec(V(0, 0, -1)) * flift, pl.Rotation)
            doc.recompute()
            set_view(view, vname, FOCUS.get(img))
            # save at the view's own size so the projected arrow ends land on the right pixels (y runs up there)
            # render at the view's aspect, RENDER_W wide (same aspect, so the projection is unchanged and the projected
            # arrow ends just scale); the parts fill only part of the frame, and the crop keeps the detail
            W, H = view.getSize()
            SCALE = max(2.0, RENDER_W / W)
            path = os.path.join(out_dir, img)
            view.saveImage(path, int(W * SCALE), int(H * SCALE), "White")
            segs = []
            for p, d in arrows:
                a, b = view.getPointOnViewport(p), view.getPointOnViewport(p + d)
                segs.append((a[0] * SCALE, (H - a[1]) * SCALE, b[0] * SCALE, (H - b[1]) * SCALE))
            if segs:
                draw_arrows(path, segs)
            shown |= set(add)
            shown_f.extend(new_f)
    finally:
        for o in list(links.values()) + fasts:
            o.Placement, o.Visibility = saved[o.Name]
        for o in extras:
            o.Visibility = evis[o.Name]
        for o in hobjs:
            o.ViewObject.Visibility = hvis[o.Name]
        doc.recompute()
    return out_dir


if __name__ == "__main__":
    run()
