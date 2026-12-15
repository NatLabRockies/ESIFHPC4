#!/bin/bash
#SBATCH --job-name=lammps-reaxff-accelerated
#SBATCH --nodes=1
#SBATCH --gres=gpu:4
#SBATCH --ntasks-per-node=4
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-gpu=85G
#SBATCH --time=00:05:00
#SBATCH --account=hpcapps

# Site example: adapt resources, modules, and account before submitting.
module load lammps/22Jul2025-kokkos-double
export OMP_NUM_THREADS=1
export OMP_PROC_BIND=true
export OMP_PLACES=cores

# Run the executable
srun --unbuffered lmp \
    -k on g ${SLURM_GPUS_ON_NODE} t "$OMP_NUM_THREADS" \
    -sf kk \
    -pk kokkos neigh half neigh/qeq full newton on \
    -in lammps-large.in \
    -log lammps.out


