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

純正の電源ケーブルは 2 種類あり、どちらも 5.5 mm の筒の L 字プラグ。
ジャック側は共通で、どちらの本体にも挿さる。違うのは胴の形で、背面から曲がり位置までの距離が変わる。
ベースステーション側の端（プラグとケーブルの根元）だけをモデル化している。

| `type` | ケーブル | 形 |
|--------|----------|-----|
| `"htc"`（既定） | HTC 純正（アダプタ TC NE30W、12V 2.5A、コード一体 2.5 m） | 丸みのある胴（10 x 10）が筒の軸方向に 17 mm 伸び、背面から約 12 mm の位置でケーブルが横に出る |
| `"valve"` | Valve 純正（V002348-00、アダプタ Chicony A16-010N1A 12V 0.833A、ケーブル 4.5 m） | 平たいブロック（30 x 12 x 厚み 10）が背面に沿って寝て、ジャックから約 30 mm の位置でケーブルが背面と平行に出る |

```openscad
bs2_power_plug_in_jack(type = "htc", angle = 0);  // ジャックに差した状態。angle でジャック軸まわりに回す
bs2_power_plug("valve");                          // プラグ単体（Z=0 が背面に当たる面、ケーブルは -Y へ）
bs2_power_plug_htc(head_len = 18);                // 寸法を個別に変える
```

- `angle`: ジャック軸（+Y）まわりの右ねじ方向の角度。0 = 下、90 = -X、180 = 上、270 = +X
  （SolidCraft アセンブリの `Power jack` ジョイントの角度と同じ）。どちらの種類もどの角度でも本体とは干渉しない（1 周スイープで確認）
- **寸法はすべて推定値**（±30% 程度）: 公式の寸法資料が無いため、筒の外径 5.5 mm を基準に写真上の比で見積もった。
  筒の内径（2.1 / 2.5）も不明。実物を測ったら `bs2_power_plug_htc()` / `bs2_power_plug_valve()` の引数を差し替える
  - HTC: iFixit の HTC 純正アダプタの製品写真、VIVE Pro Eye ユーザーガイド p49 の図
  - Valve: 形は iFixit の Valve 純正部品 V002348-00 の写真と Valve のクイックスタートガイドの図で確認。
    寸法は同じ形・同じ印字（EVERLONG）のケーブルが写った中古出品の写真から見積もった
- 下向き（angle = 0）に差すと、Valve 版はブッシュの先が接地面より下（Z ≈ -1.1）まで来るので、机に直置きした状態では下向きに差せない。
  HTC 版は背面から約 12 mm 離れた位置でケーブルが垂れる

例: [examples/bs2_desk_stand.scad](examples/bs2_desk_stand.scad)（底面インサートに下から 1/4"-20 ボルトで固定する置き台。
`plug_type` でプラグの種類を選ぶ。Valve 版のときは下向きのプラグを逃がす切り欠きを入れる。HTC 版のケーブルは置き台の後端より後ろを通るので不要）

例: [examples/bs2_wall_mount.scad](examples/bs2_wall_mount.scad)（壁掛け台。石膏ボードの壁に光 PBST-2（石膏クギで留める止め具、[hikari_pbst2](../hikari_pbst2/)）2 個で付け、
底面インサートに下から 1/4"-20 のカメラ用ネジ（頭が丸く低いもの）で固定して `tilt`（既定 40°）だけ下に、`pan`（既定 45°、±45°）だけ横に向け、`roll`（既定 0°、±45°）だけ左右に傾ける。側板は棚の側面の全長に沿い、壁へはまっすぐ延ばすので、横に向けても壁からの出幅は小さい。背面と壁の間は中央が抜けていて、電源ケーブルを下に垂らせる（ケーブルは本体の背面まである棚板の後端に沿って曲がる）。棚の前端と左右には、ボルトを締める前に本体が滑り落ちないよう高さ 3 mm の止めがある。`explode` を上げると分解図になる（プリセット「分解図」）。
本体は止めに囲まれて回せないので、ネジは下からコインか短いドライバーで回す。既定のネジ寸法（`head_d` 12、`head_h` 3.5、`bolt_len` 10.5、ネジ部 `thread_len` 5）は販売ページの図から取ったサムコスのカメラ固定ネジのもので、現物で確認する。頭の凹みの深さはネジ長から決まり、ねじ込み量は `engage_target`（5.5 mm）、ネジ部が先端だけのネジではネジ部より 0.2 mm 短くする（ネジのない軸をインサートに入れない）。
止め具 2 個はツメでつないで横に並べ、壁板の裏の 1 つのポケット（`pbst2_pocket_row_keyed`）に埋めて、前からビスで留める。ポケットには外に出ているツメの受けがあり、台をかぶせると位置と向きが止め具で決まる。壁に当たる面を下にして印刷する（`print_orientation = true`）
tilt はプリセット「組み立て」（40°）と「組み立て（tilt 30° / 35° / 45°）」で切り替えて見られる。

例: [examples/bs2_room_coverage.scad](examples/bs2_room_coverage.scad)（照射範囲の比較。部屋の角の天井近くに壁掛け台で 1 台付けたときの視野（公称 横 160° x 縦 115°、方位・仰角の箱で近似）を、`tilt_1`〜`tilt_4` の部屋を並べて比べる。
視野が届く床と本体を付けた 2 枚の壁を塗り分け、視野は端から 0° / 10° / 20° 内側の立体を入れ子にして内側ほど濃く描く。床に当たる割合、プレイ空間が視野に入る割合、視野の端からの余裕の最小値を書く。
4 x 3.5 m の部屋（本体の高さ 2.2 m、プレイ空間は壁から 0.3 m 内側）では、どの tilt でもプレイ空間の全体が視野に入り、余裕の最小値は 30° で 4.5°、35° で 9.5°、40° で 14.5°、45° で 13.8°。
`part` で部品ごとに STL を書き出せるので、SolidCraft に読み込んで色を付けて見られる。部屋の寸法、本体の高さ、プレイ空間はパラメータで変えられる）

### 壁掛け台のスライスと印刷

```bash
make -C steamvr_base_station slice           # models/slice/bs2_wall_mount_t40.gcode.3mf
make -C steamvr_base_station slice TILT=35   # 下向きの角度を変える（models/slice/bs2_wall_mount_t35.gcode.3mf）
```

OrcaSlicer の CLI でスライスする。既定は Bambu Lab A1 mini 0.4 mm、0.20mm Standard、Generic PETG、
Textured PEI Plate、ツリーサポート（自動）。部品はベッドの中央（90, 90）に置く。
止め具のポケットの天井はブリッジで刷れるので、ポケットの中にはサポートを立てない（サポートブロッカーを 3MF に入れる）。
変数で変えられる: `MACHINE`, `PROCESS`, `FILAMENT`（Bambu Studio のプリセット名）, `BED`, `SUPPORT`, `BED_CENTER`。

```bash
make -C steamvr_base_station slice FILAMENT="Bambu PETG HF @BBL A1M" PROCESS="0.24mm Draft @BBL A1M"
```

スライスは [tools/slice.sh](../tools/slice.sh)（リポジトリ共通）で行い、最後に機種と可動範囲を検査する（下の「スライスと印刷」）。

印刷は検査付きのラッパー [tools/print.sh](../tools/print.sh) から送る（`bambu job start --upload` を直接使わない）。
steamvr_base_station/ で実行し、まず `--dry-run` で内容を確認する。

```bash
../tools/print.sh models/slice/bs2_wall_mount_t40.gcode.3mf --ams-map 0 --dry-run
../tools/print.sh models/slice/bs2_wall_mount_t40.gcode.3mf --ams-map 0 --confirm
```

## FreeCAD / SolidCraft

```bash
make -C steamvr_base_station fcstd  # models/base_station.FCStd（座標系を揃えた FreeCAD ドキュメント）
make -C steamvr_base_station sc     # models/base_station.sc（同じく SolidCraft デザイン）
make -C steamvr_base_station step   # models/index_basestation.stp（元の座標系の STEP）
make -C steamvr_base_station asm    # models/bs2_power_htc.sc, bs2_power_valve.sc（ベースステーション + 電源プラグのアセンブリ）
```

アセンブリ（HTC 版 [power_plug_htc_solidcraft.json](power_plug_htc_solidcraft.json)、Valve 版 [power_plug_valve_solidcraft.json](power_plug_valve_solidcraft.json)）:

- `BaseStation`（固定）と `PowerPlug`（Barrel / Overmold / Cable）の 2 コンポーネント
- `Power jack`: 円筒ジョイント（ジャック軸 +Y）。`angle` でケーブルの向き（回転は無制限）、`distance` で抜き差し（0 = 差し込み、0〜20 mm）
- プラグの寸法はユーザーパラメータで変えられる（HTC 版は `head_len`, `relief_at` など、Valve 版は `block_l`, `barrel_from_end` など。どちらも `cable_len`）

STEP は部品ごとのソリッドに分かれている（本体、前面カバー、底面ゴムパッド、1/4"-20 インサート x2、背面ロゴ）。
自分のデザインに挿入する場合の変換は [base_station_solidcraft.json](base_station_solidcraft.json)
（`up: "y"` + 平行移動 `[0, -23.5526, 48.9542]`）と [base_station_freecad.py](base_station_freecad.py) を参照。

## 出典・ライセンス

- 3D モデル・図面: Valve Corporation, [IndexHardware](https://github.com/ValveSoftware/IndexHardware)
  （submodule `vendor/IndexHardware` の `Basestation/`）
  ライセンス: [CC BY-NC-SA 4.0](http://creativecommons.org/licenses/by-nc-sa/4.0/)
  非商用に限る。商用製品にする場合は Valve への連絡が必要。Valve による承認・提携を示すものではない。
- このライブラリのコード自体はモデルデータを含まない（submodule から読み込むだけ）。
