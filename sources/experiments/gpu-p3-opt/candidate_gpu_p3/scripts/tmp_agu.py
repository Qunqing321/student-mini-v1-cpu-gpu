def agu(lin_addr, NUM_STACKS=4):
    TOP = 0xFFFF0000
    SPAN = NUM_STACKS << 13
    BOT = (TOP - SPAN) & 0xFFFFFFFF
    WORD_BITS = 2
    THREAD_BITS = 2
    STACK_BITS = 13
    SLOT_BITS = STACK_BITS - WORD_BITS
    GROUP_BITS = STACK_BITS + THREAD_BITS
    HI_BITS = 32 - GROUP_BITS
    BOT_LSB = BOT & (-BOT & 0xFFFFFFFF)
    ALIGN_BITS = 32 if BOT_LSB == 0 else BOT_LSB.bit_length() - 1
    CORR_BITS = max(0, GROUP_BITS - ALIGN_BITS)
    LIN_WIN = lin_addr >> STACK_BITS
    in_stack = (LIN_WIN >= (BOT >> STACK_BITS)) and (LIN_WIN < (TOP >> STACK_BITS))
    lin_lo = lin_addr & ((1 << GROUP_BITS) - 1)
    lin_hi = lin_addr >> GROUP_BITS
    BOT_LO = BOT & ((1 << GROUP_BITS) - 1)
    BOT_HI = BOT >> GROUP_BITS
    if CORR_BITS == 0:
        off_lo = lin_lo
        off_borrow = 0
    else:
        diff = ((lin_lo >> ALIGN_BITS) - (BOT_LO >> ALIGN_BITS)) & ((1 << (CORR_BITS + 1)) - 1)
        off_lo = ((diff & ((1 << CORR_BITS) - 1)) << ALIGN_BITS) | (lin_lo & ((1 << ALIGN_BITS) - 1))
        off_borrow = (diff >> CORR_BITS) & 1
    stack_group = ((lin_hi & ((1 << SLOT_BITS) - 1)) - (BOT_HI & ((1 << SLOT_BITS) - 1)) - off_borrow) & ((1 << SLOT_BITS) - 1)
    stack_slot = ((off_lo >> WORD_BITS) & ((1 << SLOT_BITS) - 1)) ^ stack_group
    swz_lo = (stack_slot << STACK_BITS) | (((off_lo >> STACK_BITS) & ((1 << (GROUP_BITS - STACK_BITS)) - 1)) << STACK_BITS) if False else ((stack_slot << STACK_BITS) | ((off_lo >> STACK_BITS) & ((1 << (GROUP_BITS - STACK_BITS)) - 1)) << 0) | (off_lo & ((1 << WORD_BITS) - 1))
    # reconstruct properly: {stack_slot, off_lo[GROUP_BITS-1:STACK_BITS], off_lo[WORD_BITS-1:0]}
    swz_lo = (stack_slot << (GROUP_BITS - SLOT_BITS)) | (((off_lo >> STACK_BITS) & ((1 << (GROUP_BITS - STACK_BITS)) - 1)) << WORD_BITS) | (off_lo & ((1 << WORD_BITS) - 1))
    if CORR_BITS == 0:
        addr_lo = swz_lo
        addr_carry = 0
    else:
        s = ((swz_lo >> ALIGN_BITS) + (BOT_LO >> ALIGN_BITS)) & ((1 << (CORR_BITS + 1)) - 1)
        addr_lo = ((s & ((1 << CORR_BITS) - 1)) << ALIGN_BITS) | (swz_lo & ((1 << ALIGN_BITS) - 1))
        addr_carry = (s >> CORR_BITS) & 1
    addr_hi = (lin_hi - off_borrow + addr_carry) & ((1 << HI_BITS) - 1)
    addr = ((addr_hi << GROUP_BITS) | addr_lo) & 0xFFFFFFFF if in_stack else lin_addr
    return dict(TOP=hex(TOP), BOT=hex(BOT), in_stack=in_stack, lin_win=hex(LIN_WIN), addr=hex(addr), addr_lo=hex(addr_lo), addr_hi=hex(addr_hi), off_lo=hex(off_lo), swz_lo=hex(swz_lo))

for a in [0xFFFEFFF0, 0xFFFEF000, 0xFFFF0000 - 16, 0xFFFEFFFC]:
    print(hex(a), agu(a))
