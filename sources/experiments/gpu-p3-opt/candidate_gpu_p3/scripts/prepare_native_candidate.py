#!/usr/bin/env python3
"""Generate a candidate native_nano.cu from candidate source files and a frozen image dir.

Self-contained projection of candidate/gpu-p3/platform_full.cu and
candidate/gpu-p3/student_mini_native_nano.c into a device compilation unit with
the selected image layout header and host launcher.
"""
import argparse
import json
import re
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
SRC = R / 'inputs/sources'
TENSORS = ['embedding', 'lm_head', 'final_norm', 'attention_norm', 'moe_norm',
           'attention_q_nope', 'attention_q_pe', 'attention_index_q', 'attention_ckv',
           'attention_kpe', 'attention_index_k', 'attention_out', 'router', 'gate', 'up',
           'down', 'shared_gate', 'shared_up', 'shared_down']


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('seam changed: ' + old)
    return source.replace(old, new)


def project(header, body):
    header = re.sub(r'^int (mini_native_)', r'__device__ int \1', header, flags=re.M)
    body = re.sub(r'^#include .*\n', '', body, flags=re.M)
    body = re.sub(r'^static ', '__device__ static ', body, flags=re.M)
    body = re.sub(r'^int (mini_native_)', r'__device__ int \1', body, flags=re.M)
    body = replace_once(body, 'n<0 ? (uint64_t)(-(n+1))+1u : (uint64_t)n', 'gpu_signed_magnitude_i64(n)')
    body = replace_once(body, 'memset(result,0,sizeof(*result));',
                        'for(unsigned i=0;i<sizeof(*result);++i)((uint8_t *)result)[i]=0;')
    body = replace_once(body, 'if(backend && (!backend->attention || !backend->expert)) return -1;',
                        'if(backend) return -1; // This device projection has static scalar dispatch only.')
    body = replace_once(body, 'mini_attention_fn attention=backend ? backend->attention : mini_native_scalar_attention;', '')
    body = replace_once(body, 'mini_expert_fn expert_fn=backend ? backend->expert : mini_native_scalar_expert;', '')
    body = replace_once(body, 'void *user=backend ? backend->user : 0;', 'void *user=0;')
    body = replace_once(body, 'if(attention(user,', 'if(mini_native_scalar_attention(user,')
    body = replace_once(body, 'if(expert_fn(user,expert,', 'if(mini_native_scalar_expert(user,expert,')
    body = replace_once(body, '|| expert_fn(user,2,', '|| mini_native_scalar_expert(user,2,')
    body = replace_once(body, 'if(backend && backend->step_complete) backend->step_complete(user,step,best);', '')
    return header + '\n' + body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image-dir', type=Path, required=True)
    ap.add_argument('--candidate-dir', type=Path, default=R / 'candidate/gpu-p3')
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    cd = args.candidate_dir.resolve()
    image_dir = args.image_dir.resolve()
    manifest = json.loads((image_dir / 'manifest.json').read_text())
    if manifest.get('contains_expected_tokens') is not False:
        raise ValueError('input-only image required')
    prefix = (cd / 'platform_full.cu').read_text().split(
        '#include "../../software/include/platform_case_runtime.h"')[0]
    prefix = prefix.replace('../../software/include/numeric_luts.h',
                            str(SRC / 'software/include/numeric_luts.h'))
    device = project((cd / 'student_mini_native_nano.h').read_text(),
                     (cd / 'student_mini_native_nano.c').read_text())
    assigns = []
    for i, name in enumerate(TENSORS):
        assigns.append(
            f'model.weight[{i}]=(const int8_t *)(image+{manifest["segments"]["weight." + name]["offset"]}); '
            f'model.scale[{i}]=scales[{manifest["scale_index"][name]}];')
    host = (SRC / 'integration/vortex/student_mini_native_host.inc').read_text()
    host = replace_once(host, '// __NATIVE_MODEL_BINDINGS__', '\n    '.join(assigns))
    image_header = (image_dir / 'student_mini_native_image.h').read_text()
    out = prefix + '\n' + device + '\n' + image_header + \
        f'\n#define COURSE_NATIVE_IMAGE_BYTES {manifest["size_bytes"]}\n' + host
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(out)
    print(args.out, len(out))


if __name__ == '__main__':
    main()
