from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-src/third_party/ramulator/src/dram_controller/impl/plugin/trace_recorder.cpp')
text = p.read_text()
text = text.replace('#include <fmt/ranges.h>\n', '')
old = '''        m_tracer->trace(
          "{}, {}, {}", 
          m_clk,
          m_dram->m_commands(req_it->command),
          fmt::join(req_it->addr_vec, ", ")
        );'''
new = '''        std::string addr_vec;
        for (const auto& value : req_it->addr_vec) {
          if (!addr_vec.empty()) addr_vec += ", ";
          addr_vec += std::to_string(value);
        }
        m_tracer->trace(
          "{}, {}, {}", 
          m_clk,
          m_dram->m_commands(req_it->command),
          addr_vec
        );'''
if old not in text:
    raise SystemExit('pattern not found')
text = text.replace(old, new)
p.write_text(text)
print('patched')
