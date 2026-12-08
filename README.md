# [DRAFT] ESIF-HPC-4 Benchmark Suite 

Contains benchmarks to be run for NLR's ESIF-HPC-4 procurement.

The purpose of this draft release is so that we can make our benchmarking plans transparent to all vendors ahead of the RFP release. Our hope is that this early draft release will give vendors additional time to work with our team on the benchmarks, especially as we have a few "in-house" codes represented in the suite that may be unfamiliar to vendors.

This early draft release does not represent or guarantee any final form of the suite.

Important Notes:
- This is an in-progress draft release.
	- Different benchmarks in the suite are at various states of "in-progress"
	- Most benchmarks do not have finalized inputs or run requirements
- Please see the [Planned Changes](#planned-changes) section of this README for changes that we are planning to make/are in development, but have not yet integrated into this repo.
- The official version of the benchmark suite will be provided with the RFP.
- Until the official release, we may add or subtract benchmarks, change run requirements, etc.

## Benchmark classifications and general information

- Application-level benchmarks are divided into "Class A" and "Class B". 
	- "Class A" - Benchmarks for which one input configuration will be included in the benchmarking throughput metric, and should be returned as part of the RFP Benchmark Response.
	- "Class B" - Class B benchmarks are not included in the benchmarking throughput metric and are intended to ensure baseline functionality and software readiness of specific workloads on the offered machine. The functionality of Class B benchmarks must be demonstrated during system acceptance. Benchmark results for Class B benchmarks may be optionally returned as part of the RFP Benchmark Response.
 - In the case that only “Accelerated” nodes are offered: CPU-only results do not need to be returned for any application benchmark that can execute “as-is” on accelerated hardware. For benchmarks for which “as-is” benchmark configurations do not support acceleration (WRF, Sienna; however, see note on Class A vs Class B above), these benchmarks should be executed on the CPU cores of the accelerated nodes. Microbenchmarks with requested “CPU-only” configurations should also be executed on the CPU cores of the accelerated nodes.
 - In the case that both CPU-only and accelerated nodes are offered (including via co-scheduled logical partitioning): CPU results must be returned for the VASP and LAMMPS application benchmarks. Accelerated results must be returned for VASP, LAMMPS, and DeepCAM. All microbenchmarks must have results returned for both CPU and accelerated nodes, and CPU configurations need not be executed on the CPU cores of the accelerated nodes. Class B benchmarks may be optionally provided as part of the benchmark response, with a preference towards results shown on accelerated hardware when possible (BerkeleyGW, Kynema-SGF) and on CPU otherwise (Sienna, WRF).

**"Class A" Applications:**

- [VASP](https://github.com/NREL/ESIFHPC4/tree/main/VASP)
- [MLPerf-DeepCAM](https://github.com/NREL/ESIFHPC4/tree/main/AI-ML/app-level-benchmark)
- [LAMMPS](https://github.com/NREL/ESIFHPC4/tree/main/LAMMPS)


**"Class B" Applications:**

- [Sienna](https://github.com/NREL/ESIFHPC4/tree/main/Sienna-Ops)
- [Kynema-SGF](https://github.com/NREL/ESIFHPC4/tree/main/Kynema-SGF)
- [BerkeleyGW](https://github.com/NREL/ESIFHPC4/tree/main/BerkeleyGW)
- [WRF](https://github.com/NREL/ESIFHPC4/tree/main/WRF)

**Microbenchmarks:**

- [OSU](https://github.com/NREL/ESIFHPC4/tree/main/OSU)
- [HPL](https://github.com/NREL/ESIFHPC4/tree/main/HPL)
- [Stream](https://github.com/NREL/ESIFHPC4/tree/main/stream)
- [IOR](https://github.com/NREL/ESIFHPC4/tree/main/IOR)
- [mdtest](https://github.com/NREL/ESIFHPC4/tree/main/mdtest)
- [GPU-GPU collective](https://github.com/NREL/ESIFHPC4/tree/main/AI-ML/microbenchmark)
- FIO*

\* benchmark still in early development; not yet in repo.

## Draft definitions for baseline(as-is), ported, and optimized runs

We have established the following draft definitions for baseline, ported, and optimized runs. These broad "run rules" will apply to all benchmarks, with any exceptions noted in the corresponding benchmark's README. Runs will be categorized according to the following three (draft) categories:
- Baseline (as-is): no code modifications permitted. Library substitutions permitted if these libraries will be available to us at the time of machine arrival. Changes to compilation options generally permitted (some edge cases exist. For example, stream’s compilation option to use custom functions in place of the ones in the stream source would not be allowed) 
- Ported: only source code modifications necessary to port the code to the new architecture are permitted, in addition to allowed baseline changes. This would include addition or modification of directives or pragmas, and/or replacement of existing architecture-specific language constructs (e.g., CUDA <-> HIP) with another well-documented language or interface. Ported should not be reported without baseline, unless baseline is not possible. Changes must be minimal and reproducible. 
- Optimized: in addition to what is allowed for baseline and ported, additional source code changes are permitted under the condition that these changes are made available in a maintainable form by the time of machine arrival. For each benchmark, newer versions of the benchmark source code may be used if these versions are publicly available at the time of machine arrival. Using surrogate models is not permitted. Floating point precision-related optimizations are not allowed unless specifically stated otherwise in the corresponding benchmark README.md.

- A baseline result is required whenever possible. A ported result may be provided in place of a baseline result if the baseline result is not possible. Ported in addition to baseline is optional and optimized is fully optional. 

## Planned Changes
We have planned/upcoming changes to the suite that have not yet been integrated but are currently in development. We list any major not-yet-integrated changes here. Please note that this list is subject to change, and we make no guarantee that these changes are reflected in the finalized benchmark suite.

- A ReaxFF input set will be added to the LAMMPS benchmark.

## Changelog

### Dec 8, 2026
- Updated Class A/Class B application definitions.
- Changed benchmark tables to benchmark lists.

### Oct 19, 2026

- Minor changes to Kynema-SGF, BerkeleyGW, and WRF to clarify run rules and results.

### May 13, 2026
- Updated Sienna benchmark, reducing the number of functionality runs and updating run instructions.
- Updated OSU benchmark with an additional bandwidth-related test.

### May 5, 2026
- Changed naming of Kynema-SGF in the Class B benchmarks table and updated corresponding benchmark repo. Please note that the benchmark contents have not changed, but that the code itself was recently re-named.

### Feb 13, 2026
- Modified VASP Bench1 benchmark by reducing the k-point grid size

### Feb 11, 2026
- Updated the definitions of "Class A" and "Class B", and moved Kynema-SGF and BerkeleyGW from Class A to Class B.
- Added planned change info for VASP Bench1

### December 10, 2025
- Better clarified that most application benchmarks now request results for one of CPU-only or accelerated nodes, rather than both, though both may be optionally provided.

### December 8, 2025
- VASP: Bench 1 will now focus only on the HSE calculation (removing the GGA and GW components), with the supercell increased from 16 atoms to 128 atoms. Bench 2 will be a vasp_gam single-kpoint GGA calculation with 1149 atoms, increased from 519 atoms.

### December 5, 2025
- Changed the AI application-level benchmark from MLPerf's 3DUnet to MLPerf's DeepCAM benchmark.
- Removed the AceCAST/GPU portion of WRF, along with any requests for simultaneous/concurrent runs on test hardware.
- Removed 12 km input case from WRF
- Overhauled Kynema-SGF benchmark, simplifying and clarifying build instructions, inputs, and run requirements, and removed any requests for simultaneous/concurrent runs on test hardware for Kynema-SGF
- Added "extra large" size input to LAMMPS that should better utilize future hardware; removed any requirement to run "small" and "large" LAMMPS input sizes.

### September 22, 2025
- Removed HPGMG from the suite
- Added "planned changes" section to README
- Added draft definitions for baseline/ported/optimized runs to README

### July 29, 2025
- Removed Q-Chem from the suite
- Moved BerkeleyGW from "Class B" to "Class A"

