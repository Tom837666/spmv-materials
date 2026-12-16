# Add a single-rank stencil regression test for ComputeSPMV_ref

A constant input can hide incorrect column indices in a sparse matrix-vector product. This adds a small, deterministic test under `unittesting/ComputeSPMV_ref`. It exercises `GenerateProblem_ref`, `SetupHalo_ref` and `ComputeSPMV_ref` without MPI or changes to the benchmark build.

The input assigns a distinct signed integer to each grid point using a product of three one-dimensional factors. This lets the test compute the expected result independently of the generated sparse rows. It subtracts the product of the three clipped neighborhood sums from 27 times the center value. All intermediates are exact in double precision.

The 3×4×5 grid covers corner, edge, face and interior rows. The 1×2×3 grid exercises clipping at both ends of one axis. Prefilling each output with its expected value plus one catches missing writes even with fast-math enabled. Failures report the grid, row, coordinates and values.

## How to run

From the repository root with GNU Make and a GCC-compatible compiler, run either the serial test or both targets.

~~~sh
make -C unittesting/ComputeSPMV_ref check
OMP_DYNAMIC=FALSE OMP_NUM_THREADS=4 make -C unittesting/ComputeSPMV_ref check-all
~~~

## Validation

Tested on Windows x86-64 with GCC 16.2 and GNU Make 4.4.1 against `114602d`. Both grids passed in serial and with OpenMP configured for 1, 2, 4, 6 and 12 threads. Additional builds included C++03, fast-math, and contiguous arrays with 32-bit global indices. In separate temporary builds, changing a column index, skipping an output write or returning a nonzero status each caused the test to fail.

The test and its checks were developed with OpenAI Codex.
