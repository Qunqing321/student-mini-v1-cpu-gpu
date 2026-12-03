// SPDX-License-Identifier: Apache-2.0
// Candidate NanoChat P3 expert optimization.  This targets the runtime used by
// the delivered student_mini_native_nano.c, not the baseline P3 operator in
// student_mini_scalar.c.
#ifndef STUDENT_MINI_NATIVE_NANO_P3_OPT_H
#define STUDENT_MINI_NATIVE_NANO_P3_OPT_H

#include "student_mini_native_nano.h"

int mini_native_scalar_expert_opt(void *user, unsigned expert, const int8_t *x,
    float input_scale, const mini_native_model *model, uint16_t *output);

#endif
