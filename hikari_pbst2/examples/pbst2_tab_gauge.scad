// 光 PBST-2 のツメの段階試験片
// hikari_pbst2 ライブラリの付属品: ツメ（ブロック同士をつなぐ T 字の突起）の幅と出っ張りを、
// 溝の寸法を段階的に変えた試験片を当てて決める（ツメは写真からの推定で、実物で確かめたい）
//
// 外形: 1 個 14mm x 10mm x 5mm、幅 5 個 + 出っ張り 6 個を 4mm 間隔で並べる（つながっていない）
// 使用パーツ: なし（PBST-2 のブロックに当てて使う）
// 依存: なし
//
// 使い方: ブロックを壁に当たる面を下にして机に置き、試験片も机に置いて、溝をツメに向けて横から押し当てる。
//   試験片の溝のある面がブロックの側面にぴったり当たれば、溝はツメより大きい。
//   W の列（溝の奥行きは十分）で当たる最小の幅がツメの先端の幅、
//   P の列（溝の幅は十分）で当たる最小の奥行きがツメの出っ張り
//
// 造形: 使うときの向きから上下を逆さにする（print_orientation = true）。溝は上に開くので、
//   ツメが当たる溝の縁に 1 層目の潰れが出ず、天井のブリッジも無い（サポートも要らない）。
//   数字は使うときの上面（造形ではベッド面）に入れる
//
// ビルド（2 色: 本体と数字。tools/slice.sh の COLORS で数字を別のフィラメントにする）:
//   openscad -D 'part="base"' -D print_orientation=true -o gauge_base.stl pbst2_tab_gauge.scad
//   openscad -D 'part="label"' -D print_orientation=true -o gauge_label.stl pbst2_tab_gauge.scad

/* [出力] */
part = "all";              // [all, base, label] 出力する部分
print_orientation = false; // 造形の向き（上下逆さ、底面 Z = 0）

/* [段階] */
widths = [4.6, 4.8, 5.0, 5.2, 5.4];        // W の列: 溝の幅（ツメの先端の幅、推定 4.8）
protrusions = [1.4, 1.6, 1.8, 2.0, 2.2, 2.4]; // P の列: 溝の奥行き（ツメの出っ張り、推定 1.9）
w_depth = 3;               // W の列の溝の奥行き（どの出っ張りより深く）
p_width = 6.5;             // P の列の溝の幅（どの先端の幅より広く）
slot_h = 3.5;              // 溝の高さ（机から。ツメの高さ推定 2.5 + 余裕）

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
// 試験片の一覧: [溝の幅, 溝の奥行き, ラベル]
pieces = concat(
    [for (w = widths) [w, w_depth, str("W", f1(w))]],
    [for (p = protrusions) [p_width, p, str("P", f1(p))]]);
cols = 4;
function piece_pos(i) = [(i % cols) * (piece[0] + gap), -floor(i / cols) * (piece[1] + gap), 0];

// =============================================================================
// モジュール
// =============================================================================
// 溝: 溝のある面（Y = 0）の中央、机側（Z = 0）から slot_h まで、手前と下に開く
module slot(w, d) {
    translate([piece[0] / 2 - w / 2, -0.1, -0.1])
        cube([w, d + 0.1, slot_h + 0.1]);
}

module label_shape(txt, h) {
    translate([piece[0] / 2, piece[1] * 0.62, piece[2] - label_depth])
        linear_extrude(h)
            text(txt, size = label_size, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
}

module gauge_base(w, d, txt) {
    difference() {
        cube(piece);
        slot(w, d);
        label_shape(txt, label_depth + 0.1);
    }
}

// =============================================================================
// 出力
// =============================================================================
// 造形の向き: X 軸まわりに 180° 回し、上面を Z = 0 に
module orient() {
    if (print_orientation) translate([0, 0, piece[2]]) rotate([180, 0, 0]) children();
    else children();
}

orient() for (i = [0:len(pieces) - 1])
    translate(piece_pos(i)) {
        pc = pieces[i];
        if (part == "all" || part == "base")
            color("royalblue") gauge_base(pc[0], pc[1], pc[2]);
        if (part == "all" || part == "label")
            color("black") label_shape(pc[2], label_depth);
    }
