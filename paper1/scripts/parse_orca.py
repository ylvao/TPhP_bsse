#!/usr/bin/env python3
"""
Parse ORCA compound outputs: one row per step with its %id and final energy.

    python scripts/parse_orca.py <block>      # e.g. O-CP
writes results/energies/<block>.csv with columns
    block,basis,job,step,id,energy_Eh,status,job_done
Job folders are expected as orca/<block>/<basis>/<job>/<job>_<basis>.out.
"""
import csv
import re
import sys
from common import ROOT, ORCA_ROOT

ID_RE = re.compile(r'^\|\s*\d+>\s*%id\s+"([^"]+)"', re.M)
E_RE = re.compile(r"FINAL SINGLE POINT ENERGY\s+(-?\d+\.\d+)")


def parse_compound(path):
    text = path.read_text(errors="replace")
    done = "ORCA TERMINATED NORMALLY" in text
    parts = re.split(r"COMPOUND JOB\s+(\d+)\s*\n", text)
    rows = []
    for i in range(1, len(parts), 2):
        step, block = int(parts[i]), parts[i + 1]
        sid = ID_RE.search(block)
        e = E_RE.findall(block)
        ok = bool(e) and "SCF CONVERGED AFTER" in block and "SCF NOT CONVERGED" not in block
        rows.append({"step": step, "id": sid.group(1) if sid else "",
                     "energy_Eh": e[-1] if e else "",
                     "status": "ok" if ok else "failed"})
    return rows, done


def main(block):
    out_rows = []
    for out in sorted((ORCA_ROOT / block).glob("*/*/*.out")):
        job, basis = out.parent.name, out.parent.parent.name
        if out.stem != f"{job}_{basis}":
            continue                                  # skip SLURM logs
        rows, done = parse_compound(out)
        if not done:
            print(f"WARNING: {out} did not terminate normally (rows marked job_done=no)")
        for r in rows:
            out_rows.append({"block": block, "basis": basis, "job": job, **r,
                             "job_done": "yes" if done else "no"})
    dest = ROOT / "results" / "energies" / f"{block}.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["block", "basis", "job", "step", "id",
                                           "energy_Eh", "status", "job_done"])
        w.writeheader()
        w.writerows(out_rows)
    n_bad = sum(r["status"] != "ok" for r in out_rows)
    print(f"Wrote {dest}: {len(out_rows)} steps, {n_bad} not ok")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "O-CP")
