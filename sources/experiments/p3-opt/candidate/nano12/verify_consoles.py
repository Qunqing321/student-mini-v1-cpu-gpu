#!/usr/bin/env python3
"""Verify the 12 candidate Nano console logs against the delivered CPU records and Nano golden tokens."""
import json, re, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[5]
CAND = REPO / "sources/experiments/p3-opt/candidate"
LOGS = CAND / "nano12"
PAT = re.compile(r"STUDENT_CPU ordinal=(\d+) status=(\d+) cycles=(\d+):(\d+) instructions=(\d+):(\d+) ibus_bytes=(\d+):(\d+) dbus_bytes=(\d+):(\d+) dma_bytes=(\d+):(\d+) primitive=(-?\d+) bits=([0-9a-f,]*) selected=([0-9,]*)")
def main():
    records = [json.loads(l) for l in (REPO/"data/records/cpu.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    by_ord = {r["ordinal"]: r for r in records}
    sessions = json.loads((REPO/"data/nano/sessions.json").read_text(encoding="utf-8"))["cpu"]["sessions"]
    result = {"schema_version": 1, "status": "PASS", "sessions": []}
    for i, s in enumerate(sessions):
        log = LOGS / f"q{i:02d}-console.log"
        text = log.read_text(encoding="utf-8", errors="replace")
        rows = {}
        for line in text.splitlines():
            m = PAT.match(line)
            if not m:
                continue
            g = m.groups()
            rows[int(g[0])] = dict(status=int(g[1]), bits=[int(x,16) for x in g[13].split(",") if x], selected=[int(x) for x in g[14].split(",") if x])
        mismatches = []
        for ordinal, record in by_ord.items():
            got = rows.get(ordinal)
            if got is None:
                mismatches.append(ordinal); continue
            obs = record["observation"]
            bits = obs.get("actual_bits") or []
            sel = obs.get("actual_selected") if "actual_selected" in obs else obs.get("selected")
            sel = sel or []
            if got["bits"] != bits or got["selected"] != sel:
                mismatches.append(ordinal)
        tokens = [int(m.group(1)) for m in re.finditer(r"STUDENT_NATIVE_TOKEN step=\d+ token=(\d+)", text)]
        result["sessions"].append(dict(index=i, question=s["question"], record_lines=len(rows), record_mismatches=len(mismatches),
                                       token_expected=s["tokens"], token_actual=tokens, token_match=tokens==s["tokens"],
                                       console=str(log.relative_to(REPO)).replace("\\","/")))
    result["summary"] = dict(sessions=len(result["sessions"]), record_checks=sum(x["record_lines"] for x in result["sessions"]),
                             record_mismatches=sum(x["record_mismatches"] for x in result["sessions"]),
                             token_exact=sum(x["token_match"] for x in result["sessions"]))
    result["status"] = "PASS" if result["summary"]["record_mismatches"] == 0 and result["summary"]["token_exact"] == len(result["sessions"]) else "FAIL"
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0 if result["status"] == "PASS" else 1
if __name__ == "__main__":
    raise SystemExit(main())
