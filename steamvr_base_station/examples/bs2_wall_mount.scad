// SteamVR Base Station 2.0 壁掛け台（斜め下向き）
// steamvr_base_station ライブラリの使用例: 壁にマジッククロス8（ピン固定フック）で取り付け、
// 底面の 1/4"-20 インサートに下からボルトで固定して、ベースステーションを tilt だけ下に向ける
//
// 外形: 74.8mm x 65.1mm x 72.2mm（幅 x 壁からの出幅 x 高さ、tilt = 30° の既定値）
// 使用ネジ: 1/4"-20 六角ボルト 3/8"（9.5mm）x1
// 使用フック: マジッククロス8 Jフック x3（上 2、下 1。lower_hook = false で x2）
// 依存: steamvr_base_station.scad, magic_cross_8_hook.scad
//       フィットチェック用モデル: vendor/IndexHardware（tools/setup_vendor.sh）
//
// 構造: 壁板（フック穴）+ 傾いた棚板（ベースステーションの底面を受ける）+ 左右の側板（棚と壁板をつなぐ）。
//   ベースステーションの背面と壁板の間は左右の側板だけで、中央は抜けている。
//   電源ケーブルは背面のジャックからこの隙間を通って下に垂らす
//
// 荷重: ベースステーション本体は約 270g（重心は壁から約 50mm 前）。
//   モーメントで壁板の上が壁から離れようとし、下が壁に押し付けられるので、フックは上側に置く。
//   マジッククロス8 Jフックの耐荷重は 1 個 5〜7kg（種類による、メーカー表示）
//
// フックの取り付け: 壁板の前面の凹みにフック本体を入れ、押し込んでピンを壁に刺す。
//   壁板の厚さはフックが要求する「本体 3mm + 針出口 1mm」= 4mm（magic_cross_8_hook.scad を参照）。
//   先に台だけを壁に付けてから、ベースステーションを載せて下からボルトで留める
//
// ボルト長の計算: bs2_desk_stand.scad と同じ（棚板 8mm、頭ポケット 4.5mm → 3/8" でねじ込み約 5.3mm）
//
// 造形: 壁に当たる面を下にして置く（rotate([-90,0,0]) 済みの出力は print_orientation = true）。
//   棚板は水平から 90° - tilt の傾きで立ち上がるので、tilt ≤ 45° ならサポートは要らない
//
// ビルド:
//   openscad -o bs2_wall_mount.stl -D 'show_base_station=false' -D 'show_power_plug=false' \
//     -D 'show_hooks=false' -D 'show_wall=false' -D 'print_orientation=true' bs2_wall_mount.scad

use <../steamvr_base_station.scad>
// magic_cross_8_hook.scad の寸法変数（j_hook_*）を使うため include。
// show_wall を定義しておくと、include 先の単体プレビューが出ない
show_wall = true;          // 壁（半透明、フィットチェック用）
include <../../magic_cross_8_hook/magic_cross_8_hook.scad>

/* [表示設定] */
show_base_station = true;  // フィットチェック用モデル（印刷対象外）
show_power_plug = true;    // 電源プラグ（印刷対象外）
show_hooks = true;         // マジッククロス8 Jフック（印刷対象外）
plug_type = "htc";         // [htc:HTC 純正, valve:Valve 純正] 電源プラグの種類
plug_angle = 0;            // [0:15:345] プラグの向き（0 = 下、90 = -X、180 = 上、270 = +X）
print_orientation = false; // true: 壁に当たる面を下にして出力（印刷用）

/* [角度・位置] */
tilt = 30;                 // [0:5:60] 下向きの角度（0 = 水平に前を向く）
wall_gap = 20;             // 背面の下端から壁板の前面まで

/* [寸法] */
shelf_t = 8;               // 棚板の厚さ
shelf_front = 30;          // 底面インサートから棚板の前端まで
side_t = 5;                // 側板の厚さ
below_h = 40;              // 壁板の、棚の上面の延長線より下の高さ
above_h = 30;              // 壁板の、棚の上面の延長線より上の高さ
bolt_clearance = 0.5;      // ボルト穴のクリアランス
head_af = 11.11;           // ボルト頭の対辺（1/4" 六角: 7/16"）
head_pocket_h = 4.5;       // ボルト頭ポケット深さ（頭高 4.37mm + 余裕）
head_tolerance = 0.4;      // ボルト頭ポケットのクリアランス（対辺に加算）

/* [フック] */
hook_x = 22;               // 上のフックの中心から左右中央まで
hook_from_top = 9;         // 壁板の上端から上のフックの中心まで
lower_hook = true;         // 下のフック（左右中央）
hook_from_bottom = 9;      // 壁板の下端から下のフックの中心まで
hook_tolerance = 0.4;      // フック穴のクリアランス（垂直面相当）

// =============================================================================
// 一般パラメータ
// =============================================================================
bbox = bs2_bbox();
shelf_w = bbox[1][0] - bbox[0][0];  // 本体の幅に合わせる
back_y = bs2_back_y();
wall_t = j_hook_needle_h + j_hook_body_h;  // フックが要求する壁板の厚さ（4mm）

// 世界座標: ベースステーション座標（steamvr_base_station.scad）を X 軸まわりに tilt 回したもの。
// 原点 = 底面インサートの軸と接地面の交点、+Z = 上、-Y = 部屋側、壁は +Y 側
// 背面の下端（Y = back_y, Z = 0）は Y = back_y * cos(tilt) に来る
wall_y = back_y * cos(tilt) + wall_gap;  // 壁板の前面
wall_back_y = wall_y + wall_t;           // 壁板の背面 = 壁の表面
shelf_line_z = wall_y * tan(tilt);       // 棚の上面（接地面）の延長が壁板の前面と交わる高さ
wall_bottom_z = shelf_line_z - below_h;
wall_top_z = shelf_line_z + above_h;

head_pocket_d = (head_af + head_tolerance) / cos(30);

upper_hooks = [[-hook_x, wall_top_z - hook_from_top], [hook_x, wall_top_z - hook_from_top]];
hooks = lower_hook ? concat(upper_hooks, [[0, wall_bottom_z + hook_from_bottom]]) : upper_hooks;

echo(wall_y = wall_y, wall_bottom_z = wall_bottom_z, wall_top_z = wall_top_z, hooks = hooks);

// =============================================================================
// モジュール
// =============================================================================

// ベースステーション座標 → 世界座標
module in_bs_frame() {
    rotate([tilt, 0, 0]) children();
}

// 棚板の X 方向の一部（ベースステーション座標、上面 Z = 0 が接地面）
module shelf_slab(x0, w) {
    translate([x0, -shelf_front, -shelf_t])
        cube([w, back_y + shelf_front, shelf_t]);
}

// 壁板の X 方向の一部（世界座標）
module wall_slab(x0, w, z0, z1) {
    translate([x0, wall_y, z0])
        cube([w, wall_t, z1 - z0]);
}

module wall_mount() {
    difference() {
        union() {
            // 棚板
            in_bs_frame() shelf_slab(-shelf_w / 2, shelf_w);
            // 壁板
            wall_slab(-shelf_w / 2, shelf_w, wall_bottom_z, wall_top_z);
            // 側板: 棚板の端と壁板の端を hull でつなぐ（上面は棚の上面の延長）
            for (x0 = [-shelf_w / 2, shelf_w / 2 - side_t])
                hull() {
                    in_bs_frame() shelf_slab(x0, side_t);
                    wall_slab(x0, side_t, wall_bottom_z, shelf_line_z);
                }
        }
        // ボルト穴（貫通）とボルト頭ポケット（下面から）
        in_bs_frame() bs2_at_bottom_mount() {
            translate([0, 0, -shelf_t - 0.1])
                cylinder(d = bs2_screw_d() + bolt_clearance, h = shelf_t + 0.2, $fn = 32);
            translate([0, 0, -shelf_t - 0.1])
                cylinder(d = head_pocket_d, h = head_pocket_h + 0.1, $fn = 6);
        }
        // フック穴: 前面（Y = wall_y）に本体の凹み、壁側へ針の穴
        // rotate([90,0,0]) で穴の -Z（掘る向き）が +Y（壁の向き）になる
        for (h = hooks)
            translate([h[0], wall_y, h[1]])
                rotate([90, 0, 0])
                    magic_cross_8_j_hook_hole(
                        tolerance = hook_tolerance,
                        body_depth = j_hook_body_h,
                        wall_thickness = wall_t);
    }
}

// フィットチェック用 Jフック（凹みの中、針出口が壁の表面）
module wall_hooks() {
    for (h = hooks)
        translate([h[0], wall_back_y, h[1]])
            rotate([90, 0, 0])
                translate([0, 0, j_hook_needle_h])
                    magic_cross_8_j_hook();
}

// =============================================================================
// 組み立て
// =============================================================================
if (print_orientation) {
    // 壁に当たる面（Y = wall_back_y）を Z = 0 に
    rotate([-90, 0, 0]) translate([0, -wall_back_y, 0])
        color("white") wall_mount();
} else {
    color("white") wall_mount();
    if (show_hooks)
        wall_hooks();
    if (show_base_station)
        in_bs_frame() bs2_model();
    if (show_power_plug)
        in_bs_frame() bs2_power_plug_in_jack(type = plug_type, angle = plug_angle);
    if (show_wall)
        %translate([-60, wall_back_y, wall_bottom_z - 30])
            cube([120, 2, wall_top_z - wall_bottom_z + 60]);
}
