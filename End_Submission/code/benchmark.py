"""
benchmark.py -- Wall-clock measurements of ECLAS and ECLAS+.

Why this exists
---------------
Vallent et al. never implement their scheme. Table 4 combines a hand count of
operations with execution times borrowed from He et al. [17], measured in 2015
on a different machine at 80-bit security. cost_model.py already shows that
the hand count is wrong. This file supplies the missing half: numbers from
code that actually runs.

What is measured
----------------
STAGE 1  Primitive costs on this machine (our own Table 3): the time for one
         scalar multiplication, one small-scalar multiplication, one point
         addition and one hash, on each curve.

STAGE 2  Validation. The analytical model says
             sign            = 1 Te.m + 1 Th
             individual ver. = 3 Te.m + 3 Te.a + 2 Th
         We predict those from the Stage 1 constants and compare against the
         measured end-to-end time. Agreement is what licenses us to trust the
         operation counts we used to correct Table 4.

         Stages 1 and 2 are measured TOGETHER, INTERLEAVED (see stage12()).
         Each round times all eight quantities -- four primitives and four
         end-to-end operations -- adjacent in time, in a rotating order, and
         the median over ROUNDS rounds is reported. On a laptop with CPU
         frequency scaling, measuring all primitives first and all
         end-to-end operations later inflated the primitives by up to 20%
         and corrupted the ratio the validation tests. Interleaving makes a
         slow clock drift scale both sides of the ratio by the same factor.

STAGE 3  Verification throughput against n, for four strategies:
             ECLAS  individual, one at a time      (2n+1 Te.m)
             ECLAS  aggregate verify as specified  (2n+1 Te.m)
             ECLAS+ aggregate verify, folded + MSM (n+2  Te.m)
             ECLAS+ batch verify, randomised + MSM (n+2  Te.m, n Te.sm)
         A linear fit reports slope, intercept and R^2 for each.

Caveat, stated plainly: this is pure Python, so absolute times are one to two
orders of magnitude slower than a C or assembly implementation would be. Every
scheme is measured with the same arithmetic on the same machine, so the
RELATIVE comparison is sound; the absolute numbers are not a claim about
deployability. The analytical model in cost_model.py, which uses the paper's
own constants, is what should be compared with the paper's own table.
"""

from __future__ import annotations

import json
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, List

from curve import CURVES
from eclas import ECLAS
from eclas_plus import ECLASPlus

RESULTS = Path(__file__).resolve().parent.parent / "results"


# ---------------------------------------------------------------------------

ROUNDS = 60          # interleaved rounds for Stages 1 and 2
ADDS_PER_CALL = 25   # cheap operations are batched inside one timed call so
HASHES_PER_CALL = 400  # they are not measured at the clock's resolution limit


def interleaved(tasks: Dict[str, tuple], rounds: int) -> Dict[str, float]:
    """Median milliseconds per operation for every task, measured interleaved.

    `tasks` maps a name to (fn, ops_per_call). Each round times every task
    once, adjacent in time, in an order that rotates from round to round so
    that no task is always measured first or last. A slow drift in CPU clock
    speed therefore affects every task in a round by nearly the same factor,
    and taking the median across rounds removes the occasional outlier.

    Why not measure each quantity in its own block, after a warm-up? That was
    our first design. On a server-class container with a steady clock it
    agreed with the model to about 2%; on the project laptop it was off by up
    to 20%, because the primitives were timed early in the run at a lower
    clock than the end-to-end operations timed later. How long a CPU takes to
    ramp depends on its governor, so a warm-up only moves the problem.
    """
    names = list(tasks)
    for fn, _ in tasks.values():          # one untimed call each: imports,
        fn()                              # caches and lazy tables settle
    samples: Dict[str, List[float]] = {k: [] for k in names}
    for r in range(rounds):
        k0 = r % len(names)
        for name in names[k0:] + names[:k0]:
            fn, per = tasks[name]
            t0 = time.perf_counter()
            fn()
            samples[name].append((time.perf_counter() - t0) * 1000 / per)
    return {k: statistics.median(v) for k, v in samples.items()}


# ---------------------------------------------------------------------------
# Stages 1 and 2, measured together
# ---------------------------------------------------------------------------

def stage12(curve_name: str, rounds: int = ROUNDS):
    old, new = ECLAS(curve_name), ECLASPlus(curve_name)
    g = old.g
    k, l = g.rand_scalar(), g.rand_scalar()
    P, Q = g.mul(k), g.mul(l)
    small = 40503                          # a 16-bit batch randomiser

    t = b"1757500000"
    M = b"speed=80;lane=2"
    ov = old.register_vehicle(b"MH12AB1234")
    nv = new.register_vehicle(b"MH12AB1234", pool=1)[0]
    om, nm = old.sign(ov, M, t), new.sign(nv, M, t)
    assert old.individual_verify(om) and new.individual_verify(nm)

    # Th is the scheme's own H2, on the scheme's own inputs: domain
    # separation, length prefixing and the reduction mod q included. A bare
    # SHA-256 over a fixed buffer understates it.
    idb = om.ID.encode(g)

    def adds():
        for _ in range(ADDS_PER_CALL):
            g.add(P, Q)

    def hashes():
        for _ in range(HASHES_PER_CALL):
            old.H2(idb, om.QID)

    tasks = {
        "Te_m": (lambda: g.mul(k, P), 1),
        "Te_sm": (lambda: g.mul(small, P), 1),
        "Te_a": (adds, ADDS_PER_CALL),
        "Th": (hashes, HASHES_PER_CALL),
        "ECLAS sign": (lambda: old.sign(ov, M, t), 1),
        "ECLAS verify": (lambda: old.individual_verify(om), 1),
        "ECLAS+ sign": (lambda: new.sign(nv, M, t), 1),
        "ECLAS+ verify": (lambda: new.individual_verify(nm), 1),
    }
    med = interleaved(tasks, rounds)

    prim = {k: med[k] for k in ("Te_m", "Te_sm", "Te_a", "Th")}
    sign_pred = prim["Te_m"] + prim["Th"]
    ver_pred = 3 * prim["Te_m"] + 3 * prim["Te_a"] + 2 * prim["Th"]
    valid = {}
    for label in ("ECLAS", "ECLAS+"):
        s_meas, v_meas = med[f"{label} sign"], med[f"{label} verify"]
        valid[label] = {
            "sign_measured_ms": s_meas,
            "sign_predicted_ms": sign_pred,
            "sign_error_pct": 100 * (s_meas - sign_pred) / sign_pred,
            "verify_measured_ms": v_meas,
            "verify_predicted_ms": ver_pred,
            "verify_error_pct": 100 * (v_meas - ver_pred) / ver_pred,
        }
    return prim, valid


# ---------------------------------------------------------------------------
# Stage 3
# ---------------------------------------------------------------------------

NS = [1, 5, 10, 25, 50, 100, 200]


def stage3(curve_name: str, ns: List[int] = None) -> Dict[str, Dict[str, list]]:
    """For each n, the four strategies are timed interleaved (same reason as
    Stages 1 and 2) and the median over several rounds is kept. Small n is
    cheap and noisy, so it gets more rounds."""
    ns = ns or NS
    old = ECLAS(curve_name)
    new = ECLASPlus(curve_name)
    t = b"1757500000"

    ov = old.register_vehicle(b"MH12AB1234")
    npool = new.register_vehicle(b"MH12AB1234", pool=max(ns))

    series = {k: {"n": [], "ms": []} for k in
              ("ECLAS individual (loop)", "ECLAS aggregate verify",
               "ECLAS+ aggregate verify", "ECLAS+ batch verify")}

    for n in ns:
        om = [old.sign(ov, f"m{i}".encode(), t) for i in range(n)]
        oagg = old.aggregate(om)
        nm = [new.sign(npool[i], f"m{i}".encode(), t) for i in range(n)]
        nagg = new.aggregate(nm)
        assert old.aggregate_verify(om, oagg)
        assert new.aggregate_verify(nm, nagg) and new.batch_verify(nm)

        rounds = 9 if n <= 25 else 5 if n <= 100 else 3
        med = interleaved({
            "ECLAS individual (loop)":
                (lambda: [old.individual_verify(x) for x in om], 1),
            "ECLAS aggregate verify":
                (lambda: old.aggregate_verify(om, oagg), 1),
            "ECLAS+ aggregate verify":
                (lambda: new.aggregate_verify(nm, nagg), 1),
            "ECLAS+ batch verify":
                (lambda: new.batch_verify(nm), 1),
        }, rounds)
        for label, v in med.items():
            series[label]["n"].append(n)
            series[label]["ms"].append(v)

        print(f"    n={n:<4} done", flush=True)

    for k, v in series.items():
        v.update(linfit(v["n"], v["ms"]))
    return series


def linfit(xs, ys) -> Dict[str, float]:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx if sxx else 0.0
    inter = my - slope * mx
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (slope * x + inter)) ** 2 for x, y in zip(xs, ys))
    return {"slope_ms_per_sig": slope, "intercept_ms": inter,
            "r2": 1 - ss_res / ss_tot if ss_tot else 1.0}


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def charts(data: dict, outdir: Path) -> List[str]:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("  matplotlib not installed -- skipping charts "
              "(pip install matplotlib)")
        return []

    outdir.mkdir(parents=True, exist_ok=True)
    made = []
    curve = "secp256r1"
    s3 = data["curves"][curve]["stage3"]
    colours = {"ECLAS individual (loop)": "#b0413e",
               "ECLAS aggregate verify": "#d98c3f",
               "ECLAS+ aggregate verify": "#2f6f9f",
               "ECLAS+ batch verify": "#3f8f6f"}

    # Chart 1 -- verification cost against n
    styles = {"ECLAS individual (loop)": ("-", "o"),
              "ECLAS aggregate verify": ("-", "s"),
              "ECLAS+ aggregate verify": ("-", "^"),
              "ECLAS+ batch verify": ("--", "v")}
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for label, v in s3.items():
        ls, mk = styles[label]
        ax.plot(v["n"], v["ms"], marker=mk, ms=4.5, lw=1.6, ls=ls,
                color=colours[label],
                label=f"{label}  ({v['slope_ms_per_sig']:.2f} ms/sig)")
    ax.set_xlabel("number of signatures, n")
    ax.set_ylabel("verification time (ms)")
    ax.set_title(f"Verification cost against n  ({curve}, pure-Python "
                 f"implementation)")
    ax.grid(alpha=.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    p = outdir / "fig1_verification_vs_n.png"
    fig.savefig(p, dpi=160)
    plt.close(fig)
    made.append(p.name)

    # Chart 2 -- analytical Table 4, paper against corrected
    from cost_model import ECLAS_AGG_FOLDED, ECLAS_CORRECTED, T3, ms
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    phases = ["Message signing", "Individual verify"]
    paper = [0.8841, 0.8841]
    actual = [ms(ECLAS_CORRECTED[p][0]) for p in phases]
    kamil = [ms({"Te_m": 3, "Te_a": 2, "Th": 3}), ms({"Te_m": 2, "Te_a": 1, "Th": 1})]
    x = range(len(phases))
    w = 0.26
    ax.bar([i - w for i in x], paper, w, label="ECLAS as claimed (Table 4)",
           color="#d98c3f")
    ax.bar(list(x), actual, w, label="ECLAS recounted (this work)",
           color="#b0413e")
    ax.bar([i + w for i in x], kamil, w, label="Kamil et al. [23], as printed",
           color="#2f6f9f")
    ax.set_xticks(list(x))
    ax.set_xticklabels(phases)
    ax.set_ylabel("time (ms), analytical, Table 3 constants")
    ax.set_title("The paper's efficiency claim, recounted")
    ax.grid(axis="y", alpha=.3)
    ax.legend(fontsize=8)
    for i, (a, b, c) in enumerate(zip(paper, actual, kamil)):
        for dx, val in ((-w, a), (0, b), (w, c)):
            ax.text(i + dx, val + .02, f"{val:.3f}", ha="center", fontsize=7)
    fig.tight_layout()
    p = outdir / "fig2_cost_model_corrected.png"
    fig.savefig(p, dpi=160)
    plt.close(fig)
    made.append(p.name)

    # Chart 3 -- analytical aggregate/batch slope against n
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ns = list(range(0, 2001, 50))
    claimed = [0.8841 * n for n in ns]
    recount = [ms(ECLAS_CORRECTED["Aggregate verify"][0])
               + n * ms(ECLAS_CORRECTED["Aggregate verify"][1]) for n in ns]
    folded = [ms(ECLAS_AGG_FOLDED[0]) + n * ms(ECLAS_AGG_FOLDED[1]) for n in ns]
    batch = [ms({"Te_m": 2}) + n * ms({"Te_m": 1, "Te_sm": 1, "Te_a": 3, "Th": 2})
             for n in ns]
    ax.plot(ns, claimed, lw=1.8, color="#d98c3f", label="ECLAS as claimed, 0.8841n")
    ax.plot(ns, recount, lw=1.8, color="#b0413e", ls="--",
            label="ECLAS recounted, 0.8914n + 0.44")
    ax.plot(ns, folded, lw=1.8, color="#2f6f9f",
            label="ECLAS+ aggregate (folded), 0.4476n + 0.88")
    ax.plot(ns, batch, lw=1.8, color="#3f8f6f",
            label="ECLAS+ batch (randomised), 0.4614n + 0.88")
    ax.axhline(300, color="k", ls=":", lw=1)
    ax.text(30, 320, "300 ms VANET beacon interval", fontsize=8)
    ax.set_xlabel("number of signatures, n")
    ax.set_ylabel("time (ms), analytical, Table 3 constants")
    ax.set_title("Aggregate and batch verification cost, analytical model")
    ax.grid(alpha=.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    p = outdir / "fig3_aggregate_analytical.png"
    fig.savefig(p, dpi=160)
    plt.close(fig)
    made.append(p.name)
    return made


# ---------------------------------------------------------------------------

def main(quick: bool = False) -> dict:
    ns = [1, 5, 10, 25, 50] if quick else NS
    data = {"platform": {"python": sys.version.split()[0],
                         "machine": platform.machine(),
                         "processor": platform.processor() or "unknown",
                         "system": platform.system()},
            "note": "pure-Python arithmetic; relative comparison is the claim, "
                    "not absolute deployability",
            "curves": {}}

    data["method"] = (f"stages 1+2 interleaved: {ROUNDS} rounds x 8 quantities, "
                      f"rotating order, median; Te.a batched x{ADDS_PER_CALL}, "
                      f"Th = scheme H2 batched x{HASHES_PER_CALL}")

    for cname in ("secp160r1", "secp256r1"):
        print(f"  benchmarking {cname} (stages 1+2 interleaved, "
              f"{ROUNDS} rounds) ...", flush=True)
        prim, valid = stage12(cname)
        data["curves"][cname] = {
            "security_bits": CURVES[cname].bits,
            "stage1_primitive_ms": prim,
            "stage2_validation": valid,
            "stage3": stage3(cname, ns) if cname == "secp256r1" else None,
        }

    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "benchmark.json").write_text(json.dumps(data, indent=2))
    made = charts(data, RESULTS)
    print(f"\n  wrote results/benchmark.json"
          + ("".join(f"\n  wrote results/{m}" for m in made)))
    return data


def summary(data: dict) -> str:
    L = ["MEASURED PERFORMANCE (pure-Python reference implementation)", "",
         f"platform: {data['platform']['system']} "
         f"{data['platform']['machine']}, Python {data['platform']['python']}",
         f"method:   {data.get('method', 'n/a')}",
         ""]
    for cname, d in data["curves"].items():
        p = d["stage1_primitive_ms"]
        L += [f"{cname}  ({d['security_bits']}-bit security)",
              f"  primitives:  Te.m {p['Te_m']:.3f} ms   Te.sm {p['Te_sm']:.3f} ms"
              f"   Te.a {p['Te_a']:.4f} ms   Th {p['Th']:.5f} ms", ""]
        L.append(f"  {'':<8}{'sign meas':>11}{'sign pred':>11}{'err':>8}"
                 f"{'ver meas':>11}{'ver pred':>11}{'err':>8}")
        for label, v in d["stage2_validation"].items():
            L.append(f"  {label:<8}{v['sign_measured_ms']:>11.3f}"
                     f"{v['sign_predicted_ms']:>11.3f}"
                     f"{v['sign_error_pct']:>7.1f}%"
                     f"{v['verify_measured_ms']:>11.3f}"
                     f"{v['verify_predicted_ms']:>11.3f}"
                     f"{v['verify_error_pct']:>7.1f}%")
        worst = max(abs(v[k]) for v in d["stage2_validation"].values()
                    for k in ("sign_error_pct", "verify_error_pct"))
        L += [f"  worst gap between the analytical model and measurement on "
              f"this curve: {worst:.1f}%",
              "  (the model is sign = Te.m + Th, verify = 3Te.m + 3Te.a + 2Th; "
              "agreement is",
              "   what licenses the corrected operation counts of Table 4)",
              ""]
        if d["stage3"]:
            L.append("  verification cost against n (linear fit):")
            L.append(f"    {'strategy':<28}{'ms/signature':>14}"
                     f"{'intercept':>12}{'R^2':>8}")
            for label, v in d["stage3"].items():
                L.append(f"    {label:<28}{v['slope_ms_per_sig']:>14.3f}"
                         f"{v['intercept_ms']:>12.2f}{v['r2']:>8.4f}")
            base = d["stage3"]["ECLAS aggregate verify"]["slope_ms_per_sig"]
            new = d["stage3"]["ECLAS+ aggregate verify"]["slope_ms_per_sig"]
            L += ["", f"  ECLAS+ aggregate verification is "
                      f"{base / new:.2f}x faster per signature than ECLAS, "
                      f"while fixing five security flaws.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    if "--charts-only" in sys.argv:
        # Redraw the figures from a previous run without re-timing anything.
        d = json.loads((RESULTS / "benchmark.json").read_text())
        for m in charts(d, RESULTS):
            print(f"  wrote results/{m}")
        print()
        print(summary(d))
    else:
        quick = "--quick" in sys.argv
        print("benchmark.py" + (" (quick mode)" if quick else ""))
        d = main(quick)
        print()
        print(summary(d))
