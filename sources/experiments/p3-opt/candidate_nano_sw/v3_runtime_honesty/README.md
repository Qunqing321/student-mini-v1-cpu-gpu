# v3 runtime honest-refusal improvement (separate task)

This directory is a **standalone v3 task**, intentionally not applied to the
current v2 `candidate_nano_sw` BIOS/ROM or its signed evidence.

## What it does

The frozen Nano model uses a 256-token character vocabulary. The open question
`根号5等于几？` contains three characters outside the training vocabulary
(`根`, `号`, `5`), which encode as `UNK=5`; the frozen model then emits a nearby
weather template (`我无法获知实时天气。`) instead of addressing the question.

`guard.c` adds a deterministic runtime policy outside the model:

- if the question segment of the prompt contains any `UNK` token, emit the
  capability-boundary refusal `我无法计算。` using existing vocabulary tokens
  `[67, 69, 84, 98, 93, 8, 4]` (including EOS=4);
- otherwise return 0 and let the frozen model run unchanged.

## Benefit and explicit non-claim

- Benefit: turns the A3.2 off-topic answer from **0/1** into an honest
  capability-boundary answer for the out-of-vocabulary question.
- **Not claimed:** the model still does not know arithmetic or compute `√5`;
  no weights/training/tokenizer/model architecture changed. This is a runtime
  guardrail, not a model capability improvement.
- All 12 frozen questions are fully in-vocabulary, so the guard never triggers
  on them; their frozen model token trajectories stay unchanged (`12/12`).

## Verification (prototype only)

`python3 test_guard.py` checks:

- `根号5等于几？` prompt tokens `[1,2,5,5,5,92,16,27,111,3]`, UNK positions
  `[2,3,4]`, guard returns `我无法计算。` (`[67,69,84,98,93,8,4]`);
- all 12 frozen prompts have zero UNK and guard returns 0 (pass-through);
- the C guard prototype compiles and prints the same results.

Result JSON: `result.json`.

## If this is promoted to a deployable v3 candidate

A v3 BIOS/ROM rebuild would change BIOS/ROM hashes and cycle counts; it would
need its own RTL/Nano12, physical bank/top and routed-gate rebind/re-signoff.
For guard-triggered prompts, refusal tokens are deterministic policy output,
not model logits; hidden/logits must not be claimed as model inference for
that path. For now this remains a separate documented prototype.
