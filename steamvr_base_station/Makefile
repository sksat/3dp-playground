# FreeCAD / SolidCraft 用モデルの生成（生成物は models/ 、git 管理外）
#
#   make step   公式 STEP を展開（models/index_basestation.stp、元の座標系のまま）
#   make fcstd  座標系を steamvr_base_station.scad に揃えた models/base_station.FCStd
#   make sc     同じく SolidCraft デザイン models/base_station.sc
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

.PHONY: step fcstd sc asm
