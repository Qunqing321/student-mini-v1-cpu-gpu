# Full-SoC GDS config: same as config.mk, plus the 25 synthesized ROM bank GDS.
include /mnt/d/student-mini-v1-cpu-gpu-build/top-fullsoc/config.mk

BANK_GDS := $(sort $(wildcard /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_*/nanosw/6_final.gds))
$(info FULLSOC_BANK_GDS_COUNT=$(words $(BANK_GDS)))
export ADDITIONAL_GDS += $(BANK_GDS)
