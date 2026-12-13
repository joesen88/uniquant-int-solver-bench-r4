# Integer-Exact Packed Solver Benchmark - Round 4 (v0.4)

Day 4 of our benchmark series comparing standard float64 stencil solvers against our **integer-exact solver** (0 conservation drift), backed by a machine-checked **Lean 4 proof (0 sorry)**.

## Measured Results (Round 4 vs. Round 3 & Float64 - Single CPU Core, Pure Python Stdlib)

| Benchmark Case | Float64 | Round 3 (v0.3) | Round 4 (v0.4) | R4 vs. R3 | R4 vs. Float64 | Int64 Drift |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1D Thermal Pipe (100k steps)** | 370.2 ms | 78.2 ms | **79.4 ms** | **0.98x** | **4.66x** | **0 (exact)** |
| **2D Chip Heat Grid (2.5k steps)** | 247.7 ms | 49.1 ms | **36.8 ms** | **1.33x** | **6.72x** | **0 (exact)** |

## What Changed in Round 4 (v0.4)

1. **Full 289-Cell 2D Register Grid (`_r4_2d`):** Holds the entire 17×17 symmetry grid (`v_0_0`..`v_16_16`) in CPython `LOAD_FAST` local registers across all 2,500 steps, eliminating all per-step row and column slice allocations (`q[b:b+17]`, `q[x::17]`) and pushing 2D speedup to **6.72x** over Float64.
2. **1D Temporal Register Fusion (`_r4_1d`):** Fuses two consecutive 1D stencil sweeps per loop iteration (50,000 fused pairs = 100,000 steps), confirming that 1D execution (~78–79 ms) has reached CPython's bytecode dispatch floor.
3. **Machine-Checked Conservation & Bit-Packing (`ConservationProof.lean`):** Formally proves center and interior mass conservation as well as lossless 4×16-bit packing (`State16x4` / `pack64`) in Lean 4 with `0 sorry`.

## Quick Start (Zero External Dependencies)

- Run Round 4 vs. Round 3 vs. Float64: `python3 benchmarks_r4.py`
- Verify Lean 4 proof (0 sorry): `lean ConservationProof.lean`
