#!/bin/bash
#SBATCH --job-name=lammps-reaxff-accelerated
#SBATCH --nodes=1
#SBATCH --gres=gpu:1
#SBATCH --ntasks-per-node=1
#SBATCH --mem-per-gpu=85G
#SBATCH --time=00:05:00
#SBATCH --account=hpcapps

set -euo pipefail
# Site example: adapt resources, modules, and account before submitting.
module load lammps/22Jul2025-kokkos-double
# Submit from the prepared run directory; all paths are relative to it.
echo "Job: ${SLURM_JOB_NAME}; nodes: ${SLURM_NNODES}; MPI tasks: ${SLURM_NTASKS}"
srun --unbuffered ./run.sh


