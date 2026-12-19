// SteamVR Base Station 2.0 参照ライブラリ
// 外形寸法・1/4-20 取付インサート位置と、フィットチェック用 3D モデルの読み込み
//
// 外形: 74.8mm x 63.1mm x 78.6mm（幅 x 奥行き x 高さ、ゴムパッド込み）
// 取付: 1/4"-20 UNC インサート x2（底面・背面）
// 電源: 背面の 12V DC ジャック（5.5mm プラグ）。L 字プラグのモデルは HTC 版・Valve 版の 2 種（推定寸法、下記）
// 依存: vendor/IndexHardware（Valve 公式 CAD。取得: tools/setup_vendor.sh）
//
// 座標系（このライブラリの選択）:
//   原点 = 底面インサートの軸と接地面（ゴムパッド底面）の交点
//   +Z = 上、-Y = 前面（曲面カバー側）、+Y = 背面（端子側）、X = 幅方向（左右対称）
//   正面から見て右が +X
//
// 3D モデルの出典:
//   Valve IndexHardware（CC BY-NC-SA 4.0）https://github.com/ValveSoftware/IndexHardware
//   元データは Y が上、背面が Z=0、前面が +Z、接地面が Y=0、X は 1.785〜76.582。
//   rotate([90,0,0]) で Y→Z に倒し（このとき元の +Z = 前面は -Y を向く）、
//   底面インサートが原点に来るよう平行移動する。
//
// 寸法の出典: 公式 STEP（index_basestation.stp）の実測。公式図面
//   （index_basestation_ref_drawing.pdf）の 74.8 / 63.1 / 78.6 / 17.5 / 28.4+23.5 と一致
//
// 使用方法:
//   use <../steamvr_base_station.scad>
//   bs2_model();                              // フィットチェック用モデル
//   bs2_at_bottom_mount() cylinder(d = 6.5);  // 底面インサート位置（+Z が本体内向き）
//   bs2_at_back_mount() cylinder(d = 6.5);    // 背面インサート位置（+Z が本体内向き）
//   bs2_at_power_jack() cylinder(d = 10);     // 電源ジャック位置（+Z が本体内向き）
//   bs2_power_plug_in_jack("htc");            // ジャックに差した電源プラグ（"htc" / "valve"）

_index_dir = "../vendor/IndexHardware/Basestation/";

// =============================================================================
// 寸法
// =============================================================================

// 元 STL 座標での底面インサート軸（接地面上）の位置: [X, 接地面 Y, 背面からの Z]
_stl_origin = [39.187, 0, 17.495];

_size = [74.8, 63.06, 78.61];    // 幅 x 奥行き x 高さ（ゴムパッド込み）
_back_y = 17.495;                // 原点から背面までの距離（図面: 17.5）
_front_y = -45.562;              // 原点から前面（曲面カバー頂点）までの距離
_back_mount_z = 51.924;          // 背面インサート軸の高さ（図面: 28.4 + 23.5）
_bottom_mount_recess = 0.747;    // 接地面から底面インサート端面までの段差（パッド厚）
_back_mount_recess = 0.085;      // 背面からインサート端面までの段差
_insert_len = 7.62;              // インサート長（0.3"）
_body_bottom_r = 48.3;           // 底面前側の円弧半径（図面）

// 電源ジャック（STEP 実測。図面: 中央から 16.4、接地面から 28.4）
// 背面に φ9.46（面取り 0.5）の開口、その奥が φ8.38 x 深さ 3.0 の凹み。
// 凹みの底より奥（ジャック本体・センターピン）は公式モデルに無い（空洞）
_jack_pos = [16.38, 17.48, 28.42];  // 開口面の中心（背面パネル面は Y=17.48）
_jack_opening_d = 9.46;
_jack_bore_d = 8.38;
_jack_seat_depth = 3.0;            // 開口面から凹みの底まで

// use で読み込むと変数は見えないので関数で公開
function bs2_size() = _size;
function bs2_back_y() = _back_y;
function bs2_front_y() = _front_y;
function bs2_back_mount_z() = _back_mount_z;
function bs2_bottom_mount_recess() = _bottom_mount_recess;
function bs2_back_mount_recess() = _back_mount_recess;
function bs2_insert_len() = _insert_len;
function bs2_screw_d() = 6.35;   // 1/4"-20 呼び径
// 前面の下端の円弧（平面図）: [中心の Y, 半径]。X = 0 で前面（Y = bs2_front_y()）を通る
function bs2_front_arc() = [_front_y + _body_bottom_r, _body_bottom_r];
function bs2_power_jack_pos() = _jack_pos;
function bs2_power_jack_bore_d() = _jack_bore_d;
function bs2_power_jack_opening_d() = _jack_opening_d;
function bs2_power_jack_seat_depth() = _jack_seat_depth;

// 外形の包絡箱の最小・最大点
function bs2_bbox() = [[-_size[0] / 2, _front_y, 0], [_size[0] / 2, _back_y, _size[2]]];

// =============================================================================
// モジュール
// =============================================================================

// 底面インサート位置に子要素を配置
// 子要素の Z=0 = 接地面、+Z = 本体に入る向き（ネジの差し込み方向と同じ）
module bs2_at_bottom_mount() {
    children();
}

// 背面インサート位置に子要素を配置
// 子要素の Z=0 = 背面、+Z = 本体に入る向き（-Y 方向）
module bs2_at_back_mount() {
    translate([0, _back_y, _back_mount_z])
        rotate([90, 0, 0])
            children();
}

// 電源ジャック位置に子要素を配置
// 子要素の Z=0 = 背面（ジャック開口面）、+Z = 本体に入る向き（-Y 方向）
module bs2_at_power_jack() {
    translate(_jack_pos)
        rotate([90, 0, 0])
            children();
}

// 電源プラグ（ベースステーション側の端だけ、フィットチェック用・印刷対象外）
// 純正ケーブルは 2 種類あり、どちらも 5.5mm の筒の L 字プラグ（ジャック側は共通で、どちらの本体にも挿さる）。
// 胴の形が違う:
//   "htc"  : HTC 純正（アダプタ TC NE30W、HTC P/N 79H00142）。丸みのある胴が筒の軸方向に伸び、
//            ケーブルは胴の奥の端近くから横に出る。曲がりは背面から遠い
//   "valve": Valve 純正（V002348-00、アダプタ Chicony A16-010N1A）。平たいブロックが背面に沿って寝て、
//            ケーブルはブロックの長手方向の端から背面と平行に出る。曲がりは背面に近い
//
// 共通の座標系: Z=0 = 胴の筒側の面（背面パネルに当たる面）、+Z = ジャックから離れる向き、
//              金属の筒は -Z 側、ケーブルは -Y 方向に出る
//
// 寸法はすべて推定値（公式の寸法資料は無い）。筒の外径 5.5mm を基準に、写真上の比で見積もった。
// 誤差は ±30% 程度。実物を測ったら各モジュールの引数を差し替える
//   htc  : iFixit の HTC 純正アダプタの製品写真、VIVE Pro Eye ユーザーガイド p49 の図
//   valve: 形は iFixit の Valve 純正部品 V002348-00 の写真と、Valve クイックスタートガイドの図で確認。
//          寸法は同じ形・同じ印字（EVERLONG）のケーブルが写った中古出品の写真から見積もった
function bs2_power_plug_types() = ["htc", "valve"];
// ケーブルの出口（ブッシュの先）: [プラグ座標の位置, ケーブル径]。各モジュールの既定の寸法に対応
function bs2_power_plug_cable_exit(type) =
    type == "htc" ? [[0, -10 / 2 - 10, 12], 3.5]       // head_h / 2 + relief_len, relief_at
                  : [[0, -(30 - 6.5) - 6, 10 / 2], 4.5]; // (block_l - barrel_from_end) + relief_len, block_t / 2

module bs2_power_plug(type = "htc", cable_len = 20) {
    if (type == "htc")
        bs2_power_plug_htc(cable_len = cable_len);
    else if (type == "valve")
        bs2_power_plug_valve(cable_len = cable_len);
    else
        assert(false, str("unknown plug type: ", type, "（", bs2_power_plug_types(), "）"));
}

// 金属の筒（Z=0 から -Z へ）
module _bs2_plug_barrel(od, id, len) {
    color("silver")
        translate([0, 0, -len])
            difference() {
                cylinder(d = od, h = len, $fn = 48);
                translate([0, 0, -0.1]) cylinder(d = id, h = len + 0.2, $fn = 48);
            }
}

// HTC 純正: 胴は筒と同軸の角の丸い四角柱。ブッシュは胴の奥の端寄りから -Y に出る
module bs2_power_plug_htc(
    barrel_od = 5.5, barrel_id = 2.1, barrel_len = 9.5,
    head_len = 17,        // 背面に当たる面から胴の奥の端まで
    head_w = 10, head_h = 10, head_r = 3,  // 胴の断面（X x Y）と角R
    relief_at = 12,       // 背面に当たる面からブッシュの中心まで
    relief_d = 7, relief_len = 10,  // ブッシュ（胴の側面から先の長さ）
    cable_d = 3.5, cable_len = 20
) {
    _bs2_plug_barrel(barrel_od, barrel_id, barrel_len);
    color([0.25, 0.25, 0.25]) {
        // 胴
        linear_extrude(height = head_len)
            offset(r = head_r) offset(delta = -head_r)
                square([head_w, head_h], center = true);
        // ブッシュ（胴の中心から -Y へ）
        translate([0, 0, relief_at])
            rotate([90, 0, 0])
                cylinder(d = relief_d, h = head_h / 2 + relief_len, $fn = 48);
    }
    // ケーブルの根元（まっすぐ）
    color([0.12, 0.12, 0.12])
        translate([0, -head_h / 2 - relief_len, relief_at])
            rotate([90, 0, 0])
                cylinder(d = cable_d, h = cable_len, $fn = 32);
}

// Valve 純正: 角の丸い直方体のブロックの片端から筒が出て、反対の端から角形のブッシュを経てケーブルが出る
module bs2_power_plug_valve(
    barrel_od = 5.5, barrel_id = 2.1, barrel_len = 14,
    block_l = 30, block_w = 12, block_t = 10, block_r = 2,
    barrel_from_end = 6.5,  // ブロックの筒側の端から筒の中心まで
    relief_w = 8, relief_t = 7, relief_len = 6,
    cable_d = 4.5, cable_len = 20
) {
    $fn = 48;
    far = block_l - barrel_from_end;  // 筒の中心からブロックのケーブル側の端まで
    _bs2_plug_barrel(barrel_od, barrel_id, barrel_len);
    color([0.12, 0.12, 0.12]) {
        // ブロック（Z に平行な 4 辺を角R）
        linear_extrude(height = block_t)
            translate([-block_w / 2, -far])
                offset(r = block_r) offset(delta = -block_r)
                    square([block_w, block_l]);
        // ブッシュ（角形）
        translate([-relief_w / 2, -far - relief_len, (block_t - relief_t) / 2])
            cube([relief_w, relief_len, relief_t]);
        // ケーブルの根元（まっすぐ）
        translate([0, -far - relief_len, block_t / 2])
            rotate([90, 0, 0])
                cylinder(d = cable_d, h = cable_len);
    }
}

// ジャックに差した電源プラグ
//   type: "htc" / "valve"（bs2_power_plug() を参照）
//   angle: ケーブルの向き。ジャック軸（+Y）まわりの右ねじ方向の角度で、SolidCraft の
//          アセンブリ（Power jack ジョイントの angle）と同じ。0 = 下 -Z、90 = -X、180 = 上、270 = +X
//   pull: 差し込み位置（胴が背面に当たる位置）から引き抜いた距離
module bs2_power_plug_in_jack(type = "htc", angle = 0, pull = 0, cable_len = 20) {
    // bs2_at_power_jack() の中で rotate([180,0,0]) すると、プラグ座標 (x, y, z) は
    // ワールドの (x, z, -y) 方向になる: +Z（ジャックから離れる向き）→ +Y（本体の外）、
    // ケーブルの出る -Y → +Z（上）。プラグ軸まわりに 180 + angle 回すと
    // angle = 0 で下、90 で -X、180 で上、270 で +X（ワールド +Y まわりの右ねじ方向）
    bs2_at_power_jack()
        translate([0, 0, -pull])
            rotate([180, 0, 0])
                rotate([0, 0, 180 + angle])
                    bs2_power_plug(type = type, cable_len = cable_len);
}

// フィットチェック用 3D モデル（印刷対象外）
// 事前に tools/setup_vendor.sh で vendor/IndexHardware を取得しておくこと
module bs2_model() {
    color("dimgray")
        rotate([90, 0, 0])
            translate(-_stl_origin)
                import(str(_index_dir, "index_basestation.stl"));
}

// 外形の包絡箱（クリアランス確認用。前面の曲面は含まない箱）
module bs2_envelope() {
    b = bs2_bbox();
    translate(b[0]) cube(b[1] - b[0]);
}

// スタンドアロン実行時のプレビュー: モデルとインサート軸
bs2_model();
bs2_power_plug_in_jack("htc");
color("red") {
    bs2_at_bottom_mount() translate([0, 0, -10]) cylinder(d = bs2_screw_d(), h = 10 + _insert_len, $fn = 24);
    bs2_at_back_mount() translate([0, 0, -10]) cylinder(d = bs2_screw_d(), h = 10 + _insert_len, $fn = 24);
}
