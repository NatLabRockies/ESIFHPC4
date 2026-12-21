# DeepCAM: "Scientific Deep Learning" Workload

## Purpose and Description

The purpose of this benchmark is to capture a data-heavy deep learning workload that has similar computational bottlenecks faced by researchers at NLR. As such, we employ a [DeepCAM model training benchmark based on the implementation from MLCommons](https://github.com/mlcommons/hpc_results_v3.0), which segments images representing long-term weather data from a large number of relatively small files. Since NLR's current flagship HPC system, Kestrel, uses [NVIDIA accelerator hardware](https://www.nlr.gov/hpc/kestrel-system-configuration), note that our reference implementation is adapted from the NVIDIA submission to [MLCommons HPC Results v3.0](https://github.com/mlcommons/hpc_results_v3.0/tree/main/NVIDIA/benchmarks/deepcam/implementations/pytorch). Although the ESIF-HPC-4 benchmark for DeepCAM is inspired by MLCommons, we distinguish our specific run rules from those required by MLPerf submissions as detailed below. **This benchmark is not subject to the requirement of committing any code changes upstream that the Offeror may implement for an [*optimized* submission](#optimized-submissions) as specified in Section 6.i.ii of the ESIF-HPC-4 General Benchmark Instructions**. *Optimized* submissions of DeepCAM are still required to include the code changes for internal ESIF-HPC-4 team review.

## How to build

### Step 1: PyTorch environment

Offerors are welcome to install PyTorch and the dependencies for DeepCAM into any reproducible environment (e.g., Python/conda virtual environments, containers, etc.). The instructions here describe a typical approach installing Python 3.12 within a baremetal `conda` environment as an example, but NLR does not require a specific type of environment management tool to satisfy the run rules for this benchmark.

First, create a conda environment:

```
ENV_NAME=./deepcam-env
ml mamba
mamba create -y \
    --prefix $ENV_NAME \
    python=3.12
```

Next, activate the environment and choose **one** of the following approaches based on your hardware configuration to install PyTorch into your environment (taken from the [PyTorch documentation](https://pytorch.org/get-started/locally/)). If CUDA or ROCm versions of PyTorch are targeted, the appropriate GPU software environment should also be made available. **Note: although specific versions are listed in the `--index-url` as examples, we do not require any particular version of PyTorch or its dependencies to satisfy this benchmark.**

```
# Activate environment
conda activate $ENV_NAME

# Approach 1: NVIDIA CUDA-compatible torch
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu130

# Approach 2: AMD ROCm-compatible torch
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/rocm6.3

# Approach 3: Intel XPU-compatible torch
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/xpu

# Approach 4: CPU-only torch
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
```

*Any version of PyTorch that might be optimized for a targeted hardware architecture that is not mentioned above is acceptable for this benchmark, as long as the distribution is widely available and can run on any system hosting the hardware in question.*

### Step 2: DeepCAM

Install the DeepCAM Python package dependencies from pip and/or conda inside the PyTorch environment from step 1. For an example, see the Slurm script [`prep-env-kestrel.sh`](prep-env-kestrel.sh) for reference instructions on how we created the appropriate PyTorch environment to run the DeepCAM benchmark. Note that on Kestrel, we created the DeepCAM environment by inheriting a version of PyTorch we compile and maintain as a loadable module that is configured to work with a version of NCCL that can leverage the HPE Slingshot network rather than using a precompiled version from pip. This step may not be necessary depending on the Offeror's hardware and network configuration.

Other than the `io_helpers` package, the training scripts for DeepCAM do not require any special installation once the above environment is created. For convenience, this repository contains a modified version of [the NVIDIA submission to MLCommons HPC Results v3.0](https://github.com/mlcommons/hpc_results_v3.0/tree/main/NVIDIA/benchmarks/deepcam/implementations/pytorch) (in `deepcam-mlcommons-hpcv3/`) to enable DeepCAM to run with newer versions (>=2.3.0) of PyTorch (specifically, by updating the calls to `MultiStepLRWarmup` and `CosineAnnealingLRWarmup` in `schedulers.py` to reflect the newer API). Training scripts for DeepCAM submissions must be either forked from a [DeepCAM model training implementation hosted by MLCommons HPC Results v3.0](https://github.com/mlcommons/hpc_results_v3.0/tree/main) or obtained from the `deepcam-mlcommons-hpcv3` folder in this repository. As demonstrated in [`prep-env-kestrel.sh`](prep-env-kestrel.sh), the `io_helpers` package can also be installed from the submitted NVIDIA implementation folder.

Note: The specific packages mentioned in [`prep-env-kestrel.sh`](prep-env-kestrel.sh) may change depending on the type of accelerator being tested. As per our [general as-is run rules](../../README.md#draft-definitions-for-baselineas-is-ported-and-optimized-runs), the Offeror may freely substitute publicly available packages/libraries (and their subsequent calls in the training code itself) as necessary for as-is submissions.

### Step 3: Download and preprocess training data

Input training data can be downloaded via Globus using the [endpoint linked here](https://app.globus.org/file-manager?origin_id=0b226e2c-4de0-11ea-971a-021304b0cca7&origin_path=%2F). Note that the training data requires roughly 10TB of storage and contains HDF5-formatted files for training, validation, and test splits. Instructions for installing a Globus Connect Personal endpoint can be found [here](https://docs.globus.org/globus-connect-personal/install/linux/).

Before training can occur, offerors must convert the HDF5-formatted input data into numpy format, following guidance from MLCommons HPC Results v3.0. Please see [`preprocess-deepcam-data.sh`](./preprocess-deepcam-data.sh) for instructions on how to preprocess the input data accordingly.

## Run Definitions and Requirements

## How to run

Once the training dataset has been prepared and the PyTorch environment has been set up, offerors may adapt from [`run_and_time_kestrel.sh`](./run_and_time_kestrel.sh) as an example for how to run the model. We require that offerors scale this benchmark across multiple nodes while using all available accelerators per node (see the [Run Rules](#run-rules) section for more information).

## Run Rules

There are three types of submissions possible for this benchmark: *as-is*, *ported*, and *optimized*. Please see the ESIFHPC4 repo's [top-level README](../../README.md#draft-definitions-for-as-isas-is-ported-and-optimized-runs) for the constraints associated with each type of submission.

The ESIF-HPC-4 DeepCAM benchmark encompasses **two** types of scenarios:

- **Scenario 1.** The *local* (i.e., per-device) batch size is fixed to `16`. In this scenario, the reported metric is the average time required per training step over 3 epochs. "Weak scaling" is intended to be measured in this scenario; this test should span *N*, *4N*, and *8N* nodes (in which *N* may equal 1) accordingly. We ask for 3 replicates to be run for each node size on the test system, for a total of 9 runs. Model convergence is **not** required in Scenario 1. This scenario requires enabling verbose, per-step logging via the environment variable `LOGGING_FREQUENCY` - see [below](#as-is-scenario-1).
- **Scenario 2.** The *global* batch size is fixed to `256`, with no specific requirement on the local batch size accordingly. In this scenario, the reported metric is the time required to reach an evaluation accuracy of 82%. [Relevant hyperparameters](#common-training-variables) are fixed to ensure convergence at this global batch size (generally within 9 epochs). This test should span *M* and *2M* nodes (in which *M* may equal 1; *N* and *M* may vary between Scenario 1 and Scenario 2). We ask for 3 replicates for each size of run on the test system, for a total of 6 runs. **Results from Scenario 2 are what will be considered as part of the overall throughput metric.**

**Summary of tests**

| Scenario | Number of nodes | Number of replicates |
| :---     | :---            | :---                 |
| 1        | *N*             | 3                    |
| 1        | *4N*            | 3                    |
| 1        | *8N*            | 3                    |
| 2        | *M*             | 3                    |
| 2        | *2M*            | 3                    |

For convenience, we provide configuration file templates for Scenario 1 ([`config_scenario1.sh`](./config_scenario1.sh)) and Scenario 2 ([`config_scenario2.sh`](./config_scenario2.sh)). Environment variables that are either allowed to be freely changed or are required to be fixed for an [*as-is* submission](#as-is-submissions) are grouped accordingly in each file.

To run the DeepCAM benchmark, modify the provided [`run_and_time_kestrel.sh`](./run_and_time_kestrel.sh) script and the appropriate config file based on the guidance below. Lines under `# Load DeepCAM environment` will need to be modified to reflect the offeror's specific DeepCAM environment setup. Further, note that the appropriate config file will have to be sourced based on the scenario intended to be run. Note that this script assumes access to a Slurm scheduler and is launched as a job via **sbatch -N <number_of_nodes> [submit_kestrel.sh](./submit_kestrel.sh)**. *If an alternative job scheduler is instead preferred, offerors are welcome to modify the launcher line `srun --overlap -u -N ${SLURM_NNODES} -n ${SLURM_NTASKS} -c ${SLURM_CPUS_PER_TASK} --cpu_bind=cores --gres=gpu:${SLURM_GPUS_ON_NODE}` as needed.*

### As-is submissions

For *as-is* submissions, please use the following default runtime parameters set in [`config_scenario1.sh`](./config_scenario1.sh) or [`config_scenario2.sh`](./config_scenario2.sh) (see above), which is what we deploy on Kestrel. You will need to set the variables marked under the `# user inputs` sections appropriately (e.g., input/output locations for the run). 

Using additional Python packages (i.e., anything other than what is required for PyTorch and the DeepCAM training scripts) is *not* allowed for as-is submissions. Only variables included in the block labeled with a comment containing "`Start of Variables that CAN be modified`" in [`config_common.sh`](./config_common.sh), [`config_scenario1.sh`](./config_scenario1.sh), or [`config_scenario2.sh`](./config_scenario2.sh) may be modified for as-is submissions.

#### As-is Scenario 1

The following environment variables set in [`config_scenario1.sh`](./config_scenario1.sh) **can** be freely modified as necessary for *as-is* Scenario 1 submissions:

| Variable           | Description                              | Default Kestrel value  |
| :--                | :--                                      | :--                    |
| `STAGE_DIR_PREFIX` | Stages input training data to this directory (e.g., one on a faster filesystem or local node NVMe). If this variable is not set, then data staging does not occur (default). It is **strongly** recommended that this variable is set. | `/tmp/scratch/$SLURM_JOB_ID` (local NVMe) |
| `WIREUP_METHOD`    | Method for distributed process communication. Options are 'nccl-slurm' (default), 'nccl-openmpi', 'nccl-file', 'mpi', or 'dummy'. | `nccl-slurm` |
| `DGXNGPU`          | Number of accelerators per node.         | `4`                    |
| `MAX_THREADS`      | Number of data loading threads per node. | `4`                    |
| `USE_MMAP`         | Whether to enable (`1`) or disable (`0`) the use of `mmap` to map `.npy` files into virtual memory during training. Optimal when staging training data to DRAM via `STAGE_DIR_PREFIX` (e.g., `/dev/shm`). | `0` |
| `USE_ODIRECT`      | Whether to enable (`1`) or disable (`0`) the use of `O_DIRECT` to bypass the kernel page cache when reading `.npy` files into virtual memory during training. Optimal when staging training data to node-local NVMe drives via `STAGE_DIR_PREFIX`. | `0` |
| `ADDITIONAL_ARGS`  | Additional DeepCAM arguments. Arguments other than the defaults cannot be added, but they can be removed as desired. | `--disable_tuning --enable_graph --disable_comm_overlap` |


The following environment variables set in [`config_scenario1.sh`](./config_scenario1.sh) **must be set** for *as-is* **Scenario 1** submissions:

| Variable                 | Description                                                         | Required value           |
| :--                      | :--                                                                 | :--                      |
| `LOGGING_FREQUENCY`      | Whether to gather logs per-step (`1`) or per-epoch (`0`)            | `1`                      |
| `MAX_EPOCHS`             | Number of epochs at which training ends, regardless of convergence. | `3`                      |
| `LOCAL_BATCH_SIZE`       | Per-accelerator batch size                                          | `16`                     |

#### As-is Scenario 2

The following environment variables set in [`config_scenario2.sh`](./config_scenario2.sh) **can** be freely modified as necessary for *as-is* Scenario 2 submissions:

| Variable           | Description                              | Default Kestrel value  |
| :--                | :--                                      | :--                    |
| `STAGE_DIR_PREFIX` | Stages input training data to this directory (e.g., one on a faster filesystem or local node NVMe). If this variable is not set, then data staging does not occur (default). It is **strongly** recommended that this variable is set. | `/tmp/scratch/$SLURM_JOB_ID` (local NVMe) |
| `USE_MMAP`         | Whether to enable (`1`) or disable (`0`) the use of `mmap` to map `.npy` files into virtual memory during training. Optimal when staging training data to DRAM via `STAGE_DIR_PREFIX`. | `0` |
| `USE_ODIRECT`      | Whether to enable (`1`) or disable (`0`) the use of `O_DIRECT` to bypass the kernel page cache when reading `.npy` files into virtual memory during training. Optimal when staging training data to node-local NVMe drives via `STAGE_DIR_PREFIX`. | `0` |
| `WIREUP_METHOD`    | Method for distributed process communication. Options are 'nccl-slurm' (default), 'nccl-openmpi', 'nccl-file', 'mpi', or 'dummy' | `nccl-slurm` |
| `DGXNGPU`          | Number of accelerators per node          | `4`                    |
| `MAX_THREADS`      | Number of data loading threads per node  | `4`                    |
| `LOCAL_BATCH_SIZE` | Per-accelerator batch size               | Depends on number of GPUs used (`DGXNGPU`\*`Number of nodes`\*`LOCAL_BATCH_SIZE` must equal `256`). |
| `ADDITIONAL_ARGS`  | Additional DeepCAM arguments. Arguments other than the defaults cannot be added, but they can be removed as desired. | `--disable_tuning --enable_graph --disable_comm_overlap` |


The following environment variables set in [`config_scenario2.sh`](./config_scenario2.sh) **must be set** for *as-is* Scenario 2 submissions:

| Variable                 | Description                                                         | Required value           |
| :--                      | :--                                                                 | :--                      |
| `LOGGING_FREQUENCY`      | Whether to gather logs per-step (`1`) or per-epoch (`0`)            | `0`                      |
| `MAX_EPOCHS`             | Number of epochs at which training ends, regardless of convergence. | `50`                     | 

### Ported submissions

For *ported* submissions, the *as-is* parameters must be used, though training code modifications necessary to port the code to a new/different device architecture are also permitted. **This includes replacing any vendor-specific package/library imports and calls in the training code.** As described in the repository's [top-level README](../../README.md#draft-definitions-for-as-isas-is-ported-and-optimized-runs), *ported* submissions should not be reported without *as-is*, unless *as-is* is not possible.

### Optimized submissions

#### Optimized Scenario 1

*Optimized* submissions are encouraged (though optional) as part of Scenario 1. In an *optimized* Scenario 1 submission, the code itself is allowed to be modified to best optimize performance and demonstrate hardware capabilities. Offerors are also welcome to increase the `LOCAL_BATCH_SIZE` as part of an *optimized* Scenario 1 run. We require that any of these changes are reported and reproduceable. **Note that only results from Scenario 2 will be considered for the overall throughput metric.**

The following environment variables set in [`config_scenario1.sh`](./config_scenario1.sh) **can** be freely modified as necessary for *optimized* Scenario 1 submissions:

| Variable           | Description                              | Default Kestrel value  |
| :--                | :--                                      | :--                    |
| `STAGE_DIR_PREFIX` | Stages input training data to this directory (e.g., one on a faster filesystem or local node NVMe). If this variable is not set, then data staging does not occur (default). It is **strongly** recommended that this variable is set. | `/tmp/scratch/$SLURM_JOB_ID` (local NVMe) |
| `USE_MMAP`         | Whether to enable (`1`) or disable (`0`) the use of `mmap` to map `.npy` files into virtual memory during training. Optimal when staging training data to DRAM via `STAGE_DIR_PREFIX`. | `0` |
| `USE_ODIRECT`      | Whether to enable (`1`) or disable (`0`) the use of `O_DIRECT` to bypass the kernel page cache when reading `.npy` files into virtual memory during training. Optimal when staging training data to node-local NVMe drives via `STAGE_DIR_PREFIX`. | `0` |
| `WIREUP_METHOD`    | Method for distributed process communication. Options are 'nccl-slurm' (default), 'nccl-openmpi', 'nccl-file', 'mpi', or 'dummy' | `nccl-slurm` |
| `DGXNGPU`          | Number of accelerators per node          | `4`                    |
| `MAX_THREADS`      | Number of data loading threads per node  | `4`                    |
| `LOCAL_BATCH_SIZE` | Per-accelerator batch size               | `16`                   |
| `ADDITIONAL_ARGS`  | Additional DeepCAM arguments. Arguments other than the defaults cannot be added, but they can be removed as desired. | `--disable_tuning --enable_graph --disable_comm_overlap` |

The following environment variables set in [`config_scenario1.sh`](./config_scenario1.sh) **must be set** for *optimized* **Scenario 1** submissions:

| Variable                 | Description                                                         | Required value           |
| :--                      | :--                                                                 | :--                      |
| `LOGGING_FREQUENCY`      | Whether to gather logs per-step (`1`) or per-epoch (`0`)            | `1`                      |
| `MAX_EPOCHS`             | Number of epochs at which training ends, regardless of convergence. | `3`                      |

#### Optimized Scenario 2

*Optimized* submissions are encouraged (though optional) as part of Scenario 2. For *optimized* Scenario 2 submissions, the required parameters used for [*as-is* Scenario 2 submissions](#as-is-scenario-2), all other parameters other than `LOGGING_FREQUENCY` and `MAX_EPOCHS` (refer to [`config_scenario2.sh`](./config_scenario2.sh)), and the training code itself are allowed to be modified to best optimize performance and demonstrate hardware capabilities. We require that any of these changes are reported and reproduceable. **Note that only results from Scenario 2 will be considered for the overall throughput metric.**

### Common training variables

For transparency, we report the following hyperparameters that control the training process here. These variables **cannot** be modified as part of any valid submission, and can be found near the top of [config_common.sh](./config_common.sh).

| Variable                 | Description                                                         | Required value           |
| :--                      | :--                                                                 | :--                      |
| `START_LR`               | Starting learning rate                                              | `0.002`                  |
| `LR_SCHEDULE_TYPE`       | Learning rate scheduler type                                        | `multistep`              |
| `LR_MILESTONES`          | Training milestone at which to modify LR (for multistep scheduler)  | `4096`                   |
| `LR_WARMUP_STEPS`        | Number of LR warmup steps                                           | `0`                      |
| `OPTIMIZER`              | Learning rate optimizer                                             | `MixedPrecisionLAMB`     |
| `WEIGHT_DECAY`           | Strength of L2 regularization                                       | `0.01`                   |

### General benchmark recommendations

- **Pre-stage training data**: Although it is not required, offerors may set `STAGE_DIR_PREFIX` to a filesystem location that does not introduce network contention for I/O operations (such as local NVMes) for both *as-is/ported* and *optimized* submissions. When compared to reading training data from a shared filesystem, this may result in performance improvements without modifying any other part of the workflow.
    - **Modify data loader behavior**: Two shell variables (`USE_MMAP` and `USE_ODIRECT`) control how the DeepCAM data loader interacts with the filesystem used to host the training data. If `STAGE_DIR_PREFIX` is set to a location representing DRAM, it is recommended to set `export USE_MMAP=1`. Alternatively, if `STAGE_DIR_PREFIX` is set to use block devices such as NVMe, `export USE_ODIRECT=1` is instead suggested. If a shared filesystem (e.g., Lustre) hosts the training data, both of these variables should be set to `0` in most cases for best performance. 
- **Port alternative data loaders**: For *ported* submissions that are unable to use CUDA, offerors are encouraged to modify and/or add to the training code (e.g., [here](./deepcam-mlcommons-hpcv3/src/deepCam/data)) to enable the use of accelerator-specific data loader libraries.
- **Tune "additional DeepCAM arguments"**: The `ADDITIONAL_ARGS` variable (found in the scenario-specific config files) sets `--disable_tuning --enable_graph --disable_comm_overlap` by default. Although more variables cannot be added to this list, these may be removed as desired for all submission types.
- **Avoid tiny local batches**: It can be difficult to reliably converge the model to 82% accuracy as part of Scenario 2 when `LOCAL_BATCH_SIZE=1`. When possible, the smallest `LOCAL_BATCH_SIZE` should equal `2`. 

## Benchmark test results to report and files to return

We request the raw runtime logs for each training run in Scenario 1 and Scenario 2, in addition to the summarized tables in the following sections. 

### Convenience wrapper script to generate output tables

Please follow the [README.md in the `log-parser` folder](./log-parser/README.md) for instructions on how to validate a given benchmark run and produce an output table described below (in CSV format).

### Reference result output tables

We provide reference data from running DeepCAM on Kestrel for each Training Scenario. For transparency, we report two sets of results at each job size for Scenario 1: one that pre-stages training data to local NVMe (`Data staged = True`) and a set that does not (`Data staged = False`). It is **not** required for benchmark submissions to include both sets of data.

#### Scenario 1 submissions

Noting the median time required per training step (in seconds) across 3 epochs satisfies this submission. This time should **solely** reflect the time spent during training itself. In other words, this excludes the time required for model initiation and the time spent staging data to local storage for faster I/O. 

For each run following Scenario 1 rules, we request the following information in the table below using Kestrel reference data as an example: 

| System    | Run Type  | Test | Nodes used | Accelerators per node | Total Accelerators | Local Batch Size | Data staged     | Median time per training step (seconds)  |
| :---      | :---      | :---     | :---       | :---                  | :---               | :---             | :---            | :---                                     |
| reference | as-is | Scenario 1 | 1  | 4 | 4  | 16 | False | 1.586 |
| reference | as-is | Scenario 1 | 1  | 4 | 4  | 16 | False | 1.301 |
| reference | as-is | Scenario 1 | 1  | 4 | 4  | 16 | False | 1.302 |
| reference | as-is | Scenario 1 | 1  | 4 | 4  | 16 | True  | 0.532 |
| reference | as-is | Scenario 1 | 1  | 4 | 4  | 16 | True  | 0.530 |
| reference | as-is | Scenario 1 | 1  | 4 | 4  | 16 | True  | 0.525 |
| reference | as-is | Scenario 1 | 4  | 4 | 16 | 16 | False | 1.430 |
| reference | as-is | Scenario 1 | 4  | 4 | 16 | 16 | False | 1.376 |
| reference | as-is | Scenario 1 | 4  | 4 | 16 | 16 | False | 1.377 |
| reference | as-is | Scenario 1 | 4  | 4 | 16 | 16 | True  | 0.590 |
| reference | as-is | Scenario 1 | 4  | 4 | 16 | 16 | True  | 0.579 |
| reference | as-is | Scenario 1 | 4  | 4 | 16 | 16 | True  | 0.574 |
| reference | as-is | Scenario 1 | 8  | 4 | 32 | 16 | False | 1.578 |
| reference | as-is | Scenario 1 | 8  | 4 | 32 | 16 | False | 1.528 |
| reference | as-is | Scenario 1 | 8  | 4 | 32 | 16 | False | 1.527 |
| reference | as-is | Scenario 1 | 8  | 4 | 32 | 16 | True  | 0.590 |
| reference | as-is | Scenario 1 | 8  | 4 | 32 | 16 | True  | 0.657 |
| reference | as-is | Scenario 1 | 8  | 4 | 32 | 16 | True  | 0.581 |
| test      | as-is | Scenario 1 | *N*|*X*| -- | 16 | *<True/False>* | *T* |
| test      | as-is | Scenario 1 | 4*N*|*X*| -- | 16 | *<True/False>* | *T* |
| test      | as-is | Scenario 1 | 8*N*|*X*| -- | 16 | *<True/False>* | *T* |


#### Scenario 2 submissions

Noting the time required (in minutes) to reach 82% validation accuracy satisfies this submission and is considered the benchmark's figure of merit (FOM). As with Scenario 1, this time should **solely** reflect the time spent during training itself. In other words, this excludes the time required for model initiation and the time spent staging data to local storage for faster I/O. 

For each run following Scenario 2 rules, we request the following information using Kestrel reference data as an example:

| System | Run Type | Test | Nodes used | Accelerators per node | Total Accelerators | Local Batch Size | Data staged | LR Scheduler | Start LR | Optimizer | Total Time Required* (seconds) | Target Accuracy Reached | Epochs Required* |
|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|
| reference | as-is | Scenario 2 | 8   | 4 | 32 | 8 | True | multistep | 0.002 | LAMB | 1555.464 | 0.82 | 9 |
| reference | as-is | Scenario 2 | 8   | 4 | 32 | 8 | True | multistep | 0.002 | LAMB | 1371.377 | 0.82 | 9 |
| reference | as-is | Scenario 2 | 8   | 4 | 32 | 8 | True | multistep | 0.002 | LAMB | 1366.647 | 0.82 | 9 |
| reference | as-is | Scenario 2 | 16  | 4 | 64 | 4 | True | multistep | 0.002 | LAMB | 557.699 | 0.82 | 9 |
| reference | as-is | Scenario 2 | 16  | 4 | 64 | 4 | True | multistep | 0.002 | LAMB | 555.109 | 0.82 | 9 |
| reference | as-is | Scenario 2 | 16  | 4 | 64 | 4 | True | multistep | 0.002 | LAMB | 551.109 | 0.82 | 9 |
| test      | as-is | Scenario 2 | *M* | *X*| *X\*M* | *Y* | *<True/False>* | multistep | 0.002 | LAMB | *T* | 0.82 | *E* |
| test      | as-is | Scenario 2 | 2*M* | *X*| *X\*M* | *Y* | *<True/False>* | multistep | 0.002 | LAMB | *T* | 0.82 | *E* |

\* Time or epochs required to reach 82% evaluation accuracy target. The "Total Time Required" does not include model initialization or the time spent pre-staging any data before training.

## References and useful links

* [MLCommons HPC v3.0 Results](https://github.com/mlcommons/hpc_results_v3.0)
* [Exascale Deep Learning for Climate Analytics paper](https://arxiv.org/pdf/1810.01993)
* [NERSC10 DeepCAM reference](https://gitlab.com/NERSC/N10-benchmarks/deepcam)