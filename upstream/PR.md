# Add a single-rank 27-point stencil test for ComputeSPMV_ref

## Motivation

An all-ones input can hide a wrong column index in a sparse matrix-vector product. This test assigns a distinct signed value to every input element on a 3 × 4 × 5 grid. It checks all 60 outputs, including corner, edge, face and interior rows.

## How the check works

The test calls `GenerateProblem_ref` and `SetupHalo_ref` to build the single-rank problem and then runs `ComputeSPMV_ref`. It derives the expected result directly from the stencil. For a separable input, the sum over the clipped 3 × 3 × 3 neighborhood is a product of three one-dimensional sums. Subtracting that product from 27 times the input gives the expected result without reading the generated sparse rows.

The chosen integer inputs keep all operations exact in double precision. A NaN sentinel catches missing output writes. A mismatch prints the row and both values, then returns a nonzero exit code even with `NDEBUG` enabled.

This adds a standalone test and Makefile under `unittesting/ComputeSPMV_ref`. The benchmark sources and build targets are unchanged. MPI communication is outside the scope of this test.

## Reproduction

From the repository root with GNU Make and a GCC-compatible compiler, run

```sh
make -C unittesting/ComputeSPMV_ref check
OMP_DYNAMIC=FALSE OMP_NUM_THREADS=4 make -C unittesting/ComputeSPMV_ref check-omp
```

Both targets should print `ComputeSPMV_ref passed all 60 rows`.

## Local validation

Tested against `114602d458d1034faa52b71e4c15aba9b3a17698` on Windows x86-64 with GCC 16.2.0 and GNU Make 4.4.1, using `-O2 -std=c++17 -Wall -Wextra -Werror -DNDEBUG`. Serial and OpenMP runs passed with the latter configured for 1, 2, 4, 6 and 12 threads. A separate negative control that incremented output row 16 by one produced the expected diagnostic and exit code 1.
