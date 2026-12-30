// SteamVR Base Station 2.0 壁掛け台（斜め下向き）
// 石膏ボードの壁に光 PBST-2（石膏クギで留める止め具）で取り付け、
// 底面の 1/4"-20 インサートに下からボルトで固定して、ベースステーションを tilt だけ下に、pan だけ横に向け、
// roll だけ左右に傾ける
//
// 外形: 89.2mm x 109.9mm x 100.4mm（幅 x 壁からの出幅 x 高さ、既定の tilt = 40°、pan = 45°、roll = 0° のとき）
//       pan = 0° で 81.8mm x 79.9mm x 69.6mm。pan < 0（ジャックの側が壁から遠い向き）は +X 側の側板が
//       外へ逃げるので広い（pan = -45° で 146.7mm x 108.9mm x 134.5mm）
//       壁板の下端は棚の一番低いところ（前端の下面）に揃える。側板が壁板に付く下端はそれより浅い（side_below_h）
//       tilt は部屋の角の天井近くに付けて部屋全体を見る想定で 40°（Valve/HTC の推奨は下向き 30〜45°）。
//       4 x 3.5m の部屋の角に 1 台付けたとき、プレイ空間での視野の端からの余裕が 40〜45° で最も大きい
//       （room_coverage.scad で比較）
// 使用ネジ: 1/4"-20 カメラ用ネジ（頭 φ12 x 3.5、頭の下 10.5、ネジ部 5、マイナス溝）x1。寸法は販売ページの図から
// 使用止め具: 光 パンチングボード 石膏ボード用止め具セット PBST-2 x2（上側でツメでつないで横に並べる。付属のビス 4.3x16mm で留める）
// 依存: steamvr_base_station.scad, hikari_pbst2.scad
//       フィットチェック用モデル: vendor/IndexHardware（tools/setup_vendor.sh）
//
// 構造: 壁板 + 傾いた棚板（ベースステーションの底面を受ける）+ 左右の側板（棚と壁板をつなぐ）。
//   棚の前端と左右は本体の下端（前は平面図で半径 48.3 の円弧、左右は側面）に沿わせ、高さ 3mm の止めを付ける。
//   ボルトを締める前に、傾いた棚から本体が前や横に滑り落ちないようにするため。
//   前面カバーは光学窓なので止めは低くしている（視野の下端にかかるかは未確認）
//   側板は棚の側面の全長に沿い、壁へはまっすぐ（壁に垂直に）延ばすので、横に向けても腕は短い。
//   ベースステーションの背面と壁板の間は左右の側板だけで、中央は抜けている。
//   電源ケーブルは背面のジャックからこの隙間を通って下に垂らす。棚板は本体の背面まであり、ケーブルは
//   棚板の後端に沿って曲がる（プラグの硬い部分は棚板に当たらない）
//
// 壁板: 裏面全体が壁に当たり、裏から止め具（25.4 x 25.4 x 公称 12mm、2 辺にツメ）を埋める
//   深さ pocket_depth（13mm、段階試験片で決めた）のポケットを掘る。
//   ポケットの手前は front_t（7mm）で、ビス 16mm のうち 9mm が止め具にかかる。止め具 2 個を 1 つのポケットに埋めるので
//   ビスの間に壁板の厚い部分が残らず、ビスの周りは手前の板だけで支える。そのためパンチングボードの厚さ（5mm）より厚くし、
//   ポケットの周りにも壁板の厚さのままの縁を pocket_rim（6mm）残す
//   止め具 2 個はツメでつないで横に並べ（中心間隔 25.4mm、ツメが部屋から見て左と上に来る向き）、1 つのポケット
//   （pbst2_pocket_row_keyed）に埋める。外に出ているツメ 3 つ（左右の止め具の上と、左の止め具の左）に受けがあり、
//   台をかぶせるとツメが嵌って、台の位置と向きが止め具で決まる。台の重さは上のツメの受けに掛かるので、
//   ポケットの下側は pocket_bottom_gap（2mm）広げてかぶせやすくしてある。別々に留めた止め具では互いの位置が合わないので、
//   受けで位置を決めるにはつなぐ必要がある。切り欠きに差すツメ（pbst2_tab）は止め具より先に壁に当てる部品にしか
//   使えないので、後からかぶせるこの台には付けない
//
// 荷重: ベースステーション本体は約 270g（重心は壁から約 60mm 前）。
//   モーメントで壁板の上が壁から離れようとし、下が壁に押し付けられるので、止め具は上側に置く。
//   PBST-2 の耐荷重は、石膏ボードに 4 個使用時の総耐荷重 約 20kg（販売店の商品説明）
//
// 取り付け: 1. 台の右の止め具の穴から壁に位置を写す（台を壁に当てて穴に鉛筆を通す）
//   2. 右の止め具をツメが左と上に来る向きで印に合わせ、石膏クギで留める。左の止め具は右の止め具の左のツメに
//   切り欠きを手前からかぶせてつなぎ、クギで留める 3. 台を被せ（ツメが受けに嵌る）、前からビスで止め具に留めてキャップを付ける
//   4. ベースステーションを載せて、下からネジで留める。ネジの軸は斜め下の壁のほうへ向くので、
//      コインか短いドライバー（tilt 40°、pan 45° で約 130mm 先が壁）で回す。
//      先に本体を台に留めてから壁に掛ける順は、右の止め具のビスを締めるドライバーの軸（ビスの頭から 52mm 超）が
//      本体の上の角に当たるので向かない
//
// ネジ長の計算: 頭の凹みの深さをネジ長から決め、ねじ込み量を engage_target（5.5mm）にする。ネジ部が先端の
//   5mm だけのネジでは 4.8mm（軸をインサートに入れない）で、頭は棚の下面から 0.45mm 出る。
//   本体は止めで囲まれていて回せないので、ネジは下から回す（六角ボルトを六角の凹みに入れる机置き用の
//   方式は使えない）。ドライバーはネジの軸に沿って下から入れる
//
// 造形: 壁に当たる面を下にして置く（rotate([-90,0,0]) 済みの出力は print_orientation = true）。
//   棚板は水平から 90° - tilt の傾きで立ち上がるので、tilt ≤ 45° なら棚板の下面にサポートは要らない。
//   棚板の後端の面は印刷時に下を向くので、45° 以内になるよう上端を前に下げてある（shelf_back_bevel）。
//   残る 45° 超えの面は、前端の止めの内側（高さ 3mm）とボルト穴・切り欠きの天井だけ。
//   roll を付けると棚の下面が傾き、roll 20° で約 800mm² が 62° のオーバーハングになる（サポートが要る）
//   止め具のポケットは下向きに開く（天井は約 51 x 26mm のブリッジ）
//   tilt 45° で調べたツリーサポートは棚の前端（止めの内側）と左の側面の 2 か所、約 6.3g。止め具のポケットと
//   ボルト穴にはサポートブロッカー（print_support_blockers）で立てさせない
//
// 組み立ての確認: explode を上げると、各部品が組み付ける向きに離れる（分解図）
//   止め具は壁に残り、台は壁から離れ、ビスは台の手前に、本体は棚から上に、ボルトは棚の下に、
//   電源プラグはジャックから抜ける。プリセット（base_station_wall_mount.json）の「分解図」で切り替えられる
//
// roll を付けたときの電源ケーブル: plug_angle = -roll でケーブルは真下に垂れるが、ジャックのある側の側板の
//   近くを通る。プラグの硬い部分（筒・胴・ブッシュ）は当たらないが、ケーブルは側板に沿って曲がる
//
// ビルド:
//   openscad -o base_station_wall_mount.stl -D 'show_base_station=false' -D 'show_power_plug=false' \
//     -D 'show_anchors=false' -D 'show_wall=false' -D 'print_orientation=true' base_station_wall_mount.scad

use <../steamvr_base_station/steamvr_base_station.scad>
use <../hikari_pbst2/hikari_pbst2.scad>

/* [表示設定] */
show_mount = true;         // 壁掛け台（印刷対象）
show_base_station = true;  // フィットチェック用モデル（印刷対象外）
show_power_plug = true;    // 電源プラグ（印刷対象外）
show_anchors = true;       // 止め具 PBST-2 とビス（印刷対象外）
show_bolt = true;          // 1/4"-20 ボルト（印刷対象外）
show_wall = true;          // 壁（半透明、フィットチェック用）
plug_type = "htc";         // [htc:HTC 純正, valve:Valve 純正] 電源プラグの種類
plug_cable_len = 20;       // 表示するケーブルの根元の長さ（実物は曲がる）
plug_angle = 0;            // [0:5:355] プラグの向き（本体に対して 0 = 下、90 = -X、180 = 上、270 = +X。roll を付けたときは -roll でケーブルが真下）
print_orientation = false; // true: 壁に当たる面を下にして出力（印刷用）
print_support_blockers = false; // print_orientation と併用: 台の代わりに止め具のポケットを覆うサポートブロッカーを出力（make slice 用）
explode = 0;               // [0:5:80] 分解図: 部品を組み付ける向きに離す距離

/* [角度・位置] */
tilt = 40;                 // [0:5:60] 下向きの角度（0 = 水平に前を向く）
pan = 45;                  // [-45:5:45] 横向きの角度（正 = 部屋から壁を見て右へ向ける）
roll = 0;                  // [-45:5:45] 左右の傾き（正面の軸まわり。正 = 部屋から見て時計回り、右側が下がる）
wall_gap = 8;              // 背面の下端の、壁に一番近い角から壁板の前面まで（プラグとケーブルが通る最小 + 2mm）

/* [寸法] */
shelf_t = 8;               // 棚板の厚さ
lip = true;                // 棚の前端と左右の止め（ボルトを締める前に本体が滑り落ちないように）
lip_h = 3;                 // 止めの高さ（棚の上面から。前面カバーは光学窓なので低くする）
lip_t = 3;                 // 止めの厚さ
lip_gap = 0.5;             // 本体の下端と止めのすき間
side_t = 5;                // 側板の厚さ
above_h = 14;              // 壁板の、棚の上面の延長線より上の高さ（壁板の下端は棚の一番低いところに揃える）
side_below_h = 40;         // 側板が壁板に付く下端の、棚の上面の延長線からの深さ（深くすると下から回すドライバーに当たる）
bolt_clearance = 0.5;      // ボルト穴のクリアランス
// ネジ: 1/4"-20 のカメラ用ネジ（頭が丸く低い、マイナス溝か六角穴）。頭は丸い凹みに入り、下から回す。
// 既定値はサムコスのカメラ固定ネジ（ステンレス、ギザギザの丸頭にマイナス溝）の販売ページの図から:
// 全長 14、頭 φ12、ネジのない軸 5.5、先端のネジ部 5（図の単位は cm と書いてあるが mm の誤記）。現物で要確認
head_d = 12;               // ネジ頭の直径
head_h = 3.5;              // ネジ頭の高さ（14 - 5.5 - 5）
bolt_len = 10.5;           // ネジ長（頭の下から）
thread_len = 5;            // 先端のネジが切ってある長さ（全長にネジがあれば bolt_len と同じにする）
head_clearance = 0.6;      // 頭の凹みの直径のクリアランス
engage_target = 5.5;       // インサートへのねじ込み量の目標（インサート長 7.62mm より短く）
min_seat = 2.5;            // 頭の座面の下に残す棚板の厚さの最小

/* [止め具] */
pocket_rim = 6;            // ポケットの周りに残す、壁板の厚さのままの縁の幅（上と左右）
pocket_bottom_gap = 2;     // ポケットの下側だけ広げるすき間。台は上のツメに掛かるので下は位置決めに使わず、かぶせやすくする
wall_corner_r = 6;         // 壁板を正面から見た 4 隅の丸み（ポケットの周りの縁と同じ）
wall_edge_r = 2;           // 壁板の前面の外周の稜の丸み（背面は壁に当たるので角のまま）
pocket_depth = 13;         // ポケットの深さ。止め具の厚さは公称 12mm だが、段階試験片（P3C・PETG、12.2〜14.2mm）で
                           // 13mm がほぼ面一（天井のブリッジのたわみでわずかに浮く）だったので 13mm にする
front_t = 7;               // ポケットの手前の厚さ（ビス 16mm - 止め具にかける長さ）
pocket_clearance = 0.2;    // ポケットの止め具本体の周りの片側のすき間（受けで位置が決まるので小さい）
join_play = 0.3;           // 止め具のつなぎ目の遊びの見込み（2 個目の止め具の受けのすき間に足す。推定）
screw_hole_d = 5;          // ビスの通し穴（パンチングボードの 5mm 穴に合わせる。ワッシャー・キャップ用）

// =============================================================================
// 一般パラメータ
// =============================================================================
bbox = bs2_bbox();
body_w = bbox[1][0] - bbox[0][0];   // 本体の幅
shelf_margin = lip ? lip_gap + lip_t : 0;  // 棚板の外形 = 本体の底面の外形 + shelf_margin
shelf_w = body_w + shelf_margin * 2;
back_y = bs2_back_y();
wall_t = pocket_depth + front_t;  // 壁板の厚さ（止め具のポケット 13mm + 手前 7mm）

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

// 側板: 棚板の左右の端の帯（ベースステーション座標で side_t 幅、棚の全長）と、その帯の後端の真後ろ
// （同じ世界 X）の壁板とを hull でつなぐ。pan で横に向けても壁に向かってまっすぐ伸びるので、壁板が
// 横に広がらず、側板は棚の側面全体を支える。
// 壁から遠い側の側板は背面の後ろに少し回り込むが、ジャックの無い -X 側なら問題ない。
// 上端は棚の上面の延長より下に収める（hull が本体側にはみ出さない）
// ただしジャックのある +X 側は、壁から遠い側（pan < 0）になると、まっすぐの側板が背面の後ろに入り込み
// プラグに当たる。そのときは本体の後ろ向きに沿って外へ逃がす（2 つの候補のうち外側を選ぶ）
side_x0s = [-shelf_w / 2, shelf_w / 2 - side_t];
back_dir = to_world([0, 1, 0]);  // 本体の後ろ向き（水平成分だけ使う）
function side_wall_xc(x0, along) =
    let(c = to_world([x0 + side_t / 2, back_y, 0]))
        along ? c[0] + back_dir[0] * (wall_y - c[1]) / back_dir[1] : c[0];
side_wall_x = [
    side_wall_xc(side_x0s[0], false) - side_t / 2,
    max(side_wall_xc(side_x0s[1], false), side_wall_xc(side_x0s[1], true)) - side_t / 2];
// 壁板の厚さ（Y = wall_y〜wall_back_y）の 4 隅で最も低い高さ（pan と roll があると平面は Y 方向にも傾く）
side_wall_top = [for (xw = side_wall_x)
    min([for (x = [xw, xw + side_t], y = [wall_y, wall_y + wall_t]) shelf_plane_z(x, y)])];

// 壁板の幅: 側板の範囲と、つないだ止め具 2 個（横のツメの受けまで、ポケットの外に pocket_rim の縁）が収まる幅の広い方。
// ポケットは左のツメの受けの分だけ左に長いが、止め具の組を壁板の中央に置くので、左右とも長い側で見込む
anchor_pitch = pbst2_join_pitch();
anchor_span = (anchor_pitch / 2 + pbst2_size()[0] / 2 + pbst2_tab()[1] + 0.1 + join_play + pocket_rim) * 2;
wall_cx = (min(side_wall_x) + max(side_wall_x) + side_t) / 2;
wall_w = max(max(side_wall_x) + side_t - min(side_wall_x), anchor_span);
wall_x0 = wall_cx - wall_w / 2;
wall_x1 = wall_cx + wall_w / 2;
// 側板の壁側の端: 壁板の左右の端に揃える（壁板が止め具の幅で側板の範囲より広いと、側板が内側に入って段差になる）。
// 棚側の端は棚の左右の端のままなので、側板は壁へ向かって外へ少し開く
arm_x = [wall_x0, wall_x1 - side_t];
arm_top = [for (xw = arm_x)
    min([for (x = [xw, xw + side_t], y = [wall_y, wall_y + wall_t]) shelf_plane_z(x, y)])];
// 壁板の下端 = 棚の一番低いところ（棚板の下面の外形の頂点の最低点。前は円弧を 2° ごとに見る）
shelf_r = bs2_front_arc()[1] + shelf_margin;
shelf_bottom_pts = concat(
    [for (a = [0:2:358]) let(p = [shelf_r * sin(a), bs2_front_arc()[0] - shelf_r * cos(a)])
        if (abs(p[0]) <= shelf_w / 2 && p[1] <= back_y) p],
    [[-shelf_w / 2, back_y], [shelf_w / 2, back_y]]);
shelf_low_z = min([for (p = shelf_bottom_pts) to_world([p[0], p[1], -shelf_t])[2]]);
wall_bottom_z = shelf_low_z;
wall_top_z = max(arm_top) + above_h;

head_pocket_d = head_d + head_clearance;
// 頭の座面から棚の上面までの厚さ（seat）は、ねじ込み量 = bolt_len - seat - 底面パッドの段差 が目標になるように決める。
// ネジ部が先端だけのネジは、ネジのない軸の太さがわからないので、軸がインサートに入らないよう
// ねじ込み量をネジ部より 0.2mm 短くする。頭は棚の下面から少し出てもよい（head_protrude）
engage_eff = min(engage_target, thread_len - 0.2);
bolt_seat = bolt_len - bs2_bottom_mount_recess() - engage_eff;
head_pocket_h = shelf_t - bolt_seat;
bolt_engage = engage_eff;
head_protrude = max(0, head_h - head_pocket_h);
echo(bolt_seat = bolt_seat, head_pocket_h = head_pocket_h, bolt_engage = bolt_engage, head_protrude = head_protrude);
assert(bolt_seat >= min_seat, "ネジが短すぎる: 頭の座面の下の棚板が薄くなる");
assert(head_pocket_h >= 0, "ネジが長すぎる: 棚板より厚い座面が要る");
assert(bolt_engage >= 4 && bolt_engage < bs2_insert_len() - 0.5, "ねじ込み量が範囲外（ネジ長を見直す）");

// 止め具の位置 [x, z]（壁の表面上）。左、右の順（ポケットは右の止め具を原点に、止め具のローカル +X = 左へ並べる）
// 上端からの距離 = 止め具の半分 + 上のツメの受け（ツメの出 + すき間 + つなぎ目の遊び）+ 縁
anchor_from_top = pbst2_size()[1] / 2 + pbst2_tab()[1] + 0.1 + join_play + pocket_rim;
anchors = [for (sx = [-1, 1]) [wall_cx + sx * anchor_pitch / 2, wall_top_z - anchor_from_top]];

echo(shelf_back_y = shelf_back_y, wall_y = wall_y, wall_x = [wall_x0, wall_x1], wall_bottom_z = wall_bottom_z, wall_top_z = wall_top_z,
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

// 棚板の後端の面の傾き: 壁側を下にして印刷すると後端の面は下を向く（側板の間で宙に浮く）。
// 面の法線をベースステーション座標で上に shelf_back_bevel だけ起こすと、印刷時の張り出しは
// 水平から 90° - (tilt + shelf_back_bevel) になる（pan では変わらない）。45° 以内になるように起こす。
// 上端は shelf_t * tan(shelf_back_bevel) だけ前に下がる（tilt 30° で 2.1mm。本体の底の後ろの角は丸い）
shelf_back_bevel = max(0, 45 - tilt);

// 棚板の後端: 本体の背面まで（ネジの頭の凹みの周りにも棚板が残る）。ケーブルは後端に沿って曲がる
shelf_back_y = back_y;

// 棚板の X 方向の一部（ベースステーション座標、上面 Z = 0 が接地面）。y_end: 後端
module shelf_slab(x0, w, y_end = back_y) {
    intersection() {
        translate([0, 0, -shelf_t])
            linear_extrude(height = shelf_t)
                intersection() {
                    grown_footprint_2d(shelf_margin);
                    translate([x0, -200]) square([w, 400]);
                }
        // 後端の面: 下の縁（Y = back_y, Z = -shelf_t）を通り、上に shelf_back_bevel 倒した平面より前
        translate([0, y_end, -shelf_t])
            rotate([shelf_back_bevel, 0, 0])
                translate([-200, -400, -50]) cube([400, 400, 100]);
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

// 壁板: 正面から見た 4 隅を wall_corner_r、前面の外周の稜を wall_edge_r で丸める（背面は平ら）。
// 各隅に「背面までの円柱 + 前面の稜を丸めるトーラス」を置いて hull でつなぐ
module wall_plate() {
    r = wall_corner_r;
    e = wall_edge_r;
    hull()
        for (x = [wall_x0 + r, wall_x1 - r], z = [wall_bottom_z + r, wall_top_z - r])
            translate([x, 0, z]) rotate([-90, 0, 0]) {
                translate([0, 0, wall_y + e]) cylinder(r = r, h = wall_t - e, $fn = 48);
                translate([0, 0, wall_y + e])
                    rotate_extrude($fn = 48) translate([r - e, 0]) circle(r = e, $fn = 16);
            }
}

module wall_mount() {
    difference() {
        union() {
            // 棚板
            in_bs_frame() shelf_slab(-shelf_w / 2, shelf_w, shelf_back_y);
            // 前端の止め
            if (lip) in_bs_frame() shelf_lip();
            // 壁板
            wall_plate();
            // 側板: 棚板の端と壁板の左右の端を hull でつなぐ
            for (i = [0, 1])
                hull() {
                    in_bs_frame() shelf_slab(side_x0s[i], side_t);
                    wall_slab(arm_x[i], side_t, max(wall_bottom_z, arm_top[i] - side_below_h), arm_top[i]);
                }
        }
        // ボルト穴（貫通）とボルト頭ポケット（下面から）
        in_bs_frame() bs2_at_bottom_mount() {
            translate([0, 0, -shelf_t - 0.1])
                cylinder(d = bs2_screw_d() + bolt_clearance, h = shelf_t + 0.2, $fn = 32);
            translate([0, 0, -shelf_t - 0.1])
                cylinder(d = head_pocket_d, h = head_pocket_h + 0.1, $fn = 48);
        }
        // 止め具: 裏面からポケット、手前にビスの通し穴
        at_anchor(1) pbst2_pocket_row_keyed(n = 2, clearance = pocket_clearance, join_play = join_play, depth = pocket_depth);
        // ポケットの下側を pocket_bottom_gap 広げる（止め具のローカル +Y = 下）
        if (pocket_bottom_gap > 0) at_anchor(1) {
            hw = pbst2_size()[0] / 2 + pocket_clearance;
            translate([-hw, 0, -0.1])
                cube([anchor_pitch + join_play + hw * 2, hw + pocket_bottom_gap, pocket_depth + 0.1]);
        }
        at_anchors() pbst2_screw_hole(board_t = front_t, z0 = pocket_depth, d = screw_hole_d);
    }
}

// 止め具の位置に子要素を配置（hikari_pbst2.scad の座標系: Z = 0 が壁の表面、+Z が部屋側）
// rotate([90,0,0]) で +Z が -Y（部屋側）になる
// さらに壁の面内で 180° 回して、止め具のローカル +X = 世界 -X（部屋から見て左）、+Y = 下にする。
// ツメ（+X と -Y）は左と上に来る
module at_anchor(i) {
    translate([anchors[i][0], wall_back_y, anchors[i][1]])
        rotate([90, 0, 0]) rotate([0, 0, 180])
            children();
}
module at_anchors() {
    for (i = [0:len(anchors) - 1]) at_anchor(i) children();
}

// フィットチェック用の止め具とビス。screw_out: ビスを手前に離す距離（分解図）
module wall_anchors(screw_out = 0) {
    at_anchors() {
        pbst2_block();
        pbst2_screw(wall_t + screw_out);
    }
}

// フィットチェック用 1/4"-20 カメラ用ネジ（ベースステーション座標）。頭が凹みの奥に当たった位置
module mount_bolt() {
    head_top = -shelf_t + head_pocket_h;  // 頭の座面
    color("silver") {
        translate([0, 0, head_top - head_h])
            cylinder(d = head_d, h = head_h, $fn = 48);
        translate([0, 0, head_top])
            cylinder(d = 5, h = bolt_len - thread_len, $fn = 24);  // ネジのない軸（太さは仮）
        translate([0, 0, head_top + bolt_len - thread_len])
            cylinder(d = bs2_screw_d(), h = thread_len, $fn = 24);
    }
}

// =============================================================================
// 組み立て
// =============================================================================
if (print_orientation) {
    // 壁に当たる面（Y = wall_back_y）を Z = 0 に
    rotate([-90, 0, 0]) translate([0, -wall_back_y, 0])
        if (print_support_blockers) {
            // ポケットの天井は短い辺 26mm 程度のブリッジで刷れるので、中にサポートを立てさせない
            at_anchor(1) {
                hw = pbst2_size()[0] / 2 + 3;
                translate([-hw, -hw, 0]) cube([anchor_pitch + hw * 2, hw * 2, pocket_depth]);
            }
            // ボルト穴と頭ポケット: 印刷時は穴の軸が傾くだけで天井は小さいので、サポートは要らない。
            // 中に残るとボルトの頭が入らなくなる
            in_bs_frame() bs2_at_bottom_mount()
                translate([0, 0, -shelf_t - 1])
                    cylinder(d = head_pocket_d + 2, h = shelf_t + 1.5, $fn = 32);
        } else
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
