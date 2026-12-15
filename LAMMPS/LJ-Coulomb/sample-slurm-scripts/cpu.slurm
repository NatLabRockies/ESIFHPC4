#!/bin/bash
#SBATCH --job-name=lammps-ljcoulomb-standardnode
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=96
#SBATCH --cpus-per-task=1
#SBATCH --time=00:10:00
#SBATCH --partition=hbw
#SBATCH --account=hpcapps

# Site example: adapt resources, modules, account, and partition before submitting.
module load lammps/22Jul2025
export OMP_NUM_THREADS=1

# Run the executable
srun --unbuffered lmp \
    -sf omp \
    -pk omp "$OMP_NUM_THREADS" \
    -in lammps-large.in \
    -log lammps.out 
