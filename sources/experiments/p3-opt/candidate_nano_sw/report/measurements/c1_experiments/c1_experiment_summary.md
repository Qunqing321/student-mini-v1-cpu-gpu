# C.1 配置/格式对照实验（host/reference，2026-12-18）

> 性质：**host-only 参考实验，不是 RTL/目标执行证据**，不改变 v2final 的 A2 / D.1–D.5 数据，也不修改 `vpath/`、BIOS、ROM、网表或 GDS。用于 C.1 的“换一种格式或配置会怎样，并验证”。

## 方法

- 复制冻结候选的 `vpath/student_mini_scalar.c`、`vpath/operator_scalar.c` 与头文件到临时目录，用同一 `vpath` 源码编译基准 host 可执行文件和若干格式变体；**不修改**工作包内 `vpath/` 原文件。
- 输入：`rtl_inputs/inputs.bin`（1000 条 delivered 1936-byte 记录，SHA `baafea...`）。
- 基准校验：host 结果与 `data/records/cpu.jsonl` 的 golden **output bits 1000/1000 一致（0 mismatch）**；状态计数 OK 770 / BAD_DESCRIPTOR 30 / BAD_LENGTH 20 / NUMERIC_ERROR 150 / BUS_ERROR 30（host 对 30 条 bus-fault 返回 6=WITNESS_UNAVAILABLE，对应目标 adapter 的 BUS_ERROR witness，不改变输出位比较）。
- 配置边界：对 P1/P2/P3 各取一条 baseline OK 记录（ordinal 0/330/670），逐字段越界变异后重新执行。

## 结果

### 1. 配置边界（实际执行验证）

| 变异 | baseline | 变异后 status | 说明 |
|---|---|---|---|
| P1 page_size=2 | OK | BAD_DESCRIPTOR (1) | page_size 只允许 1 或 4 |
| P1 k=5 | OK | BAD_DESCRIPTOR (1) | K ≤ 4 |
| P1 rows=3 | OK | BAD_LENGTH (2) | rows ≤ 2 |
| P1 n=9 | OK | BAD_LENGTH (2) | n ≤ 8 |
| P1 scale=inf | OK | NUMERIC_ERROR (4) | scale 越界 |
| P2 split=3 | OK | BAD_DESCRIPTOR (1) | split ∈ {1,2,4} |
| P2 split=4, n=1 | OK | BAD_LENGTH (2) | split > n |
| P2 page_size=2 | OK | BAD_DESCRIPTOR (1) | page_size 只允许 1 或 4 |
| P2 scale=inf | OK | NUMERIC_ERROR (4) | scale 越界 |
| P3 hidden=32 | OK | BAD_DESCRIPTOR (1) | 16×16 特化要求 hidden=16 |
| P3 intermediate=32 | OK | BAD_DESCRIPTOR (1) | 要求 intermediate=16 |
| P3 rows=3 | OK | BAD_DESCRIPTOR (1) | rows ≤ 2 |
| P3 expert=2 | OK | BAD_DESCRIPTOR (1) | expert 索引必须 <2 |
| P3 scale=inf | OK | NUMERIC_ERROR (4) | scale 越界 |

结论：配置超出 SPEC/候选特化边界时不是“静默算错”，而是按 contract 返回 `BAD_DESCRIPTOR/BAD_LENGTH/NUMERIC_ERROR`；这也解释了为什么换 hidden/intermediate/rows/expert/split 配置不能直接沿用当前 16×16 特化收益。

### 2. 格式变体（同一 1000 条输入，对比 baseline host 输出位）

| 变体 | 与 baseline 不同的记录数 | 不同输出值总数 | P1/P2/P3 不同记录数 |
|---|---:|---:|---|
| BF16 RNE → BF16 截断（丢低 16 位） | **543 / 1000** | **3248** | 160 / 193 / 190 |
| Q5.11 RNE → 截断（library flag P3_LIB_Q5=1） | 0 / 1000 | 0 | 0 / 0 / 0 |
| Q22 RNE → half-up（P3_LIB_Q22=1） | 0 / 1000 | 0 | 0 / 0 / 0 |
| Q5.11 → Q5.10 精度（丢最低位） | 0 / 1000 | 0 | 0 / 0 / 0 |

观察与解释：

- 把输出 BF16 从 RNE 改成截断后，**543/1000 条记录、3248 个输出值**改变，且不是只影响边界题（full-page、shuffle、backpressure、reset 等普通题也中招），说明 BF16 RNE 是交付测试集上最敏感的格式边界；这验证了 A1.3 要求的 RNE/ties-to-even 不能改为截断。
- 交付 1000 题的 scale 分布使 Q5.11/Q22 的舍入差异被掩盖（0 条改变），说明“换格式一定变”不是普适结论：必须看 scale/数值分布是否真的落在舍入边界上；这为 C.4“模型在什么条件下失效/何时成立”提供了一个反例边界。
- 所有变体只用于 host 数值原理验证，不进入 A2/D.1/D.5 的 RTL 计数或目标执行指标。

## 3. 预注册验证 round 2：BF16 round-half-up vs RNE（2026-12-18 12:22:42 预测，随后运行）

- 预测原件：`c1_preregistration_round2.md`（SHA-256 `360f67bdd91a977202734db3c2c905f62e11a7c4f8f939271cf582a6a21521a7`，运行时已先提交 git `28a53b0`）；结果字段：`c1_experiment_results.json` 的 `format_variants.bf16_half_up` 与 `bf16_tie_unit_tests`。
- 变体规则：`course_bf16_rne_bits()` 从 RNE `if (lower > 0x8000u || (lower == 0x8000u && (upper & 1u))) ++upper;` 改为 `if (lower >= 0x8000u) ++upper;`。

### 预注册预测 vs 实测

| 项目 | 预注册预测 | 实测 | 是否命中 |
|---|---|---|---|
| 定向 tie 单元测试 `0x3f808000` baseline / half_up | `3f80` / `3f81` | `3f80` / `3f81` | ✅ |
| `0x3f818000` | `3f82` / `3f82` | `3f82` / `3f82` | ✅ |
| `0xbf808000` | `bf80` / `bf81` | `bf80` / `bf81` | ✅ |
| `0x3f807fff` | `3f80` / `3f80` | `3f80` / `3f80` | ✅ |
| `0x3f808001` | `3f81` / `3f81` | `3f81` / `3f81` | ✅ |
| 1000 条交付输入中不同输出值总数 | 均匀尾数假设：期望 `12320/131072 ≈ 0.094`，预测大概率为 **0**（至多 1，更可能在 P3） | **592 个输出值、196/1000 条记录**（P1/P2/P3 记录数 20/2/174） | ❌ 预测被证伪 |

### 偏差分析与适用范围

- 实测 592 个值改变，远高于均匀尾数预测的 0.094；说明 **交付输出不是均匀随机 FP32 尾数**：固定点/INT8 加权平均与 power-of-two scale 产生大量尾数低位恰为 `0x8000` 的值（精确 BF16 tie），尤其 P3（7840 个输出中 174 条记录命中）。预测模型的“均匀尾数”前提失效，但定向 tie 单元测试证明规则差异本身被正确预测和验证。
- 因此格式改变的可见性取决于数值分布是否落在 tie 边界：若换一个随机浮点分布，half-up 与 RNE 差异会接近 `1/131072`；在本交付分布上则会放大到 196/1000 条记录、592 个输出值。这同时给出 C.1 的适用范围边界，并可作为 C.4“模型在什么条件下失效”的实例。
- 仍为 host-only 实验；不进入 A2/D.1–D.5 目标执行指标。

## 复现

```bash
# WSL/Linux with gcc
python3 run_c1_experiment.py --cc gcc
```

输出：`c1_experiment_results.json`；源码：`c1_host_harness.c`、`run_c1_experiment.py`；预注册原件：`c1_preregistration_round2.md`、`report/logs/c1_preregistration_round2.sha256`。
