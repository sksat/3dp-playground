// SteamVR Base Station 2.0 の照射範囲の比較（部屋のモデル）
// steamvr_base_station ライブラリの使用例: 壁掛け台（bs2_wall_mount.scad）で部屋の対角の 2 隅の天井近くに
// ベースステーションを付けたときに、プレイ空間のどこが 2 台から見えるかを tilt ごとに比べる
//
// 外形: 部屋 4000mm x 3500mm x 2400mm（compare = true で tilt_1〜tilt_4 の 4 部屋を横に並べる）
// 使用パーツ: なし（表示と計算だけ。印刷対象外）
// 依存: steamvr_base_station.scad
//       フィットチェック用モデル: vendor/IndexHardware（tools/setup_vendor.sh）
//
// 視野: Base Station 2.0 の公称 横 160° x 縦 115°。本体の座標で、正面（-Y）からの左右の角度（方位）が ±80°、
//   本体の水平面からの上下の角度（仰角）が ±57.5° の範囲を視野とする（方位・仰角の箱で近似。実物の境目の形や
//   距離による減衰、人や家具による遮りは入れていない）。視野の頂点は本体の外形の中心
// 置き方: 1 台目は奥の壁（Y = room_d）の左の隅、2 台目は手前の壁（Y = 0）の右の隅に、部屋の中心に対して
//   点対称に付ける。どちらも壁掛け台と同じ変換（pan で部屋の内側へ向け、tilt で下へ向ける）。
//   本体と壁の距離は壁掛け台の計算（背面の下端の壁に近い角から壁板の前面まで wall_gap、壁板の厚さ wall_t）に合わせる
// 色: プレイ空間の水平な断面（slice_zs の高さ）を、2 台の視野の端からの余裕の小さい方で塗り分ける。
//   緑 = good_margin 以上、黄緑 = edge_margin〜good_margin、黄 = 0〜edge_margin（2 台から見えるが端に近い）、
//   橙 = 1 台だけ、赤 = どちらからも見えない。
//   4m 四方程度の部屋なら、どの tilt でもほぼ全体が 2 台から見える（視野が広い）ので、差は視野の端からの
//   余裕（どれだけ内側で見えるか）に出る。プレイ空間を sample_step 間隔の点で数え、緑の割合と、
//   2 台のうち余裕の小さい方の角度の最小値を echo し、部屋の手前に書く
//
// ビルド（画像）:
//   openscad -o coverage.png --render --imgsize=1600,700 -D compare=true bs2_room_coverage.scad

use <../steamvr_base_station.scad>

/* [比較] */
compare = true;            // true: tilt_1〜tilt_4 の部屋を並べる、false: tilt の部屋 1 つ（視野も表示）
tilt_1 = 30;
tilt_2 = 35;
tilt_3 = 40;
tilt_4 = 45;
tilts = [tilt_1, tilt_2, tilt_3, tilt_4];

/* [ベースステーション] */
tilt = 45;                 // [0:5:60] compare = false のときの下向きの角度
pan = 45;                  // [0:5:45] 部屋の内側へ向ける角度（壁掛け台の pan）
station_z = 2200;          // 本体の中心の床からの高さ
corner_x = 150;            // 横の壁から本体の中心まで
fov_h = 160;               // 横の視野（公称）
fov_v = 115;               // 縦の視野（公称）
edge_margin = 10;          // 視野の端からこれだけ内側を「余裕あり」とする角度
good_margin = 20;          // 色分けでさらに一段上の余裕

/* [部屋] */
room_w = 4000;             // 幅（X）
room_d = 3500;             // 奥行き（Y）
room_h = 2400;             // 天井の高さ
play_margin = 500;         // 壁からプレイ空間までの距離
play_z0 = 100;             // プレイ空間の下端（コントローラーを床近くまで下げる）
play_z1 = 2100;            // プレイ空間の上端（手を上げた高さ）

/* [表示] */
show_fov = true;           // compare = false のとき、視野を半透明で表示
slice_z_1 = 100;           // 色分けする水平な断面の高さ（床近く・腰・頭）
slice_z_2 = 1000;
slice_z_3 = 1800;
slice_zs = [slice_z_1, slice_z_2, slice_z_3];
slice_t = 40;              // 断面の厚さ
label_font = "Noto Sans CJK JP";
sample_step = 200;         // 見える割合を数える点の間隔

// =============================================================================
// 一般パラメータ
// =============================================================================
wall_gap = 8;              // 壁掛け台と同じ
wall_t = 19;               // 壁掛け台の壁板の厚さ（ポケット 12mm + 手前 7mm）
bb = bs2_bbox();
body_w = bb[1][0] - bb[0][0];
center_local = [(bb[0][0] + bb[1][0]) / 2, (bb[0][1] + bb[1][1]) / 2, (bb[0][2] + bb[1][2]) / 2];
fov_range = norm([room_w, room_d, room_h]) * 1.2;  // 視野の表示の長さ（部屋で切る）

function rx(a, p) = [p[0], p[1] * cos(a) - p[2] * sin(a), p[1] * sin(a) + p[2] * cos(a)];
function ry(a, p) = [p[0] * cos(a) + p[2] * sin(a), p[1], -p[0] * sin(a) + p[2] * cos(a)];
function rz(a, p) = [p[0] * cos(a) - p[1] * sin(a), p[0] * sin(a) + p[1] * cos(a), p[2]];
// 本体の座標 → 壁掛け台の座標（壁は +Y、本体の原点 = 底面インサート）
function to_mount(t, p) = rz(pan, rx(t, p));
function from_mount(t, p) = rx(-t, rz(-pan, p));

// 1 台目の本体の原点（部屋の座標）: 壁の表面が Y = room_d、本体の中心の高さが station_z、横の壁から corner_x
function wall_back_y(t) =
    max([for (sx = [-1, 1]) to_mount(t, [sx * body_w / 2, bb[1][1], 0])[1]]) + wall_gap + wall_t;
function station_origin(t) =
    let(c = to_mount(t, center_local))
        [corner_x - c[0], room_d - wall_back_y(t), station_z - c[2]];
// 2 台目は部屋の中心まわりに 180° 回したもの
function station_room_rot(i) = i == 0 ? 0 : 180;
function station_pos(t, i) =
    let(o = station_origin(t))
        i == 0 ? o : [room_w - o[0], room_d - o[1], o[2]];

// 部屋の点 p の、i 台目の視野の端からの余裕（度。負なら視野の外）
function fov_margin(t, i, p) =
    let(q = from_mount(t, rz(-station_room_rot(i), p - station_pos(t, i))) - center_local,
        az = atan2(q[0], -q[1]),
        el = atan2(q[2], norm([q[0], q[1]])))
        min(fov_h / 2 - abs(az), fov_v / 2 - abs(el));

// プレイ空間の点（各軸 sample_step 間隔、端を含む）
function axis_pts(a, b) = let(n = max(1, round((b - a) / sample_step))) [for (k = [0:n]) a + (b - a) * k / n];
play_pts = [for (x = axis_pts(play_margin, room_w - play_margin), y = axis_pts(play_margin, room_d - play_margin),
                 z = axis_pts(play_z0, play_z1)) [x, y, z]];
// [2 台から余裕ありで見える割合, 2 台から見える割合, 1 台以上から見える割合（%）, 2 台の余裕の小さい方の最小値（度）]
function coverage(t) =
    let(m = [for (p = play_pts) [fov_margin(t, 0, p), fov_margin(t, 1, p)]],
        n = len(m))
        [100 * len([for (v = m) if (min(v) >= edge_margin) 1]) / n,
         100 * len([for (v = m) if (min(v) >= 0) 1]) / n,
         100 * len([for (v = m) if (max(v) >= 0) 1]) / n,
         min([for (v = m) min(v)])];

// =============================================================================
// モジュール
// =============================================================================
// 視野（本体の座標）: 頂点を本体の中心に置き、方位・仰角の格子で遠い面を作る。
// shrink: 視野の端から内側へ狭める角度（余裕ありの範囲）
module fov_local(shrink = 0) {
    h = fov_h - shrink * 2;
    v = fov_v - shrink * 2;
    na = 16; ne = 12;
    dir = function(a, e) [sin(a) * cos(e), -cos(a) * cos(e), sin(e)];
    far = [for (i = [0:na], j = [0:ne])
        center_local + fov_range * dir(-h / 2 + h * i / na, -v / 2 + v * j / ne)];
    idx = function(i, j) 1 + i * (ne + 1) + j;
    polyhedron(
        points = concat([center_local], far),
        faces = concat(
            [for (i = [0:na - 1], j = [0:ne - 1]) [idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)]],
            [for (i = [0:na - 1]) [0, idx(i, 0), idx(i + 1, 0)]],
            [for (i = [0:na - 1]) [0, idx(i + 1, ne), idx(i, ne)]],
            [for (j = [0:ne - 1]) [0, idx(0, j + 1), idx(0, j)]],
            [for (j = [0:ne - 1]) [0, idx(na, j), idx(na, j + 1)]]));
}

module at_station(t, i) {
    translate(station_pos(t, i)) rotate([0, 0, station_room_rot(i)]) rotate([0, 0, pan]) rotate([t, 0, 0])
        children();
}

module fov(t, i, shrink = 0) at_station(t, i) fov_local(shrink);

module play_box() {
    translate([play_margin, play_margin, play_z0])
        cube([room_w - play_margin * 2, room_d - play_margin * 2, play_z1 - play_z0]);
}

// 部屋の枠線（12 本の稜）
module room_frame(w = 15) {
    for (y = [0, room_d], z = [0, room_h]) translate([0, y - w / 2, z - w / 2]) cube([room_w, w, w]);
    for (x = [0, room_w], z = [0, room_h]) translate([x - w / 2, 0, z - w / 2]) cube([w, room_d, w]);
    for (x = [0, room_w], y = [0, room_d]) translate([x - w / 2, y - w / 2, 0]) cube([w, w, room_h]);
}

// プレイ空間の高さ z の水平な断面
module slab(z) {
    translate([play_margin, play_margin, z - slice_t / 2])
        cube([room_w - play_margin * 2, room_d - play_margin * 2, slice_t]);
}

// 2 台とも視野の端から m 以上内側の範囲
module both(t, m = 0) intersection() { fov(t, 0, m); fov(t, 1, m); }

// 1 部屋分: 床、枠線、本体、プレイ空間の断面の色分け
module room(t, fov_vis = false) {
    color("tan", 0.4) translate([0, 0, -20]) cube([room_w, room_d, 20]);
    color("gray") room_frame();
    for (i = [0, 1]) at_station(t, i) color("dimgray") bs2_envelope();
    for (z = slice_zs) {
        color("forestgreen") intersection() { slab(z); both(t, good_margin); }
        color("yellowgreen") difference() { intersection() { slab(z); both(t, edge_margin); } both(t, good_margin); }
        color("gold") difference() { intersection() { slab(z); both(t); } both(t, edge_margin); }
        color("orange") difference() { intersection() { slab(z); union() { fov(t, 0); fov(t, 1); } } both(t); }
        color("red") difference() { slab(z); fov(t, 0); fov(t, 1); }
    }
    if (fov_vis)
        for (i = [0, 1])
            %intersection() { fov(t, i); cube([room_w, room_d, room_h]); }
    // 見える割合（プレイ空間の全体の点で数える）
    cv = coverage(t);
    echo(tilt = t, both_with_margin_pct = cv[0], both_pct = cv[1], any_pct = cv[2], min_margin_deg = cv[3]);
    color("black") translate([0, -500, 0])
        linear_extrude(1) {
            text(str("tilt ", t, "°"), size = 220, font = label_font);
            translate([0, -380]) text(str("余裕", edge_margin, "°以上で2台: ", round(cv[0]), "%"), size = 150, font = label_font);
            translate([0, -650]) text(str("最小の余裕: ", round(cv[3] * 10) / 10, "°"), size = 150, font = label_font);
        }
}

// =============================================================================
// 組み立て
// =============================================================================
if (compare)
    for (k = [0:len(tilts) - 1])
        translate([k * (room_w + 1000), 0, 0]) room(tilts[k]);
else
    room(tilt, show_fov);
