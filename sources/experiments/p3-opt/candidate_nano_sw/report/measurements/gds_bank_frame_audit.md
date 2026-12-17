# GDS bank-cell frame audit correction（2026-12-17）

## Finding

The prior metadata note claiming the CPU-top GDS had empty bank frames
(`bank_frames_populated: false`) was stale/incorrect. A direct KLayout 0.30.0
read of the packaged canonical top GDS:

- path: `/mnt/d/student-mini-v1-cpu-gpu-build/gds-nanosw/top/cpu_student_mini_physical_top_asic.gds`
- bytes: `400,973,334`
- SHA-256: `e7606dce3ef478aca4837cbb5c7347c682944454551e06e1e891e2f0a0faafc0`
- top cell: `cpu_student_mini_physical_top_asic`, bbox `5200 x 4600 µm`
- KLayout layout cells: **422**
- ROM bank cell definitions matched: **25 / 25**
- populated bank cells (nonzero direct shapes and stdcell instances): **25 / 25**
- placed bank instances in top cell: **25 / 25**

Every bank cell has bbox `(0,0;300000,300000)` DBU = **300 x 300 µm**
(registered candidate bank size), nonzero direct shapes (5,182–38,043 per
bank) and 16,971–46,081 stdcell instances; all 25 are placed on the expected
5x5 grid (`x=400.2, 790.28, 1180.36, 1570.44, 1960.06 µm`,
`y=1481.0, 1871.0, 2261.0, 2651.0, 3041.0 µm`).

The streamout log `/mnt/d/student-mini-v1-cpu-gpu-build/gds-nanosw/logs/top.log`
(SHA-256 `0343f549586481cabd3d8460b5d9877a71c9eee5869d875a87a722532b79a341`)
ends with:

```
[INFO] All LEF cells have matching GDS/OAS cells
[INFO] No orphan cells in the final layout
```

Full per-cell audit: `physical/gds_bankframes_audit.json`
(`report/scripts/audit_gds_bankframes.rb` reproduces it). No re-stream was
needed. The standalone old bank GDS files in the overwritten ORFS `nanosw`
directory are a separate provenance issue (`candidate_bank_netlist_provenance.md`);
the packaged canonical top GDS itself already embeds and places the 25 old
300x300 bank cell layouts.

## Metadata correction

`physical/top_physical_results.json`, `physical/gds_manifest.json`,
`release-entry.json` and `CORRECTION.md` are updated to mark
`bank_frames_populated: true` and reference this audit.
