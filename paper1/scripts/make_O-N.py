#!/usr/bin/env python3
"""
O-N: settings check (plan sec. E.3, step 2 -> decision D1).

One single point on Ni-3CO-PH3 (geom/opt) at def2-QZVPP with the production
settings: LibXC PBE, RI off (NoRI), DefGrid3, VeryTightSCF, no dispersion.
After the run, verify the settings with:
    python scripts/check_orca_settings.py orca/O-N/Ni-3CO-PH3/def2-qzvpp/*.out

Usage:
    python scripts/make_O-N.py
    sbatch orca/O-N/Ni-3CO-PH3/def2-qzvpp/run_Ni-3CO-PH3_def2-qzvpp.sh
"""
import os
from common import (GEOM, ORCA_ROOT, SP_KEYWORDS, pal_block, basis_dir,
                    write_runscript)

SPECIES = "Ni-3CO-PH3"
BASIS   = "def2-QZVPP"
CHARGE, MULT = 0, 1


def main():
    xyz = GEOM / "opt" / f"{SPECIES}.xyz"
    if not xyz.exists():
        raise SystemExit(f"missing {xyz}")
    jobdir = ORCA_ROOT / "O-N" / SPECIES / basis_dir(BASIS)
    name = f"{SPECIES}_{basis_dir(BASIS)}"
    if (jobdir / f"{name}.inp").exists():
        raise SystemExit(f"{jobdir} already holds an input; remove it first")
    jobdir.mkdir(parents=True)

    rel = os.path.relpath(xyz, jobdir)
    inp = f"""# O-N settings check: {SPECIES}, {BASIS}
# LibXC PBE, RI off, DefGrid3, VeryTightSCF, no dispersion, non-relativistic
{SP_KEYWORDS.format(basis=BASIS)}
{pal_block()}

*xyzfile {CHARGE} {MULT} {rel}
"""
    (jobdir / f"{name}.inp").write_text(inp)
    run = write_runscript(jobdir, f"{name}.inp", job_name="O-N", walltime="0-04:00:00")
    print(f"Wrote {jobdir / (name + '.inp')}\nWrote {run}")


if __name__ == "__main__":
    main()
