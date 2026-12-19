# SteamVR Base Station 2.0 の公式 STEP を、steamvr_base_station.scad と同じ座標系に
# 置いた FreeCAD ドキュメント（models/base_station.FCStd）を生成する
#
#   cd steamvr_base_station && freecadcmd base_station_freecad.py
#   （通常は make fcstd から呼ぶ）
#
# 座標系: 原点 = 底面インサートの軸と接地面の交点、+Z = 上、-Y = 前面
# 元 STEP は Y が上・前面 +Z なので、X 軸まわりに +90° 回してから平行移動する
# （SolidCraft の up: "y" と同じ回転。base_station_solidcraft.json と同じ変換）
import os

import FreeCAD
import Import

STEP = os.path.join(os.getcwd(), "models", "index_basestation.stp")
OUT = os.path.join(os.getcwd(), "models", "base_station.FCStd")

doc = FreeCAD.newDocument("base_station")
Import.insert(STEP, doc.Name)

part = doc.addObject("App::Part", "SteamVR_Base_Station_2")
for obj in list(doc.RootObjects):
    if obj is not part:
        part.addObject(obj)
part.Placement = FreeCAD.Placement(
    FreeCAD.Vector(0, -23.5526, 48.9542),
    FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), 90),
)
doc.recompute()
doc.saveAs(OUT)
print("saved", OUT)
