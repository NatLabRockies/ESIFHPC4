#!/bin/bash
#SBATCH --job-name="osu-bw"
#SBATCH --nodes=2
#SBATCH --ntasks=2
#SBATCH --ntasks-per-node=1
#SBATCH --time=06:00:00
#SBATCH --output=osu-bw/osu-bw-results_%a.out
#SBATCH --array=1-5
#SBATCH --exclusive
#SBATCH --mem=0


### Script is written to be submitted to a slurm job scheduler, basic parameters are filled in
### Script can be modified to fit other job schedulers as necessary

ml cpe-stack
ml PrgEnv-cray

nodes=2
PPN=1
MSG=67108864
TYPE=mpi_char

RANKS=$((nodes * PPN))


for k in `seq 8`
do
srun -N $nodes -n $RANKS --ntasks-per-node=$PPN  --cpu-bind=map_cpu:1 ./osu_bw -m 1:$MSG -i 5000 -T $TYPE
done
