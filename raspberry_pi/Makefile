# SolidCraft 用デザインの生成
#
#   make sc   向きを正規化した models/rpi4b.sc を生成（git 管理外）
#
# 元データは vendor/FreeCAD-library（tools/setup_vendor.sh で取得）

SOLIDCRAFT ?= solidcraft
RPI4B_STEP := ../vendor/FreeCAD-library/Computing/SingleBoardComputers/Raspberry/Raspberry\ Pi\ 4B/Raspberry\ Pi\ 4B.step

sc: models/rpi4b.sc

$(RPI4B_STEP):
	../tools/setup_vendor.sh FreeCAD-library

models/rpi4b.sc: $(RPI4B_STEP) rpi4b_solidcraft.json
	mkdir -p models
	$(SOLIDCRAFT) --cli run rpi4b_solidcraft.json --save $@ > /dev/null

.PHONY: sc
