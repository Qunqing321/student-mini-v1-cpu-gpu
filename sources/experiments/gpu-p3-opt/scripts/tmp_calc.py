for a in [0xFFFF0000, 0xFFFEFFFC, 0xFFFEF000, 0xFFFF1000, 0xFFFF4000, 0xFFFEC000]:
    b = a >> 6
    print(hex(a), 'block', hex(b), 'blk[25:8]', hex((b >> 8) & 0x3FFFF), 'base[25:8]', hex((0xFFFF0000 >> 6) >> 8))
