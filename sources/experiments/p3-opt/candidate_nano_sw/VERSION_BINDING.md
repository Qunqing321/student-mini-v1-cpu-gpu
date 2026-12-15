# CPU candidate 版本绑定 / Version binding

生成日期：2026-12-15；状态：HOLD。

## 硬件与测试

- CPU core: VexRiscv_Full_4k SH-A256 `1ee38dc4b0f3a2ce08de9df1f8e2bb8fceb628a89adb7f624f38ae44cebe9fcc`（未改）
- platform: sky130hd tt / 1.8 V / 25 °C
- ROM: 25 banks × 512 words = 12800 words；baseline 12558 → candidate 12420
- BIOS SHA-256: `45157020a0654afd12e81598cd0714fdce650c3b52151d4a92a168fc87f540ac`
- sim_rom SHA-256: `a101ea998122aaa59c9df12a539698779008e10d44ac348c0c8e7dd604943f7e`
- SPEC: `d7b8ee7fb1d1f985ab144c9b0207a226d3e4d5b3cef52f9d7924707dfe579e20`
- golden vectors: `b96fc48dc57b6792203c39682dc08c51c65187f03c2e8f54444f32892858b974`
- Nano sessions: `0a815042276436238e49f6ff6631ecdab5908baff1aa94e22266c090072ffc45`
- baseline CPU records: `36496672bc181855d15a173238ec16e396ec007013a340e1aa9fcc6f953aa6f6`
- trace: `0dfddf5f962e2b39cc57ed713a6b9088db0955f3f51c60a853a745d457b7e8cd`
- RTL console: `f1671979d4cc4a0b7438ace6896199b39b1133f777232d6a415e31eb6d42990c`

## 工具链

- verilator: 5.055 devel rev v5.054-497-g35a5fbb50 (mod)
- openroad: 26Q2-1164-g08f67ee5ec
- orfs: 2026-05-13
- yosys: 0.71+185 (git sha1 0511be530, Release, Clang 21.1.8)
- klayout: 0.30.0
- sky130_ref: 120b0bd69c745825a0b8b76f364043a1cd08bb6a
- liberty: sky130_fd_sc_hd__tt_025C_1v80.lib
- openram_macro: vortex_sp_32x1024_w4

## 已知缺口

- candidate CPU operator 1000-case per-question/per-seed result JSON is not packaged; only baseline data/records/cpu.jsonl and candidate mean cycles exist
- routed gate 1000-record replay is still in progress; see fullsoc/routed10_* when complete
- new 10x10 routed top has no 30-seed power/energy report yet
- B2.1 pre-change prediction record is absent

## 2026-12-15 追加

- candidate RTL 1000 题逐题记录: `D:/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/cpu_records_candidate.jsonl` SHA-256 `8abca576e40b6d1e1c95f76af796bbc99686b009e7bcc47de36e9252e3d9ed54`
- input container: `D:/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/rtl_inputs/inputs.bin` SHA-256 `baafeaeb6b75e03a6df72a6841d043140154d74bfcbede6011eaf69948c83bf6`
- A4 seed/input manifest: `D:/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/report/measurements/a4_input_seed_manifest.json` SHA-256 `9e666ebe86ea982cb834f3e15055e850aaf68a8a8d3b7847b25b38385eba88ee`

## 2026-12-15 追加 SHA

- VexRiscv_Full_4k.v: `1ee38dc4b0f3a2ce08de9df1f8e2bb8fceb628a89adb7f624f38ae44cebe9fcc`
- data/nano/model-card.json: `d251f735103c46f06b4e224463c2669fe921bcec32f54bada9247d00b451806a`
- bios/Makefile: `89e02348a1f6d3302bc9312d190f6f78f38b0412b6ff5b331812b2b57fa443e3`
