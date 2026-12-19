# FreeCAD / SolidCraft 用モデルの生成（生成物は models/ 、git 管理外）
#
#   make step   公式 STEP を展開（models/index_basestation.stp、元の座標系のまま）
#   make fcstd  座標系を steamvr_base_station.scad に揃えた models/base_station.FCStd
#   make sc     同じく SolidCraft デザイン models/base_station.sc
#   make slice  壁掛け台（examples/bs2_wall_mount.scad）を OrcaSlicer の CLI でスライス
#               → models/slice/bs2_wall_mount.gcode.3mf（bambu job start --upload で印刷できる）
#               スライス後に機種と可動範囲を検査し、通らなければ失敗する（ファイルは REFUSED.gcode.3mf に改名）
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
# OrcaSlicer 同梱のプロファイルは独自形式なので、Bambu Studio の JSON プリセットを
# tools/bbl_profile.py で 1 ファイルにまとめて渡す。止め具のポケットにはサポートを立てない
# （サポートブロッカーを tools/orca_project_3mf.py で 3MF に入れる）
ORCA ?= orca-slicer
OPENSCAD ?= openscad
BBL_PROFILES ?= /opt/bambustudio-bin/resources/profiles/BBL
MACHINE ?= Bambu Lab A1 mini 0.4 nozzle
PROCESS ?= 0.20mm Standard @BBL A1M
FILAMENT ?= Generic PETG @BBL A1M
BED ?= Textured PEI Plate
SUPPORT ?= tree(auto)
BED_CENTER ?= 90 90
# スライス結果の検査（tools/check_gcode.py）: 開始 G コードの機種名と、全移動が機種の可動範囲内か。
# 通らなければ make slice は失敗する。MACHINE を変えたらこれも合わせる
CHECK_MACHINE ?= A1 mini
WALL_MOUNT := examples/bs2_wall_mount.scad
WALL_MOUNT_DEPS := $(WALL_MOUNT) examples/bs2_wall_mount.json steamvr_base_station.scad ../hikari_pbst2/hikari_pbst2.scad

models/bs2_wall_mount.stl: $(WALL_MOUNT_DEPS)
	mkdir -p models
	$(OPENSCAD) --backend=manifold -p examples/bs2_wall_mount.json -P 印刷用 -o $@ $(WALL_MOUNT)

models/bs2_wall_mount_blockers.stl: $(WALL_MOUNT_DEPS)
	mkdir -p models
	$(OPENSCAD) --backend=manifold -p examples/bs2_wall_mount.json -P 印刷用 -D print_support_blockers=true -o $@ $(WALL_MOUNT)

models/bs2_wall_mount.3mf: models/bs2_wall_mount.stl models/bs2_wall_mount_blockers.stl ../tools/orca_project_3mf.py
	python3 ../tools/orca_project_3mf.py models/bs2_wall_mount.stl $@ $(BED_CENTER) models/bs2_wall_mount_blockers.stl

# プロファイルは変数で変わるので毎回作り直す
slice: models/bs2_wall_mount.3mf
	mkdir -p models/profiles models/slice
	python3 ../tools/bbl_profile.py $(BBL_PROFILES) machine "$(MACHINE)" models/profiles/machine.json
	python3 ../tools/bbl_profile.py $(BBL_PROFILES) process "$(PROCESS)" models/profiles/process.json \
		"curr_bed_type=$(BED)" enable_support=1 "support_type=$(SUPPORT)"
	python3 ../tools/bbl_profile.py $(BBL_PROFILES) filament "$(FILAMENT)" models/profiles/filament.json
	rm -f models/slice/*
	$(ORCA) --load-settings "models/profiles/machine.json;models/profiles/process.json" \
		--load-filaments models/profiles/filament.json --orient 0 --arrange 0 --slice 0 \
		--export-statistics --export-3mf bs2_wall_mount.gcode.3mf --outputdir models/slice \
		models/bs2_wall_mount.3mf > models/slice/orca.log 2>&1
	python3 -c "import json; r = json.load(open('models/slice/result.json')); \
		s = json.load(open('models/slice/plate_1.statistics.json'))['summary']; \
		print(r['error_string'], '%d min, %.1f g' % (s['time'] / 60, s['weight'])); \
		[print('warning:', w['text']) for w in r.get('warnings', [])]"
	python3 ../tools/check_gcode.py models/slice/bs2_wall_mount.gcode.3mf "$(CHECK_MACHINE)" \
		|| { mv models/slice/bs2_wall_mount.gcode.3mf models/slice/REFUSED.gcode.3mf; exit 1; }

.PHONY: step fcstd sc asm slice
