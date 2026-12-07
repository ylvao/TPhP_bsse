#!/bin/sh
#SBATCH --account=nn14654k
#SBATCH --partition=small
#SBATCH --output=%j.out
#SBATCH --error=%j.err

#SBATCH --job-name=Ni_opt_freq
#SBATCH --time=0-20:00:00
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

dir="/cluster/projects/nn14654k/ylvaos/TPhP_bsse/Ni-compexes/orca"
xyzdir="/cluster/projects/nn14654k/ylvaos/TPhP_bsse/Ni-compexes/xyz"
name="ni_complexes_pbe-d4_def2svp"

cd "$dir" || exit 1

/cluster/projects/nn14654k/ylvaos/orca_6_1_1_linux_x86-64_shared_openmpi418/orca "$name.inp" > "$name.out"

# Copy optimized geometries: step N -> $xyzdir/opt_<complex>.xyz
for pair in \
    1:Ni-2CO-2PH3 \
    2:Ni-2CO-2PMe3 \
    3:Ni-2CO-PH3 \
    4:Ni-2CO-PMe3 \
    5:Ni-3CO-PH3 \
    6:Ni-3CO-PMe3 \
    7:Ni-3CO \
    8:PH3 \
    9:PMe3
do
    step=${pair%%:*}
    mol=${pair#*:}
    src="${name}_Compound_${step}.xyz"
    if [ -f "$src" ]; then
        cp "$src" "$xyzdir/opt_${mol}.xyz"
        echo "step $step: $src -> $xyzdir/opt_${mol}.xyz"
    else
        echo "WARNING: $src not found (step $step, $mol)" >&2
    fi
done

exit 0
