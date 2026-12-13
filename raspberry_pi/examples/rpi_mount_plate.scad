// Raspberry Pi マウントプレート
// raspberry_pi ライブラリの使用例: 取付穴位置にスタンドオフを立てる
//
// 外形: 基板 + 余白 5mm（4B: 95mm x 66mm x 8mm、スタンドオフ込み）
// 使用ネジ: M2.5 x4（M2.5 ヒートセットインサート x4）
// 依存: raspberry_pi.scad, heat_insert.scad
//       フィットチェック用モデル: vendor/FreeCAD-library（tools/setup_vendor.sh）
//
// ビルド:
//   openscad -o rpi_mount_plate.stl -D 'board="4B"' -D 'show_pi=false' rpi_mount_plate.scad

use <../raspberry_pi.scad>
use <../../heat_insert/heat_insert.scad>

/* [ボード] */
board = "4B"; // ["5", "4B", "3B", "3A+", "Zero"]

/* [表示設定] */
show_pi = true;  // フィットチェック用モデル（印刷対象外）

/* [寸法] */
margin = 5;         // 基板外形からプレート端までの余白
plate_t = 2;        // プレート厚
standoff_h = 6;     // スタンドオフ高さ（プレート上面から基板裏面まで）

// =============================================================================
// 一般パラメータ
// =============================================================================
pcb = rpi_pcb_size(board);
standoff_d = rpi_hole_pad_d(board);  // パッド径に合わせる（部品に当たらない）
plate_size = [pcb[0] + margin * 2, pcb[1] + margin * 2];

// =============================================================================
// 組み立て
// =============================================================================
color("white") difference() {
    union() {
        // プレート（基板と同じ角R + 余白）
        translate([-margin, -margin, 0])
            linear_extrude(height = plate_t)
                offset(r = margin) offset(delta = -margin)
                    square(plate_size);
        // スタンドオフ
        translate([0, 0, plate_t])
            rpi_at_holes(board)
                cylinder(h = standoff_h, d = standoff_d, $fn = 32);
    }
    // インサート穴（スタンドオフ上面から）
    translate([0, 0, plate_t + standoff_h])
        rpi_at_holes(board)
            m2p5_insert_hole();
}

if (show_pi)
    translate([0, 0, plate_t + standoff_h])
        rpi_model(board);
