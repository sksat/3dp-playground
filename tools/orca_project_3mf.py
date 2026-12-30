#!/usr/bin/env python3
"""Pack a part and its support blockers into one OrcaSlicer / Bambu Studio project 3MF.

The CLI cannot mark a mesh as a support blocker, so this writes the 3MF directly:
one object whose first part is the print and whose other parts are support
blockers. Both are shifted together so the part's XY bounding box is centred
at (CX, CY) on the bed (the slicer's auto-arrange does not centre it).

Usage:
  orca_project_3mf.py PART.stl OUT.3mf CX CY [BLOCKER.stl ...]
"""
import sys
import uuid
import zipfile

NS = (
    'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
    'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
    'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
    'requiredextensions="p"'
)
CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="config" ContentType="text/xml"/>
</Types>
"""
ROOT_RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""
MODEL_RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""


def read_stl(path):
    """ASCII STL -> list of triangles."""
    v = [tuple(map(float, l.split()[1:])) for l in open(path) if l.strip().startswith("vertex")]
    return [v[i:i + 3] for i in range(0, len(v), 3)]


def mesh_xml(tris, dx, dy):
    idx, verts, faces = {}, [], []
    for t in tris:
        f = []
        for x, y, z in t:
            k = (round(x + dx, 5), round(y + dy, 5), round(z, 5))
            if k not in idx:
                idx[k] = len(verts)
                verts.append(k)
            f.append(idx[k])
        if len(set(f)) == 3:
            faces.append(f)
    vx = "\n".join(f'     <vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in verts)
    tx = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in faces)
    return f"   <mesh>\n    <vertices>\n{vx}\n    </vertices>\n    <triangles>\n{tx}\n    </triangles>\n   </mesh>"


def main() -> None:
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    part_stl, out, cx, cy, *blockers = sys.argv[1:]
    meshes = [read_stl(part_stl)] + [read_stl(b) for b in blockers]
    xs = [p[0] for t in meshes[0] for p in t]
    ys = [p[1] for t in meshes[0] for p in t]
    dx = float(cx) - (min(xs) + max(xs)) / 2
    dy = float(cy) - (min(ys) + max(ys)) / 2
    u = lambda: str(uuid.uuid4())
    objs = "\n".join(
        f'  <object id="{i + 1}" p:UUID="{u()}" type="model">\n{mesh_xml(m, dx, dy)}\n  </object>'
        for i, m in enumerate(meshes))
    sub = f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS}>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n{objs}\n </resources>\n</model>\n'
    top_id = len(meshes) + 1
    comps = "\n".join(
        f'    <component p:path="/3D/Objects/object_1.model" objectid="{i + 1}" p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
        for i in range(len(meshes)))
    main_model = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" {NS}>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <resources>
  <object id="{top_id}" p:UUID="{u()}" type="model">
   <components>
{comps}
   </components>
  </object>
 </resources>
 <build p:UUID="{u()}">
  <item objectid="{top_id}" p:UUID="{u()}" transform="1 0 0 0 1 0 0 0 1 0 0 0" printable="1"/>
 </build>
</model>
'''
    name = part_stl.rsplit("/", 1)[-1].removesuffix(".stl")
    ident = '<metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>'
    parts = [f'    <part id="1" subtype="normal_part">\n      <metadata key="name" value="{name}"/>\n      {ident}\n    </part>']
    parts += [f'    <part id="{i + 2}" subtype="support_blocker">\n      <metadata key="name" value="support blocker {i + 1}"/>\n      {ident}\n    </part>'
              for i in range(len(blockers))]
    nl = "\n"
    cfg = f'''<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="{top_id}">
    <metadata key="name" value="{name}"/>
    <metadata key="extruder" value="1"/>
{nl.join(parts)}
  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="locked" value="false"/>
  </plate>
</config>
'''
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("3D/3dmodel.model", main_model)
        z.writestr("3D/_rels/3dmodel.model.rels", MODEL_RELS)
        z.writestr("3D/Objects/object_1.model", sub)
        z.writestr("Metadata/model_settings.config", cfg)


if __name__ == "__main__":
    main()
