// 光 パンチングボード 石膏ボード用止め具セット PBST-2 ライブラリ
// 石膏ボードの壁に細い石膏クギで留める止め具（スペーサーブロック）に、板をビスで固定する。
// クギの抜き跡が目立たない。フィットチェック用モデルと、板側の穴・ポケットを提供
//
// 外形: 25.4mm x 25.4mm x 12mm（ブロック 1 個、パッケージ表記「本体：約25.4×25.4×12mm」）+ 2 辺にツメ（1.9mm）
// 使用パーツ（1 組）: 本体（ABS）x1、ワッシャー・キャップ（PP）、石膏クギ（ステンレス）x4、ビス 4.3x16mm x1
// 依存: なし
//
// 寸法の出典:
//   本体寸法: パッケージ表記（販売店の商品写真）。対応穴「5φ-25P / 8φ-30P」、ビス 4.3x16mm は販売店の商品説明
//   耐荷重: 販売店の表記で「20」（単位欄 N/kgf）、石膏ボードに 4 個使用時の総耐荷重 約 20kg。
//   パンチングボードには 6〜8 個の使用を推奨（販売店の商品説明）
//   形状: メーカーの商品写真（販売店に掲載。寸法の入った図は見つからなかった）から読み取った。
//     角の丸い正方形のブロックで、前面（板が当たる面）は 4 つの区画が風車状に並ぶ（pbst2_block のコメント）。
//     中央にビス穴の付いた丸いボス、各区画の斜面にクギ穴がある（クギは斜面から斜めに壁へ差す）。
//     壁側の縁の 2 辺に小さな四角いツメ、残りの 2 辺にそれを受ける切り欠きがあり、ブロック同士をつなげる。
//   ツメの寸法・位置と前面の凹凸は写真からの推定（_tab 等）。ポケットはツメがどの向きでも入るよう、
//     外形 + ツメの出っ張り分の正方形で掘る（pbst2_pocket_w）
//
// 取り付け順（想定。パッケージの取り付け方法の図は細部が読めていない）:
//   1. 板の穴から壁に位置を写す 2. 止め具の中心を印に合わせ、石膏クギ 4 本で壁に留める
//   3. 板を当て、板の穴からビスで止め具の中央に留める 4. キャップを付ける
//
// 座標系: 原点 = 壁の表面上のブロック中心、+Z = 壁から離れる向き（ブロックは Z = 0〜12）
//
// 使用方法:
//   use <../hikari_pbst2/hikari_pbst2.scad>
//   pbst2_block();                          // フィットチェック用モデル
//   pbst2_pocket(clearance = 0.5);          // 板の裏にブロックを埋めるポケット（Z = 0 が壁の表面）
//   pbst2_screw_hole(board_t = 5, z0 = 12); // ビスの通し穴

_size = [25.4, 25.4, 12];
// ツメ（推定）: [幅, 外形からの出っ張り, 壁の表面からの高さ]。+X と -Y の辺の中央、-X と +Y の辺に切り欠き
// 以下は商品写真からの推定（寸法の入った図は無い）。ツメの先端の幅と出っ張りは段階試験片で確かめた:
// T 字の溝に嵌ったのは先端の幅 5.2〜5.4、出っ張り 2.0（実物はもう少し小さい）、根元の幅 3.4（一番狭い溝）。
// 刷った溝は 0.1〜0.2mm 狭くなりがちなので 5.2 / 1.9 / 3.3
// ツメ: [先端の幅, 外形からの出っ張り, 壁の表面からの高さ]。+X と -Y の辺の中央、壁側の縁。
// 上から見て T 字形（根元が細く先端が広い）
_tab = [5.2, 1.9, 3.5];
_tab_neck_w = 3.3;       // ツメの根元の幅（段階試験片の一番狭い 3.4 の溝に嵌った。それより細い可能性もある）
_tab_head_t = 0.8;       // ツメの先端の広い部分の厚さ
// 切り欠き（ツメの受け）: [幅, 奥行き, 高さ]。-X と +Y の辺の中央、壁側の縁で下に開く
// 奥行きは段階試験片で決めた: 根元だけ伸ばした T 字のツメ（片側 0.1 細く）を切り欠きに差すと、出っ張り 2.1 が
// ぴったり、2.4 は少し隙間。ブロック自身のツメ（1.9）より奥まで入る。実物の切り欠きも T 字（入口の縁がツメの
// 先端を引っかける）だが、縁の厚さと入口の幅は測っていないので、ここでは外形の四角で表す
_notch = [5.6, 2.2, 4];
_corner_r = 2;           // 外形の角の丸み
_boss_d = 9;             // 前面中央のボス（ビス穴の周り）。上面が Z = 12（区画より少し高い）
_plateau_h = 11.5;       // 各区画の中心での高さ（ボスより 0.5mm 低い）
_slope_low_h = 6;        // 各区画の斜面の外の辺での高さ
// 各区画の高い側の境目の、外の端での高さ。写真に重ねると 4 区画のうち 3 つは _plateau_h のまま（境目に沿って
// 下がらない）で合う。1 つ（上から見て右上、+X+Y）だけ奥の角が約 8.7mm に見えるが、写真がぼやけていて
// 面取りとも区別できないので、対称な形にしている
_edge_end_h = 11.5;
_far_corner_h = 6;       // 各区画の外の角の高さ
_nail_hole_d = 1.3;      // クギ穴
_screw_d = 4.3;
_screw_len = 16;

function pbst2_size() = _size;
function pbst2_height() = _size[2];
function pbst2_screw_d() = _screw_d;
function pbst2_screw_len() = _screw_len;
// ビスがブロックにかかる長さ（板厚 board_t のとき）
function pbst2_screw_engagement(board_t) = _screw_len - board_t;
function pbst2_tab() = _tab;
// ツメを含む外形（どの向きでも入るように、4 辺とも出っ張りがあるとした正方形の一辺）
function pbst2_envelope() = _size[0] + _tab[1] * 2;
// ポケットの一辺（clearance: 片側のすき間）
function pbst2_pocket_w(clearance = 0.5) = pbst2_envelope() + clearance * 2;

// フィットチェック用モデル（印刷対象外）。前面の凹凸、ツメ、切り欠きは商品写真からの推定
// 前面は 4 つの区画が風車状に並ぶ。区画 0 は [0, hw] x [0, hw] で、中心側の境目（x = 0）が一番高く（_plateau_h）、
// +X の辺へ斜面で下がる（4 隅の高さで上面を決める）。これを 90° ずつ回した 4 つで、区画ごとに下がる向きが回るので
// 境目は段差になる（境目は中心線を通る）。高さは商品写真にカメラを合わせてモデルを重ねて読んだ。クギ穴は斜面に垂直
module pbst2_block() {
    w = _size[0];
    h = _size[2];
    hw = w / 2;
    slope_a = atan((_plateau_h - _slope_low_h) / hw);
    nail_x = hw / 2;
    // クギ穴の位置での上面の高さ（4 隅の高さの双線形補間で近似）
    fx = nail_x / hw;
    fy = 0.5;
    nail_z = (1 - fx) * (1 - fy) * _plateau_h + fx * (1 - fy) * _slope_low_h
             + fx * fy * _far_corner_h + (1 - fx) * fy * _edge_end_h;
    color("white")
        difference() {
            union() {
                intersection() {
                    // 外形（角を丸めた正方形）
                    translate([0, 0, -1])
                        linear_extrude(h + 2)
                            offset(r = _corner_r) offset(delta = -_corner_r) square(w, center = true);
                    union() {
                        // 区画 k: [0, hw] x [0, hw] を 90k 回したもの。+X 側へ下がる断面を Y に押し出す。
                        // 上から見て、+X+Y の区画は +X の辺へ、+X-Y の区画は -Y の辺へ下がる（写真 2 枚の
                        // ツメ・切り欠きの位置と見え方から判断）
                        // 羽根 0 の上面: 角 (0,0) = _plateau_h、(hw,0) = _slope_low_h、(0,hw) = _edge_end_h、
                        // (hw,hw) = _far_corner_h を 2 枚の三角形で結ぶ（+X へも +Y へも下がる）
                        for (k = [0:3])
                            rotate([0, 0, 90 * k])
                                polyhedron(
                                    points = [[0, 0, 0], [hw, 0, 0], [hw, hw, 0], [0, hw, 0],
                                              [0, 0, _plateau_h], [hw, 0, _slope_low_h],
                                              [hw, hw, _far_corner_h], [0, hw, _edge_end_h]],
                                    faces = [[0, 1, 2, 3], [4, 7, 6], [4, 6, 5],
                                             [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]);
                        cylinder(d = _boss_d, h = h, $fn = 32);
                    }
                }
                // ツメ（+X と -Y の辺）: T 字形
                for (r = [0, -90])
                    rotate([0, 0, r]) {
                        translate([hw - 0.1, -_tab_neck_w / 2, 0]) cube([_tab[1] + 0.1, _tab_neck_w, _tab[2]]);
                        translate([hw + _tab[1] - _tab_head_t, -_tab[0] / 2, 0]) cube([_tab_head_t, _tab[0], _tab[2]]);
                    }
            }
            // 切り欠き（-X と +Y の辺）
            for (r = [180, 90])
                rotate([0, 0, r])
                    translate([hw - _notch[1], -_notch[0] / 2, -0.1])
                        cube([_notch[1] + 0.1, _notch[0], _notch[2] + 0.1]);
            // ビス穴
            translate([0, 0, -0.1])
                cylinder(d = 3.5, h = h + 0.2, $fn = 16);
            // クギ穴（各区画の斜面の中ほど、斜面に垂直）
            for (k = [0:3])
                rotate([0, 0, 90 * k])
                    translate([nail_x, hw / 2, nail_z]) rotate([0, slope_a, 0])
                        cylinder(d = _nail_hole_d, h = 30, center = true, $fn = 12);
        }
}

// ビス（フィットチェック用）。z0 = 板の表面（頭の座面）、ビスは -Z 向きに入る
module pbst2_screw(z0) {
    color("silver") {
        translate([0, 0, z0 - _screw_len])
            cylinder(d = _screw_d, h = _screw_len, $fn = 16);
        translate([0, 0, z0])
            cylinder(d = 8, h = 3, $fn = 24);
    }
}

// 板の裏にブロックを埋めるポケット（Z = 0〜depth、少し手前から）
//   clearance: 片側のすき間。ブロックは手で壁に留めるので位置の誤差を見込む
//   ツメがどの辺に来てもよいように、一辺は pbst2_pocket_w（外形 + 両側のツメの出っ張り + すき間）
module pbst2_pocket(clearance = 0.5, depth = undef) {
    d = is_undef(depth) ? _size[2] + 0.2 : depth;
    w = pbst2_pocket_w(clearance);
    translate([-w / 2, -w / 2, -0.1])
        cube([w, w, d + 0.1]);
}

// ビスの通し穴（Z = z0 から board_t、前後に 0.1 延長）
//   d: 穴径。パンチングボードの対応穴は 5mm（ワッシャーとキャップはこの穴に合わせてある）
module pbst2_screw_hole(board_t, z0 = 12, d = 5) {
    translate([0, 0, z0 - 0.1])
        cylinder(d = d, h = board_t + 0.2, $fn = 24);
}

// ツメでつないだブロック同士の中心間隔（側面どうしが接する）
function pbst2_join_pitch() = _size[0];

// ツメの位置に子要素を配置: 2 つのツメ（+X と -Y の辺の中央、壁の表面）に、+X がブロックの外向きになるよう回して置く
module pbst2_at_tabs() {
    for (r = [0, -90])
        rotate([0, 0, r]) translate([_size[0] / 2, 0, 0]) children();
}

// 切り欠きの位置に子要素を配置: 2 つの切り欠き（-X と +Y の辺の中央、壁の表面）に、+X がブロックの外向きになるよう回して置く
module pbst2_at_notches() {
    for (r = [180, 90])
        rotate([0, 0, r]) translate([_size[0] / 2, 0, 0]) children();
}

// ブロックの切り欠きに差し込む T 字のツメ（ブロック同士をつなぐツメの根元を伸ばし、clearance だけ細くしたもの）
//   原点 = ツメを付ける部品の面の、ツメの中心線と壁の表面の交点。部品は X > 0 にあり、ツメは -X へ出る。
//   pbst2_at_notches() の位置に置くと、ブロックの切り欠きに入る向きになる。
//   切り欠きは壁側（下）にだけ開くので、ツメの付いた部品を先に壁に当て、ブロックを上からかぶせて嵌める。
//   ブロックを壁に留めた後からかぶせる部品（ポケットに埋める板など）には使えない（受けの pbst2_tab_slot は使える）
//   幅・高さはブロックのツメと同じ。出っ張りは切り欠きの奥行き（_notch[1]）に合わせる（ブロックのツメより長い）
//   clearance: 片側のすき間（幅・出っ張り・高さを細くする）
module pbst2_tab(clearance = 0.1) {
    p = _notch[1] - clearance;
    h = _tab[2] - clearance;
    mirror([1, 0, 0]) {
        translate([-0.1, -(_tab_neck_w / 2 - clearance), 0])
            cube([p + 0.1, _tab_neck_w - clearance * 2, h]);
        translate([p - _tab_head_t, -(_tab[0] / 2 - clearance), 0])
            cube([_tab_head_t, _tab[0] - clearance * 2, h]);
    }
}

// ツメが嵌る T 字の受け（隣のブロックの切り欠きと同じ役目）の切り抜き
//   原点 = 受ける側の面の、ツメの中心線と壁の表面の交点。ブロックは X < 0 にあり、ツメは +X へ出る。
//   受ける部品は X > 0 にあり、この形で切り抜く（手前の爪が先端を引っかけて、横に抜けなくなる）。
//   ツメに上（+Z）からかぶせて嵌める
//   clearance: 片側のすき間。既定 0.1 で、段階試験片で嵌った溝（空洞 5.4、出っ張り 2.0、開口 3.4〜）になる
//   lip: 手前の爪の厚さ（ツメの根元の長さより薄く。試験片で嵌ったのは 0.8）
//   h: 高さ（壁の表面から。既定はツメの高さ + 0.5、受ける部品を貫通させてもよい）
module pbst2_tab_slot(clearance = 0.1, lip = 0.8, h = undef) {
    hh = is_undef(h) ? _tab[2] + 0.5 : h;
    depth = _tab[1] + clearance;
    translate([0, 0, -0.1]) {
        // 根元が通る開口
        translate([-0.1, -(_tab_neck_w / 2 + clearance), 0])
            cube([lip + 0.2, _tab_neck_w + clearance * 2, hh + 0.1]);
        // 先端が入る空洞
        translate([lip, -(_tab[0] / 2 + clearance), 0])
            cube([depth - lip, _tab[0] + clearance * 2, hh + 0.1]);
    }
}

// ツメの受け付きのポケット: 本体の外形 + clearance の正方形に、2 つのツメの位置の T 字の受けを足したもの
//   板をブロックにかぶせるとツメが受けに嵌り、板の位置と向きがブロックで決まる（pbst2_pocket はどの向きでも入る代わりに
//   位置は決まらない）。ブロックはツメが +X と -Y に来る向きで置くこと
//   clearance: 本体の周りの片側のすき間。受けの手前の爪はブロックの側面から lip の厚さなので、
//   爪の残りは lip - clearance（既定で 0.6mm）
//   tab_clearance: 受けの片側のすき間（pbst2_tab_slot の clearance）
module pbst2_pocket_keyed(clearance = 0.2, tab_clearance = 0.1, lip = 0.8, depth = undef) {
    d = is_undef(depth) ? _size[2] + 0.2 : depth;
    assert(clearance < lip - 0.3, "本体のすき間が大きく、受けの爪が残らない");
    w = _size[0] + clearance * 2;
    translate([-w / 2, -w / 2, -0.1]) cube([w, w, d + 0.1]);
    pbst2_at_tabs() pbst2_tab_slot(clearance = tab_clearance, lip = lip, h = d);
}

// ツメでつないだ n 個のブロック（+X 向きに並べる。原点 = 1 個目の中心）を 1 つに埋める、受け付きのポケット
//   つないだブロック同士は位置が決まるので、1 枚の板に止め具を 2 個以上使っても受けで位置と向きを決められる
//   （別々に留めた止め具に受け付きのポケットを 2 つ使うと、止め具どうしの位置が合っていないとはまらない）。
//   受けは外に出ているツメ（各ブロックの -Y と、最後のブロックの +X）に付ける
//   join_play: つなぎ目の遊びの見込み（ツメの先端 5.2 が切り欠き 5.6 の中で横に ±0.2、出っ張り 1.9 が奥行き 2.2 の
//   中で 0.3 動く分から見込んだ値。つないだ 2 個に高さ 4mm の試験枠をかぶせて、入って位置が決まることを確認した）。
//   2 個目以降のブロックの受けのすき間と、ポケットの長さに足す
module pbst2_pocket_row_keyed(n = 2, clearance = 0.2, tab_clearance = 0.1, join_play = 0.3, lip = 0.8, depth = undef) {
    d = is_undef(depth) ? _size[2] + 0.2 : depth;
    assert(n >= 1);
    assert(clearance < lip - 0.3, "本体のすき間が大きく、受けの爪が残らない");
    hw = _size[0] / 2;
    x1 = (n - 1) * (pbst2_join_pitch() + join_play) + hw + clearance;
    translate([-hw - clearance, -hw - clearance, -0.1]) cube([x1 + hw + clearance, _size[1] + clearance * 2, d + 0.1]);
    for (i = [0:n - 1]) {
        tc = tab_clearance + (i > 0 ? join_play : 0);
        translate([i * pbst2_join_pitch(), 0, 0]) {
            rotate([0, 0, -90]) translate([hw, 0, 0]) pbst2_tab_slot(clearance = tc, lip = lip, h = d);
            if (i == n - 1) translate([hw, 0, 0]) pbst2_tab_slot(clearance = tc, lip = lip, h = d);
        }
    }
}

// スタンドアロン実行時のプレビュー
pbst2_block();
pbst2_screw(17);
