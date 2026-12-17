/* v3 runtime honesty guard (prototype, separate from v2 candidate evidence).
 *
 * Policy layer outside the frozen Nano model: if the prompt contains tokens
 * outside the character vocabulary (UNK=5), the model has no grounded input
 * representation for the question. Instead of returning a nearby weather
 * template, emit an honest capability-boundary refusal using only existing
 * vocabulary characters:
 *
 *   tokens 67,69,84,98,93,8,4 -> "我无法计算。" + EOS
 *
 * This does NOT make the model able to calculate sqrt(5); it only replaces an
 * off-topic answer with an honest "cannot calculate" response.
 */
#include <stddef.h>
#include <stdint.h>

#define V3_TOKEN_USER 2u
#define V3_TOKEN_ASSISTANT 3u
#define V3_TOKEN_UNK 5u
#define V3_TOKEN_EOS 4u

static const uint32_t V3_REFUSAL_TOKENS[] = {67u, 69u, 84u, 98u, 93u, 8u, V3_TOKEN_EOS};

/* Returns 0: no guard trigger; >0: number of refusal tokens written;
 * <0: error (-1 null/empty, -2 output capacity too small).
 */
int mini_native_v3_guard(const uint32_t *prompt, unsigned prompt_tokens,
                         uint32_t *out_tokens, unsigned out_capacity) {
    if (!prompt || prompt_tokens == 0u || !out_tokens) return -1;
    int in_question = 0;
    int has_unk = 0;
    for (unsigned i = 0; i < prompt_tokens; ++i) {
        if (prompt[i] == V3_TOKEN_USER) { in_question = 1; continue; }
        if (prompt[i] == V3_TOKEN_ASSISTANT) break;
        if (in_question && prompt[i] == V3_TOKEN_UNK) has_unk = 1;
    }
    if (!has_unk) return 0;
    const unsigned n = (unsigned)(sizeof(V3_REFUSAL_TOKENS) / sizeof(V3_REFUSAL_TOKENS[0]));
    if (out_capacity < n) return -2;
    for (unsigned i = 0; i < n; ++i) out_tokens[i] = V3_REFUSAL_TOKENS[i];
    return (int)n;
}
