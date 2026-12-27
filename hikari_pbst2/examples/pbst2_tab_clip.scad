// 光 PBST-2 のツメに嵌る小片
// hikari_pbst2 ライブラリの使用例: pbst2_tab_slot() で T 字の受けを掘った小片。ブロックのツメに上からかぶせて嵌める
//
// 外形: 14mm x 10mm x 5mm
// 使用パーツ: なし（PBST-2 のブロックに嵌めて使う）
// 依存: hikari_pbst2.scad
//
// 造形: 上下を逆さにする（print_orientation = true）。受けは上に開くので、ツメが当たる受けの縁（机側）に
//   1 層目の潰れが出ず、サポートも要らない
//
// ビルド:
//   openscad -D print_orientation=true -D show_block=false -o pbst2_tab_clip.stl pbst2_tab_clip.scad

use <../hikari_pbst2.scad>

/* [表示設定] */
show_block = true;         // フィットチェック用のブロック（印刷対象外）
print_orientation = false; // 造形の向き（上下逆さ、底面 Z = 0）

/* [寸法] */
clip = [10, 14, 5];        // 小片: [ブロックから離れる向き, 受けのある面の長さ, 高さ]
clearance = 0.1;           // 受けの片側のすき間

// =============================================================================
// モジュール
// =============================================================================
// 小片: 原点が受ける面（X = 0）の中央、壁の表面（Z = 0）。受けは貫通させる
module tab_clip() {
    difference() {
        translate([0, -clip[1] / 2, 0]) cube(clip);
        pbst2_tab_slot(clearance = clearance, h = clip[2] + 0.2);
    }
}

// =============================================================================
// 組み立て
// =============================================================================
if (print_orientation) {
    translate([0, 0, clip[2]]) rotate([180, 0, 0]) color("royalblue") tab_clip();
} else {
    // ブロックの +X のツメに嵌めた位置
    translate([pbst2_size()[0] / 2, 0, 0]) color("royalblue") tab_clip();
    if (show_block) pbst2_block();
}
