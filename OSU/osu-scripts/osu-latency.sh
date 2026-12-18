#!/bin/bash
#SBATCH -N 2
#SBATCH --job-name=osu-latency
#SBATCH --ntasks-per-node=1
#SBATCH --ntasks=2
#SBATCH --mem=0
#SBATCH --time=00:30:00
#SBATCH --output=osu-pt2pt-latency/osu-latency_%a.out
#SBATCH --array=1-5
#SBATCH --exclusive

### Script is written to be submitted to a slurm job scheduler, basic parameters are filled in
### Script can be modified to fit other job schedulers as necessary
### We repeat the test 8 times, where each run for the OSU Micro-benchmark is iterated through 5000 times
ml cpe-stack
ml PrgEnv-cray


nodes=2
PPN=1
MSG=67108864
TYPE=mpi_char

RANKS=$((nodes * PPN))

for k in `seq 8`
do
srun -N $nodes -n $RANKS --ntasks-per-node=$PPN --cpu-bind=map_cpu:1  ./osu_latency -m 1:$MSG -i 5000 -T $TYPE
done


