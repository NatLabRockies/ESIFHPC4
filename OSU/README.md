# OSU Microbenchmarks

## Purpose and Description
The OSU Microbenchmark collection represents a suite of tests used to measure MPI performance in distributed computing systems. The tests herein include measurements of network latency (Ping Pong test), bandwidth rates across pairs of processes, collective communication tests (All-Reduce and All-to-All), and accelerator-based All-to-All and message rate tests. In addition, we have two bandwidth tests for bandwidth transfer rates across devices (CPU/Accelerator) on a single host.

## Licensing Requirements

The OSU Microbenchmark collection is available under BSD licensing. Further information can be located here: https://mvapich.cse.ohio-state.edu/static/media/mvapich/LICENSE-OMB.txt

## Other Requirements
While returned results may use any MPI distribution, we request that at least one returned osu_mbw_mr test result be obtained with OpenMPI to demonstrate OpenMPI functionality. 

## How to build

We require a version of the OSU Micro-Benchmarks >= 7.4. The micro-benchmarks are downloaded from the following webpage: https://mvapich.cse.ohio-state.edu/benchmarks/ - the micro-benchmarks are compiled according to a standard 'configure' 'make' 'make install' pipeline. An example build/configuration script is located in the 'osu-scripts' directory, labelled as 'build.sh'. With a valid MPI distribution installed, the build script should install the micro-benchmarks without any further configuration steps. As the final step, the executables for the required OSU Micro-benchmarks are copied to the current working directory.

## How to run

Example scripts for both standard and accelerated hardwares are provided in the 'osu-scripts' directory, where there are example scripts provided for each OSU Micro-benchmark that is required. Note, these example scripts are formatted for the SLURM Job Scheduler, but this is not a requirement. Run requirements are listed below.

## Run Definitions and Requirements

The tables below detail the required tests. The OSU micro-benchmarks are required to be run from the minimum possible message size to a message size of 67108864 bytes (64mb) in the default 2<sup>n</sup> increments. Each micro-benchmark should be run a minimum of 5 times, and the mean of these results reported. The number of iterations (option -i) can be chosen/changed for each benchmark as necessary, but should not be decreased below the minimum number of iterations listed below. Choosing a higher number of iterations is encouraged to generate a deeper set of results from which to average the benchmarks. If improved performance is found for a test that uses a different ranking scheme than specified as below, this may be reported under an "optimized" category submission. 

### Standard Run Requirements

| Test          | Description                    | Nodes Used | Ranks Used          | Minimum Number of Iterations |
|---------------|--------------------------------|------------|---------------------|---|
| osu_latency   | Latency (PingPong)             | 2          | 1 Per Node          | 5000 |
| osu_mbw_mr    | Multi-Bandwidth & Message Rate | 2          | At Least 80% Available Cores Per Node | 100 |
| osu_allreduce | All-Reduce MPI Operations      | All        | At Least 80% Available Cores Per Node | 500 | 
| osu_alltoall  | All-To-All MPI Operations      | All        | 1 Per NIC            | 100 |
| osu_bibw      | Bidirectional Bandwidth Transfer - CPU       | 1          | 2                    | 5000 | 

### Accelerated Run Requirements

A successful run of the OSU Micro-benchmarks on accelerator enabled hardware is defined as a run of the following three tests (alltoall, osu-mbw-mr, osu_bibw) executed as a device-to-device test.

| Test          | Description                    | Nodes Used | Ranks Used        | Minimum Number of Iterations |
|---------------|--------------------------------|------------|-------------------|---|
| osu_mbw_mr    | Multi-Bandwidth & Message Rate | 2          | 1 Per Accelerator | 200 |
| osu_alltoall  | All-To-All MPI Operations      | All        | 1 Per Accelerator | 100 |
| osu_bibw      | Bandwidth Transfer - Accelerator| 1          | 1 Accelerator    | 1000 | 



## Benchmark data/results to return

When the results from a given test are output, a table will be displayed containing the relevant information for the relevant OSU benchmark. Latency (Ping Pong), All-Reduce, and All-To-All will return latency information associated with the given operations, the Multi-bandwidth/message rate test will return a table that contains both the bandwidth and number of messages successfully sent at a given message size. The mean of results for each message size for each test should be returned in the associated benchmark reporting spreadsheet, and should come from the same series of runs. In addition, please return all output test files and run scripts used, and note the max aggregate bandwidth achieved.

Example results generated by the tests are located in the directory 'example-results' and are labelled according to OSU micro-benchmark. 

## Tech Spec Information 

Several OSU tests are used to provide information for the technical requirements for ESIF-HPC-4. These tests are used to provide information about desired node-level bandwidth performance, max bidirectional aggregate bandwidth performance, and latency characteristics for the proposed system.  The tests used for this information are as follows. 


| Test          | Description                    | Nodes Used | Ranks Used          |
|---------------|--------------------------------|------------|---------------------|
| osu_latency   | Latency (PingPong)             | 2          | 1 Per Node          |
| osu_bandwidth | Bandwidth Transfer - CPU | 2          | 1 Per Node   |
| osu_bibw      | Bidirectional Bandwidth Transfer - CPU       | 2          | 1 Per Node                   |
| osu_mbw_mr    | Multi-Bandwidth & Message Rate | Optimal # of Nodes          | Optimal # of Ranks   |
