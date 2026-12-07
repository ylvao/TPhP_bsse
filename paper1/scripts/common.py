"""Shared paths, ORCA settings and SLURM runscript writer for paper1 scripts."""
from pathlib import Path

ROOT       = Path(__file__).resolve().parent.parent      # .../TPhP_bsse/paper1
GEOM       = ROOT / "geom"
ORCA_ROOT  = ROOT / "orca"
ORCA_EXE   = "/cluster/projects/nn14654k/ylvaos/orca_6_1_1_linux_x86-64_shared_openmpi418/orca"

# Compared single points (docs/paper1-project.md, section 5; verified 2026-12-07)
SP_KEYWORDS = "! LibXC(PBE) NoRI {basis} VeryTightSCF DefGrid3 NoAutoStart"

LOC_BLOCK = """%loc
  LocMet NEWBOYS
  Occ true
end"""

NPROCS     = 32
MEM_CPU_GB = 3
MAXCORE    = int(MEM_CPU_GB * 1000 * 0.75)     # MB


def basis_dir(basis: str) -> str:
    """def2-QZVPP -> def2-qzvpp"""
    return basis.lower()


def pal_block(nprocs: int = NPROCS, maxcore: int = MAXCORE) -> str:
    return f"%pal nprocs {nprocs} end\n%maxcore {maxcore}"


def write_runscript(jobdir: Path, inp_name: str, job_name: str,
                    walltime: str = "0-20:00:00", nprocs: int = NPROCS,
                    post: str = "") -> Path:
    """SLURM script based on runscripts/olivia/olivia_orca.sh; runs in jobdir."""
    base = Path(inp_name).stem
    text = f"""#!/bin/sh
#SBATCH --account=nn14654k
#SBATCH --partition=small
#SBATCH --output={jobdir}/%j.out
#SBATCH --error={jobdir}/%j.err

#SBATCH --job-name={job_name}
#SBATCH --time={walltime}
#SBATCH --nodes=1
#SBATCH --ntasks-per-node={nprocs}
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu={MEM_CPU_GB}G
export OMP_NUM_THREADS=1

# Modules
module --force purge --silent
module load NRIS/CPU
module load OpenMPI/5.0.9-GCC-14.3.0
export CMAKE_TLS_VERIFY=0

cd "{jobdir}" || exit 1

{ORCA_EXE} "{base}.inp" > "{base}.out"
{post}
exit 0
"""
    run = jobdir / f"run_{base}.sh"
    run.write_text(text)
    run.chmod(0o755)
    return run
