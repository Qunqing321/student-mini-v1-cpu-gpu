// gatesim_fast: functionally identical zero-delay gate replay to
// inputs/sources/tools/gatesim/gatesim.cpp for this netlist (the compiled
// program has only combinational 'C' elements, flops with 1- or 3-input next
// state and no clear/preset, and macro cells; no latches, no SAIF output):
// - at load, all unary identity/inverter gates (355,437 of 658,708 elements)
//   are collapsed into per-net source parity aliases; kept multi-input gates
//   have their truth tables rewritten for the resolved input parities and the
//   netlist is compacted to canonical source nets only,
// - the pure clock cone collapses completely into canonical clk_i parity;
//   each clock edge directly evaluates the flops/macro clock pins assigned to
//   that edge instead of simulating the clock tree,
// - compact 32-byte combinational elements and 32-byte flops, packed 16-byte
//   per-net fanout metadata with two inline fanouts and two inline flop
//   fanouts, and a bit-packed net value array (a few tens of KiB),
// - exact race accounting folded into the flop-fanout update loop,
// - no SAIF toggle/time bookkeeping or SAIF file writer.
// Output checks (cycle-by-cycle qualified comparison), race accounting, macro
// model and macro access counts are the same as the reference gatesim engine.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>

struct RawFn { int n = -1; int in[6]; uint64_t tt = 0; };
struct alignas(32) Elem { uint32_t in[5]; uint32_t out; uint32_t tt; uint8_t n; uint8_t level; uint8_t pad[2]; };
struct alignas(32) Flop { uint32_t in[3]; uint32_t iq; uint32_t tt; uint8_t n; uint8_t edge; uint8_t pad[2]; };
struct RawFlop { int clk, pol, iq, n; int in[3]; uint32_t tt; };
struct RawMacro {
  int dw, aw, nwm, clk0, csb0, clk1, csb1;
  std::vector<int> addr0, wmask0, din0, addr1, dout1;
};
struct Macro {
  int dw, aw, nwm;
  int csb0, csb1;
  uint8_t csb0_inv = 0, csb1_inv = 0;
  std::vector<int> addr0, wmask0, din0, addr1, dout1;
  std::vector<uint8_t> addr0_inv, wmask0_inv, din0_inv, addr1_inv;
  int csb0_r = 1, csb1_r = 1; uint32_t addr0_r = 0, addr1_r = 0;
  std::vector<uint8_t> wmask0_r, din0_r, mem;
  uint64_t reads = 0, writes = 0;
};
struct alignas(16) NetMeta { uint64_t a, b; };
static constexpr uint32_t SENT_FAN = 0xFFFFFu;   // 20-bit sentinel
static constexpr uint32_t SENT_FFAN = 0x1FFFFu;  // 17-bit sentinel

static std::vector<uint64_t> valbits;  // packed 1-bit net values
static std::vector<uint32_t> race_epoch;
static std::vector<uint8_t> race_count;
static std::vector<NetMeta> meta;
static std::vector<uint32_t> fan_ext, ffan_ext;  // overflow fanout entries
static std::vector<Elem> elems;
static std::vector<Flop> flops;
static std::vector<Macro> macros;
static std::vector<uint8_t> flop_dirty;
static std::vector<std::vector<int>> bucket;
static std::vector<uint8_t> queued;
static std::vector<int> dirty_flops_low, dirty_flops_high;
static uint32_t epoch = 1;
static uint64_t races = 0, conflicts = 0;

static inline int getv(uint32_t net) { return int((valbits[net >> 6] >> (net & 63)) & 1ull); }
static inline int getm(int net, uint8_t inv) { return getv(uint32_t(net)) ^ int(inv); }

static inline int eval_elem(const Elem &e) {
  unsigned idx;
  switch (e.n) {
    case 0: return int(e.tt & 1u);
    case 1: return int((e.tt >> getv(e.in[0])) & 1u);
    case 2: idx = unsigned(getv(e.in[0])) | (unsigned(getv(e.in[1])) << 1); break;
    case 3: idx = unsigned(getv(e.in[0])) | (unsigned(getv(e.in[1])) << 1) | (unsigned(getv(e.in[2])) << 2); break;
    case 4: idx = unsigned(getv(e.in[0])) | (unsigned(getv(e.in[1])) << 1) | (unsigned(getv(e.in[2])) << 2) |
                (unsigned(getv(e.in[3])) << 3); break;
    default: idx = unsigned(getv(e.in[0])) | (unsigned(getv(e.in[1])) << 1) | (unsigned(getv(e.in[2])) << 2) |
                   (unsigned(getv(e.in[3])) << 3) | (unsigned(getv(e.in[4])) << 4); break;
  }
  return int((e.tt >> idx) & 1u);
}

static inline void queue_elem(uint32_t e) {
  if (!queued[e]) { queued[e] = 1; bucket[elems[e].level].push_back(int(e)); }
}

static inline void note_ffan_flop(uint32_t f, uint32_t net) {
  // exact race accounting: count every next-state input position (other
  // than the flop's own feedback net) that changes in the clock edge epoch
  if (flops[f].iq != net) {
    if (race_epoch[f] != epoch) { race_epoch[f] = epoch; race_count[f] = 1; }
    else ++race_count[f];
  }
  if (!flop_dirty[f]) {
    flop_dirty[f] = 1;
    (flops[f].edge ? dirty_flops_high : dirty_flops_low).push_back(int(f));
  }
}

static inline void set_net(int net, int v) {
  uint32_t bit = uint32_t(net) & 63u;
  uint64_t mask = 1ull << bit;
  uint64_t &word = valbits[uint32_t(net) >> 6];
  if (((word & mask) != 0) == (v != 0)) return;
  word ^= mask;
  const NetMeta &m = meta[net];
  uint64_t A = m.a, B = m.b;
  uint32_t f0 = uint32_t(A) & 0xFFFFFu;
  if (f0 != SENT_FAN) queue_elem(f0);
  uint32_t f1 = uint32_t(A >> 20) & 0xFFFFFu;
  if (f1 != SENT_FAN) queue_elem(f1);
  uint32_t fxl = uint32_t(B) & 0xFFFFu;
  if (fxl) {
    uint32_t fx = uint32_t(A >> 40) & 0xFFFFFu;
    for (uint32_t i = 0; i < fxl; ++i) queue_elem(fan_ext[fx + i]);
  }
  uint32_t ff0 = uint32_t(B >> 16) & 0x1FFFFu;
  if (ff0 != SENT_FFAN) note_ffan_flop(ff0, uint32_t(net));
  uint32_t ffl = uint32_t(B >> 53) & 0x7FFu;
  if (ffl) {
    uint32_t ffx = uint32_t(B >> 33) & 0xFFFFFu;
    for (uint32_t i = 0; i < ffl; ++i) note_ffan_flop(ffan_ext[ffx + i], uint32_t(net));
  }
}

static void propagate() {
  for (size_t level = 0; level < bucket.size(); ++level) {
    auto &b = bucket[level];
    for (size_t i = 0; i < b.size(); ++i) {
      int ei = b[i];
      queued[ei] = 0;
      const Elem &e = elems[ei];
      set_net(int(e.out), eval_elem(e));
    }
    b.clear();
  }
}

static uint32_t bits_value_inv(const std::vector<int> &nets, const std::vector<uint8_t> &inv) {
  uint32_t v = 0;
  for (size_t i = 0; i < nets.size(); ++i) v |= uint32_t(getm(nets[i], inv[i])) << i;
  return v;
}

static void process_edge(std::vector<int> &dirty_flops,
                         const std::vector<std::pair<int, int>> &macro_events) {
  if (dirty_flops.empty() && macro_events.empty()) return;
  static std::vector<std::pair<int, int>> updates, dout_updates;
  updates.clear(); dout_updates.clear();
  for (int f : dirty_flops) {
    const Flop &fl = flops[f];
    flop_dirty[f] = 0;
    if (race_epoch[f] == epoch) races += race_count[f];
    int v;
    if (fl.n == 1) v = int((fl.tt >> getv(fl.in[0])) & 1u);
    else v = int((fl.tt >> (getv(fl.in[0]) | (getv(fl.in[1]) << 1) | (getv(fl.in[2]) << 2))) & 1u);
    if (getv(fl.iq) != v) updates.push_back({int(fl.iq), v});
  }
  dirty_flops.clear();
  for (const auto &pr : macro_events) {
    int mi = pr.first, ev = pr.second;
    Macro &m = macros[mi];
    if (ev == 0) {
      int csb0 = getm(m.csb0, m.csb0_inv);
      m.csb0_r = csb0;
      if (!csb0) {
        m.addr0_r = bits_value_inv(m.addr0, m.addr0_inv);
        for (int i = 0; i < m.nwm; ++i) m.wmask0_r[i] = m.wmask0.empty() ? 1 : uint8_t(getm(m.wmask0[i], m.wmask0_inv[i]));
        for (int i = 0; i < m.dw; ++i) m.din0_r[i] = uint8_t(getm(m.din0[i], m.din0_inv[i]));
      }
    } else if (ev == 1) {
      int csb1 = getm(m.csb1, m.csb1_inv);
      m.csb1_r = csb1;
      if (!csb1) {
        m.addr1_r = bits_value_inv(m.addr1, m.addr1_inv);
        if (!getm(m.csb0, m.csb0_inv) &&
            bits_value_inv(m.addr0, m.addr0_inv) == bits_value_inv(m.addr1, m.addr1_inv)) ++conflicts;
      }
    }
  }
  for (const auto &pr : macro_events) {
    int mi = pr.first, ev = pr.second;
    Macro &m = macros[mi];
    if (ev == 2 && !m.csb0_r) {
      ++m.writes;
      int slice = m.dw / m.nwm;
      for (int i = 0; i < m.dw; ++i) if (m.wmask0_r[i / slice]) m.mem[size_t(m.addr0_r) * m.dw + i] = m.din0_r[i];
    }
  }
  for (const auto &pr : macro_events) {
    int mi = pr.first, ev = pr.second;
    Macro &m = macros[mi];
    if (ev == 3 && !m.csb1_r) {
      ++m.reads;
      for (int i = 0; i < m.dw; ++i) {
        int dn = m.dout1[i]; int b = m.mem[size_t(m.addr1_r) * m.dw + i];
        if (getv(dn) != b) dout_updates.push_back({dn, b});
      }
    }
  }
  ++epoch;
  for (auto &pr : updates) set_net(pr.first, pr.second);
  for (auto &pr : dout_updates) set_net(pr.first, pr.second);
  propagate();
}

static std::vector<int> read_ints(std::istringstream &s, int n) {
  std::vector<int> v(n);
  for (auto &x : v) s >> x;
  return v;
}

static RawFn read_fn(std::istringstream &s) {
  RawFn f; s >> f.n;
  if (f.n >= 0) {
    for (int i = 0; i < f.n; ++i) s >> f.in[i];
    std::string h; s >> h; f.tt = std::stoull(h, nullptr, 16);
  }
  return f;
}

static uint32_t remap_tt(uint32_t tt, int n, const uint8_t *par) {
  uint32_t out = 0;
  int total = 1 << n;
  for (int m = 0; m < total; ++m) {
    int oldidx = 0;
    for (int j = 0; j < n; ++j) oldidx |= (((m >> j) & 1) ^ par[j]) << j;
    if ((tt >> oldidx) & 1u) out |= 1u << m;
  }
  return out;
}

struct Window {
  long index = 0, begin = 0, end = -1, checked = 0, mismatched = 0;
  std::vector<uint64_t> base_reads, base_writes, reads, writes;
  uint64_t toggles = 0;
};

int main(int argc, char **argv) {
  if (argc < 5) { std::fprintf(stderr, "usage: gatesim_fast program saifmap stimulus out-dir [--begin N] [--check-from K] [--qualify FILE] [--mismatch-log N]\n"); return 2; }
  long begin_cycle = 0, mismatch_log = 0, check_from = 0;
  std::string qualify_path;
  FILE *mlog = nullptr;
  for (int i = 5; i < argc; ++i) {
    std::string a = argv[i];
    if (a == "--begin" && i + 1 < argc) begin_cycle = std::atol(argv[++i]);
    else if (a == "--mismatch-log" && i + 1 < argc) mismatch_log = std::atol(argv[++i]);
    else if (a == "--check-from" && i + 1 < argc) check_from = std::atol(argv[++i]);
    else if (a == "--qualify" && i + 1 < argc) qualify_path = argv[++i];
    else if (a == "--windows" || a == "--stop") { std::fprintf(stderr, "marker windows not supported by fast variant\n"); return 2; }
    else { std::fprintf(stderr, "unknown option %s\n", a.c_str()); return 2; }
  }
  std::string out_dir = argv[4];

  // Parse the raw compiled gate program.
  std::ifstream prog(argv[1]);
  std::string line, tag;
  int nets = 0, const0 = -1, const1 = -1;
  std::unordered_map<std::string, std::vector<int>> raw_ports;
  std::vector<Elem> raw_elems;
  std::vector<RawFlop> raw_flops;
  std::vector<RawMacro> raw_macros;
  std::vector<std::vector<uint32_t>> raw_buckets;
  int max_raw_level = 0;
  raw_elems.reserve(660000);
  while (std::getline(prog, line)) {
    std::istringstream s(line); s >> tag;
    if (tag == "NETS") {
      s >> nets >> const0 >> const1;
      raw_buckets.resize(256);
    } else if (tag == "PORT") {
      std::string name; int w; s >> name >> w; raw_ports[name] = read_ints(s, w);
    } else if (tag == "C") {
      Elem e{}; int out, level, n; s >> out >> level >> n;
      if (n > 5) { std::fprintf(stderr, "fanin %d unsupported by fast variant\n", n); return 8; }
      if (level > max_raw_level) max_raw_level = level;
      e.out = uint32_t(out); e.level = uint8_t(level); e.n = uint8_t(n);
      for (int i = 0; i < n; ++i) { int x; s >> x; e.in[i] = uint32_t(x); }
      std::string h; s >> h; e.tt = uint32_t(std::stoull(h, nullptr, 16));
      uint32_t idx = uint32_t(raw_elems.size());
      raw_elems.push_back(e);
      if (level >= int(raw_buckets.size())) raw_buckets.resize(level + 1);
      raw_buckets[level].push_back(idx);
    } else if (tag == "L") {
      std::fprintf(stderr, "latch element unsupported by fast variant\n"); return 8;
    } else if (tag == "F") {
      RawFlop f{}; s >> f.clk >> f.pol >> f.iq;
      RawFn ns = read_fn(s), clr = read_fn(s), pre = read_fn(s);
      if (clr.n >= 0 || pre.n >= 0) { std::fprintf(stderr, "async clear/preset unsupported by fast variant\n"); return 8; }
      if (ns.n != 1 && ns.n != 3) { std::fprintf(stderr, "next-state fanin %d unsupported by fast variant\n", ns.n); return 8; }
      f.n = ns.n; f.tt = uint32_t(ns.tt);
      for (int i = 0; i < ns.n; ++i) f.in[i] = ns.in[i];
      raw_flops.push_back(f);
    } else if (tag == "M") {
      RawMacro m; s >> m.dw >> m.aw >> m.nwm >> m.clk0 >> m.csb0 >> m.clk1 >> m.csb1;
      m.addr0 = read_ints(s, m.aw); int wm; s >> wm; m.wmask0 = read_ints(s, wm); m.din0 = read_ints(s, m.dw);
      m.addr1 = read_ints(s, m.aw); m.dout1 = read_ints(s, m.dw);
      raw_macros.push_back(std::move(m));
    }
  }
  raw_buckets.resize(max_raw_level + 1);

  // Read trace header (port names -> raw net ids) before netlist compaction.
  std::ifstream stim(argv[3]);
  std::vector<int> raw_in_nets, raw_out_nets;
  int raw_clock_net = -1;
  auto expand_raw = [&](const std::string &port, int w, std::vector<int> &dst) {
    auto it = raw_ports.find(port);
    if (it == raw_ports.end() || int(it->second.size()) != w) { std::fprintf(stderr, "port %s width %d not in netlist\n", port.c_str(), w); std::exit(4); }
    for (int i = w - 1; i >= 0; --i) dst.push_back(it->second[i]);
  };
  std::string pending_line;
  bool have_pending = false;
  while (std::getline(stim, line)) {
    if (line.empty()) continue;
    std::istringstream s(line); s >> tag;
    if (tag == "L") {
      std::string dir, port; int ww; s >> dir >> port >> ww;
      if (dir == "I") expand_raw(port, ww, raw_in_nets);
      else if (dir == "O") expand_raw(port, ww, raw_out_nets);
      else if (dir == "C") raw_clock_net = raw_ports.at(port)[0];
      continue;
    }
    pending_line = line; have_pending = true; break;
  }
  if (raw_clock_net < 0) { std::fprintf(stderr, "trace header has no clock port\n"); return 4; }
  std::vector<std::vector<int>> qualify;
  if (!qualify_path.empty()) {
    std::ifstream q(qualify_path);
    std::string ql;
    while (std::getline(q, ql)) {
      std::istringstream s(ql); long bit; s >> bit;
      if (bit < 0) continue;
      if (size_t(bit) >= qualify.size()) qualify.resize(bit + 1);
      int qb; while (s >> qb) qualify[bit].push_back(qb);
    }
  }

  // Collapse unary identity/inverter gates into per-net (source, parity) aliases.
  std::vector<uint32_t> src(nets);
  std::vector<uint8_t> inv(nets, 0);
  for (int i = 0; i < nets; ++i) src[i] = uint32_t(i);
  for (int lvl = 0; lvl <= max_raw_level; ++lvl) {
    for (uint32_t idx : raw_buckets[lvl]) {
      const Elem &e = raw_elems[idx];
      if (e.n == 1) {
        if (e.tt != 1u && e.tt != 2u) { std::fprintf(stderr, "non-unary 1-input gate %u tt=%x\n", idx, e.tt); return 8; }
        uint32_t x = e.in[0];
        src[e.out] = src[x];
        inv[e.out] = uint8_t(inv[x] ^ (e.tt == 1u ? 1 : 0));
      }
    }
  }
  if (src[raw_clock_net] != uint32_t(raw_clock_net) || inv[raw_clock_net] != 0) {
    std::fprintf(stderr, "clock port net is not a source\n"); return 9;
  }
  const uint32_t clock_src = uint32_t(raw_clock_net);

  // Assign compact ids to canonical source nets.
  std::vector<int32_t> newid(nets, -1);
  uint32_t new_nets = 0;
  for (int i = 0; i < nets; ++i) if (src[i] == uint32_t(i)) newid[i] = int32_t(new_nets++);

  auto map_net = [&](int old, int &out_net, uint8_t &out_inv) {
    out_net = newid[src[old]];
    out_inv = inv[old];
    if (out_net < 0) { std::fprintf(stderr, "unmapped net %d\n", old); std::exit(9); }
  };

  // Build compact elements, truth-table parities and fanout lists.
  std::vector<std::vector<uint32_t>> fan_lists(new_nets), ffan_lists(new_nets);
  std::vector<Elem> new_elems;
  new_elems.reserve(raw_elems.size());
  for (const Elem &re : raw_elems) {
    if (re.n == 1) continue;
    int n = re.n;
    uint8_t par[5] = {0, 0, 0, 0, 0};
    uint32_t nin[5] = {0, 0, 0, 0, 0};
    bool anypar = false;
    for (int j = 0; j < n; ++j) {
      int old = int(re.in[j]);
      if (src[old] == clock_src) { std::fprintf(stderr, "data element input %d resolves to clock net\n", old); return 9; }
      nin[j] = uint32_t(newid[src[old]]);
      par[j] = inv[old];
      anypar = anypar || (par[j] != 0);
    }
    Elem e{};
    e.out = uint32_t(newid[re.out]);
    e.level = re.level;
    e.n = re.n;
    for (int j = 0; j < n; ++j) e.in[j] = nin[j];
    e.tt = anypar ? remap_tt(re.tt, n, par) : re.tt;
    int eidx = int(new_elems.size());
    new_elems.push_back(e);
    for (int j = 0; j < n; ++j) {
      bool dup = false;
      for (int k = 0; k < j; ++k) if (nin[k] == nin[j]) { dup = true; break; }
      if (!dup) fan_lists[nin[j]].push_back(uint32_t(eidx));
    }
  }
  {
    std::vector<Elem>().swap(raw_elems);
    std::vector<std::vector<uint32_t>>().swap(raw_buckets);
  }

  // Compact flops and merge all trigger conditions into two edges.
  flops.reserve(raw_flops.size());
  for (const RawFlop &rf : raw_flops) {
    if (src[rf.iq] != uint32_t(rf.iq)) { std::fprintf(stderr, "flop iq is not a source net\n"); return 9; }
    uint8_t par[3] = {0, 0, 0};
    uint32_t nin[3] = {0, 0, 0};
    bool anypar = false;
    for (int j = 0; j < rf.n; ++j) {
      int old = rf.in[j];
      if (src[old] == clock_src) { std::fprintf(stderr, "flop D input %d resolves to clock net\n", old); return 9; }
      nin[j] = uint32_t(newid[src[old]]);
      par[j] = inv[old];
      anypar = anypar || (par[j] != 0);
    }
    if (src[rf.clk] != clock_src) { std::fprintf(stderr, "flop clock net %d does not resolve to clock source\n", rf.clk); return 9; }
    Flop f{};
    f.iq = uint32_t(newid[rf.iq]);
    f.n = uint8_t(rf.n);
    for (int j = 0; j < rf.n; ++j) f.in[j] = nin[j];
    f.tt = anypar ? remap_tt(rf.tt, rf.n, par) : rf.tt;
    f.edge = uint8_t((((rf.pol == 1) ? 1 : 0) ^ int(inv[rf.clk])) & 1);
    int fidx = int(flops.size());
    flops.push_back(f);
    for (int j = 0; j < rf.n; ++j) ffan_lists[nin[j]].push_back(uint32_t(fidx));
  }
  raw_flops.clear(); raw_flops.shrink_to_fit();

  // Compact macros and precompute their clock events for each clk_i level.
  std::vector<std::pair<int, int>> macro_low, macro_high;
  macros.reserve(raw_macros.size());
  auto map_macro_list = [&](const std::vector<int> &raw, std::vector<int> &out_nets, std::vector<uint8_t> &out_inv) {
    out_nets.resize(raw.size()); out_inv.resize(raw.size());
    for (size_t j = 0; j < raw.size(); ++j) {
      if (src[raw[j]] == clock_src) { std::fprintf(stderr, "macro data input resolves to clock net\n"); return false; }
      map_net(raw[j], out_nets[j], out_inv[j]);
    }
    return true;
  };
  for (const RawMacro &rm : raw_macros) {
    if (src[rm.clk0] != clock_src || src[rm.clk1] != clock_src) {
      std::fprintf(stderr, "macro clock pin does not resolve to clock source\n"); return 9;
    }
    Macro m;
    m.dw = rm.dw; m.aw = rm.aw; m.nwm = rm.nwm;
    m.csb0 = newid[src[rm.csb0]]; m.csb0_inv = inv[rm.csb0];
    m.csb1 = newid[src[rm.csb1]]; m.csb1_inv = inv[rm.csb1];
    if (src[rm.csb0] == clock_src || src[rm.csb1] == clock_src) { std::fprintf(stderr, "macro csb resolves to clock\n"); return 9; }
    if (!map_macro_list(rm.addr0, m.addr0, m.addr0_inv)) return 9;
    if (!map_macro_list(rm.wmask0, m.wmask0, m.wmask0_inv)) return 9;
    if (!map_macro_list(rm.din0, m.din0, m.din0_inv)) return 9;
    if (!map_macro_list(rm.addr1, m.addr1, m.addr1_inv)) return 9;
    m.dout1.resize(rm.dout1.size());
    for (size_t j = 0; j < rm.dout1.size(); ++j) {
      int old = rm.dout1[j];
      if (src[old] != uint32_t(old)) { std::fprintf(stderr, "macro dout net is not a source\n"); return 9; }
      m.dout1[j] = newid[old];
    }
    m.wmask0_r.assign(m.nwm, 0); m.din0_r.assign(m.dw, 0);
    m.mem.assign(size_t(m.dw) << m.aw, 0);
    int midx = int(macros.size());
    int p0 = int(inv[rm.clk0]), p1 = int(inv[rm.clk1]);
    macro_low.push_back({midx, (p0 ? 0 : 2) + 0});
    macro_high.push_back({midx, (((1 ^ p0) ? 0 : 2)) + 0});
    macro_low.push_back({midx, (p1 ? 0 : 2) + 1});
    macro_high.push_back({midx, (((1 ^ p1) ? 0 : 2)) + 1});
    macros.push_back(std::move(m));
  }
  raw_macros.clear(); raw_macros.shrink_to_fit();

  // Remap trace port net lists and output parities.
  std::vector<int> in_nets, out_nets;
  std::vector<uint8_t> out_inv;
  in_nets.reserve(raw_in_nets.size());
  for (int old : raw_in_nets) {
    if (src[old] != uint32_t(old)) { std::fprintf(stderr, "input port net %d is not a source\n", old); return 9; }
    in_nets.push_back(newid[old]);
  }
  out_nets.reserve(raw_out_nets.size()); out_inv.reserve(raw_out_nets.size());
  for (int old : raw_out_nets) {
    if (src[old] == clock_src) { std::fprintf(stderr, "output port net resolves to clock\n"); return 9; }
    out_nets.push_back(newid[src[old]]);
    out_inv.push_back(inv[old]);
  }

  // Pack net fanout/flop-fanout metadata and overflow lists.
  meta.resize(new_nets);
  fan_ext.reserve(300000);
  ffan_ext.reserve(150000);
  for (uint32_t i = 0; i < new_nets; ++i) {
    auto &fl = fan_lists[i];
    auto &ff = ffan_lists[i];
    uint32_t f0 = fl.size() > 0 ? fl[0] : SENT_FAN;
    uint32_t f1 = fl.size() > 1 ? fl[1] : SENT_FAN;
    uint32_t fx = 0, fxl = 0;
    if (fl.size() > 2) {
      fx = uint32_t(fan_ext.size()); fxl = uint32_t(fl.size() - 2);
      fan_ext.insert(fan_ext.end(), fl.begin() + 2, fl.end());
    }
    uint64_t A = uint64_t(f0) | (uint64_t(f1) << 20) | (uint64_t(fx) << 40);
    uint32_t ff0 = SENT_FFAN, ffx = 0, ffl = 0;
    if (ff.size() == 1) ff0 = ff[0];
    else if (ff.size() >= 2) {
      ffx = uint32_t(ffan_ext.size()); ffl = uint32_t(ff.size());
      ffan_ext.insert(ffan_ext.end(), ff.begin(), ff.end());
    }
    uint64_t B = uint64_t(fxl) | (uint64_t(ff0) << 16) | (uint64_t(ffx) << 33) | (uint64_t(ffl) << 53);
    meta[i].a = A; meta[i].b = B;
  }
  {
    std::vector<std::vector<uint32_t>>().swap(fan_lists);
    std::vector<std::vector<uint32_t>>().swap(ffan_lists);
  }

  // Finalize compact netlist state.
  int const0_new = -1, const1_new = -1;
  if (const0 >= 0) {
    if (src[const0] != uint32_t(const0)) { std::fprintf(stderr, "const0 is not a source\n"); return 9; }
    const0_new = newid[const0];
  }
  if (const1 >= 0) {
    if (src[const1] != uint32_t(const1)) { std::fprintf(stderr, "const1 is not a source\n"); return 9; }
    const1_new = newid[const1];
  }
  elems = std::move(new_elems);
  std::vector<uint32_t>().swap(src);
  std::vector<uint8_t>().swap(inv);
  std::vector<int32_t>().swap(newid);
  int max_level = 0;
  for (auto &e : elems) max_level = std::max(max_level, int(e.level));
  bucket.assign(max_level + 1, {});
  valbits.assign((new_nets + 63) / 64, 0);
  queued.assign(elems.size(), 0);
  race_epoch.assign(flops.size(), 0);
  race_count.assign(flops.size(), 0);
  flop_dirty.assign(flops.size(), 1);
  dirty_flops_low.reserve(flops.size()); dirty_flops_high.reserve(flops.size());
  for (size_t f = 0; f < flops.size(); ++f) {
    (flops[f].edge ? dirty_flops_high : dirty_flops_low).push_back(int(f));
  }
  (void)const0_new;
  if (const1_new >= 0) valbits[const1_new >> 6] |= 1ull << (const1_new & 63);
  for (size_t i = 0; i < elems.size(); ++i) { queued[i] = 1; bucket[elems[i].level].push_back(int(i)); }
  propagate();

  long cycles = 0, checked = 0, mismatched = 0, first_mismatch = -1, end_cycle = -1;
  std::string first_detail;
  auto hex_bits = [](const std::string &hex, size_t width) {
    std::vector<uint8_t> bits(width, 0);
    size_t pos = width;
    for (size_t i = hex.size(); i-- > 0 && pos > 0;) {
      char c = hex[i]; int d = (c >= '0' && c <= '9') ? c - '0' : (c | 32) - 'a' + 10;
      if (c == 'x' || c == 'X' || c == 'z' || c == 'Z') d = 0;
      for (int b = 0; b < 4 && pos > 0; ++b) bits[--pos] = uint8_t((d >> b) & 1);
    }
    return bits;
  };
  std::vector<uint8_t> cur_out, inputs_now;
  bool inputs_changed = false;
  Window w;
  long active_checked = 0, active_mismatched = 0;
  auto snapshot_window = [&](long k) {
    w.index = 0; w.begin = k;
    w.base_reads.clear(); w.base_writes.clear();
    for (auto &m : macros) { w.base_reads.push_back(m.reads); w.base_writes.push_back(m.writes); }
    active_checked = 0; active_mismatched = 0;
  };
  int clock_val = 0;
  auto run_cycle = [&](long k) {
    if (k == begin_cycle) snapshot_window(k);
    ++epoch;
    bool low_changed = (clock_val != 0);
    clock_val = 0;
    if (inputs_changed) {
      if (!inputs_now.empty()) for (size_t i = 0; i < in_nets.size(); ++i) set_net(in_nets[i], inputs_now[i]);
      inputs_changed = false;
    }
    propagate();
    if (low_changed) process_edge(dirty_flops_low, macro_low);
    if (!cur_out.empty() && k >= check_from) {
      auto differs = [&](size_t i) {
        if ((getv(out_nets[i]) ^ int(out_inv[i])) == int(cur_out[i])) return false;
        if (i < qualify.size()) for (int q : qualify[i]) if (!cur_out[q]) return false;
        return true;
      };
      ++checked; ++active_checked; bool bad = false;
      for (size_t i = 0; i < out_nets.size(); ++i) if (differs(i)) { bad = true; break; }
      if (bad) {
        ++mismatched; ++active_mismatched;
        if (mismatch_log > 0) {
          if (!mlog) mlog = std::fopen((out_dir + "/mismatch.log").c_str(), "w");
          --mismatch_log;
          std::fprintf(mlog, "%ld", k);
          for (size_t i = 0; i < out_nets.size(); ++i) if (differs(i)) std::fprintf(mlog, " %zu:%d", i, int(cur_out[i]));
          std::fputc('\n', mlog);
        }
        if (first_mismatch < 0) {
          first_mismatch = k;
          std::ostringstream d;
          for (size_t i = 0; i < out_nets.size(); ++i) if (differs(i)) d << i << ' ';
          first_detail = d.str().substr(0, 400);
        }
      }
    }
    ++epoch;
    bool high_changed = (clock_val != 1);
    clock_val = 1;
    if (high_changed) process_edge(dirty_flops_high, macro_high);
    ++cycles;
  };
  long cursor = 0;
  while (true) {
    if (!have_pending) {
      if (!std::getline(stim, line)) break;
    } else { line = pending_line; have_pending = false; }
    if (line.empty()) continue;
    std::istringstream s(line); s >> tag;
    if (tag == "L") continue;
    long k; s >> k;
    while (cursor < k) run_cycle(cursor++);
    if (tag == "I") { std::string h; s >> h; inputs_now = hex_bits(h, in_nets.size()); inputs_changed = true; }
    else if (tag == "O") { std::string h; s >> h; cur_out = hex_bits(h, out_nets.size()); }
    else if (tag == "E") { end_cycle = k; break; }
    else if (tag == "W") { /* ignore markers */ }
  }
  if (end_cycle < 0) { std::fprintf(stderr, "stimulus has no end record\n"); return 5; }
  w.end = end_cycle; w.checked = active_checked; w.mismatched = active_mismatched;
  for (size_t i = 0; i < macros.size(); ++i) {
    w.reads.push_back(macros[i].reads - w.base_reads[i]);
    w.writes.push_back(macros[i].writes - w.base_writes[i]);
  }
  FILE *rep = std::fopen((out_dir + "/gatesim.json").c_str(), "w");
  std::fprintf(rep, "{\"cycles\": %ld, \"end_cycle\": %ld, \"stopped_after_last_window\": false, \"checked_cycles\": %ld, "
               "\"mismatched_cycles\": %ld, \"first_mismatch_cycle\": %ld, \"first_mismatch_bits\": \"%s\", \"races\": %llu, "
               "\"macro_read_write_conflicts\": %llu, \"nets\": %zu, \"elements\": %zu, \"flops\": %zu, \"macros\": %zu, "
               "\"saif_instances\": 0, \"saif_pins\": 0, \"windows_seen\": 1, \"windows\": [",
               cycles, end_cycle, checked, mismatched, first_mismatch, first_detail.c_str(),
               (unsigned long long)races, (unsigned long long)conflicts, size_t(new_nets), elems.size(), flops.size(), macros.size());
  std::fprintf(rep, "{\"index\": 0, \"begin_cycle\": %ld, \"end_cycle\": %ld, \"duration_ps\": %llu, \"checked_cycles\": %ld, "
               "\"mismatched_cycles\": %ld, \"total_toggles\": 0, \"macro_reads\": [",
               w.begin, w.end, (unsigned long long)(uint64_t(w.end - w.begin) * 10000), w.checked, w.mismatched);
  for (size_t j = 0; j < w.reads.size(); ++j) std::fprintf(rep, "%s%llu", j ? ", " : "", (unsigned long long)w.reads[j]);
  std::fprintf(rep, "], \"macro_writes\": [");
  for (size_t j = 0; j < w.writes.size(); ++j) std::fprintf(rep, "%s%llu", j ? ", " : "", (unsigned long long)w.writes[j]);
  std::fprintf(rep, "]}]}\n");
  std::fclose(rep);
  if (mlog) std::fclose(mlog);
  std::printf("cycles=%ld checked=%ld mismatched=%ld races=%llu windows=1\n", cycles, checked, mismatched,
              (unsigned long long)races);
  return mismatched ? 1 : 0;
}
