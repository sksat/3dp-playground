// 光 PBST-2 のツメの段階試験片
// hikari_pbst2 ライブラリの付属品: ツメ（ブロック同士をつなぐ T 字の突起）が嵌る T 字の溝を、
// 寸法を段階的に変えて並べた試験片。ツメの寸法は写真からの推定なので、実物を嵌めて決める
//
// 外形: 1 個 14mm x 10mm x 5mm、11 個を 4mm 間隔で並べる（つながっていない）
// 使用パーツ: なし（PBST-2 のブロックのツメに嵌めて使う）
// 依存: なし
//
// 溝の形（上から見て）: 溝のある面（Y = 0）に根元が通る開口（幅 neck、壁の厚さ wall）、
//   その奥に先端が入る空洞（幅 head、奥行き head_t）。上下に貫通し、溝のある面に開く
//   （ツメの高さが写真から決めきれないので、高さには関係しないようにしてある）。
//   隣のブロックの切り欠きと同じく、ツメに上からかぶせると先端が空洞に入って横に抜けなくなる
//
// 使い方: ブロックを壁に当たる面を下にして机に置き、試験片を溝を下にしてツメに上からかぶせる。
//   試験片が机まで下りて、溝のある面がブロックの側面にぴったり当たれば嵌っている。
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
necks = [3.2, 3.5, 3.8];            // N の列: 開口の幅（ツメの根元の幅、写真では読めない）

/* [余裕を持たせる寸法] */
wall = 0.8;                // 開口の壁の厚さ（根元の長さ、推定 1.0 より薄く。2 周で刷れる厚さ）
head_free = 6.2;           // H 以外の列の空洞の幅（どの先端より広く）
head_t_free = 2.0;         // H と N の列の空洞の奥行き（wall と足してどの出っ張りより深く）
neck_free = 4.2;           // N 以外の列の開口の幅（どの根元より広く、空洞より狭く）

/* [寸法] */
piece = [14, 10, 5];       // 試験片 1 個: [溝のある面の長さ, 奥行き, 高さ]
gap = 4;                   // 試験片の間隔
label_size = 3.2;          // 数字の大きさ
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
cols = 4;
function piece_pos(i) = [(i % cols) * (piece[0] + gap), -floor(i / cols) * (piece[1] + gap), 0];

// =============================================================================
// モジュール
// =============================================================================
// T 字の溝: 溝のある面（Y = 0）の中央、上下に貫通
module t_slot(neck, head, head_t) {
    translate([piece[0] / 2, 0, -0.1]) {
        translate([-neck / 2, -0.1, 0]) cube([neck, wall + 0.2, piece[2] + 0.2]);
        translate([-head / 2, wall, 0]) cube([head, head_t, piece[2] + 0.2]);
    }
}

module label_shape(txt, h) {
    translate([piece[0] / 2, piece[1] * 0.68, piece[2] - label_depth])
        linear_extrude(h)
            text(txt, size = label_size, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
}

module gauge_base(pc) {
    difference() {
        cube(piece);
        t_slot(pc[0], pc[1], pc[2]);
        label_shape(pc[3], label_depth + 0.1);
    }
}

// 造形の向き: X 軸まわりに 180° 回し、上面を Z = 0 に
module orient() {
    if (print_orientation) translate([0, 0, piece[2]]) rotate([180, 0, 0]) children();
    else children();
}

// =============================================================================
// 出力
// =============================================================================
for (pc = pieces) assert(pc[0] < pc[1] - 0.6, "開口が空洞より広い");
orient() for (i = [0:len(pieces) - 1])
    translate(piece_pos(i)) {
        if (part == "all" || part == "base")
            color("royalblue") gauge_base(pieces[i]);
        if (part == "all" || part == "label")
            color("black") label_shape(pieces[i][3], label_depth);
    }
