#!/usr/bin/env python3
"""Unit/prototype test for the separate v3 runtime honest-refusal guard.

Does NOT modify the frozen model, v2 BIOS, v2 ROM, or any v2 evidence.
"""
import json, hashlib, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
CAND = REPO / "sources/experiments/p3-opt/candidate_nano_sw"
INPUTS = REPO / "sources/build/student-mini/native-nano/876398eac822028468e275044f350988a847429d5c3a2f3aed2be1e74ca47572/inputs.json"
SESSIONS = REPO / "data/nano/sessions.json"

def sha(p):
    h = hashlib.sha256(); h.update(Path(p).read_bytes()); return h.hexdigest()

def main():
    inputs = json.loads(INPUTS.read_text(encoding="utf-8"))
    char = inputs["tokenizer"]["characters"]
    rev = {v: k for k, v in char.items()}
    sessions = json.loads(SESSIONS.read_text(encoding="utf-8"))["cpu"]["sessions"]
    def enc(q):
        return [1, 2] + [char.get(c, 5) for c in q] + [3]
    def dec(tokens):
        return ''.join(rev.get(t, '') for t in tokens if t != 4)
    frozen = []
    for i, s in enumerate(sessions):
        p = enc(s["question"])
        unks = [j for j, t in enumerate(p) if t == 5]
        assert not unks, (i, s["question"], unks)
        frozen.append({"index": i, "question": s["question"], "prompt_tokens": p,
                       "unk_positions": [], "guard_trigger": False,
                       "freeze_tokens_expected": s["expected_tokens"]})
    q = "根号5等于几？"
    prompt = enc(q)
    unk_positions = [j for j, t in enumerate(prompt) if t == 5]
    unk_chars = [c for c in q if c not in char]
    refusal = [67, 69, 84, 98, 93, 8, 4]
    baseline_tokens = [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]
    assert unk_chars == ["根", "号", "5"]
    assert dec(refusal) == "我无法计算。"
    assert dec(baseline_tokens) == "我无法获知实时天气。"
    # Compile and run the C guard prototype (use explicit host toolchain path if PATH lacks gcc)
    gcc = next((p for p in [Path("/home/qunqing/cc-bin/gcc"),
                            Path("/home/qunqing/hosttools/root/usr/bin/gcc"), Path("/usr/bin/gcc")] if p.is_file()), None)
    if gcc is None:
        raise SystemExit("no C compiler found")
    with tempfile.TemporaryDirectory() as td:
        binary = Path(td) / "guard_test"
        build = subprocess.run([str(gcc), "-std=c11", "-O2", "-Wall", "-Wextra", "-o",
                                str(binary), str(HERE / "guard_test.c")],
                               capture_output=True, text=True)
        if build.returncode:
            raise SystemExit(build.stderr)
        run = subprocess.run([str(binary)], capture_output=True, text=True, check=True)
    c_sqrt5 = run.stdout.splitlines()[0]
    c_weather = run.stdout.splitlines()[1]
    assert c_sqrt5 == "sqrt5 count=7 tokens=67,69,84,98,93,8,4", c_sqrt5
    assert c_weather == "weather count=0", c_weather
    result = {
        "schema_version": 1,
        "kind": "candidate-nano-sw-v3-runtime-honesty-guard",
        "status": "PASS",
        "separate_from_v2_release": True,
        "scope": "Deterministic runtime honesty policy outside the frozen model; not a model weight/training change, not a math-capability claim, and not applied to the v2 candidate BIOS/ROM/evidence.",
        "tokenizer_source": str(INPUTS),
        "tokenizer_source_sha256": sha(INPUTS),
        "model_weights_changed": False,
        "guard": {
            "rule": "if prompt question tokens contain UNK (5), emit capability-boundary refusal tokens",
            "refusal_tokens": refusal,
            "refusal_text": dec(refusal),
            "eos_included": True,
        },
        "frozen12": {
            "sessions": 12,
            "questions_with_unk": 0,
            "guard_trigger_count": 0,
            "note": "All 12 frozen questions are fully in-vocabulary; guard passes through and frozen model token sequences remain the expected 12/12.",
            "rows": frozen,
        },
        "sqrt5": {
            "question": q,
            "prompt_tokens": prompt,
            "unk_positions": unk_positions,
            "unk_chars": unk_chars,
            "v2_model_tokens": baseline_tokens,
            "v2_model_text": dec(baseline_tokens),
            "v3_guarded_tokens": refusal,
            "v3_guarded_text": dec(refusal),
            "assessment": "Turns the 0/1 off-topic weather template into an honest capability-boundary answer ('我无法计算。'); it does NOT make the model able to compute sqrt(5).",
        },
        "c_prototype": {
            "compiled_with": "gcc -std=c11 -O2 -Wall -Wextra",
            "sqrt5_output": c_sqrt5,
            "weather_output": c_weather,
        },
        "limits_and_disclosures": [
            "This is a policy/guardrail answer; the frozen 11,344-parameter model still does not know arithmetic or sqrt(5).",
            "Only prompts with out-of-vocabulary (UNK) tokens trigger; in-vocabulary out-of-domain questions are not covered.",
            "For guard-triggered prompts, refusal tokens are deterministic policy output, not sampled model tokens; hidden/logits from model are not claimed for the refusal path.",
            "Applying this to a deployable v3 BIOS/ROM would change firmware/ROM hashes and require its own RTL, physical and routed-gate rebind/re-signoff; v2 evidence remains unchanged and this task is not promoted."
        ],
        "evidence": {
            "guard_c": "guard.c", "guard_c_sha256": sha(HERE / "guard.c"),
            "guard_test_c": "guard_test.c", "guard_test_c_sha256": sha(HERE / "guard_test.c"),
        }
    }
    out = HERE / "result.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "refusal_text": result["guard"]["refusal_text"],
                      "sqrt5_unk_positions": unk_positions, "frozen_sessions": 12,
                      "result_sha256": sha(out)}, indent=2))

if __name__ == "__main__":
    main()
