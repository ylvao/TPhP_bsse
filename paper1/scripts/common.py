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


# ---------------------------------------------------------------- MRChem
MRCHEM_ROOT = ROOT.parent.parent / "mrchem"                       # /cluster/projects/nn14654k/ylvaos/mrchem
MRCHEM_EXE = MRCHEM_ROOT / "install" / "bin" / "mrchem"
FROM_ORCA = MRCHEM_ROOT / "tools" / "initial_guess" / "from_orca.py"
ORCA_2JSON = Path(ORCA_EXE).parent / "orca_2json"
MRCHEM_ROOT_DIR = ROOT / "mrchem"
# MPI layout (decision M-P-5, revised M-P-5b): always 16 ranks with a bank of 4;
# the number of nodes (and so ranks per node and threads per rank) is set per level.
MR_RANKS, MR_THREADS, MR_BANK = 16, 16, 4                         # 1-node default layout


def write_mrchem_runscript(jobdir: Path, inp_name: str, job_name: str, walltime: str,
                           nodes: int = 1, ranks_per_node: int = MR_RANKS,
                           threads: int = MR_THREADS, partition: str = "small") -> Path:
    """SLURM script based on old_project/runscripts/olivia/olivia_mrchem.sh.
    Whole nodes with all their memory (--exclusive --mem=0): most MRChem memory is
    replicated per rank (density/XC functions), so the memory per node is set by
    ranks_per_node. The mrchem launcher itself writes <base>.out (do not redirect
    again), stderr goes to %j.err. checkpoint/ is kept unless the run succeeded
    (restart with guess_type = chk). Exits non-zero unless the JSON reports success."""
    base = Path(inp_name).stem
    # 'large' is always whole nodes (Exclusive=NODE, all memory) and refuses --mem
    whole_node = ("#SBATCH --exclusive\n#SBATCH --mem=0" if partition == "small"
                  else "# partition large: whole nodes with all memory (no --mem allowed)")
    text = f"""#!/bin/sh
#SBATCH --account=nn14654k
#SBATCH --partition={partition}
#SBATCH --output={jobdir}/%j.out
#SBATCH --error={jobdir}/%j.err

#SBATCH --job-name={job_name}
#SBATCH --time={walltime}
#SBATCH --nodes={nodes}
#SBATCH --ntasks-per-node={ranks_per_node}
#SBATCH --cpus-per-task={threads}
{whole_node}
export OMP_NUM_THREADS={threads}
export SRUN_CPUS_PER_TASK=$SLURM_CPUS_PER_TASK      # srun must give each rank its {threads} cores

# Modules (as mrchem/tools/olivia.env, the environment MRChem was built with)
module --force purge --silent
module load NRIS/CPU
module load GCC/14.2.0
module load Python/3.13.1-GCCcore-14.2.0
module load OpenMPI/5.0.7-GCC-14.2.0
export CMAKE_TLS_VERIFY=0

cd "{jobdir}" || exit 1

{MRCHEM_EXE} --launcher='srun --distribution=block:block' "{base}.inp"

rm -rf plots
if python3 -c "import json,sys; sys.exit(0 if json.load(open('{base}.json'))['output']['success'] else 1)"; then
    rm -rf checkpoint
    exit 0
fi
exit 1
"""
    run = jobdir / f"run_{base}.sh"
    run.write_text(text)
    run.chmod(0o755)
    return run
