#!/bin/sh
# Submit every O-CP job that has no ORCA output yet.
for run in /cluster/projects/nn14654k/ylvaos/TPhP_bsse/paper1/orca/O-CP/*/*/run_*.sh; do
    d=$(dirname "$run"); b=$(basename "$run" .sh); b=${b#run_}
    if [ -f "$d/$b.out" ]; then echo "skip $b (output exists)"; continue; fi
    sbatch "$run"
done
