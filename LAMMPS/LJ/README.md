# Prepare and run LAMMPS benchmark cases

Requires Python 3.9+, Bash, and LAMMPS with the styles used in `input.in`
(Kokkos for GPU examples; OPENMP for threaded CPU examples). Modules in `sample-slurm-scripts/`
are Kestrel examples: adapt the account, partition, memory, time, and modules.

## Create benchmark directories

Preparation copies inputs and writes `run.sh` and `resources.json`; it submits
nothing. The default input.in file is for the large benchmark for 1 node. 
`data.begin.bz2` is decompressed once if needed. It can be manually decompressed
using, e.g., `bunzip2 data.begin.bz2`. It contains coordinates and velocities of 
the atoms. Runs share `data.begin` in `lammps-data/`; other output directories 
use a relative link to it. Existing directories are refused; use 
`--output-dir` for another series.

For example, the first command below would create:
`large-cpu-4nodes large-cpu-8nodes large-cpu-16nodes`
run directories in `./`. The `--output-dir` flag would change `./` to another
directory.

```bash
python 1-prepare-scaling.py --size large --cpu-nodes 4 8 16 --tasks-per-node 96
python 1-prepare-scaling.py --size large --gpus 32 48 64 --gpus-per-node 4
```

The size settings are:

|  Size  | replicate (each direction) | thermo_print | Steps |
| :----: | :------------------------: | :----------: | :---: |
| Small  |             1              |     250      | 2500  |
| Medium |             2              |     150      | 1500  |
| Large  |             8              |      10      |  100  |

The total number of steps  was selected such that all benchmarks ran in under 
~10 minutes on NLR's Kestrel machine using the fewest resources that can 
hold each benchmark in memory. 

The GPU helper defaults to one MPI task/GPU; `--tasks-per-node` can override it.
`--omp-threads` sets threads/task and the Slurm CPU request (default: 1).
Choose a layout supported by your LAMMPS build and machine. Threaded CPU runs use
the OPENMP suffix; threaded GPU runs require a compatible Kokkos build.

### Allowed changes

Change `size_label`, `replicate`, and `thermo_print` together using the table;
`nnodes` may change with the allocation. `thermo_print` may be increased for a
longer run; total steps remain `10 * thermo_print`. Do not change other
input-file settings or `data.begin`.
Except for the changes explicitly permitted above, input-file settings must
not be changed or overridden through command-line flags (including `-var`).
MPI task counts and OpenMP thread counts may change.
Baseline results use FP64; compiler optimization flags and libraries may change,
with the build environment supplied. Other Baseline/Ported changes follow the
general technical specifications. Optimized results may modify LAMMPS source
(provide changes) and use other precisions if correctness is maintained.

The supplied data includes coordinates and velocities; all runs start from
that state. Validation uses numerical tolerances rather than identical trajectories.

## Run or submit

Use your site's MPI launcher with the prepared node/task counts, for example
**inside a suitable two-node allocation**:

```bash
# Prepared with --size small --cpu-nodes 2 --tasks-per-node 96
mpirun -np 192 ./small-cpu-2nodes/run.sh
```

Ensure the launcher distributes tasks evenly across those two nodes. `nnodes`
means nodes participating in the MPI run, not GPUs or tasks. Preparation sets it;
`run.sh` checks Slurm's step/allocation count. Outside Slurm, verify it yourself.
Set `LAMMPS_EXECUTABLE` to select the executable. `OMP_NUM_THREADS` may override
its prepared default; keep scheduler CPU requests consistent with that value.

```bash
python 2-submit-series.py large-gpu-* --dry-run
python 2-submit-series.py large-*
```

Optional Slurm overrides: `--sbatch-options="--account=myaccount --partition=gpu"`.
Submission prints each run, and continues submitting other runs after Slurm errors.
It creates `resubmit.sh`; rerun a case with `./resubmit.sh` inside its directory. 
Dry-run creates no files. Job output is `slurm-JOBID.out`; LAMMPS output is `lammps.out`.

## Collect results

```bash
python 3-collect-and-validate-results.py large-gpu-32gpus/lammps.out large-gpu-48gpus/lammps.out
bash summarize-results.sh
bash NLR-results/summarize-NLR-results.sh
```

`summarize-results.sh` is a helper script to loop over all directories and 
print a final output table. 

PASS requires matching size metadata, the expected atom count, one completed run,
finite thermo records at the requested intervals, consistent MPI/thread counts,
and no fatal errors. The number of steps must be `10 * thermo_print`.

Final energy density must be -1.236970 +/- 2e-5 kcal/mol/Angstrom^3.
The maximum sampled |E(t)/V - E(0)/V| over the complete trajectory must be
<= 2e-5 in the same units. The table shows final E/V and this maximum change.
This applies to all sizes without scaling the density tolerances. Trajectories
end at steps 2500, 1500, and 100 for the default Small, Medium, and Large cases.
Failures are reported per run.

`NLR-results/` contains historical NLR outputs.
