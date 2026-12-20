# C.1 预注册实验 round 2：BF16 round-half-up vs RNE（host-only）

- 预注册时间：**2026-12-18 12:22:42 +08:00**
- 性质：host-only 数值格式对照实验；不改 `vpath/`、BIOS、ROM、RTL、物理或 release 证据，不进入 A2/D.1–D.5 目标执行指标。
- 输入：`report/measurements/c1_experiments/../` 对应工作包 `rtl_inputs/inputs.bin`（SHA-256 `baafeaeb6b75e03a6df72a6841d043140154d74bfcbede6011eaf69948c83bf6`，1000 条记录）。
- 基线：`vpath/operator_scalar.c` + `vpath/student_mini_scalar.c`（编译时启用 `P3_LIB_Q5=1 P3_LIB_Q22=1`，与 `c1_experiment_summary.md` 的 baseline 相同，已知对 golden output bits 1000/1000 一致）。
- 预测时已存在但**尚未运行**的变体：`bf16_half_up` —— 仅将 `course_bf16_rne_bits()` 的 tie 规则从“就近取偶”改为固定向 magnitude 上舍入：
  ```c
  /* baseline RNE */
  if (lower > 0x8000u || (lower == 0x8000u && (upper & 1u))) ++upper;
  /* predicted variant bf16_half_up */
  if (lower >= 0x8000u) ++upper;
  ```
  其他函数与编译选项保持不变。

## 预测（写于运行该变体之前）

1. **逐条记录对比**：只有 `lower == 0x8000` 且 `upper` 为偶数的输出值会与 baseline 不同；若 float 低位分布近似均匀，单个输出值命中概率约 `1/2^17 = 1/131072`。
   - 交付测试集 golden 输出值总数 `N = 12320`（由 `data/records/cpu.jsonl` 的 `golden.output_bits` 长度求和，与本次变体运行无关）。
   - 预测期望不同值数：`12320 / 131072 ≈ 0.094`。
   - 因此预测：**1000 条记录中不同输出值总数大概率为 0（也可能是 1；>1 的概率很低）**；若出现 1 个，按输出数量分布（P1 2320 / P2 2160 / P3 7840）更可能落在 **P3**。不同记录数应等于不同输出值数（每个值独立）。
2. **定点 tie 单元测试**（对 `course_bf16_rne_bits` 直接输入 float 位模式，bits 为 IEEE754 float32 原始位）：
   | 输入 bits | baseline RNE 预测 | bf16_half_up 预测 | 是否不同 |
   |---|---|---|---|
   | `0x3f808000`（正数，upper even，lower 正好 0x8000） | `0x3f80` | `0x3f81` | 是 |
   | `0x3f818000`（正数，upper odd，lower 正好 0x8000） | `0x3f82` | `0x3f82` | 否 |
   | `0xbf808000`（负数，upper even，lower 正好 0x8000） | `0xbf80` | `0xbf81` | 是 |
   | `0x3f807fff`（lower < 0x8000） | `0x3f80` | `0x3f80` | 否 |
   | `0x3f808001`（lower > 0x8000） | `0x3f81` | `0x3f81` | 否 |
3. **适用范围**：只在 `lower == 0x8000` 的精确 tie 上才可能观察到差异；交付 1000 题中若观测为 0，不说明规则相同，只说明该分布未命中精确 tie；因此同时用上面的定点 tie 单元测试区分两条规则的差别。

## 预测验证方式

- 用同一 `c1_host_harness.c` 编译 baseline 与 `bf16_half_up` 变体，运行 1000 条 delivered 输入并对比 status/bits；同时运行 5 条定点 tie 单元测试。
- 结果写入 `c1_experiment_results.json` 的 `format_variants.bf16_half_up` 与 `bf16_tie_unit_tests`，并更新 `c1_experiment_summary.md`。
