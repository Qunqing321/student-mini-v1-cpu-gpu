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
| P1 topk=2 | OK | BAD_DESCRIPTOR (1) | topk 只允许 1 或 4 |
| P1 k=5 | OK | BAD_DESCRIPTOR (1) | K ≤ 4 |
| P1 rows=3 | OK | BAD_LENGTH (2) | rows ≤ 2 |
| P1 n=9 | OK | BAD_LENGTH (2) | n ≤ 8 |
| P1 scale=inf | OK | NUMERIC_ERROR (4) | scale 越界 |
| P2 split=3 | OK | BAD_DESCRIPTOR (1) | split ∈ {1,2,4} |
| P2 split=4, n=1 | OK | BAD_LENGTH (2) | split > n |
| P2 topk=2 | OK | BAD_DESCRIPTOR (1) | topk 只允许 1 或 4 |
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

## 复现

```bash
# WSL/Linux with gcc
python3 run_c1_experiment.py --cc gcc
```

输出：`c1_experiment_results.json`；源码：`c1_host_harness.c`、`run_c1_experiment.py`。
