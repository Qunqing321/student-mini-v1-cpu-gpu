# GDS bank-cell frame audit（v2final，2026-12-18）

## Finding

KLayout 0.30.0 对 **v2final** CPU-top GDS 的审计确认：25 个 v2final bank cell 定义全部非空，并全部在 top cell 中放置；所有 LEF cell 都能在 GDS/OAS 中找到匹配，无 orphan cell。

- path: `/mnt/e/v2_closure/gds/top/cpu_student_mini_physical_top_asic.gds`
- bytes: `400,808,406`
- SHA-256: `b1597800ffb1f673c32d2a146df4e53326165c07b7bc1fab73fc3a38f333e63e`
- top cell: `cpu_student_mini_physical_top_asic`，bbox `5200 x 4600 µm`
- KLayout layout cells: **424**
- top shapes / instances: **982,404 / 2,754,253**
- ROM bank cell definitions matched: **25 / 25**
- populated bank cells (nonzero direct shapes and stdcell instances): **25 / 25**
- placed bank instances in top cell: **25 / 25**

每个 bank cell 的 bbox 为 `(0,0;300000,300000)` DBU = **300 x 300 µm**（v2final registered bank），含 `6,200–38,669` 个 shapes 与 `17,967–46,461` 个 stdcell instances；25 个 bank 全部放在 5×5 网格上：

- x = `400.2, 790.28, 1180.36, 1570.44, 1960.06 µm`
- y = `1481.0, 1871.0, 2261.0, 2651.0, 3041.0 µm`

merge log `/mnt/e/v2_closure/gds/logs/top.log`（SHA-256 `68da4a9fcea1ad1b4a9251d9372afa0159b4c767185d2fe6c9a22626724fefad`）确认：

```text
[INFO] All LEF cells have matching GDS/OAS cells
[INFO] No orphan cells in the final layout
```

逐 bank 的 shapes/instances/placement 见 `physical/gds_bankframes_audit.json`（`report/scripts/audit_gds_bankframes.rb` 可复现审计）。旧 v1canonical GDS（`/mnt/d/student-mini-v1-cpu-gpu-build/gds-nanosw/top/cpu_student_mini_physical_top_asic.gds`，400,973,334 bytes，SHA `e7606dce...`，422 cells）仅作历史记录，已被 v2final 完整物理闭环取代。

## Metadata

`physical/top_physical_results.json`、`physical/gds_manifest.json`、`release-entry.json` 均绑定 v2final 对象，并标记 `bank_frames_populated: true`、`bank_frames_verified: true`，引用本审计。
