obs = 0x3FFFBFFF
exp = 0x3FFFFBFE
print(bin(obs))
print(bin(exp))
print('xor ', hex(obs ^ exp))
print('obs<<2', hex((obs << 2) & 0xFFFFFFFF), 'exp<<2', hex((exp << 2) & 0xFFFFFFFF))
print('obs>>2', hex(obs >> 2), 'exp>>2', hex(exp >> 2))
# expected byte addresses
print('exp byte', hex((exp << 2) & 0xFFFFFFFF), 'obs byte', hex((obs << 2) & 0xFFFFFFFF))
