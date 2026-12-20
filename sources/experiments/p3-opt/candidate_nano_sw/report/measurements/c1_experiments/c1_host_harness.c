/* C1 host-only experiment harness: runs the frozen candidate scalar kernel on
 * delivered 1936-byte input records and on boundary-mutated copies.  This is a
 * host/reference validation, not RTL evidence and not part of D.1/A2. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "student_mini_scalar.h"
#include "operator_scalar.h"

#define REC_BYTES 1936u

static uint32_t word(const uint8_t *p, unsigned i) {
    p += 4u * i;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void put_word(uint8_t *p, unsigned i, uint32_t v) {
    p += 4u * i;
    p[0] = (uint8_t)(v & 0xffu);
    p[1] = (uint8_t)((v >> 8) & 0xffu);
    p[2] = (uint8_t)((v >> 16) & 0xffu);
    p[3] = (uint8_t)((v >> 24) & 0xffu);
}

static uint8_t *load_records(const char *path, size_t *count_out) {
    FILE *f = fopen(path, "rb");
    if (!f) {
        fprintf(stderr, "cannot open %s\n", path);
        exit(2);
    }
    if (fseek(f, 0, SEEK_END) != 0) exit(2);
    long size = ftell(f);
    if (size <= 0 || (size % (long)REC_BYTES) != 0) {
        fprintf(stderr, "bad record file size %ld\n", size);
        exit(2);
    }
    rewind(f);
    size_t count = (size_t)size / REC_BYTES;
    uint8_t *buf = (uint8_t *)malloc((size_t)size);
    if (!buf || fread(buf, 1, (size_t)size, f) != (size_t)size) exit(2);
    fclose(f);
    *count_out = count;
    return buf;
}

static void print_result(unsigned ordinal, const student_mini_result *r) {
    printf("%u\t%u\t%u\t%u\t%d\t", ordinal, r->status, r->count,
           r->selected_count, r->primitive);
    for (unsigned i = 0; i < r->count && i < 32u; ++i) {
        printf("%s%04x", i ? "," : "", (unsigned)r->output[i]);
    }
    printf("\t");
    for (unsigned i = 0; i < r->selected_count && i < 8u; ++i) {
        printf("%s%u", i ? "," : "", (unsigned)r->selected[i]);
    }
    printf("\n");
}

static void run_records(const uint8_t *records, size_t count) {
    for (size_t i = 0; i < count; ++i) {
        student_mini_result r;
        student_mini_execute(records + i * REC_BYTES, &r);
        print_result((unsigned)i, &r);
    }
}

typedef struct {
    const char *name;
    unsigned ordinal;
    unsigned word_index;
    uint32_t value;
    int apply;
} mutation;

static void run_config_tests(const uint8_t *records, size_t count) {
    /* ordinals 0 (P1), 330 (P2), 670 (P3) are the delivered baseline first
     * records for each operator; all three are valid status=0 records. */
    static const mutation tests[] = {
        {"P1_valid_baseline", 0, 0, 0, 0},
        {"P1_page_size_2_invalid", 0, 10, 2, 1},
        {"P1_k_5_invalid", 0, 6, 5, 1},
        {"P1_rows_3_invalid", 0, 4, 3, 1},
        {"P1_n_9_invalid", 0, 5, 9, 1},
        {"P1_scale_inf_invalid", 0, 21, 0x7f800000u, 1},
        {"P2_valid_baseline", 330, 0, 0, 0},
        {"P2_split_3_invalid", 330, 7, 3, 1},
        {"P2_split_4_gt_n_invalid", 330, 7, 4, 1},
        {"P2_page_size_2_invalid", 330, 10, 2, 1},
        {"P2_scale_inf_invalid", 330, 21, 0x7f800000u, 1},
        {"P3_valid_baseline", 670, 0, 0, 0},
        {"P3_hidden_32_invalid", 670, 8, 32, 1},
        {"P3_intermediate_32_invalid", 670, 9, 32, 1},
        {"P3_rows_3_invalid", 670, 4, 3, 1},
        {"P3_expert_2_invalid", 670, 14, 2, 1},
        {"P3_scale_inf_invalid", 670, 16, 0x7f800000u, 1},
    };
    uint8_t *copy = (uint8_t *)malloc(REC_BYTES);
    if (!copy) exit(2);
    for (size_t t = 0; t < sizeof(tests) / sizeof(tests[0]); ++t) {
        const mutation *m = &tests[t];
        if (m->ordinal >= count) {
            fprintf(stderr, "ordinal %u missing\n", m->ordinal);
            exit(2);
        }
        memcpy(copy, records + (size_t)m->ordinal * REC_BYTES, REC_BYTES);
        student_mini_result base_result;
        student_mini_execute(copy, &base_result);
        unsigned before_status = base_result.status;
        if (m->apply) put_word(copy, m->word_index, m->value);
        student_mini_result mut_result;
        student_mini_execute(copy, &mut_result);
        printf("%s\t%u\t%u\t%u\t%u\n", m->name, m->ordinal,
               before_status, mut_result.status, word(copy, m->word_index));
    }
    free(copy);
}

static void run_bf16_tests(void) {
    static const uint32_t tests[] = {
        0x3f808000u, 0x3f818000u, 0xbf808000u, 0x3f807fffu, 0x3f808001u,
    };
    for (size_t i = 0; i < sizeof(tests) / sizeof(tests[0]); ++i) {
        union { uint32_t u; float f; } v;
        v.u = tests[i];
        printf("%08x\t%04x\n", (unsigned)tests[i],
               (unsigned)course_bf16_rne_bits(v.f));
    }
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "bf16-tests") == 0) {
        run_bf16_tests();
        return 0;
    }
    if (argc != 3) {
        fprintf(stderr, "usage: %s records|config <inputs.bin> | bf16-tests\n", argv[0]);
        return 2;
    }
    size_t count = 0;
    uint8_t *records = load_records(argv[2], &count);
    if (strcmp(argv[1], "records") == 0) {
        run_records(records, count);
    } else if (strcmp(argv[1], "config") == 0) {
        run_config_tests(records, count);
    } else {
        fprintf(stderr, "unknown mode %s\n", argv[1]);
        free(records);
        return 2;
    }
    free(records);
    return 0;
}
