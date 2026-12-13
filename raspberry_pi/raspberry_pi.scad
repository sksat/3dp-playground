// Raspberry Pi 参照ライブラリ
// 基板寸法・取付穴位置と、フィットチェック用の外部 3D モデル読み込み
//
// 外形: 85mm x 56mm x 1.6mm（Pi 4B 基板。部品込みの高さは約 16mm）
// 使用ネジ: M2.5（取付穴 φ2.7 x4）
// 依存: vendor/FreeCAD-library（3D モデル。取得: tools/setup_vendor.sh）
//
// 座標系（XY は公式メカニカル図面と同じ）:
//   原点 = 基板左下の角、基板裏面が Z=0、部品面が +Z（Z の基準はこのライブラリの選択）
//   注意: NopSCADlib の pcb(RPI4) は基板中心が原点・基板表面が Z=0 で、これとは異なる
//   Y=0 の辺: USB-C / micro HDMI / オーディオ
//   Y=56 の辺: GPIO ヘッダ
//   X=85 の辺: USB / Ethernet
//
// 3D モデル: FreeCAD-library "Raspberry Pi 4B"（CC-BY 3.0）
//   https://github.com/FreeCAD/FreeCAD-library
//   元データは基板が XZ 平面に立った向き（部品面 +Y、表面 Y=0）なので、
//   rotate([90,0,0]) で Y→Z に倒し、基板厚ぶん持ち上げて裏面を Z=0 にする。
//
// 使用方法:
//   use <../raspberry_pi.scad>
//   rpi4b_model();                       // フィットチェック用モデル
//   rpi4b_at_holes() cylinder(d = 2.5);  // 取付穴位置に配置

// =============================================================================
// Raspberry Pi 4B 寸法
// =============================================================================
// use で読み込むと変数は見えないので、関数として公開する

function rpi4b_pcb_size() = [85, 56, 1.6];  // 厚さはモデル実測値（公称 1.4mm の資料もある）
function rpi4b_corner_r() = 3;
function rpi4b_hole_d() = 2.7;   // M2.5 用
function rpi4b_hole_pad_d() = 6; // 穴周りの銅箔パッド径（スタンドオフ径の目安）
function rpi4b_hole_positions() = [
    [3.5, 3.5], [61.5, 3.5],
    [3.5, 52.5], [61.5, 52.5],
];

// =============================================================================
// モジュール
// =============================================================================

// 取付穴位置に子要素を配置（Z=0 = 基板裏面）
module rpi4b_at_holes() {
    for (p = rpi4b_hole_positions())
        translate([p[0], p[1], 0])
            children();
}

// 基板外形（角R付き、穴なし）: クリアランス確認やくり抜き用
module rpi4b_pcb_outline(h = undef) {
    s = rpi4b_pcb_size();
    r = rpi4b_corner_r();
    linear_extrude(height = is_undef(h) ? s[2] : h)
        hull()
            for (x = [r, s[0] - r], y = [r, s[1] - r])
                translate([x, y]) circle(r = r, $fn = 32);
}

// フィットチェック用 3D モデル（印刷対象外）
// 事前に tools/setup_vendor.sh で vendor/FreeCAD-library を取得しておくこと
module rpi4b_model() {
    color("green")
        translate([0, 0, rpi4b_pcb_size()[2]])
            rotate([90, 0, 0])
                import("../vendor/FreeCAD-library/Computing/SingleBoardComputers/Raspberry/Raspberry Pi 4B/Raspberry Pi 4B.stl");
}

// スタンドアロン実行時のプレビュー
rpi4b_model();
