"""3MF / GLB の読み書き。

OpenSCAD の色付き 3MF と FreeCAD (OCCT) の GLB を、色ごとにまとめた
少数のプリミティブを持つ GLB に変換する。
glTF の baseColorFactor はリニア値なので、sRGB の色は変換してから書く。
法線を書かない場合、three.js (model-viewer) はフラットシェーディングで描画する。
"""

from __future__ import annotations

import json
import struct
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field

import numpy as np

# 3MF の色が無いときに OpenSCAD が使う既定色 (Cornfield の黄)
DEFAULT_SRGB = (0xF9 / 255, 0xD7 / 255, 0x2C / 255, 1.0)

NS_CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_MAT = "http://schemas.microsoft.com/3dmanufacturing/material/2015/02"


@dataclass
class Part:
    srgba: tuple[float, float, float, float]
    positions: np.ndarray  # (N, 3) float32
    indices: np.ndarray  # (M, 3) uint32
    normals: np.ndarray | None = None


@dataclass
class _Mesh:
    vertices: np.ndarray
    triangles: np.ndarray
    tri_colors: list = field(default_factory=list)


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c: float) -> float:
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _parse_hex(s: str) -> tuple[float, float, float, float]:
    s = s.lstrip("#")
    if len(s) == 6:
        s += "FF"
    return tuple(int(s[i : i + 2], 16) / 255 for i in (0, 2, 4, 6))


def _parse_transform(s: str | None) -> np.ndarray:
    m = np.eye(4)
    if s:
        v = [float(x) for x in s.split()]
        # 3MF は 3x4 を列優先の行ベクトル形式で書く (m00 m01 m02 m10 ... m32)
        m[:3, :3] = np.array(v[:9]).reshape(3, 3).T
        m[:3, 3] = v[9:12]
    return m


def read_3mf(path: str) -> list[Part]:
    """色ごとに頂点を分けた Part のリストを返す (座標は mm、Z-up のまま)。"""
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".model"))
        root = ET.fromstring(z.read(name))

    q = lambda ns, tag: f"{{{ns}}}{tag}"
    resources = root.find(q(NS_CORE, "resources"))
    groups: dict[str, list] = {}
    for cg in resources.iter(q(NS_MAT, "colorgroup")):
        groups[cg.get("id")] = [
            _parse_hex(c.get("color")) for c in cg.iter(q(NS_MAT, "color"))
        ]
    for bm in resources.iter(q(NS_CORE, "basematerials")):
        groups[bm.get("id")] = [
            _parse_hex(b.get("displaycolor", "#F9D72C"))
            for b in bm.iter(q(NS_CORE, "base"))
        ]

    objects: dict[str, ET.Element] = {
        o.get("id"): o for o in resources.iter(q(NS_CORE, "object"))
    }

    def color_of(pid, idx):
        if pid is None or pid not in groups:
            return DEFAULT_SRGB
        g = groups[pid]
        return g[int(idx or 0)] if g else DEFAULT_SRGB

    buckets: dict[tuple, list] = {}

    def emit(obj: ET.Element, xf: np.ndarray):
        mesh = obj.find(q(NS_CORE, "mesh"))
        if mesh is not None:
            verts = np.array(
                [
                    (float(v.get("x")), float(v.get("y")), float(v.get("z")))
                    for v in mesh.iter(q(NS_CORE, "vertex"))
                ],
                dtype=np.float64,
            )
            verts = verts @ xf[:3, :3].T + xf[:3, 3]
            obj_color = color_of(obj.get("pid"), obj.get("pindex"))
            for t in mesh.iter(q(NS_CORE, "triangle")):
                tri = (int(t.get("v1")), int(t.get("v2")), int(t.get("v3")))
                pid = t.get("pid", obj.get("pid"))
                c = color_of(pid, t.get("p1")) if t.get("p1") is not None else obj_color
                buckets.setdefault(c, []).append(verts[list(tri)])
        comps = obj.find(q(NS_CORE, "components"))
        if comps is not None:
            for c in comps.iter(q(NS_CORE, "component")):
                emit(
                    objects[c.get("objectid")],
                    xf @ _parse_transform(c.get("transform")),
                )

    build = root.find(q(NS_CORE, "build"))
    for item in build.iter(q(NS_CORE, "item")):
        emit(objects[item.get("objectid")], _parse_transform(item.get("transform")))

    parts = []
    for color, tris in buckets.items():
        pos = np.asarray(tris, dtype=np.float64).reshape(-1, 3)
        # 共有頂点を戻してサイズを抑える
        uniq, inv = np.unique(pos, axis=0, return_inverse=True)
        parts.append(
            Part(color, uniq.astype(np.float32), inv.reshape(-1, 3).astype(np.uint32))
        )
    return parts


def _accessor_array(gltf: dict, bin_chunk: bytes, idx: int) -> np.ndarray:
    acc = gltf["accessors"][idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    comp = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[
        acc["componentType"]
    ]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride")
    itemsize = np.dtype(comp).itemsize * ncomp
    if stride and stride != itemsize:
        raw = np.frombuffer(
            bin_chunk, dtype=np.uint8, count=stride * acc["count"], offset=offset
        )
        raw = raw.reshape(acc["count"], stride)[:, :itemsize].copy()
        arr = raw.view(comp)
    else:
        arr = np.frombuffer(
            bin_chunk, dtype=comp, count=acc["count"] * ncomp, offset=offset
        )
    return arr.reshape(acc["count"], ncomp) if ncomp > 1 else arr


def _node_matrix(node: dict) -> np.ndarray:
    if "matrix" in node:
        return np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
    m = np.eye(4)
    if "scale" in node:
        m = np.diag([*node["scale"], 1.0]) @ m
    if "rotation" in node:
        x, y, z, w = node["rotation"]
        r = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ]
        )
        rm = np.eye(4)
        rm[:3, :3] = r
        m = rm @ m
    if "translation" in node:
        t = np.eye(4)
        t[:3, 3] = node["translation"]
        m = t @ m
    return m


def read_glb(path: str) -> list[Part]:
    """GLB を読み、ワールド座標に変換したうえで色ごとにまとめた Part を返す。"""
    with open(path, "rb") as f:
        data = f.read()
    magic, _, _ = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67:
        raise ValueError(f"{path}: not a GLB")
    off = 12
    gltf, bin_chunk = None, b""
    while off < len(data):
        length, ctype = struct.unpack_from("<II", data, off)
        chunk = data[off + 8 : off + 8 + length]
        if ctype == 0x4E4F534A:
            gltf = json.loads(chunk)
        elif ctype == 0x004E4942:
            bin_chunk = chunk
        off += 8 + length

    materials = gltf.get("materials", [])

    def mat_color(i):
        if i is None:
            return (1.0, 1.0, 1.0, 1.0)
        f = (
            materials[i]
            .get("pbrMetallicRoughness", {})
            .get("baseColorFactor", [1, 1, 1, 1])
        )
        return tuple(round(linear_to_srgb(c), 6) for c in f[:3]) + (round(f[3], 6),)

    buckets: dict[tuple, list] = {}

    def walk(ni: int, parent: np.ndarray):
        node = gltf["nodes"][ni]
        xf = parent @ _node_matrix(node)
        if "mesh" in node:
            nrm_xf = np.linalg.inv(xf[:3, :3]).T
            for prim in gltf["meshes"][node["mesh"]]["primitives"]:
                if prim.get("mode", 4) != 4:
                    continue
                pos = _accessor_array(
                    gltf, bin_chunk, prim["attributes"]["POSITION"]
                ).astype(np.float64)
                pos = pos @ xf[:3, :3].T + xf[:3, 3]
                nrm = None
                if "NORMAL" in prim["attributes"]:
                    nrm = (
                        _accessor_array(
                            gltf, bin_chunk, prim["attributes"]["NORMAL"]
                        ).astype(np.float64)
                        @ nrm_xf.T
                    )
                    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
                if "indices" in prim:
                    idx = (
                        _accessor_array(gltf, bin_chunk, prim["indices"])
                        .astype(np.uint32)
                        .reshape(-1, 3)
                    )
                else:
                    idx = np.arange(len(pos), dtype=np.uint32).reshape(-1, 3)
                if np.linalg.det(xf[:3, :3]) < 0:
                    idx = idx[:, ::-1]
                buckets.setdefault(mat_color(prim.get("material")), []).append(
                    (pos, nrm, idx)
                )
        for c in node.get("children", []):
            walk(c, xf)

    scene = gltf["scenes"][gltf.get("scene", 0)]
    for ni in scene["nodes"]:
        walk(ni, np.eye(4))

    parts = []
    for color, items in buckets.items():
        base = 0
        ps, ns, ids = [], [], []
        has_n = all(n is not None for _, n, _ in items)
        for pos, nrm, idx in items:
            ps.append(pos)
            if has_n:
                ns.append(nrm)
            ids.append(idx + base)
            base += len(pos)
        parts.append(
            Part(
                color,
                np.concatenate(ps).astype(np.float32),
                np.concatenate(ids).astype(np.uint32),
                np.concatenate(ns).astype(np.float32) if has_n else None,
            )
        )
    return parts


# OpenSCAD / FreeCAD は Z-up・mm、glTF は Y-up・m
ZUP_MM_TO_YUP_M = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], dtype=np.float64) * 0.001


def transform_parts(parts: list[Part], m3: np.ndarray) -> list[Part]:
    out = []
    for p in parts:
        pos = (p.positions.astype(np.float64) @ m3.T).astype(np.float32)
        nrm = None
        if p.normals is not None:
            n = p.normals.astype(np.float64) @ np.linalg.inv(m3)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            nrm = n.astype(np.float32)
        out.append(Part(p.srgba, pos, p.indices, nrm))
    return out


def write_glb(path: str, parts: list[Part], name: str = "model") -> None:
    gltf = {
        "asset": {"version": "2.0", "generator": "3dp-playground site builder"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": []}],
        "materials": [],
        "accessors": [],
        "bufferViews": [],
        "buffers": [],
    }
    blob = bytearray()

    def add_view(arr: np.ndarray, target: int) -> int:
        while len(blob) % 4:
            blob.append(0)
        gltf["bufferViews"].append(
            {
                "buffer": 0,
                "byteOffset": len(blob),
                "byteLength": arr.nbytes,
                "target": target,
            }
        )
        blob.extend(arr.tobytes())
        return len(gltf["bufferViews"]) - 1

    for i, p in enumerate(parts):
        if len(p.indices) == 0:
            continue
        r, g, b, a = p.srgba
        mat = {
            "name": f"color_{i}",
            "pbrMetallicRoughness": {
                "baseColorFactor": [
                    srgb_to_linear(r),
                    srgb_to_linear(g),
                    srgb_to_linear(b),
                    a,
                ],
                "metallicFactor": 0.0,
                "roughnessFactor": 0.6,
            },
            "doubleSided": True,
        }
        if a < 1.0:
            mat["alphaMode"] = "BLEND"
        gltf["materials"].append(mat)
        pos = np.ascontiguousarray(p.positions, dtype=np.float32)
        idx = np.ascontiguousarray(p.indices.reshape(-1), dtype=np.uint32)
        attrs = {}
        gltf["accessors"].append(
            {
                "bufferView": add_view(pos, 34962),
                "componentType": 5126,
                "count": len(pos),
                "type": "VEC3",
                "min": pos.min(axis=0).tolist(),
                "max": pos.max(axis=0).tolist(),
            }
        )
        attrs["POSITION"] = len(gltf["accessors"]) - 1
        if p.normals is not None:
            nrm = np.ascontiguousarray(p.normals, dtype=np.float32)
            gltf["accessors"].append(
                {
                    "bufferView": add_view(nrm, 34962),
                    "componentType": 5126,
                    "count": len(nrm),
                    "type": "VEC3",
                }
            )
            attrs["NORMAL"] = len(gltf["accessors"]) - 1
        gltf["accessors"].append(
            {
                "bufferView": add_view(idx, 34963),
                "componentType": 5125,
                "count": len(idx),
                "type": "SCALAR",
            }
        )
        gltf["meshes"][0]["primitives"].append(
            {
                "attributes": attrs,
                "indices": len(gltf["accessors"]) - 1,
                "material": len(gltf["materials"]) - 1,
            }
        )

    while len(blob) % 4:
        blob.append(0)
    gltf["buffers"].append({"byteLength": len(blob)})
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    total = 12 + 8 + len(js) + 8 + len(blob)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack("<II", len(blob), 0x004E4942))
        f.write(blob)


def write_stl(path: str, parts: list[Part]) -> None:
    tris = np.concatenate([p.positions[p.indices] for p in parts]).astype(np.float32)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(
        len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]
    )
    rec["n"] = n
    rec["v"] = tris
    with open(path, "wb") as f:
        f.write(b"3dp-playground".ljust(80, b"\0"))
        f.write(struct.pack("<I", len(tris)))
        f.write(rec.tobytes())


def parts_stats(parts: list[Part]) -> dict:
    allpos = np.concatenate([p.positions for p in parts]) if parts else np.zeros((0, 3))
    return {
        "triangles": int(sum(len(p.indices) for p in parts)),
        "colors": [
            "#" + "".join(f"{round(c * 255):02x}" for c in p.srgba[:3]) for p in parts
        ],
        "bbox_min": allpos.min(axis=0).tolist() if len(allpos) else None,
        "bbox_max": allpos.max(axis=0).tolist() if len(allpos) else None,
    }
