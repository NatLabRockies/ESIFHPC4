#!/usr/bin/env python3
"""Prepare CPU or GPU scaling runs without launching or submitting jobs."""
from __future__ import annotations

import argparse
import bz2
import os
import tempfile
import json
from pathlib import Path
import shutil

SIZES = {"small": 1, "medium": 2, "large": 8}
THERMO_PRINT = {"small": 250, "medium": 150, "large": 10}
INPUT_FILES = ("input.in",)


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def prepare_data(data_dir: Path, output_dir: Path) -> None:
    """Share the supplied data while retaining the input's relative read_data path."""
    target = data_dir / "data.begin"
    if not target.is_file():
        temporary = None
        try:
            with bz2.open(data_dir / "data.begin.bz2", "rb") as source:
                with tempfile.NamedTemporaryFile(dir=data_dir, delete=False) as dest:
                    temporary = Path(dest.name)
                    shutil.copyfileobj(source, dest)
            os.replace(temporary, target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    shared = output_dir / "lammps-data"
    if not shared.exists():
        shared.symlink_to(os.path.relpath(data_dir, output_dir), target_is_directory=True)


def allocation(ngpus: int, gpus_per_node: int) -> tuple[int, int]:
    if ngpus <= gpus_per_node:
        return 1, ngpus
    nodes, remainder = divmod(ngpus, gpus_per_node)
    if remainder:
        raise ValueError(f"{ngpus} GPUs cannot fill nodes with {gpus_per_node} GPUs/node")
    return nodes, gpus_per_node


def run_script(size: str, mode: str, nodes: int, gpus_per_node: int,
               tasks_per_node: int, omp_threads: int) -> str:
    lines = [
        "#!/usr/bin/env bash", "set -euo pipefail",
        'cd -- "$(dirname -- "${BASH_SOURCE[0]}")"', "",
        f"# {size}: {nodes} node(s), {tasks_per_node} MPI tasks/node.",
        "# nnodes is the participating node count, not GPUs or MPI tasks.",
        '# Slurm step information takes precedence over the full allocation.',
        'actual_nodes=${SLURM_STEP_NUM_NODES:-${SLURM_JOB_NUM_NODES:-${SLURM_NNODES:-}}}',
        f'if [[ -n "$actual_nodes" && "$actual_nodes" != "{nodes}" ]]; then',
        f'    echo "ERROR: run.sh sets nnodes={nodes}, but Slurm reports $actual_nodes participating nodes." >&2',
        '    exit 2', 'fi',
        '# Outside Slurm, ensure the MPI launcher uses the node count above.',
        f'export OMP_NUM_THREADS="${{OMP_NUM_THREADS:-{omp_threads}}}"',
        'if [[ ! "$OMP_NUM_THREADS" =~ ^[1-9][0-9]*$ ]]; then',
        '    echo "ERROR: OMP_NUM_THREADS must be a positive integer." >&2',
        '    exit 2', 'fi',
    ]
    if mode == "gpu":
        lines += [
            'export OMP_PROC_BIND="${OMP_PROC_BIND:-true}"',
            'export OMP_PLACES="${OMP_PLACES:-cores}"',
        ]
        command = ['exec "${LAMMPS_EXECUTABLE:-lmp}"',
                   f'-k on g {gpus_per_node} t "$OMP_NUM_THREADS"', '-sf kk',
                   '-pk kokkos']
    else:
        lines += [
            'thread_args=()',
            'if (( OMP_NUM_THREADS > 1 )); then',
            '    thread_args=(-sf omp -pk omp "$OMP_NUM_THREADS")',
            'fi',
        ]
        command = ['exec "${LAMMPS_EXECUTABLE:-lmp}" "${thread_args[@]}"']
    command += ['-in input.in', '-log lammps.out', f'-var size_label {size}',
                f'-var replicate {SIZES[size]}', f'-var thermo_print {THERMO_PRINT[size]}',
                f'-var nnodes {nodes}']
    return '\n'.join(lines) + '\n' + ' \\\n    '.join(command) + '\n'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--size', nargs='+', choices=SIZES, required=True)
    resources = parser.add_mutually_exclusive_group(required=True)
    resources.add_argument('--gpus', nargs='+', type=positive_int, help='total GPU counts')
    resources.add_argument('--cpu-nodes', nargs='+', type=positive_int, help='CPU node counts')
    parser.add_argument('--tasks-per-node', type=positive_int,
                        help='MPI tasks/node; required for CPU, defaults to GPUs/node for GPU')
    parser.add_argument('--omp-threads', type=positive_int, default=1,
                        help='OpenMP threads per MPI task (default: 1)')
    parser.add_argument('--gpus-per-node', type=positive_int, default=4,
                        help='GPUs per full node (default: 4)')
    parser.add_argument('--lammps-input-dir', type=Path, default=Path('lammps-inputs'))
    parser.add_argument('--lammps-data-dir', type=Path, default=Path('lammps-data'))
    parser.add_argument('--output-dir', type=Path, default=Path('.'), 
                        help='Parent directory to create all child directories in. Useful for grouping runs together (default=./)')
    args = parser.parse_args()
    mode = 'gpu' if args.gpus else 'cpu'
    if mode == 'cpu' and args.tasks_per_node is None:
        parser.error('--tasks-per-node is required with --cpu-nodes')
    missing = [str(args.lammps_input_dir / f) for f in INPUT_FILES
               if not (args.lammps_input_dir / f).is_file()]
    if missing:
        parser.error('missing input file(s): ' + ', '.join(missing))
    if not any((args.lammps_data_dir / name).is_file()
               for name in ("data.begin", "data.begin.bz2")):
        parser.error(f"missing data.begin or data.begin.bz2 in {args.lammps_data_dir}")
    shared = args.output_dir / "lammps-data"
    if shared.exists():
        if not shared.samefile(args.lammps_data_dir):
            parser.error(f"{shared} is a different data directory")
    elif shared.is_symlink():
        parser.error(f"broken data link: {shared}")
    plans = []
    for size in dict.fromkeys(args.size):
        for count in sorted(set(args.gpus or args.cpu_nodes)):
            try:
                nodes, gpn = allocation(count, args.gpus_per_node) if mode == 'gpu' else (count, 0)
            except ValueError as exc:
                parser.error(str(exc))
            tpn = args.tasks_per_node if args.tasks_per_node is not None else gpn
            unit = 'gpus' if mode == 'gpu' else 'nodes'
            directory = args.output_dir / f'{size}-{mode}-{count}{unit}'
            if directory.exists() or directory.is_symlink():
                parser.error(f'already exists: {directory}; choose another --output-dir')
            plans.append((size, nodes, gpn, tpn, directory))
    prepare_data(args.lammps_data_dir, args.output_dir)
    print(f"{'Run':<28} {'Replicate':>9} {'Nodes':>6} {'MPI tasks':>10} {'Tasks/node':>11} {'OMP/task':>9}")
    for size, nodes, gpn, tpn, directory in plans:
        directory.mkdir(parents=True)
        for filename in INPUT_FILES:
            shutil.copy2(args.lammps_input_dir / filename, directory / filename)
        (directory / 'resources.json').write_text(json.dumps({
            'mode': mode, 'nodes': nodes, 'tasks_per_node': tpn,
            'mpi_tasks': nodes * tpn, 'gpus_per_node': gpn,
            'omp_threads': args.omp_threads,
        }, indent=2) + '\n')
        script = directory / 'run.sh'
        script.write_text(run_script(size, mode, nodes, gpn, tpn, args.omp_threads))
        script.chmod(0o755)
        print(f'{str(directory):<28} {SIZES[size]:>9} {nodes:>6} {nodes * tpn:>10} {tpn:>11} {args.omp_threads:>9}')
    print()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
