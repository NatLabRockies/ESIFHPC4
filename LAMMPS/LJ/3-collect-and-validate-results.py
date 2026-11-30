#!/usr/bin/env python3

from __future__ import annotations

import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path


# ----------------------------------------------------------------------
# Validation settings
# ----------------------------------------------------------------------

# Energy-density checks use all printed records over the complete trajectory.
ENERGY_DENSITY_REF = -1.236970         # kcal/mol/A^3, final value
FINAL_ENERGY_DENSITY_TOL = 2e-05       # kcal/mol/A^3
ENERGY_DENSITY_CHANGE_TOL = 2e-05      # max_t |E(t)/V - E(0)/V|
BASE_ATOMS = 744000
BASE_VOLUME = (208.65137164518063 - 0.049808341450059856) ** 3  # Angstrom^3
THERMO_PRINT = {1: 250, 2: 150, 8: 10}
REPLICATE_TO_SIZE = {1: "small", 2: "medium", 8: "large"}

SIZE_ORDER = {
    "small": 0,
    "medium": 1,
    "large": 2,
}


# ----------------------------------------------------------------------
# Result storage
# ----------------------------------------------------------------------

@dataclass
class RunSummary:
    name: str
    size: str
    mpi_tasks: int | None
    status: str
    cpu_usage_percent: float | None = None
    size_replicate: int | None = None
    natoms: int | None = None
    thermo_print: int | None = None
    omp_threads: int | None = None
    nsteps: int | None = None
    loop_time_s: float | None = None
    timesteps_per_s: float | None = None
    matom_steps_per_s: float | None = None
    energy_density: float | None = None
    energy_drift: float | None = None
    message: str = ""

    @property
    def s_per_timestep(self) -> float | None:
        if self.timesteps_per_s is None or self.timesteps_per_s == 0:
            return None
        return 1.0 / self.timesteps_per_s


# ----------------------------------------------------------------------
# Parsing helpers
# ----------------------------------------------------------------------

# A single fixed-length run is required. Restarted/concatenated logs are rejected.
FLOAT = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
LOOP_DETAILS_RE = re.compile(
    rf"^Loop time of\s+({FLOAT})\s+on\s+(\d+)\s+procs\s+for\s+(\d+)\s+steps\s+with\s+(\d+)\s+atoms"
)
CPU_DETAILS_RE = re.compile(
    rf"({FLOAT})%\s+CPU use with\s+(\d+)\s+MPI tasks\s+x\s+(\d+)\s+OpenMP threads"
)
BOX_RE = re.compile(
    r"orthogonal box =\s*\(([^)]+)\)\s*to\s*\(([^)]+)\)"
)
LABEL_RE = re.compile(r"^Benchmark size_label\s*=\s*(\S+)\s*$")


def validate_workload(lines: list[str], result: RunSummary) -> list[str]:
    """Check completed work, numerical data, and maximum sampled energy-density change."""
    failures = []
    if sum(line.lstrip().startswith("LAMMPS (") for line in lines) != 1:
        failures.append("expected one LAMMPS run")
    loops = [(i, LOOP_DETAILS_RE.match(line)) for i, line in enumerate(lines)
             if LOOP_DETAILS_RE.match(line)]
    headers = [i for i, line in enumerate(lines) if line.split()[:1] == ["Step"]]
    walltimes = [i for i, line in enumerate(lines) if line.startswith("Total wall time")]
    if len(loops) != 1 or len(headers) != 1:
        failures.append("expected one completed loop and one thermo block (no restarts)")
    if not walltimes or (loops and walltimes[-1] <= loops[-1][0]):
        failures.append("Total wall time missing after run")
    if not any(line.startswith("Performance:") for line in lines):
        failures.append("Performance line missing")
    if any(re.match(r"^\s*(?:ERROR\b|MPI_ABORT\b|srun: error:)", line) for line in lines):
        failures.append("fatal error in output")

    if result.size_replicate not in REPLICATE_TO_SIZE:
        failures.append("missing or unsupported Benchmark size_replicate")
    labels = [m.group(1) for line in lines if (m := LABEL_RE.match(line))]
    if len(labels) != 1:
        failures.append("expected one Benchmark size_label line")
    elif labels[0] != result.size:
        failures.append("size_label does not match size_replicate")
    if len(loops) != 1 or len(headers) != 1:
        return failures
    loop_index, loop = loops[0]
    loop_time, loop_procs, nsteps, natoms = loop.groups()
    result.natoms = int(natoms)
    result.nsteps = int(nsteps)
    result.loop_time_s = float(loop_time)
    intervals = [int(m.group(1)) for line in lines
                 if (m := re.match(r"^Benchmark thermo_print\s*=\s*(\d+)\s*$", line))]
    expected_steps = None
    if len(intervals) != 1 or intervals[0] < THERMO_PRINT.get(result.size_replicate, 1):
        failures.append("missing or invalid Benchmark thermo_print (cannot decrease size default)")
    else:
        result.thermo_print = intervals[0]
        expected_steps = result.thermo_print * 10
        if int(nsteps) != expected_steps:
            failures.append(f"expected {expected_steps} steps, found {nsteps}")
    if not math.isfinite(float(loop_time)) or float(loop_time) <= 0:
        failures.append("invalid loop time")
    if result.size_replicate in REPLICATE_TO_SIZE:
        expected_atoms = BASE_ATOMS * result.size_replicate ** 3
        if result.natoms != expected_atoms:
            failures.append(f"expected {expected_atoms} atoms, found {natoms}")

    summaries = [m for line in lines if (m := CPU_DETAILS_RE.search(line))]
    if len(summaries) != 1:
        failures.append("expected one CPU use/MPI tasks summary")
    else:
        cpu, tasks, threads = summaries[0].groups()
        result.cpu_usage_percent = float(cpu)
        result.mpi_tasks, result.omp_threads = int(tasks), int(threads)
        if (not math.isfinite(float(cpu)) or float(cpu) < 0
                or int(tasks) < 1 or int(threads) < 1):
            failures.append("invalid CPU/MPI/OpenMP summary")
        if int(loop_procs) != int(tasks) * int(threads):
            failures.append("loop processor count differs from MPI tasks x OpenMP threads")

    start = headers[0]
    if start >= loop_index:
        failures.append("thermo block does not precede loop summary")
        return failures
    columns = lines[start].split()
    if columns != ["Step", "Temp", "KinEng", "PotEng", "Pxx", "Pyy", "Pzz", "TotEng"]:
        failures.append("thermo header differs from the benchmark input")
        return failures
    records = []
    for line in lines[start + 1:loop_index]:
        fields = line.split()
        if not fields or not re.fullmatch(r"[-+]?\d+", fields[0]):
            continue  # warning/timing messages are checked independently
        try:
            values = [float(value) for value in fields]
        except ValueError:
            failures.append("malformed thermo row")
            continue
        if len(values) != len(columns) or not all(math.isfinite(v) for v in values):
            failures.append("non-finite or malformed thermo row")
            continue
        records.append(dict(zip(columns, values)))
    if expected_steps is not None:
        expected = list(range(0, expected_steps + 1, result.thermo_print))
        if [row["Step"] for row in records] != expected:
            failures.append("thermo steps do not match thermo_print and total_step")
    if not records:
        return failures

    boxes = [m for line in lines[:start] if (m := BOX_RE.search(line))]
    volume = None
    if boxes:
        lo, hi = ([float(x) for x in group.split()] for group in boxes[-1].groups())
        if len(lo) == len(hi) == 3:
            lengths = [b-a for a, b in zip(lo, hi)]
            if all(math.isfinite(x) and x > 0 for x in lengths):
                volume = math.prod(lengths)
    if volume is None or not math.isfinite(volume) or volume <= 0:
        failures.append("valid cell volume not found")
        return failures
    if result.size_replicate in REPLICATE_TO_SIZE:
        scale = result.size_replicate ** 3
        if not math.isclose(volume, BASE_VOLUME * scale, rel_tol=1e-6):
            failures.append("cell volume differs from the supplied replicated system")
    densities = [row["TotEng"] / volume for row in records]
    result.energy_density = densities[-1]
    result.energy_drift = max(abs(value - densities[0]) for value in densities)
    if not all(math.isfinite(value) for value in densities):
        failures.append("non-finite energy density")
    else:
        if abs(result.energy_density - ENERGY_DENSITY_REF) > FINAL_ENERGY_DENSITY_TOL:
            failures.append("final E/V differs from reference")
        if result.energy_drift > ENERGY_DENSITY_CHANGE_TOL:
            failures.append(f"maximum energy-density change > {ENERGY_DENSITY_CHANGE_TOL:.3e}")
    return failures


TIMESTEPS_RE = re.compile(rf"({FLOAT})\s+timesteps/s")
ATOM_RATE_RE = re.compile(rf"({FLOAT})\s+([MG])atom-step/s")


def parse_performance(lines: list[str]) -> tuple[float | None, float | None]:
    """Read printed performance rates, normalizing throughput to Matom-step/s."""
    timesteps_per_s = None
    matom_steps_per_s = None
    for line in lines:
        if line.startswith("Performance:"):
            match = TIMESTEPS_RE.search(line)
            if match:
                timesteps_per_s = float(match.group(1))
            match = ATOM_RATE_RE.search(line)
            if match:
                scale = 1000.0 if match.group(2) == "G" else 1.0
                matom_steps_per_s = float(match.group(1)) * scale
    return timesteps_per_s, matom_steps_per_s


# ----------------------------------------------------------------------
# Analyze one run
# ----------------------------------------------------------------------

BENCHMARK_SIZE_RE = re.compile(r"^Benchmark size_replicate\s*=\s*(\d+)\s*$")


def parse_benchmark_size(lines: list[str]) -> int:
    """Require exactly one replication metadata line from the current input."""
    values = [int(match.group(1)) for line in lines
              if (match := BENCHMARK_SIZE_RE.match(line))]
    if len(values) != 1:
        raise ValueError("expected one Benchmark size_replicate line")
    return values[0]


def analyze_run(logfile: Path) -> RunSummary:
    # Paths identify runs only; metadata comes exclusively from file contents.
    result = RunSummary(
        name=str(logfile),
        size="",
        mpi_tasks=None,
        status="FAIL",
    )
    failures = []
    try:
        lines = logfile.read_text().splitlines()
        result.size_replicate = parse_benchmark_size(lines)
        result.size = REPLICATE_TO_SIZE.get(result.size_replicate, "")
        failures.extend(validate_workload(lines, result))
        (
            result.timesteps_per_s,
            result.matom_steps_per_s,
        ) = parse_performance(lines)
        if result.timesteps_per_s is None:
            failures.append("timesteps/s missing")
        for value in (result.timesteps_per_s, result.matom_steps_per_s):
            if value is not None and (not math.isfinite(value) or value <= 0):
                failures.append("non-finite or nonpositive performance value")
    except (OSError, UnicodeError, ValueError) as exc:
        failures.append(str(exc))

    result.status = "FAIL" if failures else "PASS"
    result.message = "; ".join(failures)
    if failures:
        # Retain the failure reason/energy diagnostics, but ignore failed timings.
        result.nsteps = None
        result.loop_time_s = None
        result.timesteps_per_s = None
        result.matom_steps_per_s = None
    return result


# ----------------------------------------------------------------------
# Formatting
# ----------------------------------------------------------------------

def fmt(value, spec):
    if value is None:
        return ""
    return format(value, spec)


def main(paths: list[str]) -> int:
    results = [analyze_run(Path(path)) for path in paths]

    # Small -> medium -> large, then increasing logged MPI task count.
    # Missing sizes/counts sort last; CPU/GPU type is not inferred.
    results.sort(
        key=lambda r: (
            SIZE_ORDER.get(r.size, 999),
            r.mpi_tasks if r.mpi_tasks is not None else float("inf"),
            r.name,
        )
    )
    name_width = max([9] + [len(r.name) for r in results])
    print(
        f"{'Benchmark':<{name_width}}"
        f" {'Size':<7}"
        f"{'Replicate':>10}"
        f"{'MPITasks':>9}"
        f"{'Nsteps':>8}"
        f"{'Loop(s)':>11}"
        f"{'%CPUusage':>11}"
        f"{'step/s':>11}"
        f"{'s/step':>11}"
        f"{'Matom-step/s':>15}"
        f"{'Final_E/V':>13}"
        f"{'Max_dE/V':>13}"
        f"{'Status':>8}"
        f"  Note"
    )
    for r in results:
        print(
            f"{r.name:<{name_width}}"
            f" {r.size.capitalize():<7}"
            f"{fmt(r.size_replicate, 'd'):>10}"
            f"{fmt(r.mpi_tasks, 'd'):>9}"
            f"{fmt(r.nsteps, 'd'):>8}"
            f"{fmt(r.loop_time_s, '.3f'):>11}"
            f"{fmt(r.cpu_usage_percent, '.1f'):>11}"
            f"{fmt(r.timesteps_per_s, '.3f'):>11}"
            f"{fmt(r.s_per_timestep, '.5f'):>11}"
            f"{fmt(r.matom_steps_per_s, '.3f'):>15}"
            f"{fmt(r.energy_density, '.6f'):>13}"
            f"{fmt(r.energy_drift, '.2e'):>13}"
            f"{r.status:>8}"
            f"  {r.message}"
        )
    print()
    return int(any(r.status == "FAIL" for r in results))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(
            "Usage: python 3-collect-and-validate-results.py "
            "path/to/run1.out path/to/run2.out ..."
        )
        raise SystemExit(1)
    raise SystemExit(main(sys.argv[1:]))

