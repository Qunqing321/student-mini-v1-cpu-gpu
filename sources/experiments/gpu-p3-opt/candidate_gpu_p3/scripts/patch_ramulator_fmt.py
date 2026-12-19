from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-src/third_party/ramulator/src/dram_controller/impl/plugin/trace_recorder.cpp')
text = p.read_text()
needle = '#include <spdlog/sinks/basic_file_sink.h>\n'
add = '#include <fmt/ranges.h>\n'
if add not in text:
    text = text.replace(needle, needle + add)
    p.write_text(text)
print(add in p.read_text())
