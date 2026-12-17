# A3.2 / v3 运行时诚实拒答改进（单独任务）

> 范围声明：这是**单独的 v3 原型任务**，不修改当前 v2 `candidate_nano_sw` 的 BIOS/ROM、RTL/Nano12 或物理/routed-gate 证据，也不改变 v2 的 A3.2 记录（v2 仍如实保留“答非所问”并按 0/1 披露）。

## 问题定位

- 开放问题：`根号5等于几？`
- 词表只有 106 个字符 + 6 个 special token（`BOS/USER/ASSISTANT/EOS/UNK/PAD`）；`根`、`号`、`5` 均不在词表中，均编码为 `UNK=5`：
  - prompt tokens：`[1, 2, 5, 5, 5, 92, 16, 27, 111, 3]`
  - UNK positions：`[2, 3, 4]`
  - 模型实际只看到“？？？等于几？”并退化为天气模板 `我无法获知实时天气。`
- 12 个冻结问题全部在词表内，prompt 中无 UNK。

## v3 原型方案

`v3_runtime_honesty/guard.c` 实现一个位于冻结模型之外的确定性运行时策略：

- 扫描 prompt 的 USER..ASSISTANT 片段；若出现 `UNK=5`，输出能力边界拒答
  `我无法计算。`（tokens `[67,69,84,98,93,8,4]`，含 EOS）；
- 否则返回 0，继续走原冻结模型路径（12 个冻结问题完全不受影响）。

集成位置（若后续构建可部署 v3）：在 native session 读取 prompt tokens 后、
调用 `mini_native_generate` 前调用该 guard；guard 路径应明确记录为 policy
输出而非模型 logits/hidden。

## 收益与明确非声明

- **收益**：仅把 A3.2 的 0/1 答非所问（天气模板）转为诚实的能力边界回答
  “我无法计算。”，不编造、不跑题。
- **不声明**：并不让 11,344 参数的冻结模型会算 √5；未改模型权重、训练数据、
  词表或模型结构；这是运行时诚实策略/guardrail，不是模型能力提升。
- 12/12 冻结问题词表完整、guard 触发 0 次，冻结 token 轨迹不变。

## 验证结果

`v3_runtime_honesty/test_guard.py`（C guard 编译 + 单元测试）通过：

- √5：UNK 触发，guard 输出 `[67,69,84,98,93,8,4]` → `我无法计算。`
- 12 个冻结问题：0 个触发，全部 pass-through
- 结果文件：`v3_runtime_honesty/result.json`（SHA-256 `e60262ce056da2d868387ddef0f5521f77b2f3ec6e2e9eae582940fbf78c10ac`）

## 限制与后续成本

- 仅覆盖含 UNK 的 OOV prompt；全在词表内但超出训练域的 prompt 不一定触发；
- guard 触发的拒答 token 是策略输出，不是模型采样 token，不应声称 hidden/logits 来自模型；
- 若要把它变成可部署 v3 候选，需要重编 BIOS/ROM（哈希和 cycle 会变化），并重新做
  RTL/Nano12、物理 bank/top 与 routed-gate 的 rebind/signoff；目前仅作为单独原型与设计披露。
