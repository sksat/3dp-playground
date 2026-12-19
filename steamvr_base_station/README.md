# SteamVR Base Station 2.0 Library

SteamVR Base Station 2.0（Valve Index 同梱のベースステーション）の外形寸法・1/4"-20 取付インサート位置と、
Valve 公式 CAD によるフィットチェック用 3D モデル。

## 寸法

公式 STEP（`index_basestation.stp`）の実測値。公式図面（`index_basestation_ref_drawing.pdf`）の値と一致する。

| 項目 | 値 | 関数 |
|------|-----|------|
| 外形（幅 x 奥行き x 高さ、ゴムパッド込み） | 74.8 x 63.1 x 78.6 mm | `bs2_size()`, `bs2_bbox()` |
| 取付ネジ | 1/4"-20 UNC インサート x2（長さ 7.62 mm） | `bs2_screw_d()`, `bs2_insert_len()` |
| 底面インサート | 左右中央、背面から 17.5 mm | `bs2_at_bottom_mount()` |
| 背面インサート | 左右中央、接地面から 51.9 mm | `bs2_at_back_mount()`, `bs2_back_mount_z()` |
| 接地面 → 底面インサート端面 | 0.75 mm（ゴムパッド厚） | `bs2_bottom_mount_recess()` |

ボルト長は「インサート長 7.62 mm + 段差 + 締結する板厚」を超えないようにする（超えるとインサートの奥に当たる）。

## 座標系

このライブラリの選択（OpenSCAD / FreeCAD / SolidCraft で共通）:

- 原点: 底面インサートの軸と接地面（ゴムパッド底面）の交点
- +Z = 上、-Y = 前面（曲面カバー側）、+Y = 背面（電源・USB 側）、X = 幅方向（左右対称）
- 外形の範囲: X ±37.4、Y -45.56〜+17.50、Z 0〜78.61

元データは Y が上・前面 +Z（STL は接地面 Y=0、背面 Z=0 に平行移動されたもの）。
X 軸まわりに +90° 回して（Y→Z）から平行移動している。

## 外部 3D モデルの取得

モデルは git submodule `vendor/IndexHardware`（[ValveSoftware/IndexHardware](https://github.com/ValveSoftware/IndexHardware)）から参照する。
sparse-checkout で `Basestation/` だけを取得する（取得パターンは `vendor/IndexHardware.sparse`）。

```bash
tools/setup_vendor.sh IndexHardware
```

`.gitmodules` は `update = none` なので、`git submodule update --init` では取得されない。

## OpenSCAD

```openscad
use <../steamvr_base_station.scad>

bs2_model();                                   // フィットチェック用モデル（公式 STL）
bs2_at_bottom_mount() cylinder(d = 6.85, h = 8, center = true);  // 底面インサート位置
bs2_at_back_mount() cylinder(d = 6.85, h = 8, center = true);    // 背面インサート位置
bs2_envelope();                                // 外形の包絡箱（前面の曲面は含まない箱）
```

`bs2_at_*_mount()` の子要素は Z=0 がインサートのある面（接地面 / 背面）、+Z が本体に入る向き（ネジの差し込み方向）。

例: [examples/bs2_desk_stand.scad](examples/bs2_desk_stand.scad)（底面インサートに下から 1/4"-20 ボルトで固定する置き台）

## FreeCAD / SolidCraft

```bash
make -C steamvr_base_station fcstd  # models/base_station.FCStd（座標系を揃えた FreeCAD ドキュメント）
make -C steamvr_base_station sc     # models/base_station.sc（同じく SolidCraft デザイン）
make -C steamvr_base_station step   # models/index_basestation.stp（元の座標系の STEP）
```

STEP は部品ごとのソリッドに分かれている（本体、前面カバー、底面ゴムパッド、1/4"-20 インサート x2、背面ロゴ）。
自分のデザインに挿入する場合の変換は [base_station_solidcraft.json](base_station_solidcraft.json)
（`up: "y"` + 平行移動 `[0, -23.5526, 48.9542]`）と [base_station_freecad.py](base_station_freecad.py) を参照。

## 出典・ライセンス

- 3D モデル・図面: Valve Corporation, [IndexHardware](https://github.com/ValveSoftware/IndexHardware)
  （submodule `vendor/IndexHardware` の `Basestation/`）
  ライセンス: [CC BY-NC-SA 4.0](http://creativecommons.org/licenses/by-nc-sa/4.0/)
  非商用に限る。商用製品にする場合は Valve への連絡が必要。Valve による承認・提携を示すものではない。
- このライブラリのコード自体はモデルデータを含まない（submodule から読み込むだけ）。
