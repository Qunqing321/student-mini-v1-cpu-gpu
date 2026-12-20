ly = RBA::Layout.new
ly.read($file)
pat = Regexp.new('^student_mini_cpu_rom_bank_\\d\\d$')
def shape_count(ly, c)
  s = 0
  ly.layer_indexes.each { |li| s += c.shapes(li).size }
  s
end
def inst_count(c)
  n = 0
  c.each_inst { |i| n += 1 }
  n
end
top = ly.top_cells[0]
puts "META\t#{ly.cells}\t#{top.name}\t#{top.bbox.to_s}\t#{shape_count(ly, top)}\t#{inst_count(top)}"
placements = {}
top.each_inst do |inst|
  if inst.cell.name =~ pat
    placements[inst.cell.name] = [inst.trans.disp.x, inst.trans.disp.y, inst.trans.angle]
  end
end
count = 0
ly.each_cell do |c|
  if c.name =~ pat
    count += 1
    p = placements[c.name]
    puts "BANK\t#{c.name}\t#{c.bbox.to_s}\t#{shape_count(ly,c)}\t#{inst_count(c)}\t#{p ? p.join(',') : 'UNPLACED'}"
  end
end
puts "BANKS\t#{count}\tPLACED\t#{placements.size}"
