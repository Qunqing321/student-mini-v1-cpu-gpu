// SPDX-License-Identifier: Apache-2.0
// Candidate CPU firmware: the frozen baseline with only its P3 expert kernel
// replaced by the optimized kernel.
//
// This file is a drop-in replacement for software/student_mini_scalar.c: it
// defines the same student_mini_execute() symbol, keeps P1/P2 and every
// validation/status path byte-identical, and shares the baseline helpers
// (word/real/valid_scale/rne/dot) instead of linking a second copy.
//
// Build variants (all bit-exact on the delivered vectors):
//   P3_UNROLL = 4 (default), 2, 1     hand unroll factor of the fused GEMV
//   P3_SPLIT_GATE_UP = 1              use dot() twice instead of one fused pass
//   P3_DOT_DOWN = 1 (default)          use dot() for the down projection
//
// The arithmetic order of every reduction is unchanged.

#include "student_mini_scalar.h"
#include "operator_scalar.h"

#include <string.h>

#ifndef P3_UNROLL
#define P3_UNROLL 4
#endif
#ifndef P3_SPLIT_GATE_UP
#define P3_SPLIT_GATE_UP 0
#endif
#ifndef P3_DOT_DOWN
#define P3_DOT_DOWN 1
#endif
#ifndef P3_LIB_Q22
#define P3_LIB_Q22 0
#endif
#ifndef P3_LIB_Q5
#define P3_LIB_Q5 0
#endif

static uint32_t word(const uint8_t *p, unsigned i) {
    p += 4 * i;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
static float real(const uint8_t *p, unsigned i) {
    union { uint32_t u; float f; } v = {.u = word(p, i)};
    return v.f;
}
static int valid_scale(float f) { return f >= 0x1p-16f && f <= 0x1p16f; }

static int64_t rne(int64_t n, int64_t d) {
    uint64_t m = n < 0 ? (uint64_t)(-(n + 1)) + 1u : (uint64_t)n;
    uint64_t q = m / (uint64_t)d, r = m % (uint64_t)d;
    if (r * 2u > (uint64_t)d || (r * 2u == (uint64_t)d && (q & 1u))) ++q;
    return n < 0 ? -(int64_t)q : (int64_t)q;
}

typedef struct { int32_t max, sum; int64_t value[8]; unsigned valid; } state;
static void update(state *s, int32_t score, const int8_t *v) {
    if (!s->valid) {
        s->valid = 1; s->max = score; s->sum = 32768;
        for (unsigned j = 0; j < 8; ++j) s->value[j] = (int32_t)v[j] * 32768;
        return;
    }
    int32_t m = s->max > score ? s->max : score;
    int32_t a = course_exp_neg_q15(s->max - m), b = course_exp_neg_q15(score - m);
    s->sum = (int32_t)rne((int64_t)s->sum * a, 32768) + b;
    for (unsigned j = 0; j < 8; ++j) s->value[j] = rne(s->value[j] * a, 32768) + (int32_t)v[j] * b;
    s->max = m;
}
static void merge(state *a, const state *b) {
    if (!b->valid) return;
    if (!a->valid) { *a = *b; return; }
    int32_t m = a->max > b->max ? a->max : b->max;
    int32_t x = course_exp_neg_q15(a->max - m), y = course_exp_neg_q15(b->max - m);
    a->sum = (int32_t)(rne((int64_t)a->sum * x, 32768) + rne((int64_t)b->sum * y, 32768));
    for (unsigned j = 0; j < 8; ++j) a->value[j] = rne(a->value[j] * x, 32768) + rne(b->value[j] * y, 32768);
    a->max = m;
}
static int32_t dot(const int8_t *a, const int8_t *b, unsigned n) {
    int32_t sum = 0;
    for (unsigned j = 0; j < n; ++j) sum += (int32_t)a[j] * b[j];
    return sum;
}

/* ------------------------------------------------------------------ */
/* Candidate P3 helpers: exact integer halves of operator_scalar.c      */
/* with the per-row scale parsing hoisted out of the element loops.     */
/* ------------------------------------------------------------------ */

static uint64_t round_divide_even(uint64_t numerator, uint64_t denominator) {
    uint64_t quotient = numerator / denominator;
    uint64_t remainder = numerator % denominator;
    uint64_t half = denominator >> 1;
    if (remainder > half ||
        (remainder == half && (denominator & 1u) == 0u && (quotient & 1u))) {
        ++quotient;
    }
    return quotient;
}

/* Parsed float scale: significand/shift for the Q5.11 and Q22 requantizers. */
typedef struct { uint32_t significand; int shift; int valid; } p3_scale;

static p3_scale p3_prepare_q5(float scale) {
    p3_scale prepared = {0u, 0, 0};
    if (!valid_scale(scale)) return prepared;
    union { float f; uint32_t u; } bits = {.f = scale};
    int exponent = (int)((bits.u >> 23) & 0xffu);
    prepared.significand = UINT32_C(0x800000) | (bits.u & 0x7fffffu);
    prepared.shift = exponent - 139;
    prepared.valid = 1;
    return prepared;
}

static p3_scale p3_prepare_q22(float scale) {
    p3_scale prepared = {0u, 0, 0};
    if (!valid_scale(scale)) return prepared;
    union { float f; uint32_t u; } bits = {.f = scale};
    int exponent = (int)((bits.u >> 23) & 0xffu);
    prepared.significand = UINT32_C(0x800000) | (bits.u & 0x7fffffu);
    prepared.shift = 128 - exponent;
    prepared.valid = 1;
    return prepared;
}

static int p3_q5_apply(int32_t value, const p3_scale *scale, int16_t *result) {
    if (!scale->valid) return -2;
    uint64_t magnitude = value < 0 ? (uint64_t)(-(int64_t)value) : (uint64_t)value;
    uint64_t product = magnitude * (uint64_t)scale->significand;
    uint64_t scaled;
    if (scale->shift >= 0) {
        scaled = product << scale->shift;
    } else {
        unsigned k = (unsigned)-scale->shift;
        uint64_t half = UINT64_C(1) << (k - 1);
        scaled = (product + half - 1 + ((product >> k) & 1u)) >> k;
    }
    if (value < 0) {
        *result = scaled >= 32768u ? INT16_MIN : (int16_t)-(int32_t)scaled;
    } else {
        *result = scaled >= 32767u ? INT16_MAX : (int16_t)scaled;
    }
    return 0;
}

/* course_q22_requantize_int8 after scale parsing.
   The caller guarantees a valid intermediate_scale and value = silu_q11*u
   with two int16 operands, so |value| <= 2^30 and shift in [-15,17]: the
   library's range and shift-overflow guards are unreachable here and are
   omitted (the host and RTL replays confirm the identical result). */
static int p3_q22_apply(int64_t value, const p3_scale *scale, int8_t *result) {
    uint64_t magnitude = value < 0 ? (uint64_t)(-value) : (uint64_t)value;
    uint64_t numerator = scale->shift >= 0
        ? magnitude << scale->shift
        : magnitude >> -scale->shift;
    uint64_t rounded = round_divide_even(numerator, (uint64_t)scale->significand);
    if (value < 0) {
        *result = rounded >= 128u ? INT8_MIN : (int8_t)-(int32_t)rounded;
    } else {
        *result = rounded >= 127u ? INT8_MAX : (int8_t)rounded;
    }
    return 0;
}

static void p3_kernel(const uint8_t *p, student_mini_result *r,
                      unsigned rows, const int8_t *x, const int8_t *gate,
                      const int8_t *up, const int8_t *down) {
    float input_scale = real(p, 16);
    p3_scale gate_scale = p3_prepare_q5(input_scale * real(p, 17));
    p3_scale up_scale = p3_prepare_q5(input_scale * real(p, 18));
    float intermediate_scale = real(p, 19);
#if !P3_LIB_Q22
    p3_scale requant = p3_prepare_q22(intermediate_scale);
#endif

    for (unsigned row = 0; row < rows; ++row) {
        unsigned expert = word(p, 14 + row);
        const int8_t *g = gate + expert * 256;
        const int8_t *u = up + expert * 256;
        const int8_t *d = down + expert * 256;
        const int8_t *xr = x + row * 16;
        float route = real(p, 23 + row);

        if (route == 0.0f) {
            for (unsigned j = 0; j < 16; ++j) r->output[r->count++] = 0;
            continue;
        }

        int8_t intermediate[16];
        for (unsigned j = 0; j < 16; ++j) {
            int32_t gate_acc, up_acc;
#if P3_SPLIT_GATE_UP
            gate_acc = dot(xr, g + j * 16, 16);
            up_acc = dot(xr, u + j * 16, 16);
#else
            const int8_t *restrict gj = g + j * 16;
            const int8_t *restrict uj = u + j * 16;
            gate_acc = 0;
            up_acc = 0;
#if P3_UNROLL == 4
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
#elif P3_UNROLL == 2
            for (unsigned k = 0; k < 16; k += 2) {
                gate_acc += (int32_t)xr[k] * gj[k];
                up_acc   += (int32_t)xr[k] * uj[k];
                gate_acc += (int32_t)xr[k + 1] * gj[k + 1];
                up_acc   += (int32_t)xr[k + 1] * uj[k + 1];
            }
#else
            for (unsigned k = 0; k < 16; ++k) {
                gate_acc += (int32_t)xr[k] * gj[k];
                up_acc   += (int32_t)xr[k] * uj[k];
            }
#endif
#endif

            int16_t gate_q11 = 0, up_q11 = 0;
#if P3_LIB_Q5
            course_int32_scale_to_q5_11(gate_acc, input_scale * real(p, 17), &gate_q11);
            course_int32_scale_to_q5_11(up_acc, input_scale * real(p, 18), &up_q11);
#else
            p3_q5_apply(gate_acc, &gate_scale, &gate_q11);
            p3_q5_apply(up_acc, &up_scale, &up_q11);
#endif
            int32_t product = (int32_t)course_silu_q11(gate_q11) * (int32_t)up_q11;
#if P3_LIB_Q22
            course_q22_requantize_int8((int64_t)product, intermediate_scale, &intermediate[j]);
#else
            p3_q22_apply((int64_t)product, &requant, &intermediate[j]);
#endif
        }

        float scale = (intermediate_scale * real(p, 20)) * route;
        for (unsigned j = 0; j < 16; ++j) {
#if P3_DOT_DOWN
            int32_t acc = dot(intermediate, d + j * 16, 16);
#else
            const int8_t *restrict dj = d + j * 16;
            int32_t acc = 0;
            for (unsigned k = 0; k < 16; ++k) acc += (int32_t)intermediate[k] * dj[k];
#endif
            r->output[r->count++] = course_bf16_rne_bits((float)acc * scale);
        }
    }
}

void student_mini_execute(const uint8_t *p, student_mini_result *r) {
    memset(r, 0, sizeof(*r));
    unsigned op = word(p, 1), rows = word(p, 4), n = word(p, 5), k = word(p, 6), splits = word(p, 7);
    const int8_t *x = (const int8_t *)(p + 128), *keys = x + 32, *v = keys + 96, *iq = v + 64, *ik = iq + 16;
    const int8_t *gate = ik + 64, *up = gate + 512, *down = up + 512;
    if (word(p, 0) != 0x31494e4d || op < 1 || op > 3) { r->status = 1; return; }
    if (op < 3) {
        if (!rows || rows > 2 || !n || n > 8) { r->status = 2; return; }
        if ((word(p, 10) != 1 && word(p, 10) != 4) || (op == 1 && (!k || k > 4)) ||
           (op == 2 && splits != 1 && splits != 2 && splits != 4)) { r->status = 1; return; }
        if (op == 2 && splits > n) { r->status = 2; return; }
        if (!valid_scale(real(p, 21)) || !valid_scale(real(p, 22))) { r->status = 4; return; }
    } else {
        if (!rows || rows > 2 || word(p, 8) != 16 || word(p, 9) != 16) { r->status = 1; return; }
        for (unsigned i = 0; i < rows; ++i) if (word(p, 14 + i) >= 2) { r->status = 1; return; }
        for (unsigned i = 16; i <= 20; ++i) if (!valid_scale(real(p, i))) { r->status = 4; return; }
    }
    // Bus-fault injection belongs to the target adapter, never to this kernel.
    // 6 means unavailable witness, deliberately NOT the golden BUS_ERROR (5).
    if (word(p, 12) & 1u) { r->status = 6; return; }
    if (op < 3) {
        for (unsigned row = 0; row < rows; ++row) {
            unsigned visible = word(p, 11) ? n - rows + row + 1 : n;
            unsigned ids[8]; int32_t scores[8];
            for (unsigned i = 0; i < visible; ++i) { ids[i] = i; scores[i] = dot(iq + row * 8, ik + i * 8, 8); }
            unsigned count = visible;
            if (op == 1) {
                for (unsigned i = 0; i < visible; ++i) for (unsigned j = i + 1; j < visible; ++j)
                    if (scores[ids[j]] > scores[ids[i]] || (scores[ids[j]] == scores[ids[i]] && ids[j] < ids[i])) {
                        unsigned t = ids[i]; ids[i] = ids[j]; ids[j] = t;
                    }
                if (count > k) count = k;
                for (unsigned i = 0; i < count; ++i) r->selected[r->selected_count++] = (uint8_t)ids[i];
            }
            state total = {0};
            unsigned chunk = op == 1 ? count : (count + splits - 1) / splits;
            for (unsigned start = 0; start < count; start += chunk) {
                state partial = {0};
                for (unsigned i = start; i < start + chunk && i < count; ++i) {
                    unsigned token = ids[i]; int16_t score;
                    course_int32_scale_to_q5_11(dot(x + row * 12, keys + token * 12, 12), real(p, 21), &score);
                    update(&partial, score, v + token * 8);
                }
                merge(&total, &partial);
            }
            for (unsigned j = 0; j < 8; ++j) {
                int64_t q = rne(total.value[j] * 65536, total.sum);
                // Weighted average of INT8 values is in [-128,127]; its Q16
                // quotient fits INT32. Avoid an unavailable RV32 int64->float
                // helper without changing either rounding boundary.
                float scaled = ((float)(int32_t)q / 65536.0f) * real(p, 22);
                r->output[r->count++] = course_bf16_rne_bits(scaled);
            }
        }
    } else {
        p3_kernel(p, r, rows, x, gate, up, down);
    }
    if (word(p, 25) == 1) r->primitive = (int32_t)rne((int32_t)word(p, 26), word(p, 27));
    if (word(p, 25) == 2) { int32_t z = (int32_t)word(p, 28); r->primitive = z < -128 ? -128 : z > 127 ? 127 : z; }
}
