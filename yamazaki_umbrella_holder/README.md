# 山崎実業 トレー付きマグネット アンブレラホルダー スマート（5041 / 5042）

フィットチェック用の外形モデル（SolidCraft）。

- [yamazaki_umbrella_holder.json](yamazaki_umbrella_holder.json): ビルド手順（SolidCraft のコマンドスクリプト、テキストで差分が見える）
- [yamazaki_umbrella_holder.sc](yamazaki_umbrella_holder.sc): 上の手順から生成したデザイン

```bash
solidcraft --cli run yamazaki_umbrella_holder.json --save yamazaki_umbrella_holder.sc
```

## カラー（5041 / 5042）

形・寸法は共通で、色だけが違う。SolidCraft のコンフィギュレーションで切り替える。

| コンフィギュレーション | 品番 | 色 |
|------------------------|------|----|
| `5042 ブラック`（既定） | 5042 | #2b2b2b |
| `5041 ホワイト` | 5041 | #f2f2f0 |

GUI ではコンフィギュレーション表から選ぶ。スクリプトからは `config.activate {"row": "5041 ホワイト"}`。

## 座標系

- ドア表面が Y=0、製品は -Y 方向に出る（SolidCraft の Front ビューで正面）
- 下端が Z=0、正面から見て右が +X（バーの開口端・立ち上がりが右）

## 寸法と出典

| 項目 | モデル値 | 出典 | 備考 |
|------|---------|------|------|
| 外形 W×D×H | 200 × 70 × 95 | 公式仕様表・公式サイズ画像、ビックカメラ、ANA Mall ほか | 一致 |
| トレー内寸 W×D×H | 195 × 40 × 15 | 公式サイズ画像（約19.5 × 4 × 1.5cm）、とらのて | Yahoo!ショッピングの 1 店舗の掲載は H1.0cm |
| 重量 | （未反映） | 公式 590g | Yahoo! 550g / 540g の掲載もあり |
| 耐荷重 | （未反映） | 公式 本体 2kg、フック 250g | Yahoo! 旧掲載はバー 1.5kg / トレー 500g |
| 板厚 t | 1.2 | **推定**（写真） | 実測推奨 |
| バー断面（幅 × 厚さ） | 8 × 3 | **推定**（公式サイズ画像の見た目） | 帯板を寝かせた形。実測推奨 |
| バー右端の立ち上がり高さ | 10 | **推定** | 実測推奨 |
| トレー前角 R / バー角 R / 立ち上がり曲げ R | 6 / 10 / 6（外側） | **推定** | 内側は外側 − 板厚 |
| トレーの取付位置 | 上端揃え | 公式サイズ画像 | |
| バーの取付位置 | 下端揃え | 公式サイズ画像（見た目） | 実測推奨 |

外形・トレー内寸は複数の出典で一致。食い違いのある Yahoo! の値は旧仕様の掲載と思われる。

### 出典

- 山崎実業 公式: https://www.yamajitsu.co.jp/products/241815 （仕様表・サイズ画像 `5041_size_image1.jpg`）
- ビックカメラ.com: https://www.biccamera.com/bc/item/8199781/ （ブラック）, https://www.biccamera.com/bc/item/8199780/ （ホワイト）
- ANA Mall: https://anamall.ana.co.jp/shop/g/g0207-smart-5041-2-a-wh/
- とらのて: https://www.torano-te.jp/p/y98-1205/
- Yahoo!ショッピング: https://store.shopping.yahoo.co.jp/back/21804.html （旧仕様と思われる値）

## 未モデル化

- 背面のマグネット、付属フック、粉体塗装の厚み
- 材質（SolidCraft 上の質量表示は実物と異なる）
