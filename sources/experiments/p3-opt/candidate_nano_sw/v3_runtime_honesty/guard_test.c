#include <stdio.h>
#include <stdint.h>
#include "guard.c"

int main(void) {
    /* 根号5等于几？: BOS USER UNK UNK UNK 等 于 几 ？ ASSISTANT */
    const uint32_t sqrt5[] = {1u,2u,5u,5u,5u,92u,16u,27u,111u,3u};
    /* 今天天气怎么样？: no UNK */
    const uint32_t weather[] = {1u,2u,18u,51u,51u,82u,63u,14u,80u,111u,3u};
    uint32_t out[12] = {0};
    int n1 = mini_native_v3_guard(sqrt5, (unsigned)(sizeof(sqrt5)/sizeof(sqrt5[0])), out, 12u);
    printf("sqrt5 count=%d tokens=", n1);
    for (int i = 0; i < n1; ++i) printf("%s%u", i ? "," : "", out[i]);
    printf("\n");
    int n2 = mini_native_v3_guard(weather, (unsigned)(sizeof(weather)/sizeof(weather[0])), out, 12u);
    printf("weather count=%d\n", n2);
    return (n1 == 7) ? 0 : 1;
}
