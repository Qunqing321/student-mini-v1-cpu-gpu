#!/usr/bin/env python3
"""Build machine-checkable hardening audits for checklist items B2.1 and D.4.

This script does not backdate or fabricate any historical prediction or
primary-metric preselection record.  It records:
  * SHA-256 bindings and git first-add commit times for the genuine
    pre-registered supplementary experiments (CPU + GPU);
  * explicit disclosure that the original main changes have no standalone
    timestamped pre-build prediction / primary-metric preselection file;
  * the D.4 three-time measurements actually reported, with their source
    files and hashes, and the prospective (not-backdated) future rule.

Outputs:
  CPU/report/measurements/b2_d4_hardening_audit.json
  GPU/evidence/b2_preregistration/b2_d4_hardening_audit.json
"""
from __future__ import annotations
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE.parent
CAND = REPORT.parent
REPO = CAND.parents[3]
GPU = REPO / 'sources/experiments/gpu-p3-opt/candidate_gpu_p3'


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def rel(p: Path) -> str:
    return p.resolve().relative_to(REPO.resolve()).as_posix()


def file_rec(p: Path) -> dict:
    return {
        'path': rel(p),
        'exists': p.is_file(),
        'bytes': p.stat().st_size if p.is_file() else None,
        'sha256': sha(p) if p.is_file() else None,
    }


def git_first_add(p: Path) -> dict:
    r = subprocess.run(
        ['git', '-C', str(REPO), 'log', '--diff-filter=A', '--format=%H %aI %s', '--', rel(p)],
        capture_output=True, text=True, timeout=30,
    )
    lines = [x for x in r.stdout.splitlines() if x.strip()]
    if r.returncode != 0 or not lines:
        return {'commit': None, 'author_time': None, 'subject': None, 'available': False}
    # git log outputs newest first; first-add is the oldest line.
    commit, when, subject = (lines[-1].split(' ', 2) + [''])[:3]
    return {'commit': commit, 'author_time': when, 'subject': subject, 'available': True}


def pair_entry(name: str, prereg: Path, result: Path, expected_prereg_sha: str) -> dict:
    pre = file_rec(prereg)
    res = file_rec(result)
    gp = git_first_add(prereg)
    gr = git_first_add(result)
    sha_ok = pre['sha256'] == expected_prereg_sha
    order_ok = bool(gp['available'] and gr['available'] and gp['author_time'] < gr['author_time'])
    return {
        'id': name,
        'prereg_file': pre,
        'result_file': res,
        'prereg_sha256_matches_expected': sha_ok,
        'expected_prereg_sha256': expected_prereg_sha,
        'prereg_first_add': gp,
        'result_first_add': gr,
        'prereg_committed_before_result': order_ok,
        'status': 'PASS' if sha_ok and order_ok else 'FAIL',
    }


def main() -> int:
    now = datetime.now(timezone.utc).isoformat()

    # ---------------- CPU B2.1 / D.4 audit ----------------
    cpu_meas = REPORT / 'measurements'
    cpu_pairs = [
        pair_entry(
            'CPU-v2-BIOS-ablation-power-prereg',
            cpu_meas / 'b2_v2_preregistration.md',
            cpu_meas / 'd3_ablation_results_v2.json',
            'b0a02d55edcebbc8aee9394f8ecfa0a6a57c6b8367e13f3245f368942a055cb0',
        ),
        pair_entry(
            'CPU-C2-fused-u2-prereg',
            cpu_meas / 'c2_experiments/c2_preregistration.md',
            cpu_meas / 'c2_experiments/c2_experiment_results.json',
            'e2d7bc46aaf7f6a714fdabbd6e8299ddf7e8d11db36531f0284dba73aa7af0fa',
        ),
    ]
    cpu_results = json.loads((CAND / 'results.json').read_text(encoding='utf-8'))
    nano = cpu_results['nano']
    cpu_prospective = REPORT / 'measurements/primary_metric_prospective_20261220.md'
    cpu_audit = {
        'schema_version': 1,
        'kind': 'cpu-b2.1-d4-hardening-audit',
        'generated_at_utc': now,
        'candidate': 'cpu-p3-nano-sw',
        'no_backdating': True,
        'historical_original_main_change': {
            'prediction_preserved_before_build': False,
            'primary_metric_preselection_preserved_before_build': False,
            'disclosure_files': [
                file_rec(cpu_meas / 'b2_chronology_and_provenance.md'),
                file_rec(cpu_meas / 'primary_metric_prospective_20261220.md'),
            ],
            'disclosure': (
                'The original 2026-12-16/17 candidate_nano_sw main change has no standalone '
                'timestamped pre-build prediction or primary-metric preselection file; this audited '
                'record does not fabricate or backdate one. B2.1 relies on the genuine pre-registered '
                'supplementary experiments below; D.4 uses the checklist rule for a P3 candidate '
                '(P3 full-session time) and reports all three times.'
            ),
        },
        'b2_1_preregistrations': cpu_pairs,
        'b2_1_supplemental_unversioned_note': {
            'file': file_rec(cpu_meas / 'b2_prediction_new_experiment.md'),
            'note': (
                'baseline_flags_on file states prediction time 2026-12-16 23:50:57, but first entered '
                'git with measured results; not used as sole chronological proof.'
            ),
        },
        'd4_primary_metric': {
            'primary_metric_selected': nano['primary_metric'],
            'rule': 'candidate primarily changes P3 -> primary metric is full-session hardware cycles',
            'three_times_reported': True,
            'all_three_times': {
                'p1_first_token': {
                    'baseline_cycles': nano['p1_first_token']['baseline_cycles'],
                    'candidate_cycles': nano['p1_first_token']['candidate_cycles'],
                    'reduction_percent': nano['p1_first_token']['reduction_percent'],
                },
                'p2_per_token_decode': {
                    'baseline_cycles': nano['p2_decode']['baseline_cycles'],
                    'candidate_cycles': nano['p2_decode']['candidate_cycles'],
                    'reduction_percent': nano['p2_decode']['reduction_percent'],
                },
                'p3_full_session_primary': {
                    'baseline_cycles': nano['p3_full']['baseline_cycles'],
                    'candidate_cycles': nano['p3_full']['candidate_cycles'],
                    'reduction_percent': nano['p3_full']['reduction_percent'],
                },
            },
            'established_baseline_cycles': nano['established_baseline_cycles'],
            'established_candidate_cycles': nano['established_candidate_cycles'],
            'established_reduction_percent': nano['established_reduction_percent'],
            'sources': {
                'results_json': file_rec(CAND / 'results.json'),
                'nano12_result_json': file_rec(CAND / 'nano12/result.json'),
                'candidate_report': file_rec(REPORT / 'candidate_nano_sw_report.md'),
            },
            'prospective_future_preselection_record': {
                **file_rec(cpu_prospective),
                'git_first_add': git_first_add(cpu_prospective),
                'applies_from': '2026-12-20 onward only; does not backdate 2026-12-16/17 original build',
            },
        },
        'verification': {
            'script': file_rec(REPORT / 'scripts/verify_preregistration_chronology.py'),
            'log': 'report/logs/preregistration_chronology_verify.log',
        },
    }
    cpu_audit['status'] = 'PASS' if (
        all(p['status'] == 'PASS' for p in cpu_pairs)
        and cpu_audit['d4_primary_metric']['three_times_reported']
        and cpu_audit['historical_original_main_change']['prediction_preserved_before_build'] is False
        and cpu_audit['historical_original_main_change']['primary_metric_preselection_preserved_before_build'] is False
    ) else 'FAIL'
    cpu_out = cpu_meas / 'b2_d4_hardening_audit.json'
    cpu_out.write_text(json.dumps(cpu_audit, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    # ---------------- GPU B2.1 / D.4 audit ----------------
    gpu_pre = GPU / 'evidence/b2_preregistration'
    gpu_pair = pair_entry(
        'GPU-supplemental-scale-route-zero-prereg',
        gpu_pre / 'prereg_scale_route_20261220.md',
        gpu_pre / 'verification_scale_route_20261220.json',
        '294918492b32aea728371156bfb7503369f596a59c80f34837f50430a6d649f3',
    )
    q00 = json.loads((GPU / 'evidence/nano_rtl_q00_summary.json').read_text(encoding='utf-8'))
    gpu_prospective = gpu_pre / 'primary_metric_prospective_20261220.md'
    gpu_audit = {
        'schema_version': 1,
        'kind': 'gpu-b2.1-d4-hardening-audit',
        'generated_at_utc': now,
        'candidate': 'GPU-P3-A1-fast-rne-route-zero',
        'no_backdating': True,
        'historical_original_main_change': {
            'prediction_preserved_before_build': False,
            'primary_metric_preselection_preserved_before_build': False,
            'disclosure_files': [
                file_rec(GPU / 'B2_PREDICTION_CHRONOLOGY.md'),
                file_rec(GPU / 'D4_PRIMARY_METRIC.md'),
                file_rec(gpu_prospective),
            ],
            'disclosure': (
                'The original 2026-12-15 GPU main change has no standalone timestamped pre-build '
                'prediction or primary-metric preselection file. B2_PREDICTION_CHRONOLOGY.md records '
                'the report-stated analytical model/formula and numbers (rule: if no date/version '
                'record, use what the report states), and the 2026-12-20 supplementary preregistration '
                'was committed before its result. No historical record is fabricated or backdated.'
            ),
        },
        'b2_1_preregistrations': [gpu_pair],
        'b2_1_reported_analytical_prediction': {
            'source': file_rec(GPU / 'B2_PREDICTION_CHRONOLOGY.md'),
            'baseline_cycles': 194453,
            'baseline_instructions': 18856,
            'removed_shift_loop_instructions': 9898,
            'slope_cycles_per_instruction': 9.8,
            'predicted_fast_rne_cycles': 97452.6,
            'measured_fast_rne_only_cycles': 98238,
            'prediction_error_percent': 0.8059302676378222,
            'note': 'No standalone timestamped pre-file preserved; model/numbers are stated in the report and chronology.',
        },
        'd4_primary_metric': {
            'primary_metric_selected': 'P3 full session E2E',
            'rule': 'candidate primarily changes P3 -> primary metric is full-session hardware cycles',
            'three_times_reported': True,
            'all_three_times_q00_instrumented_rtl': {
                'p1_first_token': {
                    'baseline_cycles': q00['baseline']['first_token_latency_cycles'],
                    'candidate_cycles': q00['candidate']['first_token_latency_cycles'],
                    'speedup': q00['ratios']['first_token_latency'],
                    'gain_percent': q00['gains_percent']['first_token_latency'],
                },
                'p2_per_token_decode': {
                    'baseline_cycles': q00['baseline']['mean_inter_token_cycles'],
                    'candidate_cycles': q00['candidate']['mean_inter_token_cycles'],
                    'speedup': q00['ratios']['mean_inter_token'],
                    'gain_percent': q00['gains_percent']['mean_inter_token'],
                },
                'p3_full_session_primary': {
                    'baseline_cycles': q00['baseline']['cycles'],
                    'candidate_cycles': q00['candidate']['cycles'],
                    'speedup': q00['ratios']['full_session_cycles'],
                    'gain_percent': q00['gains_percent']['full_session_cycles'],
                },
            },
            'twelve_questions_uninstrumented_rtl': {
                'exact_pass': 12,
                'baseline_total_cycles': 132751799,
                'candidate_total_cycles': 95244669,
                'geomean_cycle_speedup': 1.3968249843113167,
                'gain_percent': 39.68249843113168,
            },
            'sources': {
                'nano_rtl_q00_summary_json': file_rec(GPU / 'evidence/nano_rtl_q00_summary.json'),
                'nano_rtl_summary_json': file_rec(GPU / 'evidence/nano_rtl_summary.json'),
                'nano_verified_summary_json': file_rec(GPU / 'evidence/official_latency2_evidence/nano/nano_verified_summary.json'),
                'd4_primary_metric_md': file_rec(GPU / 'D4_PRIMARY_METRIC.md'),
            },
            'prospective_future_preselection_record': {
                **file_rec(gpu_prospective),
                'git_first_add': git_first_add(gpu_prospective),
                'applies_from': '2026-12-20 onward only; does not backdate 2026-12-15 original build',
            },
        },
        'verification': {
            'script': file_rec(REPORT / 'scripts/verify_preregistration_chronology.py'),
            'log': 'sources/experiments/p3-opt/candidate_nano_sw/report/logs/preregistration_chronology_verify.log',
        },
    }
    gpu_audit['status'] = 'PASS' if (
        gpu_pair['status'] == 'PASS'
        and gpu_audit['d4_primary_metric']['three_times_reported']
        and gpu_audit['historical_original_main_change']['prediction_preserved_before_build'] is False
        and gpu_audit['historical_original_main_change']['primary_metric_preselection_preserved_before_build'] is False
    ) else 'FAIL'
    gpu_out = gpu_pre / 'b2_d4_hardening_audit.json'
    gpu_out.write_text(json.dumps(gpu_audit, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    print('CPU audit:', rel(cpu_out), cpu_audit['status'])
    print('GPU audit:', rel(gpu_out), gpu_audit['status'])
    return 0 if cpu_audit['status'] == 'PASS' and gpu_audit['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
