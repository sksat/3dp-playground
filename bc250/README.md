# bc250

AMD BC-250 基板の FreeCAD モデル。

![BC-250](bc250.png)

![BC-250 上面](bc250_top.png)

## ファイル

| ファイル | 内容 |
|---------|------|
| `bc250.FCStd` | 基板本体。PCB、ヒートシンク、バックプレート、ブラケット、シルクを持ち、部品は `parts/` へのリンクで配置する |
| `parts/*.FCStd` | 再利用できる部品（M.2 SSD、コネクタ、ピンヘッダー、ネジなど） |
| `gen_smd_parts.py` | 部品面の小さな部品（`SMD_parts`、`SMD_tall_parts`）を ASRock の基板データから作るマクロ |

`bc250.FCStd` を開くと `parts/` の部品も読み込まれる。リンクは相対パスなので、`parts/` との位置関係を保ったまま扱う。

ネジ（`parts/Screw_*.FCStd`）は [Fasteners Workbench](https://github.com/shaise/FreeCAD_FastenersWB) の ISO 7045 なべ頭十字穴付きネジで、開くには同 Workbench が必要。
FreeCAD 1.1 で作成した。

## 座標系

- X: 基板の長手方向。I/O ブラケット側の PCB 端が 0
- Y: 基板の高さ方向。メインの PCB 下端が 0（電源タブは Y < 0）
- Z: 厚さ方向。PCB 裏面が 0、部品面が Z = 1.6

各部品ファイルは、基板に載る面の角（ネジとスタンドオフは軸中心、SSD は固定用切り欠きの中心）を原点にしている。

## 主な寸法

| 項目 | 値 |
|------|-----|
| PCB | 307 × 122 × 1.6 mm（電源タブ X = 207〜307, Y = -22〜0 を含めると高さ 144 mm） |
| ヒートシンク | X = 47〜287, Y = 1.5〜119.5, 上面 Z = 27.6 |
| バックプレート | Z = -4.5〜-2.0 |
| 全体の厚さ | 32.1 mm（バックプレート下面〜ヒートシンク上面） |
| I/O ブラケット込みの全長 | X = -18.1〜323.4 |

ヒートシンクはジッパーフィン構造で、フィンの上端を折り返して天面を閉じている。空気はフィン間を X 方向に流れる。

## 部品

| 部品番号 | 部品 | モデル |
|---------|------|--------|
| LAN1 | RJ45（LED 付き） | 自作 |
| USB_3_4 / USB1 | USB-A 2段（USB 3 / USB 2） | 自作 |
| J4002 | DisplayPort | 自作 |
| PANEL1 | 電源・リセットボタン | 自作 |
| J1000 | PCIe 8 ピン電源 | 自作 |
| J2000, J2001 | 2×4 電源コネクタ | 自作 |
| M2_1 | M.2 M-key スロット、2280 SSD、六角スタンドオフ | 自作 |
| TPMS1 / J4004 / J4003 | ピンヘッダー 2×7 / 2×4 / 2×8 | KiCad |
| CPU_FAN1 | ファンヘッダー 1×4 | KiCad |
| I2C_HEADER1、上端のジャンパー ×2 | ピンヘッダー 1×3 | KiCad |
| BIOS_A1 | DIP-8 ソケット | KiCad |
| BAT1 | CR2032 ホルダー（Multicomp BC-2001） | KiCad |
| H8, H9, 端のブラケット | M3 × 4、M3 × 5 | Fasteners |
| M.2 固定 | M2 × 3 | Fasteners |

部品面の表面実装部品 455 個（チップ部品、SOT、SOD、DFN、QFN、SOP、ポリマーコンデンサ、インダクタなど）は `SMD_parts` / `SMD_tall_parts` にまとめてある。ASRock の基板データ（GenCAD、[bc-250.com/public/cad](https://bc-250.com/public/cad/)）のピン位置から置き場所と向きを、部品の説明からパッケージを取り、パッケージの標準外形と公称最大の高さで箱にした（`gen_smd_parts.py`）。ヒートシンクの下にすっぽり隠れるものは、ヒートシンクを基板まで埋まった塊にしているので入れていない。TRIO のインダクタの高さは資料が見つからず 5 mm と仮定した。

`Heatsink_ear` は、ヒートシンクのベース板のうちフィンの外に出ている部分。フィンの端の J4003 側の角で、M3 ネジで基板に留まる耳（X 287 から 296.6 まで、Y = -0.6〜14.4、J4003 側は半径 9.4 mm の円弧、反対の角は半径 2.0 mm）と、ヒートシンクの下端（Y = 1.5）の外に 2.1 mm はみ出して X 273 まで続く帯。上面は Z = 4.63（部品面から 3.0 mm）、厚さ 1.26 mm。実物の写真（2027-01-01）から、部品面の未実装パッド 24 個と J4003 のピンの先 15 本でカメラを解き、写真上でなぞった耳の上面と下面の縁に合わせた（4.5 px RMS）。帯の奥の端はフィンに隠れるので ±2 mm。

KiCad の部品は [KiCad 3D モデルライブラリ](https://gitlab.com/kicad/libraries/kicad-packages3D) 10.0.8 の STEP を取り込んだもの。

## 出典

- 外形と主要部品の位置: [AMD BC-250 Model (Accurate dimenstions)](https://www.printables.com/model/1651082-amd-bc-250-model-accurate-dimenstions)（Fahad_Alduraibi）、[Accurate 3D model of the AMD BC-250 board](https://www.printables.com/model/1341336-accurate-3d-model-of-the-amd-bc-250-board)（torassk）の寸法。モデル自体は流用せず新規に作成した
- シルクとヘッダーの位置: [mothenjoyer69/bc250-documentation](https://github.com/mothenjoyer69/bc250-documentation) の基板写真 `images/annotated-chip-id.jpg` から読み取った。写真の傾きは基板外形と電源タブの角から射影変換で補正した（誤差 1〜2 mm 程度）
- 外観（ヒートシンク、I/O の並び）: [Tom's Hardware の記事](https://www.tomshardware.com/video-games/playstation/amds-rare-playstation-5-apu-based-bc-250-mining-board-resurfaces-for-usd120-and-can-actually-run-cyberpunk-2077)と [tfabris/BC-250](https://github.com/tfabris/BC-250) の写真

## 制約

- 写真から位置を取った部品（ヘッダー、BIOS、CR2032、シルク）は 1〜2 mm 程度ずれている可能性がある
- シルクのフォントは DejaVu Sans Mono で、実物の書体とは異なる。写真で読めなかった細かい部品番号は省いている
- ヒートシンク固定ネジ（4 本）は位置が不明なので入れていない（`Heatsink_ear` の 1 本だけ、頭を M3 なべ頭と仮定して置いた）
- CR2032 ホルダーの形と CPU_FAN1 の向きは写真と照合していない
- `Params` シートは寸法の記録で、値を変えてもモデルは追従しない
