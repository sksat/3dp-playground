// Raspberry Pi 参照ライブラリ
// 基板寸法・取付穴位置と、フィットチェック用 3D モデルの読み込み
//
// 対応ボード（board 引数）:
//   "5", "4B", "3B", "3A+", "Zero"（Zero / Zero W / Zero 2 W 共通）, "Pico", "Pico 2"
// 外形: 5 / 4B / 3B  85 x 56mm、3A+ 65 x 56mm、Zero 65 x 30mm、Pico / Pico 2  21 x 51mm
// 使用ネジ: Pi は M2.5（φ2.7 x4）、Pico は M2（φ2.1 x4）
// 依存: vendor/FreeCAD-library（4B / Pico の 3D モデル。取得: tools/setup_vendor.sh）
//       NopSCADlib（3B / 3A+ / Zero の 3D モデル）
//
// 座標系（XY は各ボードの公式メカニカル図面と同じ）:
//   原点 = 基板左下の角、基板裏面が Z=0、部品面が +Z（Z の基準はこのライブラリの選択）
//   注意: NopSCADlib の pcb() は基板中心が原点（裏面 Z=0）で、XY がずれる
//
//   Pi（横長）:   Y=0 の辺に電源 / HDMI、上辺に GPIO、X 最大の辺に USB / Ethernet
//   Pico（縦長）: Y=51 の辺に micro USB
//
// 3D モデルの出典:
//   4B, Pico: FreeCAD-library（CC-BY 3.0）https://github.com/FreeCAD/FreeCAD-library
//     元データは基板が XZ 平面に立った向き（部品面 +Y、長さ方向 -Z）なので、
//     rotate([90,0,0]) で Y→Z に倒し、基板裏面が Z=0 になるよう持ち上げる。
//   3B, 3A+, Zero: NopSCADlib の pcb(RPI3 / RPI3A / RPI0) を基板中心→左下角に平行移動
//   Pico 2: Pico のモデルで代用（外形・穴・ピン位置は同じ。搭載チップは異なる）
//   5: モデルなし（基板外形と穴のみ描画）
//
// 寸法の出典:
//   5: 公式メカニカル図面（RP-008347-DS）。基板厚は図面に記載なし（4B と同じと仮定）
//   4B, Pico: FreeCAD-library モデル実測（公式値と一致）。Pico 2: 公式データシート
//   3B, 3A+, Zero: NopSCADlib
//
// 使用方法:
//   use <../raspberry_pi.scad>
//   rpi_model("4B");                          // フィットチェック用モデル
//   rpi_at_holes("4B") cylinder(d = 2.5);     // 取付穴位置に配置
//   rpi_pico_at_pins() cylinder(d = 1);       // Pico のピン位置（$pin = 1〜40）

include <NopSCADlib/core.scad>
include <NopSCADlib/vitamins/pcbs.scad>

_freecad_dir = "../vendor/FreeCAD-library/Computing/SingleBoardComputers/Raspberry/";

// =============================================================================
// ボード寸法テーブル
// =============================================================================
// [名前, [長さ, 幅, 厚さ], 角R, 穴径, パッド径, 穴位置, モデル]
// モデル: ["freecad", ファイル, 元データの基板裏面 Y 座標] | ["nopscadlib", 型] | undef

_hole_pattern_85 = [[3.5, 3.5], [61.5, 3.5], [3.5, 52.5], [61.5, 52.5]];  // 58 x 49
_pico_spec = [[21, 51, 1], 0.5, 2.1, 3.8, [[4.8, 2], [16.2, 2], [4.8, 49], [16.2, 49]],
              ["freecad", "Raspberry Pi Pico/Raspberry Pi Pico-Pico-R3.stl", -0.5]];
_zero_spec = [[65, 30, 1.4], 3, 2.75, 6, [[3.5, 3.5], [61.5, 3.5], [3.5, 26.5], [61.5, 26.5]],
              ["nopscadlib", RPI0]];

_rpi_boards = [
    ["5",   [[85, 56, 1.6], 3, 2.7, 6, _hole_pattern_85, undef]],
    ["4B",  [[85, 56, 1.6], 3, 2.7, 6, _hole_pattern_85,
             ["freecad", "Raspberry Pi 4B/Raspberry Pi 4B.stl", -1.6]]],
    ["3B",  [[85, 56, 1.4], 3, 2.75, 6, _hole_pattern_85, ["nopscadlib", RPI3]]],
    ["3A+", [[65, 56, 1.4], 3, 2.75, 6, _hole_pattern_85, ["nopscadlib", RPI3A]]],
    ["Zero",     _zero_spec],
    ["Zero W",   _zero_spec],
    ["Zero 2 W", _zero_spec],
    ["Pico",   _pico_spec],
    ["Pico 2", _pico_spec],
];

// =============================================================================
// 寸法関数（use で読み込むと変数は見えないので関数で公開）
// =============================================================================

function rpi_boards() = [for (b = _rpi_boards) b[0]];

function _rpi_spec(board) =
    let (m = [for (b = _rpi_boards) if (b[0] == board) b[1]])
    assert(len(m) == 1, str("raspberry_pi: unknown board \"", board, "\" (", rpi_boards(), ")"))
    m[0];

function rpi_pcb_size(board) = _rpi_spec(board)[0];
function rpi_corner_r(board) = _rpi_spec(board)[1];
function rpi_hole_d(board) = _rpi_spec(board)[2];
function rpi_hole_pad_d(board) = _rpi_spec(board)[3];  // スタンドオフ径の目安
function rpi_hole_positions(board) = _rpi_spec(board)[4];
function rpi_has_model(board) = !is_undef(_rpi_spec(board)[5]);

// Pico / Pico 2 のピンヘッダ用スルーホール（φ1.0、2.54mm ピッチ、片側 20 本）
// ピン番号順: 1〜20 は左列を上（USB 側）から下へ、21〜40 は右列を下から上へ
// 戻り値の index 0 が 1 番ピン（GP0）
function rpi_pico_pin_positions() = [
    for (i = [0:19]) [1.61, 49.63 - i * 2.54],
    for (i = [0:19]) [19.39, 1.37 + i * 2.54],
];

// =============================================================================
// モジュール
// =============================================================================

// 取付穴位置に子要素を配置（Z=0 = 基板裏面）
module rpi_at_holes(board) {
    for (p = rpi_hole_positions(board))
        translate([p[0], p[1], 0])
            children();
}

// Pico のピン位置に子要素を配置（$pin にピン番号 1〜40 が入る）
module rpi_pico_at_pins() {
    pins = rpi_pico_pin_positions();
    for (i = [0:len(pins) - 1])
        let ($pin = i + 1)
            translate([pins[i][0], pins[i][1], 0])
                children();
}

// 基板外形（角R付き、穴なし）: クリアランス確認やくり抜き用
module rpi_pcb_outline(board, h = undef) {
    s = rpi_pcb_size(board);
    r = rpi_corner_r(board);
    linear_extrude(height = is_undef(h) ? s[2] : h)
        if (r > 0)
            hull()
                for (x = [r, s[0] - r], y = [r, s[1] - r])
                    translate([x, y]) circle(r = r, $fn = 32);
        else
            square([s[0], s[1]]);
}

// フィットチェック用 3D モデル（印刷対象外）
// FreeCAD-library のモデルは事前に tools/setup_vendor.sh で取得しておくこと
// モデルが無いボードは基板外形と取付穴のみ描画する
module rpi_model(board) {
    m = _rpi_spec(board)[5];
    if (is_undef(m)) {
        echo(str("raspberry_pi: no 3D model for \"", board, "\", drawing the board outline only"));
        color("green") difference() {
            rpi_pcb_outline(board);
            rpi_at_holes(board)
                translate([0, 0, -0.1])
                    cylinder(d = rpi_hole_d(board), h = rpi_pcb_size(board)[2] + 0.2, $fn = 24);
        }
    } else if (m[0] == "freecad") {
        color("green")
            translate([0, 0, -m[2]])
                rotate([90, 0, 0])
                    import(str(_freecad_dir, m[1]));
    } else if (m[0] == "nopscadlib") {
        translate([pcb_length(m[1]) / 2, pcb_width(m[1]) / 2, 0])
            pcb(m[1]);
    }
}

// スタンドアロン実行時のプレビュー: 全ボードを並べる
_preview = ["5", "4B", "3B", "3A+", "Zero", "Pico 2"];
for (i = [0:len(_preview) - 1])
    translate([(i % 3) * 100, -floor(i / 3) * 75, 0])
        rpi_model(_preview[i]);
