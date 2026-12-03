// SPDX-License-Identifier: Apache-2.0
// Candidate CPU P3 (MoE expert FFN) optimization.
//
// This is a candidate, not a replacement for the frozen baseline in
// software/student_mini_scalar.c.  It preserves the baseline's validation,
// status codes, output bit patterns and primitive witnesses, and is intended
// to be selected explicitly by a candidate firmware or host harness.
//
// Optimizations (items 1-6):
//   1. gate/up dot products are fused into one input pass;
//   2. the kernel is specialized for the frozen 16x16 P3 shape;
//   3. scale products, validation and FP32 bit extraction are hoisted per row;
//   4. the silu_q11(g) * u product is evaluated in INT32, which is exact for
//      two INT16 operands, before widening for the Q22 requantizer;
//   5. route_weight == 0 exits before the expert math and writes canonical +0;
//   6. the hot loops are 4x unrolled by hand; the candidate build adds
//      -O3 -finline-functions -funroll-loops (see README/build harness).
//
// The arithmetic order of every reduction is unchanged, so the candidate is
// expected to be bit-exact against the baseline.  The host/RV32IM harness
// verifies that expectation on every delivered P3 vector.

#include "student_mini_scalar_p3_opt.h"
#include "operator_scalar.h"

#include <stdint.h>
#include <string.h>

static uint32_t p3_word(const uint8_t *p, unsigned index) {
    p += 4u * index;
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static float p3_real(const uint8_t *p, unsigned index) {
    union { uint32_t u; float f; } value = {.u = p3_word(p, index)};
    return value.f;
}

static int p3_valid_scale(float value) {
    return value >= 0x1p-16f && value <= 0x1p16f;
}

/* Same signed round-to-nearest-even integer division as the baseline. */
static int64_t p3_rne(int64_t numerator, int64_t denominator) {
    uint64_t magnitude = numerator < 0
        ? (uint64_t)(-(numerator + 1)) + 1u
        : (uint64_t)numerator;
    uint64_t quotient = magnitude / (uint64_t)denominator;
    uint64_t remainder = magnitude % (uint64_t)denominator;
    if (remainder * 2u > (uint64_t)denominator
        || (remainder * 2u == (uint64_t)denominator && (quotient & 1u))) {
        ++quotient;
    }
    return numerator < 0 ? -(int64_t)quotient : (int64_t)quotient;
}

/* Exact copy of operator_scalar.c's unsigned RNE division. */
static uint64_t p3_round_divide_even(uint64_t numerator, uint64_t denominator) {
    uint64_t quotient = numerator / denominator;
    uint64_t remainder = numerator % denominator;
    uint64_t half = denominator >> 1;
    if (remainder > half
        || (remainder == half && (denominator & 1u) == 0u && (quotient & 1u))) {
        ++quotient;
    }
    return quotient;
}

typedef struct {
    uint32_t significand;
    int shift;
    int valid;
} p3_q5_scale;

typedef struct {
    uint32_t significand;
    int shift;
    int valid;
} p3_q22_scale;

/* Hoisted form of course_int32_scale_to_q5_11's scale parsing. */
static p3_q5_scale p3_prepare_q5(float scale) {
    p3_q5_scale prepared = {0u, 0, 0};
    if (!p3_valid_scale(scale)) {
        return prepared;
    }
    union { float f; uint32_t u; } bits = {.f = scale};
    uint32_t word = bits.u;
    int exponent = (int)((word >> 23) & 0xffu);
    prepared.significand = UINT32_C(0x800000) | (word & 0x7fffffu);
    prepared.shift = exponent - 139;
    prepared.valid = 1;
    return prepared;
}

/* Hoisted form of course_q22_requantize_int8's scale parsing. */
static p3_q22_scale p3_prepare_q22(float scale) {
    p3_q22_scale prepared = {0u, 0, 0};
    if (!p3_valid_scale(scale)) {
        return prepared;
    }
    union { float f; uint32_t u; } bits = {.f = scale};
    uint32_t word = bits.u;
    int exponent = (int)((word >> 23) & 0xffu);
    prepared.significand = UINT32_C(0x800000) | (word & 0x7fffffu);
    prepared.shift = 128 - exponent;
    prepared.valid = 1;
    return prepared;
}

/* Exact integer half of course_int32_scale_to_q5_11 after scale parsing. */
static int p3_q5_apply(int32_t value, const p3_q5_scale *scale, int16_t *result) {
    if (!scale->valid) {
        return -2;
    }
    uint64_t magnitude = value < 0
        ? (uint64_t)(-(int64_t)value)
        : (uint64_t)value;
    uint64_t product = magnitude * (uint64_t)scale->significand;
    uint64_t scaled = scale->shift >= 0
        ? product << scale->shift
        : p3_round_divide_even(product, UINT64_C(1) << -scale->shift);
    if (value < 0) {
        *result = scaled >= 32768u ? INT16_MIN : (int16_t)-(int32_t)scaled;
    } else {
        *result = scaled >= 32767u ? INT16_MAX : (int16_t)scaled;
    }
    return 0;
}

/* Exact integer half of course_q22_requantize_int8 after scale parsing. */
static int p3_q22_apply(int64_t value, const p3_q22_scale *scale, int8_t *result) {
    if (!scale->valid) {
        return -2;
    }
    if (value < -INT64_C(140737488355328)
        || value > INT64_C(140737488355327)) {
        return -3;
    }
    uint64_t magnitude = value < 0 ? (uint64_t)(-value) : (uint64_t)value;
    uint64_t numerator;
    if (scale->shift >= 0) {
        if (magnitude > (UINT64_MAX >> scale->shift)) {
            *result = value < 0 ? INT8_MIN : INT8_MAX;
            return 0;
        }
        numerator = magnitude << scale->shift;
    } else {
        numerator = magnitude >> -scale->shift;
    }
    uint64_t rounded = p3_round_divide_even(numerator, (uint64_t)scale->significand);
    if (value < 0) {
        *result = rounded >= 128u ? INT8_MIN : (int8_t)-(int32_t)rounded;
    } else {
        *result = rounded >= 127u ? INT8_MAX : (int8_t)rounded;
    }
    return 0;
}

void student_mini_execute_p3_opt(const uint8_t *record, student_mini_result *result) {
    memset(result, 0, sizeof(*result));

    if (p3_word(record, 0) != 0x31494e4d || p3_word(record, 1) != 3) {
        result->status = 1;
        return;
    }

    unsigned rows = p3_word(record, 4);
    if (!rows || rows > 2
        || p3_word(record, 8) != 16 || p3_word(record, 9) != 16) {
        result->status = 1;
        return;
    }
    for (unsigned row = 0; row < rows; ++row) {
        if (p3_word(record, 14 + row) >= 2) {
            result->status = 1;
            return;
        }
    }
    for (unsigned index = 16; index <= 20; ++index) {
        if (!p3_valid_scale(p3_real(record, index))) {
            result->status = 4;
            return;
        }
    }
    /* The adapter, not this kernel, owns bus-fault injection. */
    if (p3_word(record, 12) & 1u) {
        result->status = 6;
        return;
    }

    const int8_t *x = (const int8_t *)(record + 128);
    const int8_t *gate = x + 32 + 96 + 64 + 16 + 64;
    const int8_t *up = gate + 512;
    const int8_t *down = up + 512;

    float input_scale = p3_real(record, 16);
    float gate_scale = input_scale * p3_real(record, 17);
    float up_scale = input_scale * p3_real(record, 18);
    float intermediate_scale = p3_real(record, 19);
    float down_scale = p3_real(record, 20);

    p3_q5_scale gate_prepared = p3_prepare_q5(gate_scale);
    p3_q5_scale up_prepared = p3_prepare_q5(up_scale);
    p3_q22_scale requant_prepared = p3_prepare_q22(intermediate_scale);

    for (unsigned row = 0; row < rows; ++row) {
        unsigned expert = p3_word(record, 14 + row);
        const int8_t *g = gate + expert * 256;
        const int8_t *u = up + expert * 256;
        const int8_t *d = down + expert * 256;
        const int8_t *xr = x + row * 16;
        float route = p3_real(record, 23 + row);

        /* RTL has an explicit route_weight == 0 bypass; so does the baseline,
           but only after it has done the whole expert math. */
        if (route == 0.0f) {
            for (unsigned j = 0; j < 16; ++j) {
                result->output[result->count++] = 0;
            }
            continue;
        }

        int8_t intermediate[16] = {0};
        for (unsigned j = 0; j < 16; ++j) {
            const int8_t *restrict gj = g + j * 16;
            const int8_t *restrict uj = u + j * 16;
            int32_t gate_acc = 0;
            int32_t up_acc = 0;

            /* Item 1: one input pass for both projections.  Item 6: 4x
               unroll, but every addition stays in the original k order. */
            for (unsigned k = 0; k < 16; k += 4) {
                gate_acc += (int32_t)xr[k] * gj[k];
                up_acc   += (int32_t)xr[k] * uj[k];
                gate_acc += (int32_t)xr[k + 1] * gj[k + 1];
                up_acc   += (int32_t)xr[k + 1] * uj[k + 1];
                gate_acc += (int32_t)xr[k + 2] * gj[k + 2];
                up_acc   += (int32_t)xr[k + 2] * uj[k + 2];
                gate_acc += (int32_t)xr[k + 3] * gj[k + 3];
                up_acc   += (int32_t)xr[k + 3] * uj[k + 3];
            }

            int16_t gate_q11 = 0;
            int16_t up_q11 = 0;
            p3_q5_apply(gate_acc, &gate_prepared, &gate_q11);
            p3_q5_apply(up_acc, &up_prepared, &up_q11);

            /* Item 4: INT16*INT16 fits INT32; widen only for the requantizer. */
            int32_t product = (int32_t)course_silu_q11(gate_q11) * (int32_t)up_q11;
            p3_q22_apply((int64_t)product, &requant_prepared, &intermediate[j]);
        }

        float scale = (intermediate_scale * down_scale) * route;
        for (unsigned j = 0; j < 16; ++j) {
            const int8_t *restrict dj = d + j * 16;
            int32_t accumulator = 0;
            for (unsigned k = 0; k < 16; k += 4) {
                accumulator += (int32_t)intermediate[k] * dj[k];
                accumulator += (int32_t)intermediate[k + 1] * dj[k + 1];
                accumulator += (int32_t)intermediate[k + 2] * dj[k + 2];
                accumulator += (int32_t)intermediate[k + 3] * dj[k + 3];
            }
            result->output[result->count++] =
                course_bf16_rne_bits((float)accumulator * scale);
        }
    }

    if (p3_word(record, 25) == 1) {
        result->primitive = (int32_t)p3_rne(
            (int32_t)p3_word(record, 26), p3_word(record, 27));
    }
    if (p3_word(record, 25) == 2) {
        int32_t value = (int32_t)p3_word(record, 28);
        result->primitive = value < -128 ? -128 : value > 127 ? 127 : value;
    }
}

void student_mini_execute_opt(const uint8_t *record, student_mini_result *result) {
    if (p3_word(record, 1) == 3) {
        student_mini_execute_p3_opt(record, result);
    } else {
        student_mini_execute(record, result);
    }
}
