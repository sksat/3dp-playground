# SolidCraft 用デザインの生成
#
#   make sc   向きを正規化した models/*.sc を生成（git 管理外）
#
# 元データは vendor/FreeCAD-library（tools/setup_vendor.sh で取得）

SOLIDCRAFT ?= solidcraft
BOARDS := ../vendor/FreeCAD-library/Computing/SingleBoardComputers/Raspberry
RPI4B_STEP := $(BOARDS)/Raspberry\ Pi\ 4B/Raspberry\ Pi\ 4B.step
PICO_STEP := $(BOARDS)/Raspberry\ Pi\ Pico/Pico-R3.step

sc: models/rpi4b.sc models/rpi_pico.sc

$(RPI4B_STEP) $(PICO_STEP):
	../tools/setup_vendor.sh FreeCAD-library

models/rpi4b.sc: $(RPI4B_STEP) rpi4b_solidcraft.json
	mkdir -p models
	$(SOLIDCRAFT) --cli run rpi4b_solidcraft.json --save $@ > /dev/null

models/rpi_pico.sc: $(PICO_STEP) rpi_pico_solidcraft.json
	mkdir -p models
	$(SOLIDCRAFT) --cli run rpi_pico_solidcraft.json --save $@ > /dev/null

.PHONY: sc
