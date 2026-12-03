// SPDX-License-Identifier: Apache-2.0
// Candidate NanoChat P3 expert optimization.
//
// Same six safe transformations as the baseline P3 candidate:
//   * fused gate/up dot products;
//   * 16x16 specialization for the frozen Nano shape;
//   * hoisted scale products and Q5.11/Q22 scale parsing;
//   * INT16*INT16 product kept in INT32 until the Q22 requantizer;
//   * hand 4x unrolling of the hot loops;
//   * build with -O3 -finline-functions -funroll-loops for the candidate.
//
// Bit-exact against mini_native_scalar_expert for the delivered Nano model.
#include "student_mini_native_nano_p3_opt.h"
#include "operator_scalar.h"

#include <stdint.h>

static int nano_valid_scale(float value) {
    return value >= 0x1p-16f && value <= 0x1p16f;
}

/* Exact copy of operator_scalar.c's unsigned RNE division. */
static uint64_t nano_round_divide_even(uint64_t numerator, uint64_t denominator) {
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
} nano_q5_scale;

typedef struct {
    uint32_t significand;
    int shift;
    int valid;
} nano_q22_scale;

static nano_q5_scale nano_prepare_q5(float scale) {
    nano_q5_scale prepared = {0u, 0, 0};
    if (!nano_valid_scale(scale)) {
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

static nano_q22_scale nano_prepare_q22(float scale) {
    nano_q22_scale prepared = {0u, 0, 0};
    if (!nano_valid_scale(scale)) {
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

static int nano_q5_apply(int32_t value, const nano_q5_scale *scale, int16_t *result) {
    if (!scale->valid) {
        return -2;
    }
    uint64_t magnitude = value < 0
        ? (uint64_t)(-(int64_t)value)
        : (uint64_t)value;
    uint64_t product = magnitude * (uint64_t)scale->significand;
    uint64_t scaled = scale->shift >= 0
        ? product << scale->shift
        : nano_round_divide_even(product, UINT64_C(1) << -scale->shift);
    if (value < 0) {
        *result = scaled >= 32768u ? INT16_MIN : (int16_t)-(int32_t)scaled;
    } else {
        *result = scaled >= 32767u ? INT16_MAX : (int16_t)scaled;
    }
    return 0;
}

static int nano_q22_apply(int64_t value, const nano_q22_scale *scale, int8_t *result) {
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
    uint64_t rounded = nano_round_divide_even(numerator, (uint64_t)scale->significand);
    if (value < 0) {
        *result = rounded >= 128u ? INT8_MIN : (int8_t)-(int32_t)rounded;
    } else {
        *result = rounded >= 127u ? INT8_MAX : (int8_t)rounded;
    }
    return 0;
}

int mini_native_scalar_expert_opt(void *user, unsigned expert, const int8_t *x,
    float input_scale, const mini_native_model *model, uint16_t *output) {
    (void)user;
    if (expert > 2) {
        return -1;
    }

    unsigned gate = expert == 2 ? MINI_SHARED_GATE : MINI_GATE;
    unsigned up = expert == 2 ? MINI_SHARED_UP : MINI_UP;
    unsigned down = expert == 2 ? MINI_SHARED_DOWN : MINI_DOWN;
    unsigned offset = expert == 2 ? 0 : expert * 256;

    nano_q5_scale gate_prepared = nano_prepare_q5(input_scale * model->scale[gate]);
    nano_q5_scale up_prepared = nano_prepare_q5(input_scale * model->scale[up]);
    nano_q22_scale requant_prepared = nano_prepare_q22(0x1p-6f);

    const int8_t *gate_weights = model->weight[gate] + offset;
    const int8_t *up_weights = model->weight[up] + offset;
    const int8_t *down_weights = model->weight[down] + offset;

    int8_t intermediate[16] = {0};

    for (unsigned j = 0; j < 16; ++j) {
        int32_t gate_acc = 0;
        int32_t up_acc = 0;

        for (unsigned k = 0; k < 16; k += 4) {
            gate_acc += (int32_t)x[k] * gate_weights[k * 16 + j];
            up_acc   += (int32_t)x[k] * up_weights[k * 16 + j];
            gate_acc += (int32_t)x[k + 1] * gate_weights[(k + 1) * 16 + j];
            up_acc   += (int32_t)x[k + 1] * up_weights[(k + 1) * 16 + j];
            gate_acc += (int32_t)x[k + 2] * gate_weights[(k + 2) * 16 + j];
            up_acc   += (int32_t)x[k + 2] * up_weights[(k + 2) * 16 + j];
            gate_acc += (int32_t)x[k + 3] * gate_weights[(k + 3) * 16 + j];
            up_acc   += (int32_t)x[k + 3] * up_weights[(k + 3) * 16 + j];
        }

        int16_t gate_q11 = 0;
        int16_t up_q11 = 0;
        nano_q5_apply(gate_acc, &gate_prepared, &gate_q11);
        nano_q5_apply(up_acc, &up_prepared, &up_q11);

        int32_t product = (int32_t)course_silu_q11(gate_q11) * (int32_t)up_q11;
        nano_q22_apply((int64_t)product, &requant_prepared, &intermediate[j]);
    }

    float scale = 0x1p-6f * model->scale[down];
    for (unsigned j = 0; j < 16; ++j) {
        int32_t accumulator = 0;
        for (unsigned k = 0; k < 16; k += 4) {
            accumulator += (int32_t)intermediate[k] * down_weights[k * 16 + j];
            accumulator += (int32_t)intermediate[k + 1] * down_weights[(k + 1) * 16 + j];
            accumulator += (int32_t)intermediate[k + 2] * down_weights[(k + 2) * 16 + j];
            accumulator += (int32_t)intermediate[k + 3] * down_weights[(k + 3) * 16 + j];
        }
        output[j] = course_bf16_rne_bits((float)accumulator * scale);
    }
    return 0;
}
