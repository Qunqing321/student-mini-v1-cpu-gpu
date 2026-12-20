for a in [0xFFFEFFF8, 0xFFFEFFFC, 0xFFFEFFC0]:
    print(hex(a), '>>3', hex(a >> 3), 'word', hex((a >> 3) & 0xFFFFFFFF), 'low1', (a >> 3) & 1, 'mod8', a & 7)
