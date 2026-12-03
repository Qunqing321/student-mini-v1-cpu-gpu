// SPDX-License-Identifier: Apache-2.0
// Candidate CPU P3 optimization.  This file is intentionally separate from
// software/student_mini_scalar.c: the frozen baseline and its evidence remain
// untouched, and the candidate dispatches P3 here while delegating P1/P2 to
// the baseline implementation.
#ifndef STUDENT_MINI_SCALAR_P3_OPT_H
#define STUDENT_MINI_SCALAR_P3_OPT_H

#include "student_mini_scalar.h"

void student_mini_execute_p3_opt(const uint8_t *record, student_mini_result *result);
void student_mini_execute_opt(const uint8_t *record, student_mini_result *result);

#endif
