# Raspberry Pi Library

Raspberry Pi 各ボードの基板寸法・取付穴位置と、フィットチェック用 3D モデル。

## 対応ボード

`board` 引数にボード名を渡す。

| board | 外形 | 取付穴 | 3D モデル | 寸法の出典 |
|-------|------|--------|-----------|-----------|
| `"5"` | 85 x 56 | φ2.7 (M2.5) 58 x 49 | なし（外形と穴のみ描画） | 公式メカニカル図面 |
| `"4B"` | 85 x 56 x 1.6 | φ2.7 (M2.5) 58 x 49 | FreeCAD-library | モデル実測（公式値と一致） |
| `"3B"` | 85 x 56 x 1.4 | φ2.75 (M2.5) 58 x 49 | NopSCADlib `RPI3` | NopSCADlib |
| `"3A+"` | 65 x 56 x 1.4 | φ2.75 (M2.5) 58 x 49 | NopSCADlib `RPI3A` | NopSCADlib |
| `"Zero"` / `"Zero W"` / `"Zero 2 W"` | 65 x 30 x 1.4 | φ2.75 (M2.5) 58 x 23 | NopSCADlib `RPI0` | NopSCADlib |
| `"Pico"` / `"Pico 2"` | 21 x 51 x 1 | φ2.1 (M2) 11.4 x 47 | FreeCAD-library（Pico 2 は Pico で代用） | モデル実測 / 公式データシート |

- Pi 5 の基板厚は図面に記載がないため 4B と同じ 1.6mm と仮定
- Pico 2 は外形・穴・ピン位置が Pico と同じ（搭載チップのみ異なる）

## 座標系

XY は各ボードの公式メカニカル図面と同じ（図面の寸法をそのまま使える）。

- 原点: 基板左下の角、基板裏面が Z=0、部品面が +Z（Z の基準はこのライブラリの選択）
- Pi（横長）: Y=0 の辺に電源 / HDMI、上辺に GPIO、右辺に USB / Ethernet
- Pico（縦長）: 上辺（Y=51）に micro USB、1 番ピン（GP0）は左上

NopSCADlib の `pcb()` は基板中心が原点（裏面 Z=0）なので、併用する場合は XY がずれることに注意。

## 外部 3D モデルの取得

4B / Pico のモデルは git submodule `vendor/FreeCAD-library` から参照する。
本体は約 3GB あるため、partial clone + sparse-checkout で必要なファイルだけを取得する。

```bash
tools/setup_vendor.sh   # vendor/FreeCAD-library を取得（Pi 4B / Pico の STEP・STL のみ）
make -C raspberry_pi sc # SolidCraft 用に向きを正規化した models/*.sc を生成
```

- 取得するファイルは `vendor/FreeCAD-library.sparse` に記載（追加したら再実行）
- `.gitmodules` は `update = none` なので、`git submodule update --init` や
  `git clone --recursive` では取得されない（全ファイル取得の事故防止）

3B / 3A+ / Zero のモデルは NopSCADlib を使う（別途インストール、CLAUDE.md 参照）。

## OpenSCAD

```openscad
use <../raspberry_pi.scad>

rpi_model("4B");                     // フィットチェック用モデル
rpi_at_holes("4B") cylinder(...);    // 取付穴位置に配置
rpi_pcb_outline("4B");               // 基板外形（角R付き）
rpi_pico_at_pins() cylinder(...);    // Pico のピン位置（$pin = 1〜40）
```

`use` では変数が見えないため、寸法は関数で提供する:
`rpi_pcb_size(board)`, `rpi_corner_r(board)`, `rpi_hole_d(board)`, `rpi_hole_pad_d(board)`,
`rpi_hole_positions(board)`, `rpi_has_model(board)`, `rpi_boards()`, `rpi_pico_pin_positions()`

例: [examples/rpi_mount_plate.scad](examples/rpi_mount_plate.scad)（M2.5 インサート付きスタンドオフ、board を Customizer で切替）

## SolidCraft

`make -C raspberry_pi sc` で生成した `models/rpi4b.sc` / `models/rpi_pico.sc` を開くか、自分のデザインに STEP を挿入する。
向きの正規化は [rpi4b_solidcraft.json](rpi4b_solidcraft.json) / [rpi_pico_solidcraft.json](rpi_pico_solidcraft.json) を参照
（`up: "y"` で Y→Z、基板裏面が Z=0 になるよう Z を持ち上げ）。

## 出典・ライセンス

- 4B / Pico の 3D モデル: [FreeCAD-library](https://github.com/FreeCAD/FreeCAD-library)
  （submodule `vendor/FreeCAD-library` の `Computing/SingleBoardComputers/Raspberry/`）
  ライセンス: [CC-BY 3.0](http://creativecommons.org/licenses/by/3.0/)
- 3B / 3A+ / Zero の 3D モデル: [NopSCADlib](https://github.com/nophead/NopSCADlib)（GPL-3.0）
