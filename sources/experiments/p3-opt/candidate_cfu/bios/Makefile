# Candidate v2 BIOS: integration/litex/combined_mini_bios_v2 with the
# size-constrained P3 kernels.
#
# The three frozen translation units are replaced by absolute-path rules, so
# the candidate sources are used regardless of VPATH ordering.  No baseline
# file is modified; every other object keeps the frozen LiteX BIOS flags.

COURSE_CANDIDATE_DIR := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
COURSE_CANDIDATE_SRC := $(abspath $(COURSE_CANDIDATE_DIR)../vpath)

include $(COURSE_ROOT)/integration/litex/combined_mini_bios_v2/Makefile

VPATH := $(COURSE_CANDIDATE_SRC):$(VPATH)

# Size-constrained candidate configuration (see ../README.md):
#   scalar P3 : fused GEMV, hoisted Q5 parse, library Q22 requant
#   nano P3   : library Q5 (shift-round), constant-scale Q22 requant
student_mini_scalar.o student_mini_native_nano.o: CFLAGS += \
    -DP3_UNROLL=1 -DP3_SPLIT_GATE_UP=1 -DP3_LIB_Q5=0 -DP3_LIB_Q22=1 \
    -DNANO_LIB_Q5=1 -DNANO_LIB_Q22=1

student_mini_scalar.o: $(COURSE_CANDIDATE_SRC)/student_mini_scalar.c
	$(CC) -c $(CFLAGS) $< -o $@

student_mini_native_nano.o: $(COURSE_CANDIDATE_SRC)/student_mini_native_nano.c
	$(CC) -c $(CFLAGS) -O2 $< -o $@

operator_scalar.o: $(COURSE_CANDIDATE_SRC)/operator_scalar.c
	$(CC) -c $(CFLAGS) -DCOURSE_CFU $< -o $@

CFLAGS += -ffunction-sections -fdata-sections
LDFLAGS += -Wl,--gc-sections
