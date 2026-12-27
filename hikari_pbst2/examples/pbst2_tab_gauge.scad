// 光 PBST-2 のツメの段階試験片
// hikari_pbst2 ライブラリの付属品: ツメ（ブロック同士をつなぐ T 字の突起）が嵌る T 字の溝を、
// 寸法を段階的に変えて並べた試験片。ツメの寸法は写真からの推定なので、実物を嵌めて決める
//
// 外形: 72mm x 18mm x 5mm の棒 1 本。手前の辺に H と N の溝 7 つ、奥の辺に P の溝 4 つ
// 使用パーツ: なし（PBST-2 のブロックのツメに嵌めて使う）
// 依存: なし
//
// 溝の形（上から見て）: 溝のある面（Y = 0）に根元が通る開口（幅 neck、壁の厚さ wall）、
//   その奥に先端が入る空洞（幅 head、奥行き head_t）。上下に貫通し、溝のある面に開く
//   （ツメの高さが写真から決めきれないので、高さには関係しないようにしてある）。
//   隣のブロックの切り欠きと同じく、ツメに上からかぶせると先端が空洞に入って横に抜けなくなる
//
// 使い方: ブロックを壁に当たる面を下にして机に置き、棒の溝の 1 つをツメに上からかぶせる。
//   棒が机まで下りて、溝のある辺がブロックの側面にぴったり当たれば嵌っている。数字は各溝のすぐ横
//   H の列（空洞の幅を変える）で嵌る最小がツメの先端の幅、
//   P の列（壁 + 空洞の奥行きを変える）で嵌る最小がツメの出っ張り、
//   N の列（開口の幅を変える）で嵌る最小がツメの根元の幅。それぞれ他の寸法は余裕を持たせてある
//
// 段階は商品写真の輝度の縁から読んだ寸法の前後に絞った（2 個のブロックで、先端の幅 5.1〜5.5、
//   出っ張り 1.9〜2.4）。根元の幅は写真では読めなかった
//
// 造形: 使うときの向きから上下を逆さにする（print_orientation = true）。ツメが当たるのは机側の縁なので、
//   そこを 1 層目の潰れから離す。数字は使うときの上面（造形ではベッド面）に入れる
//
// ビルド（2 色: 本体と数字。tools/slice.sh の COLORS で数字を別のフィラメントにする）:
//   openscad -D 'part="base"' -D print_orientation=true -o gauge_base.stl pbst2_tab_gauge.scad
//   openscad -D 'part="label"' -D print_orientation=true -o gauge_label.stl pbst2_tab_gauge.scad

/* [出力] */
part = "all";              // [all, base, label] 出力する部分
print_orientation = false; // 造形の向き（上下逆さ、底面 Z = 0）

/* [段階] */
heads = [5.0, 5.2, 5.4, 5.6];       // H の列: 空洞の幅（ツメの先端の幅、写真から 5.1〜5.5）
protrusions = [2.0, 2.2, 2.4, 2.6]; // P の列: 壁 + 空洞の奥行き（ツメの出っ張り、写真から 1.9〜2.4）
necks = [3.4, 3.7, 4.0];            // N の列: 開口の幅（ツメの根元の幅、写真の上面の幅から 3.8〜4.1 とも読めるが不確か）

/* [余裕を持たせる寸法] */
wall = 0.8;                // 開口の壁の厚さ（根元の長さ、推定 1.0 より薄く。2 周で刷れる厚さ）
head_free = 6.2;           // H 以外の列の空洞の幅（どの先端より広く）
head_t_free = 2.0;         // H と N の列の空洞の奥行き（wall と足してどの出っ張りより深く）
neck_free = 4.0;           // N 以外の列の開口の幅（N の最大と同じ。H の列の爪の幅 = (先端 - これ) / 2 を 0.5mm 以上にする）

/* [寸法] */
bar_d = 18;                // 棒の奥行き（溝のある 2 辺の間）
bar_h = 5;                 // 棒の高さ
pitch = 10;                // 溝の間隔
end_margin = 6;            // 棒の端から最初の溝の中心まで
label_size = 2.6;          // 数字の大きさ
label_depth = 0.6;         // 数字の深さ（3 層）

// =============================================================================
// 一般パラメータ
// =============================================================================
// 小数 1 桁の文字列（str(5.0) は "5" になるので）
function f1(v) = let(t = round(v * 10)) str(floor(t / 10), ".", t % 10);
// 試験片の一覧: [開口の幅, 空洞の幅, 空洞の奥行き, ラベル]
pieces = concat(
    [for (h = heads) [neck_free, h, head_t_free, str("H", f1(h))]],
    [for (p = protrusions) [neck_free, head_free, p - wall, str("P", f1(p))]],
    [for (n = necks) [n, head_free, head_t_free, str("N", f1(n))]]);
// 溝の配置: 手前の辺（Y = 0）に H と N、奥の辺（Y = bar_d）に P
front = concat([for (i = [0:len(heads) - 1]) i], [for (i = [0:len(necks) - 1]) len(heads) + len(protrusions) + i]);
back = [for (i = [0:len(protrusions) - 1]) len(heads) + i];
bar_l = end_margin * 2 + pitch * (max(len(front), len(back)) - 1);

// =============================================================================
// モジュール
// =============================================================================
// T 字の溝: 原点が溝のある辺の上の溝の中心、+Y が棒の内側。上下に貫通
module t_slot(neck, head, head_t) {
    translate([0, 0, -0.1]) {
        translate([-neck / 2, -0.1, 0]) cube([neck, wall + 0.2, bar_h + 0.2]);
        translate([-head / 2, wall, 0]) cube([head, head_t, bar_h + 0.2]);
    }
}

// 溝 k 番目の位置（手前の辺: 向きそのまま、奥の辺: 180° 回して内側を -Y に）。数字は溝の内側に
module at_slots(list, side) {
    for (k = [0:len(list) - 1])
        translate([end_margin + pitch * k, side == 0 ? 0 : bar_d, 0])
            rotate([0, 0, side == 0 ? 0 : 180])
                children(0, $pc = pieces[list[k]]);
}

module label_shape(txt, h, side) {
    // 数字は溝の内側 5.5mm（溝の奥 2.8mm より内側）に、使う向きで上から読める向きで
    translate([0, 5.5, bar_h - label_depth])
        rotate([0, 0, side == 0 ? 0 : 180])
            linear_extrude(h)
                text(txt, size = label_size, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
}

module gauge_base() {
    difference() {
        cube([bar_l, bar_d, bar_h]);
        for (side = [0, 1]) at_slots(side == 0 ? front : back, side) {
            t_slot($pc[0], $pc[1], $pc[2]);
            label_shape($pc[3], label_depth + 0.1, side);
        }
    }
}

module gauge_label() {
    for (side = [0, 1]) at_slots(side == 0 ? front : back, side)
        label_shape($pc[3], label_depth, side);
}

// 造形の向き: X 軸まわりに 180° 回し、上面を Z = 0 に
module orient() {
    if (print_orientation) translate([0, 0, bar_h]) rotate([180, 0, 0]) children();
    else children();
}

// =============================================================================
// 出力
// =============================================================================
for (pc = pieces) assert(pc[1] - pc[0] >= 1, "爪が細すぎる（空洞と開口の差を 1mm 以上に）");
orient() {
    if (part == "all" || part == "base")
        color("royalblue") gauge_base();
    if (part == "all" || part == "label")
        color("black") gauge_label();
}
