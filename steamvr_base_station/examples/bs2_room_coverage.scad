// SteamVR Base Station 2.0 の照射範囲の比較（部屋のモデル）
// steamvr_base_station ライブラリの使用例: 壁掛け台（bs2_wall_mount.scad）で部屋の角の天井近くに 1 台付けたときに、
// 視野が部屋のどこに届くかを tilt ごとに比べる
//
// 外形: 部屋 4000mm x 3500mm x 2400mm（compare = true で tilt_1〜tilt_4 の 4 部屋を横に並べる）
// 使用パーツ: なし（表示と計算だけ。印刷対象外）
// 依存: steamvr_base_station.scad
//
// 視野: Base Station 2.0 の公称 横 160° x 縦 115°。本体の座標で、正面（-Y）からの左右の角度（方位）が ±80°、
//   本体の水平面からの上下の角度（仰角）が ±57.5° の範囲を視野とする（方位・仰角の箱で近似。実物の境目の形や
//   距離による減衰、人や家具による遮りは入れていない）。視野の頂点は本体の外形の中心
// 置き方: 奥の壁（Y = room_d）の左の隅（X = 0 の壁から corner_x）に、壁掛け台と同じ変換（pan で部屋の内側へ向け、
//   tilt で下へ向ける）で付ける。本体と壁の距離は壁掛け台の計算（背面の下端の壁に近い角から壁板の前面まで
//   wall_gap、壁板の厚さ wall_t）に合わせる
// 表示: 視野が当たる床と、本体のある奥と左の壁を黄色で、当たらない所を灰色で塗る（本体の下や角の近くで
//   tilt による差が出る。向かいの手前と右の壁は 4m 程度の部屋ならどの tilt でも全体に当たるので、手前から
//   見えるよう枠線だけにする）。プレイ空間のうち視野に入らない所は赤。show_volume で視野を部屋で切った立体も
//   薄く表示する。床に当たる割合、プレイ空間が視野に入る割合、プレイ空間での視野の端からの
//   余裕の最小値を sample_step 間隔の点で数えて echo し、部屋の手前に書く
//
// SolidCraft で見る: part で部品を 1 つずつ STL に書き出し（lit, unlit, volume, volume_10, volume_20, station,
//   frame, label）、file.insert_mesh で読み込んで部品ごとに色を付ける（volume は内側ほど濃い半透明に）
//   openscad -D 'part="lit"' -o models/room_coverage/lit.stl bs2_room_coverage.scad
//
// ビルド（画像）:
//   openscad -o coverage.png --render --imgsize=2400,1000 --camera=10250,1500,900,60,0,20,23000 bs2_room_coverage.scad

use <../steamvr_base_station.scad>

/* [比較] */
compare = true;            // true: tilt_1〜tilt_4 の部屋を並べる、false: tilt の部屋 1 つ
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

/* [部屋] */
room_w = 4000;             // 幅（X）
room_d = 3500;             // 奥行き（Y）
room_h = 2400;             // 天井の高さ
play_margin = 300;         // 壁からプレイ空間までの距離
play_z0 = 100;             // プレイ空間の下端（コントローラーを床近くまで下げる）
play_z1 = 2100;            // プレイ空間の上端（手を上げた高さ）

/* [表示] */
show_volume = false;       // 視野を部屋で切った立体を半透明で表示
show_blind = true;         // プレイ空間のうち視野に入らない所を赤で表示
label_font = "Noto Sans CJK JP";
part = "all";              // [all, lit, unlit, blind, volume, volume_10, volume_20, station, frame, label] 1 つだけ出力する（SolidCraft などで色分けして表示するため）
sample_step = 200;         // 割合を数える点の間隔

// =============================================================================
// 一般パラメータ
// =============================================================================
wall_gap = 8;              // 壁掛け台と同じ
wall_t = 19;               // 壁掛け台の壁板の厚さ（ポケット 12mm + 手前 7mm）
surface_t = 10;            // 塗り分ける床・壁の厚さ（部屋の外側へ）
bb = bs2_bbox();
body_w = bb[1][0] - bb[0][0];
center_local = [(bb[0][0] + bb[1][0]) / 2, (bb[0][1] + bb[1][1]) / 2, (bb[0][2] + bb[1][2]) / 2];
fov_range = norm([room_w, room_d, room_h]) * 1.2;  // 視野の立体の長さ（部屋で切る）

function rx(a, p) = [p[0], p[1] * cos(a) - p[2] * sin(a), p[1] * sin(a) + p[2] * cos(a)];
function rz(a, p) = [p[0] * cos(a) - p[1] * sin(a), p[0] * sin(a) + p[1] * cos(a), p[2]];
// 本体の座標 → 壁掛け台の座標（壁は +Y、本体の原点 = 底面インサート）
function to_mount(t, p) = rz(pan, rx(t, p));
function from_mount(t, p) = rx(-t, rz(-pan, p));

// 本体の原点（部屋の座標）: 壁の表面が Y = room_d、本体の中心の高さが station_z、横の壁から corner_x
function wall_back_y(t) =
    max([for (sx = [-1, 1]) to_mount(t, [sx * body_w / 2, bb[1][1], 0])[1]]) + wall_gap + wall_t;
function station_pos(t) =
    let(c = to_mount(t, center_local))
        [corner_x - c[0], room_d - wall_back_y(t), station_z - c[2]];

// 部屋の点 p の、視野の端からの余裕（度。負なら視野の外）
function fov_margin(t, p) =
    let(q = from_mount(t, p - station_pos(t)) - center_local,
        az = atan2(q[0], -q[1]),
        el = atan2(q[2], norm([q[0], q[1]])))
        min(fov_h / 2 - abs(az), fov_v / 2 - abs(el));

function axis_pts(a, b) = let(n = max(1, round((b - a) / sample_step))) [for (k = [0:n]) a + (b - a) * k / n];
floor_pts = [for (x = axis_pts(0, room_w), y = axis_pts(0, room_d)) [x, y, 0]];
play_pts = [for (x = axis_pts(play_margin, room_w - play_margin), y = axis_pts(play_margin, room_d - play_margin),
                 z = axis_pts(play_z0, play_z1)) [x, y, z]];
function pct(pts, t) = 100 * len([for (p = pts) if (fov_margin(t, p) >= 0) 1]) / len(pts);
// [床に当たる割合, プレイ空間が視野に入る割合（%）, プレイ空間での余裕の最小値（度）]
function coverage(t) = [pct(floor_pts, t), pct(play_pts, t), min([for (p = play_pts) fov_margin(t, p)])];

// =============================================================================
// モジュール
// =============================================================================
// 視野（本体の座標）: 頂点を本体の中心に置き、方位・仰角の格子で遠い面を作る。
// shrink: 視野の端から内側へ狭める角度（中心ほど濃く見せる入れ子の立体に使う）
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

module at_station(t) {
    translate(station_pos(t)) rotate([0, 0, pan]) rotate([t, 0, 0]) children();
}

module fov(t, shrink = 0) at_station(t) fov_local(shrink);

module room_box() cube([room_w, room_d, room_h]);

// 塗り分ける面: 床、本体のある奥の壁と左の壁（部屋の外側へ surface_t）
module surfaces() {
    translate([-surface_t, -surface_t, -surface_t]) cube([room_w + surface_t, room_d + surface_t * 2, surface_t]);
    translate([-surface_t, room_d, 0]) cube([room_w + surface_t, surface_t, room_h]);
    translate([-surface_t, 0, 0]) cube([surface_t, room_d, room_h]);
}

// 部屋の枠線（12 本の稜）
module room_frame(w = 15) {
    for (y = [0, room_d], z = [0, room_h]) translate([0, y - w / 2, z - w / 2]) cube([room_w, w, w]);
    for (x = [0, room_w], z = [0, room_h]) translate([x - w / 2, 0, z - w / 2]) cube([w, room_d, w]);
    for (x = [0, room_w], y = [0, room_d]) translate([x - w / 2, y - w / 2, 0]) cube([w, w, room_h]);
}

module play_box() {
    translate([play_margin, play_margin, play_z0])
        cube([room_w - play_margin * 2, room_d - play_margin * 2, play_z1 - play_z0]);
}

// 1 部屋分
function show(name) = part == "all" || part == name;
module room(t) {
    if (show("frame")) color("dimgray") room_frame();
    if (show("station")) at_station(t) color("black") bs2_envelope();
    // 視野が当たる面と当たらない面
    if (show("lit")) color("gold") intersection() { surfaces(); fov(t); }
    if (show("unlit")) color("gainsboro") difference() { surfaces(); fov(t); }
    if (show_blind && show("blind")) color("red", 0.5) difference() { play_box(); fov(t); }
    // 視野の立体: 端から 0° / 10° / 20° 内側の 3 つを入れ子にし、内側ほど濃く（光の束の芯と縁）
    if ((show_volume && part == "all") || part == "volume") color("yellow", 0.08) intersection() { room_box(); fov(t); }
    if ((show_volume && part == "all") || part == "volume_10") color("gold", 0.12) intersection() { room_box(); fov(t, 10); }
    if ((show_volume && part == "all") || part == "volume_20") color("orange", 0.18) intersection() { room_box(); fov(t, 20); }
    cv = coverage(t);
    echo(tilt = t, floor_pct = cv[0], play_pct = cv[1], min_margin_deg = cv[2]);
    if (show("label")) color("black") translate([0, -500, 0])
        linear_extrude(1) {
            text(str("tilt ", t, "°"), size = 220, font = label_font);
            translate([0, -380]) text(str("床に当たる: ", round(cv[0]), "%"), size = 150, font = label_font);
            translate([0, -620]) text(str("プレイ空間が視野に入る: ", round(cv[1]), "%"), size = 150, font = label_font);
            translate([0, -860]) text(str("視野の端からの余裕（最小）: ", round(cv[2] * 10) / 10, "°"), size = 150, font = label_font);
        }
}

// =============================================================================
// 組み立て
// =============================================================================
if (compare)
    for (k = [0:len(tilts) - 1])
        translate([k * (room_w + 1500), 0, 0]) room(tilts[k]);
else
    room(tilt);
