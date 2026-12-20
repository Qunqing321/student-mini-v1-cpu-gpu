from pathlib import Path

paths = [
    Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-fault/ebf84d1fbe2cf1adc75d107c115e777d44c04dd18a089c37c39a72d5ec597350/vortex-build/sim/rtlsim/Makefile'),
    Path('/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-src/sim/rtlsim/Makefile'),
]
needle = 'CXXFLAGS += -I$(THIRD_PARTY_DIR)/ramulator/src\n'
add = 'CXXFLAGS += -I$(THIRD_PARTY_DIR)/ramulator/src/ramulator\n'
for p in paths:
    text = p.read_text()
    if add not in text:
        text = text.replace(needle, needle + add)
        p.write_text(text)
    print(p, add.strip() in p.read_text())
