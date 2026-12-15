# B3.1 时序方程（candidate_nano_sw 真实数值）

两组约束分开记录，不能把 12 ns fullsoc 当作 10 ns / 100 MHz 签核。

## 1. 10 ns / 100 MHz CPU top 最差 setup 路径

来源：`logs/nanosw_6_finish.rpt`（`Path Type: max`，`Path Group: core_clock`）
路径：`data_mem_quad0.0.0.storage` → `VexRiscv.dBusWishbone_DAT_MISO_regNext[22]`

- 发射沿：`core_clock` falling edge = 5.00 ns
- 发射时钟路径到 `data_mem_quad0.0.0.storage/clk1`：5.00 → 7.41 ns（+2.41 ns）
- SRAM macro `clk1 -> dout1[22]`：+0.34 ns → 7.75 ns
- 数据路径 `dout1 -> ... -> D`：7.75 → 12.43 ns（+4.68 ns）
- **data arrival = 12.43 ns**
- 捕获沿：`core_clock` rising edge = 10.00 ns
- 捕获时钟路径到 endpoint `/CLK`：10.00 → 12.85 ns（+2.85 ns）
- CRPR = 0.00 ns；library setup time = -0.13 ns
- **data required = 12.85 - 0.13 = 12.72 ns**
- **setup slack = 12.72 - 12.43 = +0.29 ns**（JSON 汇总 +0.290046 ns）

## 2. 10 ns / 100 MHz CPU top 最差 hold 路径

来源：同一 `logs/nanosw_6_finish.rpt`（`Path Type: min`，`Path Group: core_clock`）
路径：`build_soc_coursesimsoc_dfi_p0_rddata[120]` → `student_mini_native_dma_bridge.u_native.rsp_rdata_o[120]$_DFFE_PP0P_`

- input external delay = 0.50 ns；输入到 D 的路径延时 = 2.46 ns
- **data arrival = 2.96 ns**
- 捕获时钟路径到 `/CLK` = 2.80 ns；library hold time = -0.04 ns；CRPR = 0.00
- **data required = 2.80 - 0.04 = 2.76 ns**
- **hold slack = 2.96 - 2.76 = +0.20 ns**（JSON 汇总 +0.202292 ns）

## 3. 12 ns full SoC 最差 setup 路径

来源：`logs/fullsoc_6_finish.rpt`（`Path Type: max`，`Path Group: core_clock`）
路径：`data_mem_quad3.0.0.storage` → `build_soc_coursesimsoc_dfi_p0_wrdata[112]`

- 发射沿：falling edge = 6.00 ns
- 发射时钟路径到 `data_mem_quad3.0.0.storage/clk1`：6.00 → 8.72 ns（+2.72 ns）
- SRAM macro `clk1 -> dout1[16]`：+0.38 ns → 9.10 ns
- 数据路径到输出端口：9.10 → 11.43 ns（+2.33 ns）
- **data arrival = 11.43 ns**
- 捕获时钟上升沿 = 12.00 ns；output external delay = 0.50 ns
- **data required = 12.00 - 0.50 = 11.50 ns**
- **setup slack = 11.50 - 11.43 = +0.07 ns**（JSON 汇总 +0.071342 ns）

## 4. 12 ns full SoC 最差 hold 路径

来源：同一 `logs/fullsoc_6_finish.rpt`（`Path Type: min`，`Path Group: core_clock`）
路径：`build_soc_coursesimsoc_uart_tx_fifo_produce[3]$_SDFFE_PP0P_` → `_2185_[3]$_DFF_P_`

- 报告给出 **data arrival = 3.57 ns**，**data required = 3.22 ns**
- **hold slack = 3.57 - 3.22 = +0.35 ns**（JSON 汇总 +0.345554 ns）

## 5. 结论

- 10 ns top：setup +0.290 ns，hold +0.202 ns（DRC 0，antenna 0）
- 12 ns fullsoc：setup +0.071 ns，hold +0.346 ns（DRC 0，antenna 0）
- 以上数值与 `physical/top_physical_results.json`、`physical/fullsoc_physical_results.json` 的报告一致（报告内四舍五入到 0.01 ns）。
