# 3dp-playground

3Dプリント用のライブラリ・作品置き場。

モデル一覧（サムネイルとブラウザ上の 3D ビューア）: https://sksat.github.io/3dp-playground/

## OpenSCAD ライブラリ

| ライブラリ | 説明 |
|-----------|------|
| [dsub_panel_mount](dsub_panel_mount/) | D-SUBコネクタのパネルマウント |
| [heat_insert](heat_insert/) | ヒートセットインサート用穴 |
| [screw_post](screw_post/) | ネジポスト＋ナットポケット |
| [tamiya_parts](tamiya_parts/) | タミヤ楽しい工作シリーズ互換パーツ |
| [gridfinity](gridfinity/) | Gridfinity モジュラー収納システム |
| [raspberry_pi](raspberry_pi/) | Raspberry Pi（5 / 4B / 3B / 3A+ / Zero / Pico）寸法・取付穴・フィットチェック用モデル |
| [steamvr_base_station](steamvr_base_station/) | SteamVR Base Station 2.0 寸法・1/4"-20 取付位置・フィットチェック用モデル（Valve 公式 CAD） |
| [hikari_pbst2](hikari_pbst2/) | 光 パンチングボード 石膏ボード用止め具 PBST-2（石膏クギで留めるスペーサー）のポケット・ビス穴・フィットチェック用モデル |

各ライブラリの詳細は `library_name/README.md` を参照。

## OpenSCAD モデル

| モデル | 説明 |
|-------|------|
| [base_station_wall_mount](base_station_wall_mount/) | SteamVR Base Station 2.0 の壁掛け台（斜め下向き、光 PBST-2 で石膏ボードに留める） |

## FreeCAD モデル

| モデル | 説明 |
|-------|------|
| [bc250](bc250/) | AMD BC-250 基板 |
| [bc250_case](bc250_case/) | BC-250 と ATX 電源のケース（A1 mini で分割印刷） |

## SolidCraft モデル

| モデル | 説明 |
|--------|------|
| [yamazaki_umbrella_holder](yamazaki_umbrella_holder/) | 山崎実業 トレー付きマグネット アンブレラホルダー スマート（フィットチェック用外形） |

## モデル一覧サイト

`main` への push ごとに GitHub Actions（`.github/workflows/pages.yml`）がすべてのモデルをレンダリングし、GitHub Pages に公開する。
OpenSCAD は `color()` の色を保った 3MF から GLB を、FreeCAD はアセンブリ全体を GLB に書き出して表示する。
SolidCraft は `solidcraft-cli` で外観の色付き 3MF を書き出し、そこから GLB を作る（保存時のコンフィギュレーションで描画）。
各モデルのページから 3MF（マルチカラー）・STL（SolidCraft は STEP も）をダウンロードできる。

手元でビルドする場合:

```bash
uv run site/build.py --out _site
uv run python -m http.server -d _site 8000   # http://localhost:8000/
```

必要なもの:

- OpenSCAD（Manifold 対応版。`--enable=lazy-union` が使える nightly 推奨）と BOSL2・NopSCADlib
- FreeCAD 1.1（GUI 版。ウィンドウは出さずにオフスクリーンで起動する）
- SolidCraft の `solidcraft-cli`（AppImage 版なら `--solidcraft 'solidcraft --cli'`）
- 実行ファイルの場所は `OPENSCAD` / `FREECAD` / `SOLIDCRAFT` 環境変数か `--openscad` / `--freecad` / `--solidcraft` で指定する。省くときは `--skip-freecad` / `--skip-solidcraft`

何も描画しない `.scad`（ライブラリ本体）はモデルとして扱わず、ライブラリのソースとして一覧に載せる。
ビルドに失敗したモデルもページは生成され、ログを確認できる。
