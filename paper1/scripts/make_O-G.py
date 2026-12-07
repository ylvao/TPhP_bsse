#!/usr/bin/env python3
"""
O-G: build ONE ORCA %Compound input that optimizes (Opt Freq) every geometry
in geom/start/, plus a SLURM runscript (based on runscripts/olivia/olivia_orca.sh)
that runs it in orca/O-G/<BATCH>/ and copies each optimized geometry to
geom/opt/<name>.xyz.

Usage (from anywhere):
    python scripts/make_O-G.py
    sbatch orca/O-G/<BATCH>/run_<basename>.sh

The Phase A pilot batch (orca/O-G/phaseA_pilot) was produced by the earlier
version of this script (then make_orca_compound.py in Ni-compexes/).
"""
from pathlib import Path

# ---------------------------------------------------------------- settings
ROOT     = Path(__file__).resolve().parent.parent   # .../paper1
BATCH    = "phaseA_pilot"                           # new batch name for new species
XYZ_DIR  = ROOT / "geom" / "start"                  # input structures
OPT_DIR  = ROOT / "geom" / "opt"                    # optimized structures
ORCA_DIR = ROOT / "orca" / "O-G" / BATCH
BASENAME = "ni_complexes_pbe-d4_def2svp"            # -> <BASENAME>.inp
ORCA_EXE = "/cluster/projects/nn14654k/ylvaos/orca_6_1_1_linux_x86-64_shared_openmpi418/orca"

KEYWORDS = "! PBE D4 def2-SVP VeryTightSCF DefGrid3 NoAutoStart Opt Freq"

NPROCS   = 32         # must match --ntasks-per-node
MEM_CPU_GB = 3        # must match --mem-per-cpu
MAXCORE  = int(MEM_CPU_GB * 1000 * 0.75)            # MB, leave ORCA headroom

# charge / multiplicity; default neutral singlet (all Ni(0) d10 + free ligands)
DEFAULT_CHARGE_MULT = (0, 1)
CHARGE_MULT = {
    # "Ni-3CO": (0, 1),
}

# SLURM
JOB_NAME = "Ni_opt_freq"
WALLTIME = "0-20:00:00"
# --------------------------------------------------------------------------


def complex_name(xyz: Path) -> str:
    """geom_Ni-3CO-PH3.xyz -> Ni-3CO-PH3"""
    stem = xyz.stem
    return stem[len("geom_"):] if stem.startswith("geom_") else stem


def read_xyz(xyz: Path):
    """Return atom lines. Tolerates a missing comment line (as in ./xyz)."""
    lines = xyz.read_text().splitlines()
    n = int(lines[0].split()[0])
    atoms = []
    for ln in lines[1:]:
        tok = ln.split()
        if len(tok) >= 4 and tok[0][0].isalpha():
            try:
                x, y, z = map(float, tok[1:4])
            except ValueError:
                continue          # comment line
            atoms.append(f"      {tok[0]:<3s} {x:14.8f} {y:14.8f} {z:14.8f}")
    if len(atoms) != n:
        raise SystemExit(f"{xyz.name}: header says {n} atoms, found {len(atoms)}")
    return atoms


def main():
    xyz_files = sorted(p for p in XYZ_DIR.glob("*.xyz")
                       )
    if not xyz_files:
        raise SystemExit(f"No .xyz files in {XYZ_DIR}")
    if (ORCA_DIR / f"{BASENAME}.inp").exists():
        raise SystemExit(f"{ORCA_DIR} already holds a run; set a new BATCH")
    ORCA_DIR.mkdir(parents=True)

    names = [complex_name(p) for p in xyz_files]

    # ---------------- ORCA compound input
    lines = [
        f"# Compound job: {KEYWORDS[2:]}",
        "# Step N -> molecule:",
        *[f"#   {i:2d}  {n}" for i, n in enumerate(names, 1)],
        "",
        f"%pal nprocs {NPROCS} end",
        f"%maxcore {MAXCORE}",
        "",
        "%Compound",
    ]
    for i, (xyz, name) in enumerate(zip(xyz_files, names), 1):
        q, m = CHARGE_MULT.get(name, DEFAULT_CHARGE_MULT)
        lines += [
            "",
            f"  # ---- Step {i}: {name}",
            "  New_Step",
            f"    {KEYWORDS}",
            f"    # from xyz/{xyz.name}",
            f"    * xyz {q} {m}",
            *read_xyz(xyz),
            "    *",
            "  Step_End",
        ]
    lines += ["", "End", ""]
    inp = ORCA_DIR / f"{BASENAME}.inp"
    inp.write_text("\n".join(lines))

    # ---------------- SLURM runscript
    step_list = " \\\n".join(f"    {i}:{n}" for i, n in enumerate(names, 1))
    run = f"""#!/bin/sh
#SBATCH --account=nn14654k
#SBATCH --partition=small
#SBATCH --output=%j.out
#SBATCH --error=%j.err

#SBATCH --job-name={JOB_NAME}
#SBATCH --time={WALLTIME}
#SBATCH --nodes=1
#SBATCH --ntasks-per-node={NPROCS}
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu={MEM_CPU_GB}G
export OMP_NUM_THREADS=1

# Modules
module --force purge --silent
module load NRIS/CPU
module load OpenMPI/5.0.9-GCC-14.3.0
export CMAKE_TLS_VERIFY=0

dir="{ORCA_DIR}"
xyzdir="{OPT_DIR}"
name="{BASENAME}"

cd "$dir" || exit 1

{ORCA_EXE} "$name.inp" > "$name.out"

# Copy optimized geometries: step N -> $xyzdir/<complex>.xyz
for pair in \\
{step_list}
do
    step=${{pair%%:*}}
    mol=${{pair#*:}}
    src="${{name}}_Compound_${{step}}.xyz"
    if [ -f "$src" ]; then
        cp "$src" "$xyzdir/${{mol}}.xyz"
        echo "step $step: $src -> $xyzdir/${{mol}}.xyz"
    else
        echo "WARNING: $src not found (step $step, $mol)" >&2
    fi
done

exit 0
"""
    runfile = ORCA_DIR / f"run_{BASENAME}.sh"
    runfile.write_text(run)
    runfile.chmod(0o755)

    print(f"Wrote {inp}  ({len(names)} steps)")
    print(f"Wrote {runfile}")
    for i, n in enumerate(names, 1):
        print(f"  step {i:2d}: {n}")


if __name__ == "__main__":
    main()
