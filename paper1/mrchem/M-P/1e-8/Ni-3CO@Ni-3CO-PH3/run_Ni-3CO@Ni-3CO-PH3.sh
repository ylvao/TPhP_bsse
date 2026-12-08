#!/bin/sh
#SBATCH --account=nn14654k
#SBATCH --partition=large
#SBATCH --output=/cluster/projects/nn14654k/ylvaos/TPhP_bsse/paper1/mrchem/M-P/1e-8/Ni-3CO@Ni-3CO-PH3/%j.out
#SBATCH --error=/cluster/projects/nn14654k/ylvaos/TPhP_bsse/paper1/mrchem/M-P/1e-8/Ni-3CO@Ni-3CO-PH3/%j.err

#SBATCH --job-name=MP_Ni-3CO@Ni-3CO-PH3_1e-8
#SBATCH --time=2-00:00:00
#SBATCH --nodes=8
#SBATCH --ntasks-per-node=2
#SBATCH --cpus-per-task=128
# partition large: whole nodes with all memory (no --mem allowed)
export OMP_NUM_THREADS=128
export SRUN_CPUS_PER_TASK=$SLURM_CPUS_PER_TASK      # srun must give each rank its 128 cores

# Modules (as mrchem/tools/olivia.env, the environment MRChem was built with)
module --force purge --silent
module load NRIS/CPU
module load GCC/14.2.0
module load Python/3.13.1-GCCcore-14.2.0
module load OpenMPI/5.0.7-GCC-14.2.0
export CMAKE_TLS_VERIFY=0

cd "/cluster/projects/nn14654k/ylvaos/TPhP_bsse/paper1/mrchem/M-P/1e-8/Ni-3CO@Ni-3CO-PH3" || exit 1

/cluster/projects/nn14654k/ylvaos/mrchem/install/bin/mrchem --launcher='srun --distribution=block:block' "Ni-3CO@Ni-3CO-PH3.inp"

rm -rf plots
if python3 -c "import json,sys; sys.exit(0 if json.load(open('Ni-3CO@Ni-3CO-PH3.json'))['output']['success'] else 1)"; then
    rm -rf checkpoint
    exit 0
fi
exit 1
