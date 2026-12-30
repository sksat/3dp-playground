# 壁掛け台のスライス
#
#   make slice  base_station_wall_mount.scad を OrcaSlicer の CLI でスライス
#               → models/slice/base_station_wall_mount_t40.gcode.3mf（下向きの角度は TILT=30 などで変えられ、名前の数字も変わる）
#               スライス後に機種と可動範囲を検査し、通らなければ失敗する（ファイルは REFUSED.gcode.3mf に改名）
#               印刷は ../tools/print.sh models/slice/base_station_wall_mount_t40.gcode.3mf（送る前にもう一度検査する）
#               プリンター・設定・フィラメントは MACHINE / PROCESS / FILAMENT / BED で変えられる
#
# tools/slice.sh で OrcaSlicer の CLI に渡す（プリセットの展開、サポートブロッカー入りの 3MF、
# スライス後の機種・可動範囲の検査まで）。MACHINE / PROCESS / FILAMENT / BED / SUPPORT / BED_CENTER は
# 環境変数としてそのまま渡る。止め具のポケットにはサポートを立てない（サポートブロッカー）
# フィットチェック用のベースステーションのモデルは印刷用の出力には含まれないので、vendor/ は要らない

OPENSCAD ?= openscad
NAME := base_station_wall_mount
SRC := $(NAME).scad
DEPS := $(SRC) $(NAME).json ../steamvr_base_station/steamvr_base_station.scad ../hikari_pbst2/hikari_pbst2.scad
export MACHINE PROCESS FILAMENT BED SUPPORT BED_CENTER BBL_PROFILES ORCA

TILT ?= 40

models/$(NAME)_t%.stl: $(DEPS)
	mkdir -p models
	$(OPENSCAD) --backend=manifold -p $(NAME).json -P 印刷用 -D tilt=$* -o $@ $(SRC)

models/$(NAME)_t%_blockers.stl: $(DEPS)
	mkdir -p models
	$(OPENSCAD) --backend=manifold -p $(NAME).json -P 印刷用 -D tilt=$* -D print_support_blockers=true -o $@ $(SRC)

# 設定は変数で変わるので毎回スライスし直す
slice: models/$(NAME)_t$(TILT).stl models/$(NAME)_t$(TILT)_blockers.stl
	../tools/slice.sh models/$(NAME)_t$(TILT).stl models/slice $(NAME)_t$(TILT) models/$(NAME)_t$(TILT)_blockers.stl

.PHONY: slice
