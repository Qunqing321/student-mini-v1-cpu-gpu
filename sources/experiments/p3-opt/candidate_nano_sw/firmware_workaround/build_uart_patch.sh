#!/usr/bin/env bash
set -eu
SRC=/mnt/d/student-mini-v1-cpu-gpu-build/nanosw-bios
DST=/mnt/e/sram_uarthack/nanosw-bios-uarthack
rm -rf "$DST"
mkdir -p "$DST/soc/software"
cp -a "$SRC/soc/gateware" "$DST/soc/"
cp -a "$SRC/soc/software/bios" "$DST/soc/software/"
cp -a "$SRC/soc/software/libbase" "$DST/soc/software/"
cp -a "$SRC/soc/software/include" "$DST/soc/software/"
for d in libc libcompiler_rt libfatfs liblitespi liblitedram libliteeth liblitesdcard liblitesata; do
  ln -s "$SRC/soc/software/$d" "$DST/soc/software/$d"
done
mkdir -p "$DST/patched_src"
python3 - <<'PY'
from pathlib import Path
src=Path('/home/qunqing/venv312/lib/python3.12/site-packages/litex/soc/software/libbase/uart.c').read_text()
old='''\tif(stat & UART_EV_TX) {
\t\tuart_ev_pending_write(UART_EV_TX);
\t\twhile((tx_consume != tx_produce) && !uart_txfull_read()) {
\t\t\tuart_rxtx_write(tx_buf[tx_consume]);
\t\t\ttx_consume = (tx_consume + 1) & UART_RINGBUFFER_MASK_TX;
\t\t}
\t}'''
new='''\tif(stat & UART_EV_TX) {
\t\tuart_ev_pending_write(UART_EV_TX);
\t\twhile((tx_consume != tx_produce) && !uart_txfull_read()) {
\t\t\tuart_rxtx_write(tx_buf[tx_consume]);
\t\t\ttx_consume = (tx_consume + 1) & UART_RINGBUFFER_MASK_TX;
\t\t}
\t\t/* Work around the canonical routed top's simplified UART event pending
\t\t * logic: the TX event is a level (FIFO not full), so disable the TX
\t\t * interrupt enable whenever the software TX ring is empty. */
\t\tif(tx_consume == tx_produce)
\t\t\tuart_ev_enable_write(UART_EV_RX);
\t}'''
assert src.count(old)==1
src=src.replace(old,new)
old='''\tif((tx_consume != tx_produce) || uart_txfull_read()) {
\t\ttx_buf[tx_produce] = c;
\t\ttx_produce = tx_produce_next;
\t} else {
\t\tuart_rxtx_write(c);
\t}'''
new='''\tif((tx_consume != tx_produce) || uart_txfull_read()) {
\t\ttx_buf[tx_produce] = c;
\t\ttx_produce = tx_produce_next;
\t\tuart_ev_enable_write(UART_EV_TX | UART_EV_RX);
\t} else {
\t\tuart_rxtx_write(c);
\t}'''
assert src.count(old)==1
src=src.replace(old,new)
old='''\tuart_ev_pending_write(uart_ev_pending_read());
\tuart_ev_enable_write(UART_EV_TX | UART_EV_RX);
\tif (irq_attach)'''
new='''\tuart_ev_pending_write(uart_ev_pending_read());
\tuart_ev_enable_write(UART_EV_RX);
\tif (irq_attach)'''
assert src.count(old)==1
src=src.replace(old,new)
Path('/mnt/e/sram_uarthack/nanosw-bios-uarthack/patched_src/uart.c').write_text(src)
print('patched uart.c written')
PY
export PATH=/home/qunqing/xpack-riscv/bin:/home/qunqing/venv312/bin:/home/qunqing/cc-bin:/home/qunqing/hosttools/root/usr/bin:/usr/local/bin:/usr/bin:/bin
cd "$DST/soc/software/libbase"
BUILDINC=/mnt/e/sram_uarthack/nanosw-bios-uarthack/soc/software/include
SOC=/home/qunqing/venv312/lib/python3.12/site-packages/litex/soc
PICO=/home/qunqing/venv312/lib/python3.12/site-packages/pythondata_software_picolibc/data
LIBBASE=/home/qunqing/venv312/lib/python3.12/site-packages/litex/soc/software/libbase
CPU=/home/qunqing/venv312/lib/python3.12/site-packages/litex/soc/cores/cpu/vexriscv
riscv-none-elf-gcc -c -MD -MP -Os -march=rv32i2p0_m -mabi=ilp32 -D__vexriscv__ -g3 -no-pie -fomit-frame-pointer -Wall -fno-builtin -fno-stack-protector \
  -I"$PICO/newlib/libc/tinystdio" -I"$PICO/newlib/libc/include" -I"$LIBBASE" -I"$SOC/software/include" -I"$SOC/software" -I"$BUILDINC" -I"$BUILDINC/../libc" -I"$CPU" \
  -Wstrict-prototypes -Wold-style-definition -Wmissing-prototypes \
  "$DST/patched_src/uart.c" -o uart.o
rm -f libbase.a
riscv-none-elf-gcc-ar crs libbase.a crc16.o crc32.o console.o system.o progress.o memtest.o uart.o spiflash.o i2c.o isr.o hyperram.o
cd "$DST/soc/software/bios"
rm -f bios.elf bios.bin
export COURSE_ROOT=/mnt/d/student-mini-v1-cpu-gpu/sources
export COURSE_NATIVE_IMAGE_DIR=/mnt/d/student-mini-v1-cpu-gpu/sources/build/student-mini/selected-native-image/7de13d49c71d6a6a0b2e816757d1eb8e6a2480d4438c6bd40f5fc84cf50a1a64
export COURSE_MINI_BASELINE_RECORD_COUNT=1000
export COURSE_NATIVE_BASE_OFFSET=1936000
make PYTHON=/home/qunqing/venv312/bin/python TRIPLE=riscv-none-elf -f /mnt/d/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/bios/Makefile bios.bin V=1 > make.log 2>&1
tail -5 make.log
ls -l bios.bin bios.elf
