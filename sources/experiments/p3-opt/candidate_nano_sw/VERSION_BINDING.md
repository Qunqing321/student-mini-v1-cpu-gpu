# CPU candidate 版本绑定 / Version binding

生成日期：2026-12-15；2026-12-17 更新 v2 firmware rebind；状态：HOLD。

## 硬件与测试

- CPU core: VexRiscv_Full_4k SHA-256 `1ee38dc4b0f3a2ce08de9df1f8e2bb8fceb628a89adb7f624f38ae44cebe9fcc`（未改）
- platform: sky130hd tt / 1.8 V / 25 °C
- ROM: 25 banks × 512 words = 12800 words；baseline 12558 → candidate **12428**（余 372 words）
- BIOS SHA-256 (v2 UART-IRQ workaround, current evidence): `ef145c322992841fbe628b5b5ee15f4f131975bb32509f415bd96b6583d87502`（49,712 bytes）
- sim_rom SHA-256 (v2, padded to 12800 words): `937f6ca002d008a13397f8df6761beacb8cdc680514bcb3d1a4afbce632c22ed`
- SPEC: `d7b8ee7fb1d1f985ab144c9b0207a226d3e4d5b3cef52f9d7924707dfe579e20`
- golden vectors: `b96fc48dc57b6792203c39682dc08c51c65187f03c2e8f54444f32892858b974`
- Nano sessions: `0a815042276436238e49f6ff6631ecdab5908baff1aa94e22266c090072ffc45`
- baseline CPU records: `36496672bc181855d15a173238ec16e396ec007013a340e1aa9fcc6f953aa6f6`
- trace (v1 historical reference): `0dfddf5f962e2b39cc57ed713a6b9088db0955f3f51c60a853a745d457b7e8cd`
- RTL console (v2 packaged): `fd4bf5eccacb211064aa3be9a5b7b17d5983f37005c35f72ccc311743b84d582`
- candidate RTL records (v2, from q00 console): `8993c421b1bc1cfd8f42b1d6856df2d354b1ae68a27e51441e37e18cda438d70`
- gate_1000_results.json (v2 RTL boundary replay): `f4d35a983c99188819bd618908a1ba446c7753a41a79656fb7f0f6c494e75f06`

### Firmware version history / disclosure

- **v1** — original `nanosw-bios` BIOS SHA-256
  `45157020a0654afd12e81598cd0714fdce650c3b52151d4a92a168fc87f540ac`
  (12,420 words; `sim_rom` `a101ea99...`). Enabled UART TX IRQ permanently,
  which hangs on the canonical routed top (simplified level UART IRQ).
  All v1 RTL/Nano12 transcripts have been superseded and remain only in git
  history; pre-rebind hashes are audited in `firmware_workaround/rtl_v2_rebind.json`.
- **v2** — UART-IRQ workaround BIOS SHA-256 `ef145c32...` (12,428 words;
  only `libbase/uart.o` + relinked BIOS differ from v1;
  `firmware_workaround/object_diff.json`). All current RTL/Nano12/boundary
  evidence is rebound to v2; details in
  `report/measurements/firmware_version_binding.md`.
- D.3 ablation logs have been rerun/rebuilt with v2 BIOS (`report/logs/ablation_v2_*`, `d3_ablation_results_v2.*`); v1 logs remain historical. D.5 v2 RTL trace + 30-window replay/power is running; original 300x300 bank physical ODB overwrite is disclosed in `report/measurements/firmware_version_binding.md`.

## 工具链

- verilator: 5.055 devel rev v5.054-497-g35a5fbb50 (mod)
- openroad: 26Q2-1164-g08f67ee5ec
- orfs: 2026-05-13
- yosys: 0.71+185 (git sha1 0511be530, Release, Clang 21.1.8)
- klayout: 0.30.0
- sky130_ref: 120b0bd69c745825a0b8b76f364043a1cd08bb6a
- liberty: sky130_fd_sc_hd__tt_025C_1v80.lib
- openram_macro: vortex_sp_32x1024_w4

## 已知缺口（2026-12-17）

- canonical 10 ns routed gate 1000-record replay 与 12 个 per-question routed Nano
  会话仍在后台运行；完成后才可更新 gate/promote。
- A3.2 √5 开放问题答非所问（按 0/1）。
- B2.1 原主改动历史预测缺失，已补新预注册 `baseline_flags_on` 实验。
- A4.1 从零安装的一键全流程受外部工具链/镜像限制（部分完成）。

## 2026-12-15 追加

- candidate RTL 1000 题逐题记录: `D:/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/cpu_records_candidate.jsonl`
  （2026-12-17 v2 rebind 后 SHA-256 `8993c421...`）
- input container: `D:/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/rtl_inputs/inputs.bin` SHA-256 `baafeaeb6b75e03a6df72a6841d043140154d74bfcbede6011eaf69948c83bf6`
- A4 seed/input manifest: `D:/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/report/measurements/a4_input_seed_manifest.json` SHA-256 `9e666ebe86ea982cb834f3e15055e850aaf68a8a8d3b7847b25b38385eba88ee`

## 2026-12-15 追加 SHA

- VexRiscv_Full_4k.v: `1ee38dc4b0f3a2ce08de9df1f8e2bb8fceb628a89adb7f624f38ae44cebe9fcc`
- data/nano/model-card.json: `d251f735103c46f06b4e224463c2669fe921bcec32f54bada9247d00b451806a`
- bios/Makefile: `89e02348a1f6d3302bc9312d190f6f78f38b0412b6ff5b331812b2b57fa443e3`

## 2026-12-17 v2 rebind 追加

- `firmware_workaround/uart_irq_workaround.patch` SHA-256 `48d0384cd685eaf9fdc70f1538ba213ef90392c9ff15ec498b5e90d2beec4e1f`
  （patched `uart.c` 同哈希）
- `firmware_workaround/manifest.json`（v2 BIOS + 25 gate banks + canonical top）
- `firmware_workaround/object_diff.json` SHA-256 `60665fb9a4c5ac6e28f544f4f9f6fafe78866479c26e75e59b1b41472c116e9f`
- `firmware_workaround/rtl_v2_rebind.json` SHA-256 `3e8c502ec5b425c49b618f74d7972c99a06c0eeaaaf0e24b71c84f3885413939`
- `report/measurements/firmware_version_binding.md` SHA-256 `3299b853cc9b3a9c3be58c5e781cecd48d13e1eff39edbd5d8b39ee1fac33e90`
