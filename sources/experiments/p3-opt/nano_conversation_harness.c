// SPDX-License-Identifier: Apache-2.0
// Shared NanoChat conversation harness for the candidate P3 expert.
// Compile with -DHOST_MAIN for the host bit-exact check, or -DRV32_MAIN with
// -DUSE_OPT=0/1 for the RV32IM instruction-count proxy.
#include <stdint.h>

#include "student_mini_native_nano.h"
#include "student_mini_native_nano_p3_opt.h"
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

static int nano_run(const uint8_t *image, int optimized, mini_native_result *result) {
    mini_native_model model;
    bind_model(image, &model);
    const uint32_t *prompt =
        (const uint32_t *)(image + COURSE_NANO_SEGMENT_PROMPT_TOKENS_U32_OFFSET);
    mini_native_backend backend = {
        .user = 0,
        .attention = mini_native_scalar_attention,
        .expert = mini_native_scalar_expert_opt,
        .step_complete = 0,
    };
    return mini_native_generate(
        &model, prompt, COURSE_NANO_PROMPT_TOKENS,
        optimized ? &backend : (const mini_native_backend *)0, result);
}

#ifdef HOST_MAIN
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: %s image.bin\n", argv[0]);
        return 2;
    }
    FILE *file = fopen(argv[1], "rb");
    if (!file) {
        perror(argv[1]);
        return 2;
    }
    if (fseek(file, 0, SEEK_END) != 0) return 2;
    long length = ftell(file);
    if (length <= 0) return 2;
    rewind(file);
    uint8_t *image = (uint8_t *)malloc((size_t)length);
    if (!image || fread(image, 1, (size_t)length, file) != (size_t)length) return 2;
    fclose(file);

    mini_native_result *baseline =
        (mini_native_result *)malloc(sizeof(mini_native_result));
    mini_native_result *optimized =
        (mini_native_result *)malloc(sizeof(mini_native_result));
    if (!baseline || !optimized) return 2;

    int baseline_status = nano_run(image, 0, baseline);
    int optimized_status = nano_run(image, 1, optimized);
    int match = baseline_status == optimized_status
             && memcmp(baseline, optimized, sizeof(*baseline)) == 0;

    printf("baseline_status=%d count=%u tokens=", baseline_status, baseline->count);
    for (unsigned i = 0; i < baseline->count; ++i) {
        printf("%s%u", i ? "," : "", baseline->tokens[i]);
    }
    printf("\nbaseline_p1=%u p2=%u p3=%u\n",
           baseline->p1_calls, baseline->p2_calls, baseline->p3_calls);

    printf("status=%d count=%u tokens=", optimized_status, optimized->count);
    for (unsigned i = 0; i < optimized->count; ++i) {
        printf("%s%u", i ? "," : "", optimized->tokens[i]);
    }
    printf("\np1=%u p2=%u p3=%u match=%d\n",
           optimized->p1_calls, optimized->p2_calls, optimized->p3_calls, match);

    free(image);
    free(baseline);
    free(optimized);
    return match ? 0 : 1;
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
    int status = nano_run(image, USE_OPT, &result);
    volatile uint32_t *uart = (volatile uint32_t *)UART_ADDR;
    uint32_t checksum = 0;
    for (unsigned i = 0; i < result.count; ++i) {
        checksum = checksum * 31u + result.tokens[i];
    }
    uart[0] = (uint32_t)status;
    uart[1] = result.count;
    uart[2] = checksum;
    uart[3] = 0u; /* finish */
    for (;;) { }
}
#endif
