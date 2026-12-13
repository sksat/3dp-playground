# Exports the assembly for the 3D viewer of the guide page: meshes of every part (case coordinates, mm) and, for each
# step of assembly_steps.STEPS, what is shown, which parts move by how much when the step is pulled apart, and its
# arrows. Writes <out_dir>/model.json. Run in the FreeCAD GUI with bc250_case.FCStd open.
import base64
import json
import os

import FreeCAD as App
import MeshPart

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
DEFL = 0.4

# colours of the parts (the viewer has no access to FreeCAD's view providers)
COLOURS = {"tray": "#c9d1d6", "top": "#d8dde0", "side_fan": "#8a9aa5", "side_back": "#8a9aa5", "Fan": "#26292c",
           "ATX_PSU": "#2b2d30", "PCB": "#1f6b3a", "Heatsink": "#c7cbcf", "IO": "#b9bec2", "Brackets": "#9ea4a9",
           "Power": "#1d1f21", "Storage": "#3a3f44", "Headers": "#1d1f21", "Silkscreen": "#f2f2ee", "Backplate": "#a8adb2",
           "PCIe_wire": "#e8b923", "PCIe_plug": "#1d1f21", "lead": "#1d1f21", "fastener": "#4a4f54"}


def colour(name):
    for k, c in COLOURS.items():
        if name.startswith(k) or k in name:
            return c
    return "#9aa1a7"


def b64(arr, fmt):
    import array
    return base64.b64encode(array.array(fmt, arr).tobytes()).decode()


def mesh(shape, offsets=None):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=DEFL, AngularDeflection=0.6)
    pts, facets = m.Topology
    d = {"p": b64([c for p in pts for c in (p.x, p.y, p.z)], "f"), "i": b64([i for f in facets for i in f], "I")}
    if offsets is not None:
        d["o"] = b64([c for p in pts for c in offsets(p)], "f")
    return d


def export(doc_name="bc250_case", out_dir=None):
    out_dir = out_dir or os.path.join(HERE, "guide")
    os.makedirs(out_dir, exist_ok=True)
    ns = {"__name__": "assembly_steps_lib"}
    exec(open(os.path.join(HERE, "assembly_steps.py")).read(), ns)
    doc = App.getDocument(doc_name)
    asm = doc.getObject("Assembly")
    links = {o.Name: o for o in asm.OutList if o.TypeId == "App::Link"}
    groups = {g.Label: g.Group for g in doc.getObject("Fasteners").Group}
    objs, ids_of = {}, {}

    def add(oid, shape, col):
        objs[oid] = dict(mesh(shape), c=col)

    for n, l in links.items():
        if n == "BC250":
            # the board is a tree of groups and links: collect its leaves with their placement applied, then merge
            # them by top-level group and colour
            import Part
            leaves = []
            def walk(prefix, depth=0):
                obj = l.getSubObject(prefix, retType=1) if prefix else l
                subs = obj.getSubObjects() if hasattr(obj, "getSubObjects") else []
                if not subs or depth > 5:
                    leaves.append(prefix)
                    return
                for sub in subs:
                    walk(prefix + sub, depth + 1)
            walk("")
            buckets = {}
            for path in leaves:
                sh = Part.getShape(l, path, needSubElement=False, transform=True)
                if sh.isNull() or sh.Volume <= 0 and not sh.Faces:
                    continue
                names = [x for x in path.split(".") if x]
                col = next((colour(x) for x in reversed(names) if colour(x) != "#9aa1a7"), "#9aa1a7")
                buckets.setdefault((names[0], col), []).append(sh)
            ids_of[n] = []
            for k, ((top, col), shapes) in enumerate(sorted(buckets.items())):
                oid = f"BC250_{top}_{k}"
                add(oid, Part.makeCompound(shapes), col)
                ids_of[n].append(oid)
        elif n == "Harness":
            hd = l.LinkedObject.Document
            pc = [o.Shape for o in hd.Objects if o.TypeId.startswith("Part::Feature") and o.Name.startswith("PCIe_wire")]
            pl = [o.Shape for o in hd.Objects if o.TypeId.startswith("Part::Feature") and o.Name.startswith("PCIe_plug")]
            ld = [o.Shape for o in hd.Objects if o.TypeId.startswith("Part::Feature") and not o.Name.startswith("PCIe_")]
            import Part
            add("h_pcie", Part.makeCompound(pc), COLOURS["PCIe_wire"])
            add("h_pcie_plugs", Part.makeCompound(pl), COLOURS["PCIe_plug"])
            add("h_leads", Part.makeCompound(ld), COLOURS["lead"])
        else:
            add(n, l.Shape, colour(n))
            ids_of[n] = [n]
    steps, shown_f = [], []
    import Part
    for k, (img, add_links, fsel, lift, flift, arrows, vname, only) in enumerate(ns["STEPS"], start=1):
        new_f = fsel(groups) if fsel else []
        fid = None
        if new_f:
            fid = f"f{k:02d}"
            dirs = []
            for f in new_f:
                d = f.Placement.Rotation.multVec(V(0, 0, -1)) * -(flift or 0.0)
                dirs.append((f.Shape.BoundBox, d))
            def off(p, dirs=dirs):
                for bb, d in dirs:
                    if bb.isInside(p) or (bb.XMin - 0.01 <= p.x <= bb.XMax + 0.01 and bb.YMin - 0.01 <= p.y <= bb.YMax + 0.01 and bb.ZMin - 0.01 <= p.z <= bb.ZMax + 0.01):
                        return (d.x, d.y, d.z)
                return (0.0, 0.0, 0.0)
            objs[fid] = dict(mesh(Part.makeCompound([f.Shape for f in new_f]), off), c=COLOURS["fastener"])
        steps.append({"img": img, "add": [i for n in add_links for i in ids_of.get(n, [])], "only": [i for n in (only or []) for i in ids_of.get(n, [])] or None,
                      "move": {i: [d.x, d.y, d.z] for n, d in lift.items() for i in ids_of.get(n, [])},
                      "fast": fid, "arrows": [[p.x, p.y, p.z, d.x, d.y, d.z] for p, d in arrows], "view": vname,
                      "focus": [ns["FOCUS"][img][0].x, ns["FOCUS"][img][0].y, ns["FOCUS"][img][0].z, ns["FOCUS"][img][1]] if img in ns["FOCUS"] else None})
    # the harness appears in two steps: the PCIe lead, then the fan leads
    for st in steps:
        if st["img"].startswith("10_"):
            st["add"] += ["h_pcie", "h_pcie_plugs"]
        if st["img"].startswith("11_"):
            st["add"] += ["h_leads"]
    with open(os.path.join(out_dir, "model.json"), "w") as f:
        json.dump({"objects": objs, "steps": steps}, f, separators=(",", ":"))
    return os.path.getsize(os.path.join(out_dir, "model.json"))


if __name__ == "__main__":
    print(export())
