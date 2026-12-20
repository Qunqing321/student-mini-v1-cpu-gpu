# A3.4 NanoChat 回答原因解释（CPU）

## 模型事实（来自 `data/nano/model-card.json`）

- 总参数量：**11,344**（embedding 4,096 + lm_head 4,096 + 其余约 3,152）。
- 结构：1 层 Transformer，hidden=16，heads=1，intermediate=16，experts=2，
  active_experts=1，shared_experts=1。
- 词表：256 tokens；上下文长度：32；最多生成 12 tokens。
- CPU 后端：`vexriscv-rtl`；冻结题输出逐 token 与 `data/nano/sessions.json`
  一致（12/12）。

## 为什么会出现这些回答

1. **容量与格式限制**：11,344 个 int8 参数、16 维隐藏层、1 层网络和 256-token
   词表只能存储很浅的 token 模式和少量固定模板；模型不具备通用算术推理或
   实时信息检索能力。`√5` 这类需要数值计算的问题不能从这 11k 参数中推导，
   因此出现答非所问（报告记录的输出是“我无法获知实时天气”）；
   这属于模型能力/训练模式不覆盖，不是编造事实。
2. **词表和上下文限制**：上下文仅 32 tokens，输出最多 12 tokens；
   12 个冻结问题（问候、身份、天气、一加一等）与训练/量化后的固定模式
   匹配，能逐 token 复现；开放问题一旦偏离这些模式，最容易退化为相近模板
   （天气模板）而不是“不知道”。
3. **“不编造”判定**：报告中的失败回答没有编造具体天气或事实，只是把问题
   答成了相近的固定模板，因此 A3.2 按“答非所问”扣分；A3.3 不按编造事实
   处理。

## 证据边界

- 模型卡没有提供训练语料的逐文件清单；以上解释只用模型卡的结构/参数量/
  词表/上下文事实，不编造训练集内容。
- 12 个冻结会话的 token 记录见 `nano12/result.json`、`nano12/verification.json`；
  开放问题 √5 已有候选 v2 BIOS RTL 原始运行日志（`logs/open_q_sqrt5_v2_rtl_console.log`，
  摘要 `measurements/a3_sqrt5_open_question_rtl.json`：prompt_tokens=8、status=0 count=11、
  tokens `67,69,84,97,90,56,71,51,82,8,4`，1000 条 CPU records payload 0 mismatch）；
  该回答仍是天气模板，答非所问，因此 **A3.2 仍按 0/1**。同一 tokens 也见冻结模型 host reference
  `sources/experiments/p3-opt/nano_sqrt_results.json`（`target_execution=false`），用于说明
  回答原文不是编造事实。
- 此解释同时说明：即使继续优化 CPU 周期，模型对未覆盖开放问题的回答也不会
  自动变正确；要改善 A3.2 需要重新训练/扩充模型或改变冻结题集（不属于本候选
  的硬件/固件优化）。
