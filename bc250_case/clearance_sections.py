# Section drawings of the fits for the guide page: each fit is cut by a plane through the mating parts and drawn
# close up as SVG, so the clearance shows as the white gap between two coloured sections. Writes
# <out_dir>/clearance/*.svg and clearance.json. Run in the FreeCAD GUI with bc250_case.FCStd open.
import json
import os

import FreeCAD as App
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
CASE, PART2 = "#8a9aa5", "#2e6f8e"

# (id, title, clearance text, why, plane axis and position, [(part, colour)], window centre (u, v), window size (mm),
#  axis labels). Plane X: u = Y, v = Z; plane Y: u = X, v = Z; plane Z: u = X, v = Y.
FITS = [
    ("rail", "基板と床のレール", "片側 0.4 mm", "立てて刷る面（垂直面）なので大きめ", ("x", 100.0),
     [("tray_1", CASE), ("BC250", PART2)], (0.8, 5.0), 12.0),
    ("clamp", "基板の上辺と天板の押さえ", "片側 0.4 mm", "同じく垂直面", ("x", 36.0),
     [("top_1", CASE), ("BC250", PART2)], (0.8, 124.5), 12.0),
    ("ioslot", "I/O ブラケットとスロット", "片側 0.3 mm", "ブラケットの位置は基板が決めるので、スロットは当たらない逃げ", ("z", 60.0),
     [("side_back_1", CASE), ("BC250", PART2)], (-2.5, -1.2), 6.0),
    ("rim", "側板と天板の縁", "0.3 mm", "水平面の目安", ("x", 100.0),
     [("side_fan_1", PART2), ("top_1", CASE)], (52.5, 181.0), 12.0),
    ("seam", "底トレーの継ぎ目", "0.2 mm", "突き合わせの面", ("y", -30.0),
     [("tray_1", CASE), ("tray_2", PART2)], (150.0, 0.5), 8.0),
    ("dovetail", "底トレーのあり継ぎ", "斜面で約 0.2 mm", "引き離す向きの遊びは約 0.45 mm", ("z", 0.0),
     [("tray_1", CASE), ("tray_2", PART2)], (156.0, 17.0), 22.0),
    ("cradle", "電源と受け台の縁", "0.8 mm", "ATX 電源の外形は ±0.5 mm ほどばらつく", ("x", 350.0),
     [("tray_3", CASE), ("ATX_PSU", "#2b2d30")], (-36.0, 9.0), 12.0),
    ("rabbet", "電源の横の側板と底トレーの段差（相欠き）", "0.2 mm", "段差にはめて位置を決める", ("x", 400.0),
     [("tray_3", CASE), ("side_fan_3", PART2)], (53.6, 16.0), 10.0),
    ("fanpad", "ファンの枠と台", "0.1 mm", "台で枠を受けるのが目的", ("x", 80.0),
     [("tray_1", CASE), ("Fan_1", "#26292c")], (40.0, 4.5), 6.0),
]


def uv(p, axis):
    return {"x": (p.y, p.z), "y": (p.x, p.z), "z": (p.x, p.y)}[axis]


def section(shape, axis, pos, c, size):
    n = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[axis]
    # a big face on the plane, kept to the window so the boolean stays small
    h = size * 1.5
    u0, v0 = c[0] - h, c[1] - h
    if axis == "x":
        corners = [V(pos, u0, v0), V(pos, u0 + 2 * h, v0), V(pos, u0 + 2 * h, v0 + 2 * h), V(pos, u0, v0 + 2 * h)]
    elif axis == "y":
        corners = [V(u0, pos, v0), V(u0 + 2 * h, pos, v0), V(u0 + 2 * h, pos, v0 + 2 * h), V(u0, pos, v0 + 2 * h)]
    else:
        corners = [V(u0, v0, pos), V(u0 + 2 * h, v0, pos), V(u0 + 2 * h, v0 + 2 * h, pos), V(u0, v0 + 2 * h, pos)]
    face = Part.Face(Part.makePolygon(corners + [corners[0]]))
    sec = shape.common(face)
    if sec.Faces:
        return sec
    # some linked parts (the fan) do not take the boolean: rebuild the section from the slice wires instead
    faces = []
    for sol in (shape.Solids or [shape]):
        wires = [w for w in sol.slice(n, pos) if w.isClosed()]
        if wires:
            try:
                faces.append(Part.Face(wires, "Part::FaceMakerBullseye").common(face))
            except Exception:
                pass
    return Part.makeCompound(faces)


def svg(fid, axis, pos, parts, c, size, W=360):
    s = W / size
    def xy(p):
        u, v = uv(p, axis)
        return ((u - (c[0] - size / 2)) * s, W - (v - (c[1] - size / 2)) * s)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {W}" width="{W}" height="{W}"><rect width="{W}" height="{W}" fill="#fff"/>']
    for shape, col in parts:
        sec = section(shape, axis, pos, c, size)
        for f in sec.Faces:
            d = ""
            for w in f.Wires:
                pts = [xy(p) for p in w.discretize(Deflection=size / 400.0)]
                d += "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z "
            out.append(f'<path d="{d}" fill="{col}" fill-rule="evenodd" stroke="#15191c" stroke-width="0.6"/>')
    # a 1 mm scale bar
    out.append(f'<g><line x1="14" y1="{W - 16}" x2="{14 + s}" y2="{W - 16}" stroke="#e3120b" stroke-width="3"/>'
               f'<text x="{18 + s}" y="{W - 11}" font-size="14" font-family="sans-serif" fill="#15191c">1 mm</text></g>')
    out.append("</svg>")
    return "".join(out)


def run(doc_name="bc250_case", out_dir=None):
    out_dir = out_dir or os.path.join(HERE, "guide")
    d = os.path.join(out_dir, "clearance")
    os.makedirs(d, exist_ok=True)
    doc = App.getDocument(doc_name)
    asm = doc.getObject("Assembly")
    links = {o.Name: o for o in asm.OutList if o.TypeId == "App::Link"}
    meta = []
    for fid, title, clr, why, (axis, pos), parts, c, size in FITS:
        shapes = [((links[n] if n in links else doc.getObject(n)).Shape, col) for n, col in parts]
        with open(os.path.join(d, fid + ".svg"), "w") as f:
            f.write(svg(fid, axis, pos, shapes, c, size))
        plane = {"x": "X", "y": "Y", "z": "Z"}[axis]
        meta.append({"id": fid, "title": title, "clearance": clr, "why": why, "plane": f"{plane} = {pos:g} mm の断面"})
    with open(os.path.join(out_dir, "clearance.json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False)
    return d


if __name__ == "__main__":
    print(run())
