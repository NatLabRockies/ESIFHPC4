#!/usr/bin/env python3
"""Submit prepared scaling directories to Slurm, or preview with --dry-run."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess


def submission(run_dir: Path, templates: Path, site_options: list[str]) -> tuple[Path, list[str]]:
    run_dir = Path(os.path.relpath(run_dir))
    with (run_dir / "resources.json").open() as f:
        resources = json.load(f)
    mode = resources["mode"]
    nodes = resources["nodes"]
    per_node = resources["tasks_per_node"]
    tasks = resources["mpi_tasks"]
    if mode not in ("cpu", "gpu"):
        raise ValueError(f"invalid mode in {run_dir}/resources.json")
    if any(type(n) is not int or n < 1 for n in (nodes, per_node, tasks)):
        raise ValueError(f"invalid resource counts in {run_dir}/resources.json")
    if tasks != nodes * per_node:
        raise ValueError(f"inconsistent MPI task count in {run_dir}/resources.json")
    threads = resources["omp_threads"]
    gpus_per_node = resources["gpus_per_node"]
    if type(threads) is not int or threads < 1:
        raise ValueError(f"invalid OpenMP thread count in {run_dir}/resources.json")
    if mode == "gpu" and (type(gpus_per_node) is not int or gpus_per_node < 1):
        raise ValueError(f"invalid GPU count in {run_dir}/resources.json")
    template = Path(os.path.relpath(templates / f"{mode}.slurm"))
    if not template.is_file() or not (run_dir / "run.sh").is_file():
        raise ValueError(f"missing Slurm template or run.sh for {run_dir}")
    command = [
        "sbatch", *site_options,
        f"--job-name={run_dir.name}", f"--nodes={nodes}",
        f"--ntasks={tasks}", f"--ntasks-per-node={per_node}",
        f"--cpus-per-task={threads}", "--output=slurm-%j.out",
    ]
    if mode == "gpu":
        command.append(f"--gres=gpu:{gpus_per_node}")
    return template, command + ["submit.slurm"]


def write_resubmit_script(run_dir: Path, command: list[str]) -> None:
    """Save the exact submission command, including site options and template."""
    script = run_dir / "resubmit.sh"
    script.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "# Run from this benchmark directory to resubmit with the same settings.\n"
        "trap 'printf \"\\n\"' EXIT\n"
        + shlex.join(command) + "\n"
    )
    script.chmod(0o755)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path, help="run directories; shell wildcards allowed")
    parser.add_argument("--dry-run", action="store_true", help="print commands without submitting")
    parser.add_argument("--queue-template-dir", type=Path,
                        default=Path(os.path.relpath(Path(__file__).parent / "sample-slurm-scripts")),
                        help='Path to another directory containing queue submission scripts (default: sample-slurm-scripts/)')
    parser.add_argument("--sbatch-options", default="",
                        help="quoted site options, e.g. '--account=myaccount --partition=gpu'")
    args = parser.parse_args()
    # Check every directory before submitting the first job.
    try:
        site_options = shlex.split(args.sbatch_options)
        runs = list(dict.fromkeys(Path(os.path.relpath(path)) for path in args.runs))
        commands = []
        for path in runs:
            template, command = submission(path, args.queue_template_dir, site_options)
            commands.append((path, template, command))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    any_failed = False
    for path, template, command in commands:
        print(path.name, flush=True)
        try:
            if args.dry_run:
                print(f"(cd {shlex.quote(str(path))} && {shlex.join(command)})", flush=True)
            else:
                local_template = path / "submit.slurm"
                if not local_template.exists() or not template.samefile(local_template):
                    shutil.copy2(template, local_template)
                write_resubmit_script(path, command)
                # Combine Slurm stdout/stderr so warnings and errors stay together.
                result = subprocess.run(
                    command, cwd=path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True,
                )
                if result.stdout:
                    print(result.stdout.rstrip("\n"), flush=True)
                if result.returncode != 0:
                    any_failed = True
                    if not result.stdout:
                        print(f"Submission failed (exit code {result.returncode}).", flush=True)
        except OSError as exc:
            any_failed = True
            print(f"Submission error: {exc}", flush=True)
        print(flush=True)
    return int(any_failed)



if __name__ == "__main__":
    raise SystemExit(main())


