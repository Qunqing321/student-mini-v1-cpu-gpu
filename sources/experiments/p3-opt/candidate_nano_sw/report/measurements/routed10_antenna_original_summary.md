# Antenna violation analysis (boundary-10 original drt_antennas.log)

> **历史归档说明（2026-12-18）**：本文件为 v2final 闭环前的历史过程/中间状态记录，其中的 HOLD / FAIL / in-progress / 待完成 仅为当时状态，不再代表当前交付。当前最终状态为 **PROMOTE**：v2final top/25 bank 物理签核 PASS，routed-gate weather 1000/1000 + q00..q11 12/12 sessions PASS，D.3 v2 五变体 PASS，D.5 v2final 30-window power PASS。最终口径见 `candidate_nano_sw_report.md`、`evidence_map.md`、`../release-entry.json`。


- source: `/home/qunqing/OpenROAD-flow-scripts/flow/reports/sky130hd/cpu_student_mini_physical_top_asic/boundary-10/drt_antennas.log` (547,443,479 bytes)
- net blocks: **11,025**
- pin blocks printed (all pins on violating nets): **268,046**
- violating nets (check_antennas metric): **11,025**
- violating pin blocks / pins with at least one VIOLATED ratio: **36,768**
- violating ratio entries (layer-pin pairs): **44,898**
- max partial/required ratio: **110.1579**

## By layer

| layer | violating entries | violating pins | max partial/required | mean ratio | types |
|---|---:|---:|---:|---:|---|
| met3 | 20,826 | 20,826 | 58.885 | 3.985 | {'Side area': 20826} |
| met2 | 14,581 | 14,581 | 50.357 | 2.329 | {'Side area': 14581} |
| met4 | 5,629 | 5,629 | 110.158 | 3.348 | {'Side area': 5629} |
| met1 | 3,383 | 3,383 | 14.793 | 1.564 | {'Side area': 3383} |
| met5 | 477 | 477 | 47.449 | 4.658 | {'Side area': 477} |
| via4 | 2 | 2 | 2.540 | 1.917 | {'Gate area': 2} |

## By violation type

- Side area: 44,896
- Gate area: 2

## Top masters (by violating pin count)

| master | violating pins |
|---|---:|
| sky130_fd_sc_hd__nor2_1 | 17,942 |
| sky130_fd_sc_hd__clkbuf_1 | 5,272 |
| sky130_fd_sc_hd__edfxtp_1 | 4,045 |
| sky130_fd_sc_hd__mux4_2 | 3,321 |
| sky130_fd_sc_hd__buf_1 | 854 |
| sky130_fd_sc_hd__nand2_1 | 850 |
| sky130_fd_sc_hd__buf_2 | 543 |
| sky130_fd_sc_hd__a22oi_1 | 471 |
| sky130_fd_sc_hd__nand3_1 | 449 |
| sky130_fd_sc_hd__a221oi_1 | 361 |
| sky130_fd_sc_hd__o311ai_0 | 284 |
| sky130_fd_sc_hd__a222oi_1 | 223 |
| sky130_fd_sc_hd__mux2_2 | 208 |
| sky130_fd_sc_hd__a311oi_1 | 189 |
| sky130_fd_sc_hd__and3_1 | 174 |
| sky130_fd_sc_hd__a22o_1 | 141 |
| sky130_fd_sc_hd__clkbuf_16 | 131 |
| sky130_fd_sc_hd__o21ai_0 | 120 |
| sky130_fd_sc_hd__dfxtp_1 | 107 |
| sky130_fd_sc_hd__nor3_1 | 103 |
| sky130_fd_sc_hd__dlygate4sd3_1 | 99 |
| sky130_fd_sc_hd__and2_1 | 77 |
| sky130_fd_sc_hd__a31oi_1 | 74 |
| sky130_fd_sc_hd__nand4_1 | 69 |
| sky130_fd_sc_hd__a311o_1 | 58 |
| sky130_fd_sc_hd__mux2i_1 | 52 |
| sky130_fd_sc_hd__a21oi_1 | 50 |
| sky130_fd_sc_hd__a2111oi_0 | 50 |
| sky130_fd_sc_hd__clkdlybuf4s50_1 | 46 |
| sky130_fd_sc_hd__inv_1 | 40 |

## Top nets by violating pin count

| net | violating pins | ratio entries | total pins on net |
|---|---:|---:|---:|
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[10\]` | 43 | 43 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[5\]` | 33 | 34 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[1\]` | 31 | 31 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[6\]` | 31 | 31 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[11\]` | 30 | 30 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[18\]` | 30 | 30 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[4\]` | 27 | 27 | 2,054 |
| `build_soc_coursesimsoc_data_port_dat_w\[107\]` | 26 | 26 | 512 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[20\]` | 23 | 23 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[26\]` | 21 | 22 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[29\]` | 21 | 22 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[31\]` | 21 | 22 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[15\]` | 21 | 21 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[17\]` | 21 | 21 | 2,054 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[19\]` | 21 | 21 | 2,054 |
| `_0856729_` | 20 | 21 | 20 |
| `_0848149_` | 20 | 20 | 20 |
| `_0857719_` | 20 | 20 | 20 |
| `_0847291_` | 19 | 21 | 20 |
| `_0852065_` | 19 | 19 | 20 |
| `_0852505_` | 19 | 19 | 20 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[16\]` | 19 | 19 | 2,054 |
| `build_soc_coursesimsoc_data_port_dat_w\[74\]` | 19 | 19 | 512 |
| `_0855519_` | 18 | 19 | 20 |
| `boundary_VexRiscv.dBusWishbone_DAT_MOSI\[27\]` | 18 | 19 | 2,054 |
| `_0854881_` | 18 | 18 | 20 |
| `build_soc_coursesimsoc_data_port_dat_w\[102\]` | 18 | 18 | 512 |
| `_0849051_` | 17 | 23 | 20 |
| `_0853583_` | 16 | 20 | 20 |
| `_0849381_` | 16 | 17 | 20 |

## Violating pin count distribution per net

- 1 violating pin(s): 5730 nets
- 2 violating pin(s): 858 nets
- 3 violating pin(s): 583 nets
- 4 violating pin(s): 541 nets
- 5 violating pin(s): 540 nets
- 6 violating pin(s): 650 nets
- 7 violating pin(s): 537 nets
- 8 violating pin(s): 501 nets
- 9 violating pin(s): 451 nets
- 10 violating pin(s): 515 nets
- 11 violating pin(s): 20 nets
- 12 violating pin(s): 22 nets
- 13 violating pin(s): 11 nets
- 14 violating pin(s): 15 nets
- 15 violating pin(s): 16 nets
- 16 violating pin(s): 7 nets
- 17 violating pin(s): 1 nets
- 18 violating pin(s): 4 nets
- 19 violating pin(s): 5 nets
- 20 violating pin(s): 3 nets
- 21 violating pin(s): 6 nets
- 23 violating pin(s): 1 nets
- 26 violating pin(s): 1 nets
- 27 violating pin(s): 1 nets
- 30 violating pin(s): 2 nets
- 31 violating pin(s): 2 nets
- 33 violating pin(s): 1 nets
- 43 violating pin(s): 1 nets

## Top pin instance prefixes

| prefix | violating pins |
|---|---:|
| `boundary_VexRiscv.IBusCachedPlugin_cache` | 377 |
| `boundary_VexRiscv.dataCache_1` | 258 |
| `_1166338_` | 5 |
| `_1207064_` | 5 |
| `_1055026_` | 5 |
| `_1055800_` | 5 |
| `_1166038_` | 5 |
| `_1166174_` | 5 |
| `_1166050_` | 4 |
| `_1165966_` | 4 |
| `_1166437_` | 4 |
| `_1166156_` | 4 |
| `_1166447_` | 4 |
| `_1051645_` | 4 |
| `_1166302_` | 4 |
| `_1165970_` | 4 |
| `_1166060_` | 4 |
| `_1165972_` | 4 |
| `_1070534_` | 4 |
| `_1097200_` | 4 |
| `_1219381_` | 4 |
| `_1220037_` | 4 |
| `_1205091_` | 4 |
| `_1241454_` | 4 |
| `_1226932_` | 4 |
