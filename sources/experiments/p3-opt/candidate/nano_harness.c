// SPDX-License-Identifier: Apache-2.0
// Single-implementation NanoChat harness for the size-constrained candidate.
// Compile with -DHOST_MAIN (host tokens) or -DRV32_MAIN (RV32 checksum).
// The candidate is compared against the recorded baseline tokens, because the
// merged expert replaces mini_native_scalar_expert in this translation unit.
#include <stdint.h>

#include "student_mini_native_nano.h"
#include "student_mini_native_image.h"

#define TENSOR_MAP(X) \
 X(EMBEDDING,EMBEDDING) X(LM_HEAD,LM_HEAD) X(FINAL_NORM,FINAL_NORM) \
 X(ATTN_NORM,ATTENTION_NORM) X(MOE_NORM,MOE_NORM) \
 X(Q_NOPE,ATTENTION_Q_NOPE) X(Q_PE,ATTENTION_Q_PE) X(INDEX_Q,ATTENTION_INDEX_Q) \
 X(CKV,ATTENTION_CKV) X(KPE,ATTENTION_KPE) X(INDEX_K,ATTENTION_INDEX_K) \
 X(ATTN_OUT,ATTENTION_OUT) X(ROUTER,ROUTER) X(GATE,GATE) X(UP,UP) X(DOWN,DOWN) \
 X(SHARED_GATE,SHARED_GATE) X(SHARED_UP,SHARED_UP) X(SHARED_DOWN,SHARED_DOWN)

static void bind_model(const uint8_t *image, mini_native_model *model) {
    const float *scales =
        (const float *)(image + COURSE_NANO_SEGMENT_SCALES_FP32_OFFSET);
#define BIND(ID, NAME) \
    model->weight[MINI_##ID] = \
        (const int8_t *)(image + COURSE_NANO_SEGMENT_WEIGHT_##NAME##_OFFSET); \
    model->scale[MINI_##ID] = scales[COURSE_NANO_SCALE_##NAME##_INDEX];
    TENSOR_MAP(BIND)
#undef BIND
}

static int nano_run(const uint8_t *image, mini_native_result *result) {
    mini_native_model model;
    bind_model(image, &model);
    const uint32_t *prompt =
        (const uint32_t *)(image + COURSE_NANO_SEGMENT_PROMPT_TOKENS_U32_OFFSET);
    return mini_native_generate(&model, prompt, COURSE_NANO_PROMPT_TOKENS, 0, result);
}

#ifdef HOST_MAIN
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s image.bin\n", argv[0]); return 2; }
    FILE *file = fopen(argv[1], "rb");
    if (!file) { perror(argv[1]); return 2; }
    if (fseek(file, 0, SEEK_END) != 0) return 2;
    long length = ftell(file);
    if (length <= 0) return 2;
    rewind(file);
    uint8_t *image = (uint8_t *)malloc((size_t)length);
    if (!image || fread(image, 1, (size_t)length, file) != (size_t)length) return 2;
    fclose(file);

    mini_native_result *result = (mini_native_result *)malloc(sizeof(mini_native_result));
    if (!result) return 2;
    int status = nano_run(image, result);
    printf("status=%d count=%u tokens=", status, result->count);
    for (unsigned i = 0; i < result->count; ++i) {
        printf("%s%u", i ? "," : "", result->tokens[i]);
    }
    printf("\np1=%u p2=%u p3=%u\n", result->p1_calls, result->p2_calls, result->p3_calls);
    return 0;
}
#endif

#ifdef RV32_MAIN
#define IMAGE_ADDR 0x00100000u
#define UART_ADDR 0x10000000u

void *memset(void *destination, int value, unsigned length) {
    unsigned char *p = (unsigned char *)destination;
    while (length--) *p++ = (unsigned char)value;
    return destination;
}

int main(void) {
    const uint8_t *image = (const uint8_t *)IMAGE_ADDR;
    static mini_native_result result;
    int status = nano_run(image, &result);
    volatile uint32_t *uart = (volatile uint32_t *)UART_ADDR;
    uint32_t checksum = 0;
    for (unsigned i = 0; i < result.count; ++i) checksum = checksum * 31u + result.tokens[i];
    uart[0] = (uint32_t)status;
    uart[1] = result.count;
    uart[2] = checksum;
    uart[3] = 0u;
    for (;;) { }
}
#endif
