# Prepare and run LAMMPS benchmark cases

Requires Python 3.9+, Bash, and LAMMPS with ReaxFF support (Kokkos for the GPU
examples; OPENMP for threaded CPU examples). Modules in `sample-slurm-scripts/`
are Kestrel examples: adapt the account, partition, memory, time, and modules.
`--mem-per-gpu` requests host memory, not GPU memory.

## Create benchmark directories

Preparation copies inputs and writes `run.sh` and `resources.json`; it submits
nothing. The default input.in file is for the large benchmark for 1 node. 
Existing directories are refused; use `--output-dir` for another series.

For example, the first command below would create:
`large-cpu-4nodes large-cpu-8nodes large-cpu-16nodes` 
run directories in `./`. The `--output-dir` flag would change `./` to another 
directory.

```bash
python 1-prepare-scaling.py --size large --cpu-nodes 4 8 16 --tasks-per-node 96
python 1-prepare-scaling.py --size large --gpus 32 48 64 --gpus-per-node 4
```

Sizes: small = 40, medium = 80, large = 127 replications in each direction.
The sizes above were chosen to fit on approximately 1, 8, and 32 Kestrel H100
GPUs, respectively. Each size can use other GPU counts for strong scaling.

The GPU helper defaults to one MPI task/GPU; `--tasks-per-node` can override it.
`--omp-threads` sets threads/task and the Slurm CPU request (default: 1).
Choose a layout supported by your LAMMPS build and machine. Threaded CPU runs use
the OPENMP suffix; threaded GPU runs require a compatible Kokkos build.

### Allowed changes

Change `size_label` and `size_replicate` together to select a listed size;
`nnodes` may change with the allocation. Instead of setting the `nnodes`
variable, the `processors` tag may be changed directly instead, to specify
two level parallelization for LAMMPS. 

Do not change other input-file settings, `data.reax`, or `ffield.reax`. 
Except for the changes explicitly permitted above, input-file settings must
not be changed or overridden through command-line flags (including `-var`).
MPI task counts and OpenMP thread counts may change.
Baseline results use FP64; compiler optimization flags and libraries may change,
with the build environment supplied. Other Baseline/Ported changes follow the
general technical specifications. Optimized results may modify LAMMPS source
(provide changes) and use other precisions if correctness is maintained.

`velocity ... loop local` assigns velocities according to MPI ownership, so
changing the MPI layout changes individual initial velocities. Validation checks
physical tolerances, not identical trajectories.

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

PASS requires one `Benchmark size_label` and one `Benchmark size_replicate` line
that agree, plus one completed run with the expected atom count, 100 steps, finite
thermo data at steps 0, 10, ..., 100, consistent MPI/thread counts, and no fatal or
QEq convergence errors. Final E/V must be -9.082354 +/- 5e-4 kcal/mol/Angstrom^3;
The maximum sampled |E(t)/V - E(0)/V| over steps 0 through 100 must be <= 5e-4
in the same units. The table shows final E/V and this maximum change. Harmless force-field warnings
are not automatically failures. Missing required data will fail validation. The
validator checks reported work and numerical criteria. Failure reasons are printed per run.
