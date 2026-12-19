// SteamVR Base Station 2.0 参照ライブラリ
// 外形寸法・1/4-20 取付インサート位置と、フィットチェック用 3D モデルの読み込み
//
// 外形: 74.8mm x 63.1mm x 78.6mm（幅 x 奥行き x 高さ、ゴムパッド込み）
// 取付: 1/4"-20 UNC インサート x2（底面・背面）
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

// use で読み込むと変数は見えないので関数で公開
function bs2_size() = _size;
function bs2_back_y() = _back_y;
function bs2_front_y() = _front_y;
function bs2_back_mount_z() = _back_mount_z;
function bs2_bottom_mount_recess() = _bottom_mount_recess;
function bs2_back_mount_recess() = _back_mount_recess;
function bs2_insert_len() = _insert_len;
function bs2_screw_d() = 6.35;   // 1/4"-20 呼び径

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
color("red") {
    bs2_at_bottom_mount() translate([0, 0, -10]) cylinder(d = bs2_screw_d(), h = 10 + _insert_len, $fn = 24);
    bs2_at_back_mount() translate([0, 0, -10]) cylinder(d = bs2_screw_d(), h = 10 + _insert_len, $fn = 24);
}
