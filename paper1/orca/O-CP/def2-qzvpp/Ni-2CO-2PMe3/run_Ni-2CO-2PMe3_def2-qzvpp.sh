#!/bin/sh
#SBATCH --account=nn14654k
#SBATCH --partition=small
#SBATCH --output=/cluster/projects/nn14654k/ylvaos/TPhP_bsse/paper1/orca/O-CP/def2-qzvpp/Ni-2CO-2PMe3/%j.out
#SBATCH --error=/cluster/projects/nn14654k/ylvaos/TPhP_bsse/paper1/orca/O-CP/def2-qzvpp/Ni-2CO-2PMe3/%j.err

#SBATCH --job-name=CP_Ni-2CO-2PMe3_def2-qzvpp
#SBATCH --time=0-02:00:00
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=32
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=3G
export OMP_NUM_THREADS=1

# Modules
module --force purge --silent
module load NRIS/CPU
module load OpenMPI/5.0.9-GCC-14.3.0
export CMAKE_TLS_VERIFY=0

cd "/cluster/projects/nn14654k/ylvaos/TPhP_bsse/paper1/orca/O-CP/def2-qzvpp/Ni-2CO-2PMe3" || exit 1

/cluster/projects/nn14654k/ylvaos/orca_6_1_1_linux_x86-64_shared_openmpi418/orca "Ni-2CO-2PMe3_def2-qzvpp.inp" > "Ni-2CO-2PMe3_def2-qzvpp.out"

exit 0
