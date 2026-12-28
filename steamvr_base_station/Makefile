# FreeCAD / SolidCraft 用モデルの生成（生成物は models/ 、git 管理外）
#
#   make step   公式 STEP を展開（models/index_basestation.stp、元の座標系のまま）
#   make fcstd  座標系を steamvr_base_station.scad に揃えた models/base_station.FCStd
#   make sc     同じく SolidCraft デザイン models/base_station.sc
#   make slice  壁掛け台（examples/bs2_wall_mount.scad）を OrcaSlicer の CLI でスライス
#               → models/slice/bs2_wall_mount_t40.gcode.3mf（下向きの角度は TILT=30 などで変えられ、名前の数字も変わる）
#               スライス後に機種と可動範囲を検査し、通らなければ失敗する（ファイルは REFUSED.gcode.3mf に改名）
#               印刷は ../tools/print.sh models/slice/bs2_wall_mount_t40.gcode.3mf（送る前にもう一度検査する）
#               プリンター・設定・フィラメントは MACHINE / PROCESS / FILAMENT / BED で変えられる
#   make asm    ベースステーション + 電源プラグ（L 字）の SolidCraft アセンブリ
#               models/bs2_power_htc.sc（HTC 純正）と models/bs2_power_valve.sc（Valve 純正）
#
# 元データは vendor/IndexHardware（tools/setup_vendor.sh で取得）

FREECADCMD ?= freecadcmd
SOLIDCRAFT ?= solidcraft
SRC := ../vendor/IndexHardware/Basestation
STEP_ZIP := $(SRC)/index_basestation.stp.zip

step: models/index_basestation.stp
fcstd: models/base_station.FCStd
sc: models/base_station.sc
asm: models/bs2_power_htc.sc models/bs2_power_valve.sc

$(STEP_ZIP):
	../tools/setup_vendor.sh IndexHardware

models/index_basestation.stp: $(STEP_ZIP)
	mkdir -p models
	unzip -o -q $< -d models
	touch $@

models/base_station.FCStd: models/index_basestation.stp base_station_freecad.py
	$(FREECADCMD) base_station_freecad.py > /dev/null

models/base_station.sc: models/index_basestation.stp base_station_solidcraft.json
	$(SOLIDCRAFT) --cli run base_station_solidcraft.json --save $@ > /dev/null

models/bs2_power_%.sc: models/base_station.sc power_plug_%_solidcraft.json
	$(SOLIDCRAFT) --cli run power_plug_$*_solidcraft.json --save $@ > /dev/null

# --- スライス ---------------------------------------------------------------
# tools/slice.sh で OrcaSlicer の CLI に渡す（プリセットの展開、サポートブロッカー入りの 3MF、
# スライス後の機種・可動範囲の検査まで）。MACHINE / PROCESS / FILAMENT / BED / SUPPORT / BED_CENTER は
# 環境変数としてそのまま渡る。止め具のポケットにはサポートを立てない（サポートブロッカー）
OPENSCAD ?= openscad
WALL_MOUNT := examples/bs2_wall_mount.scad
WALL_MOUNT_DEPS := $(WALL_MOUNT) examples/bs2_wall_mount.json steamvr_base_station.scad ../hikari_pbst2/hikari_pbst2.scad
export MACHINE PROCESS FILAMENT BED SUPPORT BED_CENTER BBL_PROFILES ORCA

TILT ?= 40

models/bs2_wall_mount_t%.stl: $(WALL_MOUNT_DEPS)
	mkdir -p models
	$(OPENSCAD) --backend=manifold -p examples/bs2_wall_mount.json -P 印刷用 -D tilt=$* -o $@ $(WALL_MOUNT)

models/bs2_wall_mount_t%_blockers.stl: $(WALL_MOUNT_DEPS)
	mkdir -p models
	$(OPENSCAD) --backend=manifold -p examples/bs2_wall_mount.json -P 印刷用 -D tilt=$* -D print_support_blockers=true -o $@ $(WALL_MOUNT)

# 設定は変数で変わるので毎回スライスし直す
slice: models/bs2_wall_mount_t$(TILT).stl models/bs2_wall_mount_t$(TILT)_blockers.stl
	../tools/slice.sh models/bs2_wall_mount_t$(TILT).stl models/slice bs2_wall_mount_t$(TILT) models/bs2_wall_mount_t$(TILT)_blockers.stl

.PHONY: step fcstd sc asm slice
