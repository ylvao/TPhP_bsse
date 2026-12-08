#!/bin/sh
#SBATCH --account=nn14654k
#SBATCH --partition=small
#SBATCH --time=0-00:15:00
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=16
#SBATCH --cpus-per-task=16
#SBATCH --exclusive
#SBATCH --mem=0
#SBATCH --output=m_%j.out
export OMP_NUM_THREADS=16
export SRUN_CPUS_PER_TASK=$SLURM_CPUS_PER_TASK
module --force purge --silent; module load NRIS/CPU GCC/14.2.0 Python/3.13.1-GCCcore-14.2.0 OpenMPI/5.0.7-GCC-14.2.0
env | grep -E "^OMP_|^GOMP|^KMP" 
srun --distribution=block:block python3 -c 'import os;print(os.environ.get("SLURM_PROCID"),len(os.sched_getaffinity(0)),os.environ.get("OMP_NUM_THREADS"))' | sort -n | head -2
/cluster/projects/nn14654k/ylvaos/mrchem/install/bin/mrchem --launcher='srun --distribution=block:block' PH3.inp
