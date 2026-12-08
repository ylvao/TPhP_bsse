#!/usr/bin/env python3
"""
Parse MRChem outputs of one block: one row per run.

    python3 scripts/parse_mrchem.py [M-P]

Reads mrchem/<block>/<prec>/<species>/<species>.json (+ .out, SLURM log) and
writes results/energies/<block>.csv with the quantities the plan (D.5) asks
to record per run:
    block, prec, species, E_tot_Eh, E_guess_Eh, success, converged, scf_cycles, wall_s,
    world_prec, poly_order, box_bohr, libxc_version, xc_ids_ok, density_cutoff,
    slurm_job, mem_GB, elapsed
Memory (TRESUsageInTot, all tasks) and Elapsed come from sacct (job id = name of the SLURM log %j.out).
"""
import csv
import json
import re
import subprocess
import sys
from common import ROOT, MRCHEM_ROOT_DIR

FIELDS = ["block", "prec", "species", "E_tot_Eh", "E_guess_Eh", "success", "converged", "scf_cycles",
          "wall_s", "world_prec", "poly_order", "box_bohr", "libxc_version", "xc_ids_ok",
          "density_cutoff", "slurm_job", "mem_GB", "elapsed"]


def sacct(jobid):
    """(memory in GB summed over all tasks of the largest step, elapsed).
    MaxRSS is per task only, so TRESUsageInTot (mem=, all tasks) is used."""
    try:
        res = subprocess.run(["sacct", "-j", jobid, "-n", "-P", "-o", "TRESUsageInTot,Elapsed"],
                             stdout=subprocess.PIPE, universal_newlines=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return "", ""
    rss, elapsed = 0.0, ""
    unit = {"K": 1e-6, "M": 1e-3, "G": 1.0, "T": 1e3}
    for line in res.stdout.splitlines():
        r, e = (line.split("|") + [""])[:2]
        elapsed = elapsed or e
        m = re.search(r"mem=([\d.]+)([KMGT]?)", r)
        if m:
            rss = max(rss, float(m.group(1)) * unit.get(m.group(2), 1e-9))
    return (f"{rss:.2f}" if rss else ""), elapsed


def parse_run(jobdir, species):
    row = {"species": species, "prec": jobdir.parent.name}
    js, out = jobdir / f"{species}.json", jobdir / f"{species}.out"
    if js.exists():
        j = json.loads(js.read_text())
        o, inp = j.get("output") or {}, j.get("input") or {}
        scf = (o.get("scf_calculation") or {}).get("scf_solver") or {}
        init = ((o.get("scf_calculation") or {}).get("initial_energy") or {}).get("E_tot", "")
        row.update(success=o.get("success", False), converged=scf.get("converged", False), E_guess_Eh=init,
                   scf_cycles=len(scf.get("cycles", [])), wall_s=round(scf.get("wall_time", 0), 1),
                   E_tot_Eh=((o.get("properties") or {}).get("scf_energy") or {}).get("E_tot", ""))
        row["poly_order"] = (inp.get("mra") or {}).get("basis_order", "")
    else:
        row.update(success=False, converged=False)
    if out.exists():
        t = out.read_text(errors="replace")
        m = re.search(r"Libxc \(version ([\d.]+)\)", t)
        row["libxc_version"] = m.group(1) if m else ""
        row["xc_ids_ok"] = "ID 101" in t and "ID 130" in t
        m = re.search(r"total length\s*:\s*\[\s*([\d.]+)", t)
        row["box_bohr"] = m.group(1) if m else ""
        m = re.search(r"Precision\s*:\s*([\d.eE+-]+)", t)
        row["world_prec"] = m.group(1) if m else ""
        m = re.search(r"Density cutoff\s*:\s*([\d.eE+-]+)", t)
        row["density_cutoff"] = m.group(1) if m else ""
    logs = sorted((p.stem for p in jobdir.glob("[0-9]*.out")), key=int)
    if logs:
        row["slurm_job"] = logs[-1]
        row["mem_GB"], row["elapsed"] = sacct(logs[-1])
    return row


def main(block):
    rows = []
    for js_dir in sorted((MRCHEM_ROOT_DIR / block).glob("*/*")):
        if js_dir.is_dir() and (js_dir / f"{js_dir.name}.inp").exists():
            rows.append({"block": block, **parse_run(js_dir, js_dir.name)})
    dest = ROOT / "results" / "energies" / f"{block}.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    n_ok = sum(1 for r in rows if r.get("success") and r.get("converged") and r.get("xc_ids_ok"))
    print(f"Wrote {dest}: {len(rows)} runs, {n_ok} finished OK")
    for r in rows:
        if not (r.get("success") and r.get("converged") and r.get("xc_ids_ok")):
            print(f"  not OK: {r['prec']}/{r['species']}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "M-P")
