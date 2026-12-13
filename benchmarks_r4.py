import array
import time

def bench_1d_r4(steps=100_000, half_n=33):
    full_n = 2 * half_n - 1
    m = array.array("d", [1000.0 + (half_n - abs(i - (half_n - 1))) * 25.0 for i in range(full_n)])
    nxt = array.array("d", m)
    a, c = 0.14285714285714285, 1.0 - 2.0 * 0.14285714285714285
    t0 = time.perf_counter()
    for _ in range(steps):
        nxt[0] = (1.0 - a) * m[0] + a * m[1]
        for i in range(1, full_n - 1):
            nxt[i] = a * m[i - 1] + c * m[i] + a * m[i + 1]
        nxt[full_n - 1] = a * m[full_n - 2] + (1.0 - a) * m[full_n - 1]
        m, nxt = nxt, m
    f_ms = (time.perf_counter() - t0) * 1000.0

    # Round 3 (v0.3): 1-step unrolled local registers
    st3 = [1000 + (half_n - r) * 25 for r in range(half_n)]
    v33 = ",".join(f"c{i}" for i in range(33))
    b3 = [f"def _r3_1d(st, steps):", f"    {v33} = st", "    for _ in range(steps):"]
    b3.append("        d=(c0-c1)>>3; c0-=2*d; c1+=d")
    b3.extend(f"        d=(c{r}-c{r+1})>>3; c{r}-=d; c{r+1}+=d" for r in range(1, 32))
    b3.append(f"    st[:] = [{v33}]")
    ns3 = {}; exec(compile("\n".join(b3), "<r3>", "exec"), ns3)
    t0 = time.perf_counter(); ns3["_r3_1d"](st3, steps); r3_ms = (time.perf_counter() - t0) * 1000.0

    # Round 4 (v0.4): 2-step temporal register fusion (50,000 fused pairs = 100,000 steps)
    st4 = [1000 + (half_n - r) * 25 for r in range(half_n)]
    init_i = st4[0] + 2 * sum(st4[1:])
    step_lines = ["        d=(c0-c1)>>3; c0-=2*d; c1+=d"] + [f"        d=(c{r}-c{r+1})>>3; c{r}-=d; c{r+1}+=d" for r in range(1, 32)]
    b4 = [f"def _r4_1d(st, half_steps):", f"    {v33} = st", "    for _ in range(half_steps):"] + step_lines + step_lines + [f"    st[:] = [{v33}]"]
    ns4 = {}; exec(compile("\n".join(b4), "<r4>", "exec"), ns4)
    t0 = time.perf_counter(); ns4["_r4_1d"](st4, steps // 2); r4_ms = (time.perf_counter() - t0) * 1000.0
    return ("1. 1D Thermal Pipe (100k)", f_ms, r3_ms, r4_ms, abs((st4[0] + 2 * sum(st4[1:])) - init_i))

def bench_2d_r4(steps=2_500, half_n=17):
    full_n = 2 * half_n - 1
    g = [[1000.0 + (half_n - abs(x - (half_n - 1))) * 10.0 for x in range(full_n)] for _ in range(full_n)]
    a = 0.125
    t0 = time.perf_counter()
    for _ in range(steps):
        for y in range(full_n):
            gy = g[y]
            for x in range(full_n - 1):
                d = (gy[x] - gy[x + 1]) * a; gy[x] -= d; gy[x + 1] += d
        for y in range(full_n - 1):
            gy0, gy1 = g[y], g[y + 1]
            for x in range(full_n):
                d = (gy0[x] - gy1[x]) * a; gy0[x] -= d; gy1[x] += d
    f_ms = (time.perf_counter() - t0) * 1000.0

    # Round 3 (v0.3): Row/col slice-unrolled 2D
    q3 = [1000 + (half_n - (idx % half_n)) * 10 for idx in range(half_n * half_n)]
    r_offs, c_offs = tuple(y * half_n for y in range(half_n)), tuple(range(half_n))
    v17 = ",".join(f"c{i}" for i in range(17))
    s3 = ["def _r3_2d(q, steps, r_offs, c_offs):", "    for _ in range(steps):", "        for b in r_offs:", f"            {v17} = q[b:b+17]", "            d=(c0-c1)>>3; c0-=2*d; c1+=d"]
    s3.extend(f"            d=(c{i}-c{i+1})>>3; c{i}-=d; c{i+1}+=d" for i in range(1, 16))
    s3.extend([f"            q[b:b+17] = ({v17})", "        for x in c_offs:", f"            {v17} = q[x::17]", "            d=(c0-c1)>>3; c0-=2*d; c1+=d"])
    s3.extend(f"            d=(c{i}-c{i+1})>>3; c{i}-=d; c{i+1}+=d" for i in range(1, 16))
    s3.append(f"            q[x::17] = ({v17})")
    ns3 = {}; exec(compile("\n".join(s3), "<r3_2d>", "exec"), ns3)
    t0 = time.perf_counter(); ns3["_r3_2d"](q3, steps, r_offs, c_offs); r3_ms = (time.perf_counter() - t0) * 1000.0

    # Round 4 (v0.4): Full 289-cell local register grid (zero slice allocations per step)
    q4 = [1000 + (half_n - (idx % half_n)) * 10 for idx in range(half_n * half_n)]
    def sum_q4():
        tot = q4[0] + 2 * sum(q4[1:half_n]) + 2 * sum(q4[y * half_n] for y in range(1, half_n))
        return tot + 4 * sum(sum(q4[y * half_n + 1:(y + 1) * half_n]) for y in range(1, half_n))
    init_i = sum_q4()
    v289 = ",".join(f"v_{y}_{x}" for y in range(17) for x in range(17))
    s4 = ["def _r4_2d(q, steps):", f"    {v289} = q", "    for _ in range(steps):"]
    for y in range(17):
        s4.append(f"        d=(v_{y}_0-v_{y}_1)>>3; v_{y}_0-=2*d; v_{y}_1+=d")
        s4.extend(f"        d=(v_{y}_{x}-v_{y}_{x+1})>>3; v_{y}_{x}-=d; v_{y}_{x+1}+=d" for x in range(1, 16))
    for x in range(17):
        s4.append(f"        d=(v_0_{x}-v_1_{x})>>3; v_0_{x}-=2*d; v_1_{x}+=d")
        s4.extend(f"        d=(v_{y}_{x}-v_{y+1}_{x})>>3; v_{y}_{x}-=d; v_{y+1}_{x}+=d" for y in range(1, 16))
    s4.append(f"    q[:] = [{v289}]")
    ns4 = {}; exec(compile("\n".join(s4), "<r4_2d>", "exec"), ns4)
    t0 = time.perf_counter(); ns4["_r4_2d"](q4, steps); r4_ms = (time.perf_counter() - t0) * 1000.0
    return ("2. 2D Chip Heat Grid (2.5k)", f_ms, r3_ms, r4_ms, abs(sum_q4() - init_i))

if __name__ == "__main__":
    print(f"{'Benchmark Case':<27} | {'Float64':>8} | {'R3 (v0.3)':>9} | {'R4 (v0.4)':>9} | {'R4 vs R3':>8} | {'R4 vs F64':>9} | {'Drift':>6}")
    print("-" * 93)
    for name, f_ms, r3_ms, r4_ms, d in [bench_1d_r4(), bench_2d_r4()]:
        print(f"{name:<27} | {f_ms:6.1f}ms | {r3_ms:7.1f}ms | {r4_ms:7.1f}ms | {r3_ms/r4_ms:7.2f}x | {f_ms/r4_ms:8.2f}x | {d:>6}")
