// 光 PBST-2 で壁に留める板の例
// hikari_pbst2 ライブラリの使用例: 板の裏に止め具を埋めるポケットとビスの通し穴を掘る
//
// 外形: 80mm x 50mm x 17mm（幅 x 高さ x 厚さ、壁に当たる裏面が Z = 0）
// 使用止め具: 光 パンチングボード 石膏ボード用止め具セット PBST-2 x2（付属のビス 4.3x16mm で留める）
// 依存: hikari_pbst2.scad
//
// ビルド:
//   openscad -o pbst2_plate.stl -D 'show_anchors=false' pbst2_plate.scad

use <../hikari_pbst2.scad>

/* [表示設定] */
show_anchors = true;       // フィットチェック用の止め具とビス（印刷対象外）

/* [寸法] */
plate_w = 80;              // 板の幅
plate_h = 50;              // 板の高さ
front_t = 5;               // ポケットの手前の厚さ（ビス 16mm のうち 16 - front_t が止め具にかかる）
anchor_pitch = 44;         // 止め具の間隔
pocket_clearance = 0.5;    // ポケットの片側のすき間（止め具は手で壁に留めるので位置の誤差を見込む）

// =============================================================================
// 一般パラメータ
// =============================================================================
plate_t = pbst2_height() + front_t;
anchors = [[-anchor_pitch / 2, 0], [anchor_pitch / 2, 0]];
echo(plate_t = plate_t, pocket_w = pbst2_pocket_w(pocket_clearance),
     screw_engagement = pbst2_screw_engagement(front_t));
assert(anchor_pitch >= pbst2_pocket_w(pocket_clearance) + 3, "ポケットの間の壁が薄い");

// 止め具の位置に子要素を配置（ライブラリの座標系: Z = 0 が壁の表面、+Z が部屋側）
module at_anchors() {
    for (a = anchors) translate([a[0], a[1], 0]) children();
}

module plate() {
    difference() {
        translate([-plate_w / 2, -plate_h / 2, 0]) cube([plate_w, plate_h, plate_t]);
        at_anchors() {
            pbst2_pocket(clearance = pocket_clearance);
            pbst2_screw_hole(board_t = front_t, z0 = pbst2_height());
        }
    }
}

// =============================================================================
// 組み立て
// =============================================================================
color("lightsteelblue") plate();
if (show_anchors)
    at_anchors() {
        pbst2_block();
        pbst2_screw(plate_t);
    }
