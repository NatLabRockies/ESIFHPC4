#!/bin/bash
#SBATCH --job-name=lammps-reaxff-standardnode
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=96
#SBATCH --time=00:10:00
#SBATCH --account=hpcapps
#SBATCH --partition=hbw
#SBATCH --exclusive

set -euo pipefail
# Site example: adapt resources, modules, account, and partition before submitting.
module load lammps/22Jul2025
# Submit from the prepared run directory; all paths are relative to it.
echo "Job: ${SLURM_JOB_NAME}; nodes: ${SLURM_NNODES}; MPI tasks: ${SLURM_NTASKS}"
srun --unbuffered ./run.sh

