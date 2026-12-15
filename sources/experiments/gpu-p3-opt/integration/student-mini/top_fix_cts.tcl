# Recover the failed top CTS: the CTS inserted clock buffers at the block
# clock pins, inside the hardened block bboxes; detailed placement failed on
# wire1086.  Move every non-block cell inside a quadrant bbox to the free
# vertical channel (same mover as PRE_DETAIL_PLACE), legalize, and write the
# 4_1_cts database so the ORFS flow can continue.
read_db $env(STUDENT_MINI_TOP_ERROR_ODB)
source /mnt/d/student-mini-v1-gpu-resign/integration/student-mini/gpu_top_skip_empty_metrics.tcl
detailed_placement
check_placement
write_db $env(STUDENT_MINI_TOP_CTS_ODB)
puts "STUDENT_MINI_TOP_CTS_RECOVERED"
exit
