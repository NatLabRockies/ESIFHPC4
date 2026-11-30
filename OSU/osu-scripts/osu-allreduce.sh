#!/bin/bash
#SBATCH --job-name="osu-allreduce"
#SBATCH --nodes=96
#SBATCH --ntasks-per-node=96
#SBATCH --time=12:00:00
#SBATCH --output=osu-allreduce/osu-allreduce-results_%a.out
#SBATCH --array=1-5
#SBATCH --exclusive
#SBATCH --mem=0

### Script is written to be submitted to a slurm job scheduler, basic parameters are filled in
### Script can be modified to fit other job schedulers as necessary
### We repeat the test 8 times, where each run for the OSU Micro-benchmark is iterated through 5000 times
ml cpe-stack
ml PrgEnv-cray

nodes=$SLURM_JOB_NUM_NODES
PPN=96
MSG=67108864
TYPE=mpi_char

RANKS=$((nodes * PPN))


for k in `seq 8`
do
srun -N $nodes -n $RANKS --ntasks-per-node=$PPN --distribution=block:cyclic --cpu-bind=cores ./osu_allreduce -m 1:$MSG -i 5000 -f -T $TYPE
done
