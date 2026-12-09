# Screenshots for ASSEMBLY.md: one image per step, with the parts installed so far and the parts added in that
# step lifted out along the way they go in. Run in the FreeCAD GUI with bc250_case.FCStd open.
import os

import FreeCAD as App
import FreeCADGui as Gui

V = App.Vector

LINKS_FRAME = ["tray_1", "tray_2", "tray_3"]
STEPS = [
    # (image, links added, fastener groups added, lift of the added parts, view)
    ("01_tray.png", LINKS_FRAME, ["floor seams"], V(0, 0, 0), "viewIsometric"),
    ("02_board.png", ["BC250"], ["board", "I/O bracket"], V(0, 0, 90), "viewIsometric"),
    ("03_psu.png", ["ATX_PSU", "end_psu"], ["PSU"], V(70, 0, 0), "viewIsometric"),
    ("04_fan_side.png", ["side_fan_1", "side_fan_2", "side_fan_3", "Fan_1", "Fan_2"], [], V(0, 90, 0), "isometric_from_fan_side"),
    ("05_harness.png", ["Harness"], [], V(0, 0, 0), "viewIsometric"),   # over the open back side
    ("06_top.png", ["top_1", "top_2", "top_3"], [], V(0, 0, 90), "viewIsometric"),
    ("07_back_side.png", ["side_back_1", "side_back_2", "side_back_3", "Fan_backplate"], [], V(0, -90, 0), "viewIsometric"),
]


def run(doc_name="bc250_case", out_dir=None):
    doc = App.getDocument(doc_name)
    asm = doc.getObject("Assembly")
    out_dir = out_dir or os.path.join(os.path.dirname(doc.FileName), "images", "steps")
    os.makedirs(out_dir, exist_ok=True)
    links = {o.Name: o for o in asm.OutList if o.TypeId == "App::Link"}
    groups = {g.Label: g for g in doc.getObject("Fasteners").Group}
    saved = {o.Name: App.Placement(o.Placement) for o in list(links.values()) + [f for g in groups.values() for f in g.Group]}
    extras = [doc.getObject(n) for n in ("Joints", "Exploded_Views") if doc.getObject(n)]
    vis = {o.Name: o.Visibility for o in list(links.values()) + [f for g in groups.values() for f in g.Group] + extras}
    for o in extras:
        o.Visibility = False
    view = Gui.getDocument(doc_name).ActiveView
    shown_links, shown_fast = set(), []
    try:
        for img, add_links, add_groups, lift, vname in STEPS:
            new_fast = [f for gname in add_groups for f in groups[gname].Group]
            low = lambda f: f.Placement.Base.z < 100
            panel_screws = [f for gname in ("panels", "end plates") for f in groups[gname].Group]
            if img == "04_fan_side.png":
                # the fan side goes on before the top: only its lower screws, into the tray rim, go in now
                new_fast = [f for f in groups["fans"].Group if f.Placement.Base.y > 0] + \
                           [f for f in panel_screws if f.Placement.Base.y > 0 and low(f) and f.Placement.Base.x < 470]
            elif img == "06_top.png":
                # with the top on, the fan side's upper screws and the PSU end plate's go into the top rim
                new_fast = [f for f in panel_screws if not low(f) and (f.Placement.Base.y > 0 or f.Placement.Base.x > 470)]
            elif img == "07_back_side.png":
                new_fast = [f for f in groups["fans"].Group if f.Placement.Base.y < 0] + \
                           [f for f in panel_screws if f.Placement.Base.y < 0 and f.Placement.Base.x < 470]
            for o in list(links.values()) + [f for g in groups.values() for f in g.Group]:
                o.Placement = App.Placement(saved[o.Name])
            for n, o in links.items():
                o.Visibility = n in shown_links or n in add_links
            for g in groups.values():
                for f in g.Group:
                    f.Visibility = f in shown_fast or f in new_fast
            for n in add_links:
                links[n].Placement = App.Placement(saved[n].Base + lift, saved[n].Rotation)
            for f in new_fast:
                f.Placement = App.Placement(saved[f.Name].Base + lift * 1.3, saved[f.Name].Rotation)
            doc.recompute()
            if vname == "isometric_from_fan_side":
                # the stock isometric looks at the -Y (back) side; a quarter turn faces the fans
                view.viewIsometric()
                view.setCameraOrientation(App.Rotation(V(0, 0, 1), 90).multiply(view.getCameraOrientation()))
            else:
                getattr(view, vname)()
            view.fitAll()
            view.saveImage(os.path.join(out_dir, img), 1600, 1100, "White")
            shown_links.update(add_links)
            shown_fast.extend(new_fast)
    finally:
        for n, o in links.items():
            o.Visibility = vis[n]
            o.Placement = saved[n]
        for g in groups.values():
            for f in g.Group:
                f.Visibility = vis[f.Name]
                f.Placement = saved[f.Name]
        for o in extras:
            o.Visibility = vis[o.Name]
        doc.recompute()
    return out_dir


if __name__ == "__main__":
    run()
