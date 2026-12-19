from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
src = R / 'scripts/run_student_mini_platform_physical.py'
dst = R / 'scripts/run_student_mini_platform_physical_ctx.py'
text = src.read_text()

def rep(old, new):
    global text
    n = text.count(old)
    if n != 1:
        raise SystemExit(f'expected 1 occurrence of {old[:80]!r}, found {n}')
    text = text.replace(old, new)

rep('"""Complete ORFS implementation',
    '"""Context variant: --eco-context SDC runs the post-route ECO and its pass timing against the block\'s\n'
    'chip timing context (gpu_block_context.tcl) with post_route_eco_ctx.tcl / post_route_timing_ctx.tcl.\n\n'
    'Complete ORFS implementation')
rep("    result = dict(status='HOLD', platform=args.platform, bindings=bindings,",
    "    result = dict(status='HOLD', platform=args.platform, eco_context=str(args.eco_context.resolve()) if args.eco_context else None,\n"
    "                  bindings=bindings,")
rep("               STUDENT_MINI_ECO_CHIP_IO='1' if args.platform == 'gpu-block' else '0')",
    "               STUDENT_MINI_ECO_CHIP_IO='1' if args.platform == 'gpu-block' else '0',\n"
    "               STUDENT_MINI_ECO_CONTEXT=str(args.eco_context.resolve()) if args.eco_context else '')")
rep("    audit_scripts = [Path(__file__), ROOT / 'scripts/audit_student_mini_route.py',",
    "    audit_scripts = [Path(__file__), ROOT / 'scripts/run_student_mini_platform_physical.py',\n"
    "                     ROOT / 'scripts/audit_student_mini_route.py',")
rep("tool('post_route_timing.tcl',", "tool('post_route_timing_ctx.tcl',")
rep("tool('post_route_eco.tcl',", "tool('post_route_eco_ctx.tcl',")
rep("    parser.add_argument('--eco-passes', type=int, default=3)\n",
    "    parser.add_argument('--eco-passes', type=int, default=3)\n"
    "    parser.add_argument('--eco-context', type=Path,\n"
    "                        help='chip timing context SDC of a GPU quadrant block (gpu_block_context.tcl) for the post-route ECO')\n")
rep("        'post_route_eco.tcl', 'post_route_timing.tcl', 'rc_calibrated.tcl', 'useful_skew_eco.tcl', 'eco_chip_io.tcl')] \\",
    "        'post_route_eco_ctx.tcl', 'post_route_timing_ctx.tcl', 'rc_calibrated.tcl', 'useful_skew_eco.tcl', 'eco_chip_io.tcl')] \\")
# add eco_context to eco_scripts if provided
rep("    bindings = {str(p): sha(p) for p in [*audit_scripts, config, parent, *inputs, *tools, *eco_scripts]}",
    "    if args.eco_context:\n"
    "        if not eco_scripts:\n"
    "            raise ValueError('--eco-context needs --eco-from or --post-route-eco')\n"
    "        eco_scripts.append(args.eco_context.resolve())\n"
    "    bindings = {str(p): sha(p) for p in [*audit_scripts, config, parent, *inputs, *tools, *eco_scripts]}")
dst.write_text(text)
print('wrote', dst, len(text))
