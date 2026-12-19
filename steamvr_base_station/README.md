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
| 電源ジャック | 背面、中央から +X 16.4、接地面から 28.4。開口 φ9.46、奥に φ8.38 x 深さ 3.0 の凹み | `bs2_at_power_jack()`, `bs2_power_jack_pos()` |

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

`bs2_at_*_mount()` / `bs2_at_power_jack()` の子要素は Z=0 がインサートやジャックのある面（接地面 / 背面）、
+Z が本体に入る向き（ネジやプラグの差し込み方向）。

### 電源プラグ

公式の電源ケーブルは L 字（直角）プラグ。ベースステーション側の端（プラグとケーブルの根元）だけをモデル化している。

```openscad
bs2_power_plug_in_jack(angle = 0);   // ジャックに差した状態。angle はケーブルの向き
bs2_power_plug();                    // プラグ単体（Z=0 が先端、ケーブルは -Y へ）
```

- `angle`: ジャック軸（+Y）まわりの右ねじ方向の角度。0 = 下、90 = -X、180 = 上、270 = +X
  （SolidCraft アセンブリの `Power jack` ジョイントの角度と同じ）
- **寸法は仮**: 公式の仕様が見つからないため、5.5 x 2.1 mm 直角成形プラグの一般的な形にしてある
  （先端 φ8 x 4、ヘッド φ10 x 11、張り出し 9、ブッシュ φ7→φ4 x 10、ケーブル φ3.5）。
  先端径だけはジャックの凹み φ8.38 に入るよう決めた。実物を測ったら `bs2_power_plug()` の引数を差し替える
- 金属の筒は凹みの底より奥（ジャック内部）に入る。公式モデルのそこは空洞で、干渉はない

例: [examples/bs2_desk_stand.scad](examples/bs2_desk_stand.scad)（底面インサートに下から 1/4"-20 ボルトで固定する置き台。
下向きに差した L 字プラグのケーブルを逃がす切り欠き付き）

## FreeCAD / SolidCraft

```bash
make -C steamvr_base_station fcstd  # models/base_station.FCStd（座標系を揃えた FreeCAD ドキュメント）
make -C steamvr_base_station sc     # models/base_station.sc（同じく SolidCraft デザイン）
make -C steamvr_base_station step   # models/index_basestation.stp（元の座標系の STEP）
make -C steamvr_base_station asm    # models/bs2_power_assembly.sc（ベースステーション + 電源プラグのアセンブリ）
```

アセンブリ（[power_plug_assembly_solidcraft.json](power_plug_assembly_solidcraft.json)）:

- `BaseStation`（固定）と `PowerPlug`（Barrel / Overmold / Cable）の 2 コンポーネント
- `Power jack`: 円筒ジョイント（ジャック軸 +Y）。`angle` でケーブルの向き、`distance` で抜き差し（0 = 差し込み、0〜20 mm）
- プラグの寸法はユーザーパラメータ（`head_len`, `arm_len`, `cable_len` など）で変えられる

STEP は部品ごとのソリッドに分かれている（本体、前面カバー、底面ゴムパッド、1/4"-20 インサート x2、背面ロゴ）。
自分のデザインに挿入する場合の変換は [base_station_solidcraft.json](base_station_solidcraft.json)
（`up: "y"` + 平行移動 `[0, -23.5526, 48.9542]`）と [base_station_freecad.py](base_station_freecad.py) を参照。

## 出典・ライセンス

- 3D モデル・図面: Valve Corporation, [IndexHardware](https://github.com/ValveSoftware/IndexHardware)
  （submodule `vendor/IndexHardware` の `Basestation/`）
  ライセンス: [CC BY-NC-SA 4.0](http://creativecommons.org/licenses/by-nc-sa/4.0/)
  非商用に限る。商用製品にする場合は Valve への連絡が必要。Valve による承認・提携を示すものではない。
- このライブラリのコード自体はモデルデータを含まない（submodule から読み込むだけ）。
