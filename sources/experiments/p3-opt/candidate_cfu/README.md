# CPU P3 CFU + Nano candidate (RTL evidence)

This candidate combines the P3 scalar optimization with a **VexRiscv FullCfu
core** and a custom-0 Q511/RQ8 unit.  It is the only CPU variant in this
repository that beats the Nano baseline in the 2-point band.

## Hardware

- `sources/build/vexriscv-profiles/VexRiscv_Full_4k_cfu.v` contains:
  - the generated FullCfu core (`VexRiscvCore`, 4 KiB I/D caches, earlyBranch);
  - the `VexRiscv` wrapper that exposes only the standard LiteX ports;
  - `cfu_q511_rq8`, a 1-cycle custom-0 unit.
- Function IDs (`{instr[31:25], instr[14:12]}`):
  - `0` = Q511(value, scale) -> int16 (sign-extended);
  - `1` = RQ8(value, scale) -> int8 (sign-extended).
- Invalid scales return `0x80000000`; the C helpers validate/fallback.
- 87-vector standalone unit test: 87/87, 0 errors (`cfu_unit/result.json`).

## Firmware

`vpath/operator_scalar.c` binds the two helpers to the custom instructions
under `COURSE_CFU`; the Nano expert uses the full 16x16 fused/unrolled variant
and the library Q22 path.  The BIOS is built with `-O2` for the Nano object and
`-ffunction-sections -fdata-sections -Wl,--gc-sections`.

| item | value |
|---|---:|
| hardened ROM capacity | 12,800 words |
| CFU + P3 + Nano BIOS | **12,434 words** |
| spare | 366 words |

The LiteX builder selects the core with `COURSE_VEXRISCV_VARIANT` (see
`sources/integration/litex/soc.py`).

## Results (RTL; same image/inputs/clock/model)

- **1000/1000** delivered records bit-exact; 12 independent sessions each
  executed all 1000 records, total **12,000 checks, 0 mismatches**.
- **12/12** frozen Nano questions token-exact.
- P3 mean cycles **77,619.5 -> 36,498.3** (2.127x); P1 1.174x; P2 1.212x;
  three-operator geometric mean **1.4466x (+44.66%)**.
- Weather Nano cycles **12,581,881 -> 8,738,839** (-30.54%; 125.819 ms ->
  87.388 ms at 100 MHz).  Primary metric: P3 full-session E2E.

Evidence: `nano12/result.json`, `nano12/verification.json`, the 12
`nano12/qNN-console.log` transcripts, and `cfu_unit/`.

## Physical status

The CFU core and the new 12,434-word ROM content **require re-synthesis,
place-and-route and signoff**; the delivered/software candidate physical views
do not apply.  This candidate is therefore `CANDIDATE_READY_RTL`, not a
PROMOTE or physical PASS.  Gate-level 1000-record replay and 30-seed power need
the new physical netlist.

The 25 CFU ROM banks are being re-hardened from `banks-cfu/` (bank 00 already
completes with the standard bank flow).  The remaining physical blocker is the
**CPU core boundary**: the RTL CFU core uses internal cache arrays, while the
routed candidate top uses 12 OpenRAM cache macros and the mapped boundary
`mapped.v`.  A physical CFU top must regenerate that cache-macro boundary with
the Q511/RQ8 unit; the report's C1 cache-macro source is not present in this
repository.  Until that boundary is rebuilt, the RTL evidence above is the
scoreable part and the physical/promotion gates stay open.

## Build

```bash
export COURSE_VEXRISCV_VARIANT=$PWD/sources/build/vexriscv-profiles/VexRiscv_Full_4k_cfu.v
python3 sources/experiments/p3-opt/candidate_cfu/build_candidate.py   --image-dir <selected-native-image>   --baseline-input-dir <inputs-builder>   --output <work>
```
