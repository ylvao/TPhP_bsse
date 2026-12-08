#!/bin/sh
#SBATCH --account=nn14654k
#SBATCH --partition=small
#SBATCH --time=0-00:05:00
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=16
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=2800M
#SBATCH --output=aff_%j.out
module --force purge --silent; module load NRIS/CPU GCC/14.2.0 OpenMPI/5.0.7-GCC-14.2.0
P='import os;print(os.environ.get("SLURM_PROCID"),len(os.sched_getaffinity(0)))'
echo "A: plain srun with SRUN_CPUS_PER_TASK"; export SRUN_CPUS_PER_TASK=$SLURM_CPUS_PER_TASK
srun --distribution=block:block python3 -c "$P" | sort -n | head -3
echo "B: srun -c 16 --cpu-bind=cores"; srun -c 16 --cpu-bind=cores python3 -c "$P" | sort -n | head -3
echo "C: block:block + --hint=nomultithread"; srun --distribution=block:block --hint=nomultithread python3 -c "$P" | sort -n | head -3
echo "D: --cpu-bind=none"; srun --cpu-bind=none python3 -c "$P" | sort -n | head -3
