// SteamVR Base Station 2.0 壁掛け台（斜め下向き）
// steamvr_base_station ライブラリの使用例: 石膏ボードの壁に光 PBST-2（石膏クギで留める止め具）で取り付け、
// 底面の 1/4"-20 インサートに下からボルトで固定して、ベースステーションを tilt だけ下に、pan だけ横に向け、
// roll だけ左右に傾ける
//
// 外形: 74.8mm x 96.1mm x 81.8mm（幅 x 壁からの出幅 x 高さ、tilt = 30°、pan = 0° のとき）
//       pan を付けると全体が広がる（pan = ±30° で 120.2mm x 114.8mm x 106.9mm）
// 使用ネジ: 1/4"-20 六角ボルト 3/8"（9.5mm）x1
// 使用止め具: 光 パンチングボード 石膏ボード用止め具セット PBST-2 x2（上側。付属のビス 4.3x16mm で留める）
// 依存: steamvr_base_station.scad, hikari_pbst2.scad
//       フィットチェック用モデル: vendor/IndexHardware（tools/setup_vendor.sh）
//
// 構造: 壁板 + 傾いた棚板（ベースステーションの底面を受ける）+ 左右の側板（棚と壁板をつなぐ）。
//   棚の前端と左右は本体の下端（前は平面図で半径 48.3 の円弧、左右は側面）に沿わせ、高さ 3mm の止めを付ける。
//   ボルトを締める前に、傾いた棚から本体が前や横に滑り落ちないようにするため。
//   前面カバーは光学窓なので止めは低くしている（視野の下端にかかるかは未確認）
//   側板はベースステーションの後ろ向きにまっすぐ壁まで延ばすので、pan を付けると左右で長さが変わる。
//   ベースステーションの背面と壁板の間は左右の側板だけで、中央は抜けている。
//   電源ケーブルは背面のジャックからこの隙間を通って下に垂らす
//
// 壁板: 裏面全体が壁に当たり、裏から止め具（25.4 x 25.4 x 12mm）を埋めるポケットを掘る。
//   ポケットの手前は front_t（5mm）で、ビス 16mm のうち 11mm が止め具にかかる。
//   止め具は手で壁に留めるので、ポケットは片側 pocket_clearance だけ大きくする
//
// 荷重: ベースステーション本体は約 270g（重心は壁から約 60mm 前）。
//   モーメントで壁板の上が壁から離れようとし、下が壁に押し付けられるので、止め具は上側に置く。
//   PBST-2 の耐荷重は、石膏ボードに 4 個使用時の総耐荷重 約 20kg（販売店の商品説明）
//
// 取り付け: 1. 台の止め具の穴から壁に位置を写す（台を壁に当てて穴に鉛筆を通す）
//   2. 止め具の中心を印に合わせ、石膏クギで壁に留める 3. 台を被せ、前からビスで止め具に留めてキャップを付ける
//   4. ベースステーションを載せて下からボルトで留める
//
// ボルト長の計算: bs2_desk_stand.scad と同じ（棚板 8mm、頭ポケット 4.5mm → 3/8" でねじ込み約 5.3mm）
//
// 造形: 壁に当たる面を下にして置く（rotate([-90,0,0]) 済みの出力は print_orientation = true）。
//   棚板は水平から 90° - tilt の傾きで立ち上がるので、tilt ≤ 45° ならサポートは要らない。
//   側板の面は鉛直から pan だけ傾くので、|pan| ≤ 45° ならサポートは要らない。
//   roll を付けると棚の下面がさらに傾く。tilt 30° なら roll ±45° でも 45° 以内だが、
//   tilt 45° + roll 30° では棚の下面が 51° のオーバーハングになりサポートが要る
//   止め具のポケットは下向きに開く（天井は 26mm 角のブリッジ）
//
// 組み立ての確認: explode を上げると、各部品が組み付ける向きに離れる（分解図）
//   止め具は壁に残り、台は壁から離れ、ビスは台の手前に、本体は棚から上に、ボルトは棚の下に、
//   電源プラグはジャックから抜ける。プリセット（bs2_wall_mount.json）の「分解図」で切り替えられる
//
// roll を付けたときの電源ケーブル: plug_angle = -roll でケーブルは真下に垂れるが、ジャックのある側の側板の
//   近くを通る。プラグの硬い部分（筒・胴・ブッシュ）は当たらないが、ケーブルは側板に沿って曲がる
//
// ビルド:
//   openscad -o bs2_wall_mount.stl -D 'show_base_station=false' -D 'show_power_plug=false' \
//     -D 'show_anchors=false' -D 'show_wall=false' -D 'print_orientation=true' bs2_wall_mount.scad

use <../steamvr_base_station.scad>
use <../../hikari_pbst2/hikari_pbst2.scad>

/* [表示設定] */
show_mount = true;         // 壁掛け台（印刷対象）
show_base_station = true;  // フィットチェック用モデル（印刷対象外）
show_power_plug = true;    // 電源プラグ（印刷対象外）
show_anchors = true;       // 止め具 PBST-2 とビス（印刷対象外）
show_bolt = true;          // 1/4"-20 ボルト（印刷対象外）
show_wall = true;          // 壁（半透明、フィットチェック用）
plug_type = "htc";         // [htc:HTC 純正, valve:Valve 純正] 電源プラグの種類
plug_cable_len = 20;       // 表示するケーブルの根元の長さ（実物は曲がる）
plug_angle = 0;            // [0:15:345] プラグの向き（本体に対して 0 = 下、90 = -X、180 = 上、270 = +X。roll を付けたときは -roll でケーブルが真下）
print_orientation = false; // true: 壁に当たる面を下にして出力（印刷用）
explode = 0;               // [0:5:80] 分解図: 部品を組み付ける向きに離す距離

/* [角度・位置] */
tilt = 30;                 // [0:5:60] 下向きの角度（0 = 水平に前を向く）
pan = 0;                   // [-45:5:45] 横向きの角度（正 = 部屋から壁を見て右へ向ける）
roll = 0;                  // [-45:5:45] 左右の傾き（正面の軸まわり。正 = 部屋から見て時計回り、右側が下がる）
wall_gap = 20;             // 背面の下端の、壁に一番近い角から壁板の前面まで

/* [寸法] */
shelf_t = 8;               // 棚板の厚さ
lip = true;                // 棚の前端と左右の止め（ボルトを締める前に本体が滑り落ちないように）
lip_h = 3;                 // 止めの高さ（棚の上面から。前面カバーは光学窓なので低くする）
lip_t = 3;                 // 止めの厚さ
lip_gap = 0.5;             // 本体の下端と止めのすき間
side_t = 5;                // 側板の厚さ
below_h = 40;              // 壁板の、棚の上面の延長線より下の高さ
above_h = 30;              // 壁板の、棚の上面の延長線より上の高さ
bolt_clearance = 0.5;      // ボルト穴のクリアランス
head_af = 11.11;           // ボルト頭の対辺（1/4" 六角: 7/16"）
head_pocket_h = 4.5;       // ボルト頭ポケット深さ（頭高 4.37mm + 余裕）
head_tolerance = 0.4;      // ボルト頭ポケットのクリアランス（対辺に加算）
head_h = 4.37;             // ボルト頭の高さ（1/4" 六角ボルト、フィットチェック用）
bolt_len = 9.525;          // ボルト長（3/8"、頭の下から）

/* [止め具] */
anchor_x = 22;             // 止め具の中心から壁板の左右中央まで
anchor_from_top = 17;      // 壁板の上端から止め具の中心まで
front_t = 5;               // ポケットの手前の厚さ（ビス 16mm - 止め具にかける長さ）
pocket_clearance = 0.5;    // ポケットの片側のすき間（止め具の位置の誤差を見込む）
screw_hole_d = 5;          // ビスの通し穴（パンチングボードの 5mm 穴に合わせる。ワッシャー・キャップ用）

// =============================================================================
// 一般パラメータ
// =============================================================================
bbox = bs2_bbox();
body_w = bbox[1][0] - bbox[0][0];   // 本体の幅
shelf_margin = lip ? lip_gap + lip_t : 0;  // 棚板の外形 = 本体の底面の外形 + shelf_margin
shelf_w = body_w + shelf_margin * 2;
back_y = bs2_back_y();
wall_t = pbst2_height() + front_t;  // 壁板の厚さ（止め具のポケット 12mm + 手前 5mm）

// 世界座標: ベースステーション座標（steamvr_base_station.scad）を、まず前後の軸（Y）まわりに roll 回して
// 左右に傾け、次に X 軸まわりに tilt 回して下に向け、最後に鉛直軸（Z）まわりに pan 回して横に向けたもの
// （pan を最後にするので、正面の軸の下向きの角度は tilt のまま）。
// 原点 = 底面インサートの軸と接地面の交点、+Z = 上、-Y = 部屋側、壁は +Y 側（壁の表面は XZ 平面に平行）
function rot_y(p) = [p[0] * cos(roll) + p[2] * sin(roll), p[1], -p[0] * sin(roll) + p[2] * cos(roll)];
function rot_x(p) = [p[0], p[1] * cos(tilt) - p[2] * sin(tilt), p[1] * sin(tilt) + p[2] * cos(tilt)];
function rot_z(p) = [p[0] * cos(pan) - p[1] * sin(pan), p[0] * sin(pan) + p[1] * cos(pan), p[2]];
function to_world(p) = rot_z(rot_x(rot_y(p)));

// 棚の上面（= 接地面、ベースステーション座標の Z = 0）を延長した平面の、世界座標 (x, y) での高さ
shelf_n = to_world([0, 0, 1]);
function shelf_plane_z(x, y) = -(shelf_n[0] * x + shelf_n[1] * y) / shelf_n[2];

// 壁板の前面: 背面の下端の左右の角のうち壁に近い方から wall_gap
back_corners = [for (sx = [-1, 1]) to_world([sx * body_w / 2, back_y, 0])];
wall_y = max([for (c = back_corners) c[1]]) + wall_gap;
wall_back_y = wall_y + wall_t;           // 壁板の背面 = 壁の表面

// 側板: ベースステーション座標で棚板の左右の端から side_t の帯。壁側の端は、その帯の背面側の端から
// ベースステーションの後ろ向き（+Y）を水平に延ばして壁板に当たる位置に置く。pan で回しても側板は
// 本体の幅の外側を通り、背面の後ろ（ケーブルが垂れる所）に入り込まない。
// 上端は棚の上面の延長より下に収める（hull が本体側にはみ出さない）
side_x0s = [-shelf_w / 2, shelf_w / 2 - side_t];
back_dir = to_world([0, 1, 0]);  // 後ろ向き（水平成分だけ使う）
function side_wall_xc(x0) =
    let(c = to_world([x0 + side_t / 2, back_y, 0]))
        c[0] + back_dir[0] * (wall_y - c[1]) / back_dir[1];
side_wall_x = [for (x0 = side_x0s) side_wall_xc(x0) - side_t / 2];
// 壁板の厚さ（Y = wall_y〜wall_back_y）の 4 隅で最も低い高さ（pan と roll があると平面は Y 方向にも傾く）
side_wall_top = [for (xw = side_wall_x)
    min([for (x = [xw, xw + side_t], y = [wall_y, wall_y + wall_t]) shelf_plane_z(x, y)])];

wall_x0 = min(side_wall_x);
wall_x1 = max(side_wall_x) + side_t;
wall_cx = (wall_x0 + wall_x1) / 2;
wall_bottom_z = min(side_wall_top) - below_h;
wall_top_z = max(side_wall_top) + above_h;

head_pocket_d = (head_af + head_tolerance) / cos(30);

// 止め具の位置 [x, z]（壁の表面上）
anchors = [for (sx = [-1, 1]) [wall_cx + sx * anchor_x, wall_top_z - anchor_from_top]];

echo(wall_y = wall_y, wall_x = [wall_x0, wall_x1], wall_bottom_z = wall_bottom_z, wall_top_z = wall_top_z,
     anchors = anchors, screw_engagement = pbst2_screw_engagement(front_t));

// =============================================================================
// モジュール
// =============================================================================

// ベースステーション座標 → 世界座標
module in_bs_frame() {
    rotate([0, 0, pan]) rotate([tilt, 0, 0]) rotate([0, roll, 0]) children();
}

// 本体の底面の外形（平面、ベースステーション座標）: 前は円弧（平面図で半径 48.3）、左右は側面、後ろは背面
front_arc = bs2_front_arc();  // [中心の Y, 半径]
module body_footprint_2d() {
    intersection() {
        translate([0, front_arc[0]]) circle(r = front_arc[1], $fn = 360);
        translate([-body_w / 2, -200]) square([body_w, 200 + back_y]);
    }
}

// 外形を m だけ広げ、後ろは背面（Y = back_y）で切る
module grown_footprint_2d(m) {
    intersection() {
        offset(r = m, $fn = 48) body_footprint_2d();
        translate([-200, -200]) square([400, 200 + back_y]);
    }
}

// 棚板の X 方向の一部（ベースステーション座標、上面 Z = 0 が接地面）
module shelf_slab(x0, w) {
    translate([0, 0, -shelf_t])
        linear_extrude(height = shelf_t)
            intersection() {
                grown_footprint_2d(shelf_margin);
                translate([x0, -200]) square([w, 400]);
            }
}

// 止め（ベースステーション座標）: 本体の下端の前と左右を lip_gap あけて囲む、高さ lip_h の壁
module shelf_lip() {
    translate([0, 0, -0.1])
        linear_extrude(height = lip_h + 0.1)
            difference() {
                grown_footprint_2d(lip_gap + lip_t);
                offset(r = lip_gap, $fn = 48) body_footprint_2d();
            }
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
            // 前端の止め
            if (lip) in_bs_frame() shelf_lip();
            // 壁板
            wall_slab(wall_x0, wall_x1 - wall_x0, wall_bottom_z, wall_top_z);
            // 側板: 棚板の端と壁板を hull でつなぐ
            for (i = [0, 1])
                hull() {
                    in_bs_frame() shelf_slab(side_x0s[i], side_t);
                    wall_slab(side_wall_x[i], side_t, wall_bottom_z, side_wall_top[i]);
                }
        }
        // ボルト穴（貫通）とボルト頭ポケット（下面から）
        in_bs_frame() bs2_at_bottom_mount() {
            translate([0, 0, -shelf_t - 0.1])
                cylinder(d = bs2_screw_d() + bolt_clearance, h = shelf_t + 0.2, $fn = 32);
            translate([0, 0, -shelf_t - 0.1])
                cylinder(d = head_pocket_d, h = head_pocket_h + 0.1, $fn = 6);
        }
        // 止め具: 裏面からポケット、手前にビスの通し穴
        at_anchors() {
            pbst2_pocket(clearance = pocket_clearance);
            pbst2_screw_hole(board_t = front_t, z0 = pbst2_height(), d = screw_hole_d);
        }
    }
}

// 止め具の位置に子要素を配置（hikari_pbst2.scad の座標系: Z = 0 が壁の表面、+Z が部屋側）
// rotate([90,0,0]) で +Z が -Y（部屋側）になる
module at_anchors() {
    for (a = anchors)
        translate([a[0], wall_back_y, a[1]])
            rotate([90, 0, 0])
                children();
}

// フィットチェック用の止め具とビス。screw_out: ビスを手前に離す距離（分解図）
module wall_anchors(screw_out = 0) {
    at_anchors() {
        pbst2_block();
        pbst2_screw(wall_t + screw_out);
    }
}

// フィットチェック用 1/4"-20 六角ボルト（ベースステーション座標）。頭がポケットの奥に当たった位置
module mount_bolt() {
    head_top = -shelf_t + head_pocket_h;  // 頭の座面
    color("silver") {
        translate([0, 0, head_top - head_h])
            cylinder(d = head_af / cos(30), h = head_h, $fn = 6);
        translate([0, 0, head_top])
            cylinder(d = bs2_screw_d(), h = bolt_len, $fn = 24);
    }
}

// =============================================================================
// 組み立て
// =============================================================================
if (print_orientation) {
    // 壁に当たる面（Y = wall_back_y）を Z = 0 に
    rotate([-90, 0, 0]) translate([0, -wall_back_y, 0])
        color("white") wall_mount();
} else {
    // 分解図: 台は壁から explode 離れ、本体とボルトは台に対して棚の上下に explode 離れる
    mount_move = [0, -explode, 0];
    if (show_mount)
        translate(mount_move) color("lightsteelblue") wall_mount();
    if (show_anchors)
        wall_anchors(screw_out = explode * 2);
    if (show_base_station)
        translate(mount_move) in_bs_frame() translate([0, 0, explode]) bs2_model();
    if (show_power_plug)
        translate(mount_move) in_bs_frame() translate([0, 0, explode])
            bs2_power_plug_in_jack(type = plug_type, angle = plug_angle, pull = explode / 2,
                                  cable_len = plug_cable_len);
    if (show_bolt)
        translate(mount_move) in_bs_frame() translate([0, 0, -explode]) mount_bolt();
    if (show_wall)
        %translate([wall_cx - 60, wall_back_y, wall_bottom_z - 30])
            cube([120, 2, wall_top_z - wall_bottom_z + 60]);
}
