# Raspberry Pi Library

Raspberry Pi の基板寸法・取付穴位置と、フィットチェック用の外部 3D モデル。

現在の対応: Raspberry Pi 4B

## 座標系

XY は公式メカニカル図面と同じ（図面の寸法をそのまま使える）。

- 原点: 基板左下の角、基板裏面が Z=0、部品面が +Z（Z の基準はこのライブラリの選択）
- Y=0 の辺: USB-C / micro HDMI / オーディオ
- Y=56 の辺: GPIO ヘッダ
- X=85 の辺: USB / Ethernet

NopSCADlib の `pcb(RPI4)` は基板中心が原点・基板表面が Z=0 なので、併用する場合は注意。

| 項目 | 値 |
|------|-----|
| 基板 | 85 x 56 x 1.6mm（角 R3） |
| 取付穴 | φ2.7（M2.5）x4: (3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5) |
| 穴パッド | φ6 |

## 外部 3D モデルの取得

3D モデルは git submodule `vendor/FreeCAD-library` から参照する。
本体は約 3GB あるため、partial clone + sparse-checkout で必要なファイルだけを取得する。

```bash
tools/setup_vendor.sh   # vendor/FreeCAD-library を取得（Pi 4B / Pico の STEP・STL のみ）
make -C raspberry_pi sc # SolidCraft 用に向きを正規化した models/rpi4b.sc を生成
```

- 取得するファイルは `vendor/FreeCAD-library.sparse` に記載（追加したら再実行）
- `.gitmodules` は `update = none` なので、`git submodule update --init` や
  `git clone --recursive` では取得されない（全ファイル取得の事故防止）

## OpenSCAD

```openscad
use <../raspberry_pi.scad>

rpi4b_model();                  // フィットチェック用モデル（STL を読み込み）
rpi4b_at_holes() cylinder(...); // 取付穴位置に配置
rpi4b_pcb_outline();            // 基板外形（角R付き）
```

`use` では変数が見えないため、寸法は関数で提供する:
`rpi4b_pcb_size()`, `rpi4b_corner_r()`, `rpi4b_hole_d()`, `rpi4b_hole_pad_d()`, `rpi4b_hole_positions()`

例: [examples/rpi4b_mount_plate.scad](examples/rpi4b_mount_plate.scad)（M2.5 インサート付きスタンドオフ）

## SolidCraft

`make -C raspberry_pi sc` で生成した `models/rpi4b.sc` を開くか、自分のデザインに STEP を挿入する。
向きの正規化は [rpi4b_solidcraft.json](rpi4b_solidcraft.json) を参照（`up: "y"` で Y→Z、Z +1.6mm）。

元の STEP は基板が XZ 平面に立った向き（部品面 +Y、基板表面 Y=0）。

## 出典・ライセンス

3D モデル: [FreeCAD-library](https://github.com/FreeCAD/FreeCAD-library) "Raspberry Pi 4B"
（submodule `vendor/FreeCAD-library` の `Computing/SingleBoardComputers/Raspberry/Raspberry Pi 4B/`）
ライセンス: [CC-BY 3.0](http://creativecommons.org/licenses/by/3.0/)
