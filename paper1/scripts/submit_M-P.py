#!/usr/bin/env python3
"""
Submit the M-P runs (independent jobs; every level has its own gto guess).

    python3 scripts/submit_M-P.py --dry-run     # show what would be submitted
    python3 scripts/submit_M-P.py               # submit
    python3 scripts/submit_M-P.py --retry       # also resubmit runs that failed

A run is skipped if its JSON output reports success, or if a job with its
name is queued or running. A run with output but no success is reported and
only resubmitted with --retry (after a timeout, consider guess_type = chk).
"""
import argparse
import importlib
import json
import subprocess

from common import MRCHEM_ROOT_DIR

_mp = importlib.import_module("make_M-P")                 # file name contains '-'


def state(jobdir, species):
    """'done', 'failed' (ran, no success) or 'new'."""
    js = jobdir / f"{species}.json"
    try:
        return "done" if json.loads(js.read_text())["output"]["success"] else "failed"
    except FileNotFoundError:
        return "failed" if any(jobdir.glob("[0-9]*.out")) else "new"
    except (KeyError, ValueError, TypeError):
        return "failed"


def queued():
    res = subprocess.run(["squeue", "--me", "-h", "-o", "%j %i"],
                         stdout=subprocess.PIPE, universal_newlines=True, check=True)
    return dict(line.split() for line in res.stdout.splitlines() if line.strip())


def main(dry, retry):
    inq = queued()
    n = 0
    for level in _mp.LEVELS:
        for species in _mp.RELAXED + _mp.FROZEN:
            jobdir = MRCHEM_ROOT_DIR / _mp.BLOCK / level / species
            name = f"MP_{species}_{level}"
            st = state(jobdir, species)
            if st == "done":
                print(f"  {name}: finished")
                continue
            if name in inq:
                print(f"  {name}: already queued as {inq[name]}")
                continue
            if st == "failed" and not retry:
                print(f"  {name}: FAILED earlier, not resubmitted (use --retry)")
                continue
            cmd = ["sbatch", "--parsable", str(jobdir / f"run_{species}.sh")]
            if dry:
                print("  " + " ".join(cmd))
            else:
                res = subprocess.run(cmd, stdout=subprocess.PIPE,
                                     universal_newlines=True, check=True)
                print(f"  {name}: submitted {res.stdout.strip().split(';')[0]}")
            n += 1
    print(f"{'Would submit' if dry else 'Submitted'} {n} jobs")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--retry", action="store_true")
    a = ap.parse_args()
    main(a.dry_run, a.retry)
