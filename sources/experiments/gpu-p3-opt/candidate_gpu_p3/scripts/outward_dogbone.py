#!/usr/bin/env python3
"""Add outward, track-aligned via3 dogbones to OpenRAM met4 perimeter pins.

OpenRAM's met4 power grid fills the macro interior (a large met4 OBS), so an
inward escape shorts.  The escape must go outside the macro boundary, where the
block floorplan provides a halo.  Each bottom/top met4 signal pin gets:

  native pin -> short vertical met4 stem -> horizontal met4 jog at the nearest
  M3 track outside the boundary -> 0.33x0.33 met4 landing + 0.38x0.32 met3
  landing, centred on a real M4/M3 track intersection.

The same shapes are added to the GDS, so LEF and layout stay consistent.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'inputs' / 'sources' / 'scripts'))
from add_openram_via3_dogbones import (  # noqa: E402
    GDS_LAYERS, PIN_RE, END_PIN_RE, LAYER_RE, RECT_RE, SIZE_RE, Rect,
    parse_lef, rewrite_gds, sha256, _rect,
)

POWER_PINS = {'vccd1', 'vssd1', 'vdd', 'gnd'}


def nearest_track(value: float, offset: float, pitch: float, origin: float) -> float:
    k = round((origin + value - offset) / pitch)
    return offset + k * pitch - origin


def outside_track(value: float, offset: float, pitch: float, origin: float,
                  limit: float, below: bool) -> float:
    """Nearest track strictly outside [0, limit] on the requested side."""
    k = int((origin + value - offset) // pitch)
    candidates = []
    for kk in range(k - 4, k + 6):
        t = offset + kk * pitch - origin
        if below and t < -0.001:
            candidates.append(t)
        if not below and t > limit + 0.001:
            candidates.append(t)
    if not candidates:
        raise ValueError('no outside track')
    return min(candidates, key=lambda t: abs(t - value))


def add_dogbones(lef: Path, out: Path, ox: float, oy: float,
                 sides: tuple[str, ...] = ('bottom', 'top'),
                 evidence: Path | None = None):
    text = lef.read_text()
    m = re.search(r'^\s*SIZE\s+([0-9.]+)\s+BY\s+([0-9.]+)\s*;', text, re.M)
    if not m:
        raise SystemExit('no SIZE')
    w, h = float(m.group(1)), float(m.group(2))
    _, pins = parse_lef(lef)

    # Assign unique tracks per side, nearest first.
    used: dict[str, set[float]] = {'bottom': set(), 'top': set()}
    extras: dict[str, list[tuple[str, Rect]]] = {}
    for name, shapes in pins.items():
        if name.lower() in POWER_PINS:
            continue
        native = None
        side = None
        for layer, rect in shapes:
            if layer != 'met4':
                continue
            if rect.y1 <= 0.001:
                native, side = rect, 'bottom'
                break
            if rect.y2 >= h - 0.001:
                native, side = rect, 'top'
                break
        if native is None or side not in sides:
            continue
        # nearest unused M4 x track
        preferred = native.cx
        k = round((ox + preferred - 0.46) / 0.92)
        candidates = []
        for kk in range(k - 3, k + 4):
            t = 0.46 + kk * 0.92 - ox
            if t not in used[side]:
                candidates.append(t)
        if not candidates:
            raise ValueError(f'{name}: no M4 track')
        x_track = min(candidates, key=lambda t: abs(t - preferred))
        used[side].add(x_track)
        # nearest M3 y track outside the macro
        y_lane = outside_track(native.cy, 0.34, 0.68, oy, h, side == 'bottom')
        y_stem0 = min(native.cy, y_lane)
        y_stem1 = max(native.cy, y_lane)
        stem = Rect(native.cx - 0.07, y_stem0, native.cx + 0.07, y_stem1)
        if abs(x_track - native.cx) >= 0.001:
            jog = Rect(min(native.cx, x_track), y_lane - 0.07,
                       max(native.cx, x_track), y_lane + 0.07)
        else:
            jog = None
        m4_landing = _rect(x_track, y_lane, 0.33, 0.33)
        m3_landing = _rect(x_track, y_lane, 0.38, 0.32)
        via3 = _rect(x_track, y_lane, 0.20, 0.20)
        shapes = [('met4', stem)]
        if jog is not None:
            shapes.append(('met4', jog))
        shapes += [('met4', m4_landing), ('met3', m3_landing)]
        extras[name] = shapes

    # Rewrite LEF: append the new shapes before the first PORT END.
    lines = text.splitlines()
    rendered = []
    pin = None
    for line in lines:
        mm = PIN_RE.match(line)
        if mm:
            pin = mm.group(2)
        if pin in extras and line.strip() == 'END':
            indent = line[:len(line) - len(line.lstrip())] + '   '
            for layer in ('met3', 'met4'):
                rects = [r for l, r in extras[pin] if l == layer]
                if not rects:
                    continue
                rendered.append(f'{indent}LAYER {layer} ;')
                for r in rects:
                    rendered.append(f'{indent}RECT  {r.x1:.3f} {r.y1:.3f} {r.x2:.3f} {r.y2:.3f} ;')
            pin = None
        rendered.append(line)
    out.write_text('\n'.join(rendered) + '\n')
    if evidence:
        evidence.write_text(json.dumps({
            'macro': lef.stem, 'size': [w, h], 'origin': [ox, oy],
            'pins': {k: [(l, [r.x1, r.y1, r.x2, r.y2]) for l, r in v]
                     for k, v in extras.items()},
        }, indent=2, sort_keys=True) + '\n')
    return extras, (w, h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lef', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--origin-x', type=float, required=True)
    ap.add_argument('--origin-y', type=float, required=True)
    ap.add_argument('--sides', default='bottom,top')
    ap.add_argument('--gds', type=Path)
    ap.add_argument('--gds-out', type=Path)
    ap.add_argument('--compiler', type=Path, default=Path('/home/qunqing/OpenRAM/compiler'))
    ap.add_argument('--evidence', type=Path)
    args = ap.parse_args()
    sides = tuple(s for s in args.sides.split(',') if s)
    extras, size = add_dogbones(args.lef, args.out, args.origin_x, args.origin_y,
                                 sides, args.evidence)
    print(f'{args.out}: {len(extras)} pins, size {size}')
    if args.gds and args.gds_out:
        # Build a dogbone map in the format expected by rewrite_gds.
        dog = {}
        for name, shapes in extras.items():
            by_layer = {}
            for layer, rect in shapes:
                by_layer.setdefault(layer, []).append(rect)
            # via cut centred on each 0.33 x 0.33 met4 landing
            by_layer['via3'] = [
                Rect(r.cx - 0.10, r.cy - 0.10, r.cx + 0.10, r.cy + 0.10)
                for layer, r in shapes
                if layer == 'met4' and abs(r.x2 - r.x1 - 0.33) < 1e-6
                and abs(r.y2 - r.y1 - 0.33) < 1e-6
            ]
            dog[name] = by_layer
        args.gds_out.parent.mkdir(parents=True, exist_ok=True)
        import shutil
        shutil.copy(args.gds, args.gds_out)
        rewrite_gds(args.gds_out, dog, args.compiler)
        print(f'{args.gds_out}: GDS updated')


if __name__ == '__main__':
    main()
