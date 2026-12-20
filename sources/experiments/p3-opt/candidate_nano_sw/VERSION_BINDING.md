# CPU candidate 版本绑定 / Version binding

更新日期：2026-12-18；状态：**PROMOTE**（v2final 完整物理闭环）。

## 当前签核对象（v2final）

- CPU core: VexRiscv_Full_4k `1ee38dc4b0f3a2ce08de9df1f8e2bb8fceb628a89adb7f624f38ae44cebe9fcc`（未改）
- platform: sky130hd tt / 1.8 V / 25 °C
- ROM: 25 banks × 512 words = 12,800 words；baseline 12,558 → candidate **12,428**
- BIOS (v2 UART-IRQ workaround): `ef145c322992841fbe628b5b5ee15f4f131975bb32509f415bd96b6583d87502`（49,712 bytes）
- sim_rom (v2, padded 12,800 words): `937f6ca002d008a13397f8df6761beacb8cdc680514bcb3d1a4afbce632c22ed`
- 候选物理 closure：v2final 25 v2final banks（300×300/met4/density 0.25）+ 重新路由 top
- top netlist: `bf20c2f478c4d75166674f5c43c8462cb06cd4bc954da990552443adeed1ac15`
- top GDS: `b1597800ffb1f673c32d2a146df4e53326165c07b7bc1fab73fc3a38f333e63e`（400,808,406 bytes）
- top SPEF: `1c9aeabf9ca72f3d5b549559efe547aa81b806005f50f981ef485abd2a531bef`；SDC: `27c0ce337f21a5c6fa8ff1f2cb803fb8c3a810fbeb55cadd757d4e1425addd6f`；DEF: `0eada6ab3edcb55868e6a5900046b6ac9148f8a30b3cde4745db76269703fb3d`
- top 签核：setup +0.759638 ns / hold +0.254039 ns / Fmax 108.22 MHz / DRC 0 / antenna 0 / PSM clean
- 25 banks：DRC 0 / antenna 0；min setup +1.861 ns / min hold +3.129 ns；bank sweep 12,800 words 0 mismatch
- 规格/黄金/模型/输入 SHA 见 `version_binding.json` `test_vectors` 与 `candidate_sources`。

## 关键证据 SHA

- RTL console（v2）：`fd4bf5eccacb211064aa3be9a5b7b17d5983f37005c35f72ccc311743b84d582`
- candidate RTL records（v2）：`8993c421b1bc1cfd8f42b1d6856df2d354b1ae68a27e51441e37e18cda438d70`
- routed weather summary：`860dfc9ff7a4834f360e0ba5a60fbd3b670cc3422dd98abf5224981013d09d10`；console：`d1b3cfa903aa6a09db2921ecea5be3b38826ebc51016b6eb5fcf6208178484e9`
- routed q00..q11 summary：`82378f0676d70e348fa25859cf714c89968813822462a974ec91d38b72482cbc`
- A2 四格 summary：`9b23d13cbc90d07bcc3f98cf5bc600147d8b89f7d80a0d7f2758baa23de1b037`
- power_activity_results.json：`c21f5a0e75c1ac6fc4dff4588316fd4ebcb2085d5fa8cb24dffbbec6f63af947`
- top physical：`f400d89f3c156757bb40b4e70a47729d9f782370de5c326eb600a0866abce6b0`；bank physical：`5972d65cf1a181759c22fb7545c7f08a26d23454d77fcdf80179d27930b3ffab`
- GDS manifest：`e435f8aec05fed9d0aea17c7f44f0e3b155dbaa3efe6cbae0638130da6f2f304`；GDS bankframe audit：`1c27cfada41ed9aa0412a5112af3a263a157536fa5b6b79b40d68541e18b846c`
- D5：`d24f7574daaf1ce19866eb34c34a11c3e407a50373ffacb7569b8f28a81c42bf`
- v2final closure manifest：`b7a07844def40d35868c445361438fecdc76dd43d881e38453de189054b52bfc`

## 工具链

- verilator 5.055 devel rev v5.054-497-g35a5fbb50 (mod)
- openroad 26Q2-1164-g08f67ee5ec
- orfs 2026-05-13
- yosys 0.71+185 (git sha1 0511be530, Release, Clang 21.1.8)
- klayout 0.30.0
- sky130_ref 120b0bd69c745825a0b8b76f364043a1cd08bb6a
- liberty sky130_fd_sc_hd__tt_025C_1v80.lib
- openram_macro vortex_sp_32x1024_w4

## 已知缺口（如实披露）

- A3.2 √5 开放问题回答“我无法获知实时天气”，答非所问（按 0/1 披露）
- A4.1 一键 CPU 复现已提供（`report/one_click_reproduce_cpu.sh`、根 `Dockerfile`、`report/ONE_CLICK_REPRO.md`；实测日志 `report/logs/one_click_repro.log`），完整 25 bank/top 物理与功耗从源码重建仍需外部 ORFS/OpenRAM/LiteX 环境
- B2.1 原主改动历史事前预测缺失；已用两个真正预注册补充实验补证
- 历史 v1canonical top/bank ODB 被覆盖事件已通过完整 v2final 物理重建消除于当前证据；旧 v1 证据仅存 git 历史。
