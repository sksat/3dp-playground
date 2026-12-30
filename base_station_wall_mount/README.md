# SteamVR Base Station 2.0 壁掛け台

SteamVR Base Station 2.0 を石膏ボードの壁に斜め下向きに付ける台。
壁へは光 PBST-2（石膏クギで留める止め具、[hikari_pbst2](../hikari_pbst2/)）2 個で留め、
本体は底面の 1/4"-20 インサートに下からカメラ用ネジで固定する。
ベースステーションの寸法とフィットチェック用モデルは [steamvr_base_station](../steamvr_base_station/) を使う。

| ファイル | 内容 |
|---------|------|
| [base_station_wall_mount.scad](base_station_wall_mount.scad) | 壁掛け台（構造・寸法の理由・取り付け手順はファイルの冒頭に記載） |
| [base_station_wall_mount.json](base_station_wall_mount.json) | プリセット（組み立て、tilt 30° / 35° / 45°、分解図、印刷用、roll） |
| [room_coverage.scad](room_coverage.scad) | 部屋の角に 1 台付けたときの照射範囲を tilt ごとに比べる |

## 壁掛け台

ネジは頭が丸く低い 1/4"-20 のカメラ用ネジを使う。本体を `tilt`（既定 40°）だけ下に、`pan`（既定 45°、±45°）だけ横に向け、`roll`（既定 0°、±45°）だけ左右に傾ける。側板は棚の側面の全長に沿い、壁へはまっすぐ延ばすので、横に向けても壁からの出幅は小さい。背面と壁の間は中央が抜けていて、電源ケーブルを下に垂らせる（ケーブルは本体の背面まである棚板の後端に沿って曲がる）。棚の前端と左右には、ボルトを締める前に本体が滑り落ちないよう高さ 3 mm の止めがある。`explode` を上げると分解図になる（プリセット「分解図」）。
本体は止めに囲まれて回せないので、ネジは下からコインか短いドライバーで回す。既定のネジ寸法（`head_d` 12、`head_h` 3.5、`bolt_len` 10.5、ネジ部 `thread_len` 5）は販売ページの図から取ったサムコスのカメラ固定ネジのもので、現物で確認する。頭の凹みの深さはネジ長から決まり、ねじ込み量は `engage_target`（5.5 mm）、ネジ部が先端だけのネジではネジ部より 0.2 mm 短くする（ネジのない軸をインサートに入れない）。
止め具 2 個はツメでつないで横に並べ、壁板の裏の 1 つのポケット（`pbst2_pocket_row_keyed`）に埋めて、前からビスで留める。ポケットには外に出ているツメの受けがあり、台をかぶせると位置と向きが止め具で決まる。壁に当たる面を下にして印刷する（`print_orientation = true`）。
tilt はプリセット「組み立て」（40°）と「組み立て（tilt 30° / 35° / 45°）」で切り替えて見られる。

## 照射範囲の比較

[room_coverage.scad](room_coverage.scad) は、部屋の角の天井近くに壁掛け台で 1 台付けたときの視野（公称 横 160° x 縦 115°、方位・仰角の箱で近似）を、`tilt_1`〜`tilt_4` の部屋を並べて比べる。
視野が届く床と本体を付けた 2 枚の壁を塗り分け、視野は端から 0° / 10° / 20° 内側の立体を入れ子にして内側ほど濃く描く。床に当たる割合、プレイ空間が視野に入る割合、視野の端からの余裕の最小値を書く。
4 x 3.5 m の部屋（本体の高さ 2.2 m、プレイ空間は壁から 0.3 m 内側）では、どの tilt でもプレイ空間の全体が視野に入り、余裕の最小値は 30° で 4.5°、35° で 9.5°、40° で 14.5°、45° で 13.8°。
`part` で部品ごとに STL を書き出せるので、SolidCraft に読み込んで色を付けて見られる。部屋の寸法、本体の高さ、プレイ空間はパラメータで変えられる。

## スライスと印刷

```bash
make -C base_station_wall_mount slice           # models/slice/base_station_wall_mount_t40.gcode.3mf
make -C base_station_wall_mount slice TILT=35   # 下向きの角度を変える（models/slice/base_station_wall_mount_t35.gcode.3mf）
```

OrcaSlicer の CLI でスライスする。既定は Bambu Lab A1 mini 0.4 mm、0.20mm Standard、Generic PETG、
Textured PEI Plate、ツリーサポート（自動）。部品はベッドの中央（90, 90）に置く。
止め具のポケットの天井はブリッジで刷れるので、ポケットの中にはサポートを立てない（サポートブロッカーを 3MF に入れる）。
変数で変えられる: `MACHINE`, `PROCESS`, `FILAMENT`（Bambu Studio のプリセット名）, `BED`, `SUPPORT`, `BED_CENTER`。

```bash
make -C base_station_wall_mount slice FILAMENT="Bambu PETG HF @BBL A1M" PROCESS="0.24mm Draft @BBL A1M"
```

スライスは [tools/slice.sh](../tools/slice.sh)（リポジトリ共通）で行い、最後に機種と可動範囲を検査する（[CLAUDE.md](../CLAUDE.md) の「スライスと印刷」）。

印刷は検査付きのラッパー [tools/print.sh](../tools/print.sh) から送る（`bambu job start --upload` を直接使わない）。
base_station_wall_mount/ で実行し、まず `--dry-run` で内容を確認する。

```bash
../tools/print.sh models/slice/base_station_wall_mount_t40.gcode.3mf --ams-map 0 --dry-run
../tools/print.sh models/slice/base_station_wall_mount_t40.gcode.3mf --ams-map 0 --confirm
```
