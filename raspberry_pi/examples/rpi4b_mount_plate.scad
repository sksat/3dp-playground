// Raspberry Pi 4B マウントプレート
// raspberry_pi ライブラリの使用例: 取付穴位置にスタンドオフを立てる
//
// 外形: 95mm x 66mm x 8mm（スタンドオフ込み）
// 使用ネジ: M2.5 x4（M2.5 ヒートセットインサート x4）
// 依存: raspberry_pi.scad, heat_insert.scad
//       フィットチェック用モデル: vendor/FreeCAD-library（tools/setup_vendor.sh）
//
// ビルド:
//   openscad -o rpi4b_mount_plate.stl -D 'show_pi=false' rpi4b_mount_plate.scad

use <../raspberry_pi.scad>
use <../../heat_insert/heat_insert.scad>

/* [表示設定] */
show_pi = true;  // フィットチェック用 Pi 4B モデル（印刷対象外）

/* [寸法] */
margin = 5;         // 基板外形からプレート端までの余白
plate_t = 2;        // プレート厚
standoff_h = 6;     // スタンドオフ高さ（プレート上面から基板裏面まで）

// =============================================================================
// 一般パラメータ
// =============================================================================
pcb = rpi4b_pcb_size();
standoff_d = rpi4b_hole_pad_d();  // パッド径に合わせる（部品に当たらない）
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
            rpi4b_at_holes()
                cylinder(h = standoff_h, d = standoff_d, $fn = 32);
    }
    // インサート穴（スタンドオフ上面から）
    translate([0, 0, plate_t + standoff_h])
        rpi4b_at_holes()
            m2p5_insert_hole();
}

if (show_pi)
    translate([0, 0, plate_t + standoff_h])
        rpi4b_model();
