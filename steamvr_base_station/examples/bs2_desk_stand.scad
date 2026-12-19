// SteamVR Base Station 2.0 置き台
// steamvr_base_station ライブラリの使用例: 底面の 1/4"-20 インサートに下からボルトで固定する
//
// 外形: 86.8mm x 75.1mm x 8mm（本体外形 + 余白 6mm）
// 使用ネジ: 1/4"-20 六角ボルト 3/8"（9.5mm）x1
// 依存: steamvr_base_station.scad
//       フィットチェック用モデル: vendor/IndexHardware（tools/setup_vendor.sh）
//
// 電源プラグ: 公式ケーブルは L 字プラグ。下向き（plug_angle = 0）に差すとブッシュとケーブルが
//   接地面より下まで来て置き台の後端にかかるため、ジャックの真下に切り欠きを入れて逃がす。
//   横向き・上向きなら切り欠きは不要（プラグは plug_angle で回せる）
//
// ボルト長の計算:
//   ねじ込み量 = ボルト長 - (plate_t - head_pocket_h) - パッド段差 0.75mm
//   3/8" の場合 9.5 - 3.5 - 0.75 ≒ 5.3mm（インサート長 7.62mm 未満なので底付きしない）
//   1/2"（12.7mm）だと 8.5mm になりインサートを突き抜けるので使わない
//
// ビルド:
//   openscad -o bs2_desk_stand.stl -D 'show_base_station=false' -D 'show_power_plug=false' bs2_desk_stand.scad

use <../steamvr_base_station.scad>

/* [表示設定] */
show_base_station = true;  // フィットチェック用モデル（印刷対象外）
show_power_plug = true;    // 電源プラグ（L 字。印刷対象外）
plug_angle = 0;            // [0:15:345] プラグの向き（0 = 下、90 = -X、180 = 上、270 = +X）

/* [寸法] */
margin = 6;            // 本体外形からプレート端までの余白
plate_t = 8;           // プレート厚
corner_r = 6;          // プレート角R
bolt_clearance = 0.5;  // ボルト穴のクリアランス
head_af = 11.11;       // ボルト頭の対辺（1/4" 六角: 7/16"）
head_pocket_h = 4.5;   // ボルト頭ポケット深さ（頭高 4.37mm + 余裕）
head_tolerance = 0.4;  // ボルト頭ポケットのクリアランス（対辺に加算）
cable_notch_w = 10;    // ケーブル逃げの切り欠き幅（ブッシュ幅 8 + 余裕）
cable_notch_y = 18.5;  // 切り欠きの奥端（Y。ブッシュは Y 18.98〜25.98、背面は Y=17.48）

// =============================================================================
// 一般パラメータ
// =============================================================================
bbox = bs2_bbox();
plate_min = [bbox[0][0] - margin, bbox[0][1] - margin];
plate_size = [bbox[1][0] - bbox[0][0] + margin * 2, bbox[1][1] - bbox[0][1] + margin * 2];

// 対辺 → 外接円直径（circle($fn=6) は外接円で指定）
head_pocket_d = (head_af + head_tolerance) / cos(30);

// =============================================================================
// 組み立て
// =============================================================================
color("white") difference() {
    // プレート（上面 Z=0 が本体の接地面）
    translate([plate_min[0], plate_min[1], -plate_t])
        linear_extrude(height = plate_t)
            offset(r = corner_r) offset(delta = -corner_r)
                square(plate_size);
    // ボルト穴（貫通）
    bs2_at_bottom_mount()
        translate([0, 0, -plate_t - 0.1])
            cylinder(d = bs2_screw_d() + bolt_clearance, h = plate_t + 0.2, $fn = 32);
    // ケーブル逃げ（ジャックの真下、後端から切り欠く）
    translate([bs2_power_jack_pos()[0] - cable_notch_w / 2, cable_notch_y, -plate_t - 0.1])
        cube([cable_notch_w, plate_min[1] + plate_size[1] - cable_notch_y + 0.1, plate_t + 0.2]);
    // ボルト頭ポケット（下面から）
    bs2_at_bottom_mount()
        translate([0, 0, -plate_t - 0.1])
            cylinder(d = head_pocket_d, h = head_pocket_h + 0.1, $fn = 6);
}

if (show_base_station)
    bs2_model();
if (show_power_plug)
    bs2_power_plug_in_jack(angle = plug_angle);
