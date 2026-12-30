// 光 PBST-2 のツメ・切り欠きでつなぐ小片
// hikari_pbst2 ライブラリの使用例: kind = "slot" は pbst2_tab_slot() で T 字の受けを掘った小片で、ブロックのツメに
// 上からかぶせて嵌める。kind = "tab" は pbst2_tab() のツメを付けた小片で、壁に当てた小片にブロックを上からかぶせ、
// ブロックの切り欠きに嵌める
//
// 外形: 14mm x 10mm x 5mm
// 使用パーツ: なし（PBST-2 のブロックに嵌めて使う）
// 依存: hikari_pbst2.scad
//
// 造形: slot は上下を逆さにする（print_orientation = true）。受けは上に開くので、ツメが当たる受けの縁（机側）に
//   1 層目の潰れが出ず、サポートも要らない。tab はそのまま（ツメは壁側の面に付いていて、ベッドに載る）
//
// ビルド:
//   openscad -D print_orientation=true -D show_block=false -o pbst2_tab_clip.stl pbst2_tab_clip.scad
//   openscad -D 'kind="tab"' -D print_orientation=true -D show_block=false -o pbst2_tab_plug.stl pbst2_tab_clip.scad

use <../hikari_pbst2.scad>

/* [種類] */
kind = "slot";             // [slot, tab] slot: ツメに嵌る受け、tab: 切り欠きに差すツメ

/* [表示設定] */
show_block = true;         // フィットチェック用のブロック（印刷対象外）
print_orientation = false; // 造形の向き（上下逆さ、底面 Z = 0）

/* [寸法] */
clip = [10, 14, 5];        // 小片: [ブロックから離れる向き, 受けのある面の長さ, 高さ]
clearance = 0.1;           // 受けの片側のすき間

// =============================================================================
// モジュール
// =============================================================================
// 小片: 原点がブロックに向く面（X = 0）の中央、壁の表面（Z = 0）
module tab_clip() {
    if (kind == "slot")
        difference() {
            translate([0, -clip[1] / 2, 0]) cube(clip);
            pbst2_tab_slot(clearance = clearance, h = clip[2] + 0.2);  // 受けは貫通させる
        }
    else
        union() {
            translate([0, -clip[1] / 2, 0]) cube(clip);
            pbst2_tab(clearance = clearance);
        }
}

// =============================================================================
// 組み立て
// =============================================================================
if (print_orientation) {
    if (kind == "slot") translate([0, 0, clip[2]]) rotate([180, 0, 0]) color("royalblue") tab_clip();
    else color("royalblue") tab_clip();
} else {
    // slot: ブロックの +X のツメに嵌めた位置、tab: -X の切り欠きに差した位置（どちらも +X がブロックの外向きの座標）
    if (kind == "slot") translate([pbst2_size()[0] / 2, 0, 0]) color("royalblue") tab_clip();
    else rotate([0, 0, 180]) translate([pbst2_size()[0] / 2, 0, 0]) color("royalblue") tab_clip();
    if (show_block) pbst2_block();
}
