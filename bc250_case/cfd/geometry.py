# The air in one duct, for the CFD study (study.py): run with freecadcmd, the duct's name and a JSON of its shape
# parameters in CFD_PART / CFD_PARAMS and the output folder in CFD_OUT. Writes domain.stl (metres) with three named
# regions, inlet, outlet and walls, and domain.json with its bounding box and a point inside.
import json
import os
import sys

import FreeCAD as App
import MeshPart

HERE = os.environ.get("CFD_HERE") or os.path.dirname(os.path.abspath(__file__))   # freecadcmd -c sets no __file__
sys.path.insert(0, os.path.dirname(HERE))
import ducts_v2 as D  # noqa: E402

part, out = os.environ["CFD_PART"], os.environ["CFD_OUT"]
params = json.loads(os.environ.get("CFD_PARAMS", "{}"))
def _apply(table, ps):
    for k, v in ps.items():
        table[k] = tuple(v) if isinstance(v, list) else v


if part == "assembly":   # {"funnel": {...}, "exhaust": {...}}
    _apply(D.PI, params.get("funnel", {}))
    _apply(D.P, params.get("exhaust", {}))
else:
    _apply(D.PI if part == "funnel" else D.P, params)

if part == "funnel":
    solid = D.funnel_passage()
    slab = float(os.environ.get("CFD_SLAB", "0"))   # a slab of the fins past the fin face (study.py FIN), mm
    if slab:
        import Part
        q = D.PI
        y1 = q["y_hs"] + 0.5
        solid = solid.fuse(Part.makeBox(slab, y1 - 5.5, q["z"][1] - q["z"][0], App.Vector(47.0, 5.5, q["z"][0])))
        solid = solid.removeSplitter()
    x_out = 47.0 + slab
    def region(f):

        bb = f.BoundBox
        if bb.YLength < 1e-6 and abs(bb.YMin - D.PI["fan_in_y"]) < 1e-3:
            return "inlet"
        if bb.XLength < 1e-6 and abs(bb.XMin - x_out) < 1e-3:
            return "outlet"
        return "walls"
    inside = App.Vector(D.PI["fan_xc"], D.PI["fan_in_y"] - 1.0, 64.5)
elif part == "assembly":
    # the whole path: the funnel, the fins as one block (a porous zone in study.py: X 47..287 below the heatsink's
    # closed top), and the exhaust duct from the fins' end on
    import Part
    fins = Part.makeBox(D.P["fin_x1"] + D.P["gap"] + 0.5 - 46.5, D.P["fin_y1"] - 5.5, D.P["fin_z"][1] - D.P["fin_z"][0],
                        App.Vector(46.5, 5.5, D.P["fin_z"][0]))
    # the two fans themselves, 25 mm deep, as annuli round their hubs (study.py drives the air through them with a
    # local fan curve); air comes in over the intake fan's far face and leaves through the end fan's
    T, R_O, R_HUB = 25.0, D.P["fan_open"] / 2, 20.0
    zc_i = sum(D.PI["z"]) / 2
    c_in, c_out = App.Vector(D.PI["fan_xc"], D.PI["fan_in_y"], zc_i), None
    x_f = D.P["board_end_x"] + D.P["gap"] + D.P["widen"]
    c_out = App.Vector(x_f, (D.P["pcb_face_y"] + D.P["fin_y1"]) / 2, D.P["fan_zc"])
    def annulus(c, d):
        return Part.makeCylinder(R_O, T, c, d).cut(Part.makeCylinder(R_HUB, T, c, d))
    fan_in, fan_out = annulus(c_in, App.Vector(0, 1, 0)), annulus(c_out, App.Vector(1, 0, 0))
    solid = D.funnel_passage().fuse([fins, D.exhaust_passage(), fan_in, fan_out]).removeSplitter()
    fan_zones = [{"name": "fanIn", "p1": [c_in.x, c_in.y, c_in.z], "p2": [c_in.x, c_in.y + T, c_in.z], "dir": [0, -1, 0]},
                 {"name": "fanOut", "p1": [c_out.x, c_out.y, c_out.z], "p2": [c_out.x + T, c_out.y, c_out.z],
                  "dir": [1, 0, 0]}]
    fan_geom = {"t": T, "r_out": R_O, "r_hub": R_HUB, "zones": fan_zones}
    x_out = x_f + T
    def region(f):
        bb = f.BoundBox
        if bb.YLength < 1e-6 and abs(bb.YMin - (D.PI["fan_in_y"] + T)) < 1e-3:
            return "inlet"
        if bb.XLength < 1e-6 and abs(bb.XMax - x_out) < 1e-3:
            return "outlet"
        return "walls"
    inside = App.Vector(D.PI["fan_xc"], D.PI["fan_in_y"] - 1.0, 64.5)
else:
    solid = D.exhaust_passage()
    x_in = D.P["fin_x1"] + D.P["gap"]
    x_out = D.P["board_end_x"] + D.P["gap"] + D.P["widen"]                  # the fan's face
    def region(f):
        bb = f.BoundBox
        if bb.XLength < 1e-6 and abs(bb.XMin - x_in) < 1e-3:
            return "inlet"
        if bb.XLength < 1e-6 and abs(bb.XMax - x_out) < 1e-3:
            return "outlet"
        return "walls"
    inside = App.Vector(x_in + 5.0, 14.0, 64.5)

clearance = min(D.corner_clearance(p) for p in (("funnel", "exhaust") if part == "assembly" else (part,)))
if clearance < 3.5:   # the fan's corner screws could not be reached past this shape: not a candidate
    print("GEOM reject clearance", round(clearance, 2))
    raise SystemExit(0)
assert solid.isValid() and len(solid.Solids) == 1, "the passage is not one valid solid"
groups = {"inlet": [], "outlet": [], "walls": []}
for f in solid.Faces:
    groups[region(f)].append(f)
assert groups["inlet"] and groups["outlet"], "inlet or outlet face not found"
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "domain.stl"), "w") as fh:
    for name, faces in groups.items():
        import Part
        m = MeshPart.meshFromShape(Shape=Part.makeCompound(faces), LinearDeflection=0.05, AngularDeflection=0.15)
        fh.write(f"solid {name}\n")
        for fct in m.Facets:
            nx, ny, nz = fct.Normal
            fh.write(f" facet normal {nx:e} {ny:e} {nz:e}\n  outer loop\n")
            for p in fct.Points:
                fh.write(f"   vertex {p[0] / 1000:.7e} {p[1] / 1000:.7e} {p[2] / 1000:.7e}\n")
            fh.write("  endloop\n endfacet\n")
        fh.write(f"endsolid {name}\n")
b = solid.BoundBox
json.dump({"bbox_m": [b.XMin / 1000, b.YMin / 1000, b.ZMin / 1000, b.XMax / 1000, b.YMax / 1000, b.ZMax / 1000],
           "inside_m": [inside.x / 1000, inside.y / 1000, inside.z / 1000],
           "areas_mm2": {k: sum(f.Area for f in v) for k, v in groups.items()}, "volume_mm3": solid.Volume,
           "clearance_mm": clearance, "fans": fan_geom if part == "assembly" else None},
          open(os.path.join(out, "domain.json"), "w"))
print("GEOM ok", {k: len(v) for k, v in groups.items()})
