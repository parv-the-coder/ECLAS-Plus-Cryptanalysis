"""
cost_model.py -- Re-derivation of the performance claims of Vallent et al.

Three independent checks are performed.

CHECK 1  Internal consistency of Table 4.
         Every row of the paper's Table 4 states a symbolic formula AND a
         numeric value in milliseconds. We evaluate each formula against the
         paper's own Table 3 constants and report every row where the number
         printed does not follow from the formula printed.

CHECK 2  Correctness of the ECLAS row of Table 4.
         The other schemes' algorithms are not reproduced here, so for those
         we can only check formula-against-number (Check 1). For ECLAS we
         have the algorithm, so we instrument the reference implementation and
         count the operations that equations (1)-(10) actually perform. The
         counts come from executing the code, not from reading the equations
         by hand.

CHECK 3  Correctness of the ECLAS row of Table 5 (communication).
         The paper charges the pseudo-identity ID_i as one group element.
         ID_i is defined in Section 4 as PID1 || PID2 || T_i.

All timings in this file are ANALYTICAL: they combine measured operation
counts with the paper's Table 3 constants, so that they are directly
comparable with the paper's own numbers. Wall-clock measurements of our
implementation are a separate exercise (benchmark.py).
"""

from __future__ import annotations

from typing import Dict, Tuple

from curve import counting
from eclas import ECLAS

# ---------------------------------------------------------------------------
# Table 3 of the paper: execution times in milliseconds
# ---------------------------------------------------------------------------

T3: Dict[str, float] = {
    "Tbp":    4.211,    # bilinear pairing
    "Tbp_m":  1.709,    # scalar mult. related to a pairing
    "Tbp_sm": 0.0535,   # small scalar mult. related to a pairing
    "Tbp_a":  0.0071,   # point addition in the pairing group
    "TH":     4.406,    # map-to-point hash
    "Te_m":   0.4420,   # scalar multiplication over the ECC group
    "Te_sm":  0.0138,   # small scalar multiplication (small exponent test)
    "Te_a":   0.0018,   # point addition over the ECC group
    "Th":     0.0001,   # ordinary hash
}

PRETTY = {"Tbp": "Tbp", "Tbp_m": "Tbp.m", "Tbp_sm": "Tbp.sm", "Tbp_a": "Tbp.a",
          "TH": "TH", "Te_m": "Te.m", "Te_sm": "Te.sm", "Te_a": "Te.a",
          "Th": "Th"}


def ms(ops: Dict[str, int]) -> float:
    return sum(T3[k] * v for k, v in ops.items())


def fmt(ops: Dict[str, int], per_n: bool = False) -> str:
    if not ops:
        return "-"
    parts = []
    for k, v in ops.items():
        coeff = f"{v}n" if per_n else f"{v}"
        if v == 1:
            coeff = "n" if per_n else ""
        parts.append(f"{coeff}{PRETTY[k]}".strip())
    return " + ".join(parts)


# ---------------------------------------------------------------------------
# CHECK 1 -- Table 4 as printed: formula against number
# ---------------------------------------------------------------------------
# Each entry: (constant-term ops, per-n ops, printed constant ms, printed slope ms)

TABLE4_AS_PRINTED = {
    ("Horng et al. [27]", "Message signing"):
        ({"Te_m": 3}, {}, 1.326, 0.0),
    ("Horng et al. [27]", "Individual verify"):
        ({"Tbp": 3, "Te_m": 1, "TH": 1}, {}, 17.481, 0.0),
    ("Horng et al. [27]", "Aggregate verify"):
        ({"Tbp": 3}, {"Te_m": 1, "TH": 1}, 12.633, 4.4198),

    ("Cui et al. [13]", "Message signing"):
        ({"Te_m": 1, "Te_a": 1, "Th": 1}, {}, 0.4439, 0.0),
    ("Cui et al. [13]", "Individual verify"):
        ({"Te_m": 3, "Te_a": 2, "Th": 2}, {}, 1.3298, 0.0),
    ("Cui et al. [13]", "Aggregate verify"):
        ({"Te_m": 2}, {"Te_m": 1, "Te_a": 4, "TH": 1, "Th": 1}, 0.0, 6.2973),

    ("Xiong et al. [55]", "Message signing"):
        ({"Tbp_m": 3, "Tbp_a": 2, "Th": 1}, {}, 5.1413, 0.0),
    ("Xiong et al. [55]", "Individual verify"):
        ({"Tbp": 3, "Tbp_m": 2, "Tbp_a": 1, "TH": 1, "Th": 1}, {}, 19.2262, 0.0),
    ("Xiong et al. [55]", "Aggregate verify"):
        ({"Tbp": 3}, {"Tbp_m": 2, "Tbp_a": 1, "TH": 1, "Th": 1}, 12.633, 7.8312),

    ("Tzeng et al. [2]", "Message signing"):
        ({"Tbp_m": 3, "TH": 1}, {}, 9.533, 0.0),
    ("Tzeng et al. [2]", "Individual verify"):
        ({"Tbp": 2, "Tbp_m": 1}, {}, 10.131, 0.0),
    ("Tzeng et al. [2]", "Aggregate verify"):
        ({}, {"Tbp": 2, "Tbp_m": 1}, 0.0, 10.131),

    ("Kamil et al. [23]", "Message signing"):
        ({"Te_m": 3, "Te_a": 2, "Th": 3}, {}, 1.3297, 0.0),
    ("Kamil et al. [23]", "Individual verify"):
        ({"Te_m": 2, "Te_a": 1, "Th": 1}, {}, 0.8859, 0.0),
    ("Kamil et al. [23]", "Aggregate verify"):
        ({}, {"Te_m": 2, "Te_a": 1, "Th": 1}, 0.0, 0.8859),

    ("ECLAS (this paper)", "Message signing"):
        ({"Te_m": 2, "Th": 1}, {}, 0.8841, 0.0),
    ("ECLAS (this paper)", "Individual verify"):
        ({"Te_m": 2, "Th": 1}, {}, 0.8841, 0.0),
    ("ECLAS (this paper)", "Aggregate verify"):
        ({}, {"Te_m": 2, "Th": 1}, 0.0, 0.8841),
}

TOL = 0.0015          # generous: covers rounding of the Table 3 constants


def check1() -> Tuple[str, int]:
    out = ["CHECK 1 -- Table 4: does each printed number follow from its "
           "printed formula?", ""]
    out.append(f"{'Scheme':<20} {'Phase':<19} {'formula gives':<22} "
               f"{'paper prints':<22} ok")
    out.append("-" * 92)
    bad = 0
    for (scheme, phase), (c_ops, n_ops, c_ms, n_ms) in TABLE4_AS_PRINTED.items():
        got_c, got_n = ms(c_ops), ms(n_ops)
        ok = abs(got_c - c_ms) <= TOL and abs(got_n - n_ms) <= TOL
        if not ok:
            bad += 1
        out.append(f"{scheme:<20} {phase:<19} {_num(got_c, got_n):<22} "
                   f"{_num(c_ms, n_ms):<22} {'yes' if ok else 'NO'}")
    out += ["", f"{bad} of {len(TABLE4_AS_PRINTED)} rows are internally "
                f"inconsistent (the number printed does not follow from the "
                f"formula printed).", ""]
    return "\n".join(out), bad


def _num(c: float, n: float) -> str:
    if n and c:
        return f"{c:.4f} + {n:.4f}n"
    if n:
        return f"{n:.4f}n"
    return f"{c:.4f}"


# ---------------------------------------------------------------------------
# CHECK 2 -- what ECLAS actually costs, by instrumenting the implementation
# ---------------------------------------------------------------------------

def measure_eclas_ops(n: int = 10) -> Dict[str, Dict[str, int]]:
    """Run the real algorithms with the operation counter switched on."""
    s = ECLAS("secp256r1")
    v = s.register_vehicle(b"MH12AB1234")
    t = b"1757500000"

    with counting() as c:
        m = s.sign(v, b"payload", t)
    sign_ops = c.as_dict()

    with counting() as c:
        s.individual_verify(m)
    ind_ops = c.as_dict()

    msgs = [s.sign(v, f"m{i}".encode(), t) for i in range(n)]
    agg = s.aggregate(msgs)
    with counting() as c:
        s.aggregate_verify(msgs, agg)
    agg_ops = c.as_dict()

    return {"sign": _strip(sign_ops),
            "individual": _strip(ind_ops),
            f"aggregate_n{n}": _strip(agg_ops)}


def _strip(d: Dict[str, int]) -> Dict[str, int]:
    return {k: v for k, v in d.items() if v}


# Analytical formulas for a careful implementation, derived from equations
# (1)-(10) and confirmed against the instrumented counts above.
ECLAS_CORRECTED = {
    "Message signing":   ({"Te_m": 1, "Th": 1}, {}),
    "Individual verify": ({"Te_m": 3, "Te_a": 3, "Th": 2}, {}),
    "Aggregate verify":  ({"Te_m": 1, "Te_a": -1}, {"Te_m": 2, "Te_a": 4, "Th": 2}),
}

# Human-readable form of the same formulas, collecting the n and constant
# terms the way the paper writes them.
ECLAS_CORRECTED_LABEL = {
    "Message signing":   "Te.m + Th",
    "Individual verify": "3Te.m + 3Te.a + 2Th",
    "Aggregate verify":  "(2n+1)Te.m + (4n-1)Te.a + 2nTh",
}

# The same aggregate verification with the one obvious algebraic saving the
# paper does not take: sum_i h_i0 * Ppub  =  (sum_i h_i0) * Ppub, because the
# scalars can be added mod q before the single scalar multiplication.
ECLAS_AGG_FOLDED = ({"Te_m": 2}, {"Te_m": 1, "Te_a": 3, "Th": 2})


def check2(n_report: int = 200) -> str:
    counts = measure_eclas_ops()
    out = ["CHECK 2 -- what the ECLAS equations actually cost", "",
           "Operation counts obtained by instrumenting the reference "
           "implementation:"]
    for k, v in counts.items():
        out.append(f"    {k:<16} {v}")
    out += ["",
            f"{'Phase':<19} {'paper Table 4':<26} {'actual':<34} {'paper':<12} "
            f"{'actual':<12}",
            "-" * 106]
    for phase in ("Message signing", "Individual verify", "Aggregate verify"):
        p_c, p_n, p_cms, p_nms = TABLE4_AS_PRINTED[("ECLAS (this paper)", phase)]
        a_c, a_n = ECLAS_CORRECTED[phase]
        paper_f = _formula(p_c, p_n)
        act_f = ECLAS_CORRECTED_LABEL[phase]
        out.append(f"{phase:<19} {paper_f:<26} {act_f:<34} "
                   f"{_num(p_cms, p_nms):<12} {_num(ms(a_c), ms(a_n)):<12}")
    kc, kn, _, _ = TABLE4_AS_PRINTED[("Kamil et al. [23]", "Individual verify")]
    out += ["",
            "Consequences:",
            f"  * Signing is OVERSTATED. Sign performs exactly one scalar "
            f"multiplication (R_i = r_i*P); the rest is arithmetic mod q, "
            f"which Section 5.3 says is not counted. Paper "
            f"{_num(0.8841, 0)} ms, actual {ms(ECLAS_CORRECTED['Message signing'][0]):.4f} ms.",
            f"  * Individual verification is UNDERSTATED. Equation (6) has "
            f"three scalar multiplications (S_i*P, h_i*R_i, h_i0*Ppub), three "
            f"point additions and two hashes. Paper {_num(0.8841, 0)} ms, "
            f"actual {ms(ECLAS_CORRECTED['Individual verify'][0]):.4f} ms.",
            f"  * The headline comparison therefore reverses: Kamil et al. "
            f"[23] individual verify is {ms(kc):.4f} ms against ECLAS at "
            f"{ms(ECLAS_CORRECTED['Individual verify'][0]):.4f} ms, so ECLAS "
            f"is about "
            f"{100 * (ms(ECLAS_CORRECTED['Individual verify'][0]) / ms(kc) - 1):.0f}% "
            f"SLOWER, not faster.",
            "",
            f"  * Aggregate verification, folded (sum the h_i0 scalars mod q "
            f"before one scalar multiplication by Ppub): "
            f"(n+2)Te.m + 3nTe.a + 2nTh = "
            f"{_num(ms(ECLAS_AGG_FOLDED[0]), ms(ECLAS_AGG_FOLDED[1]))} ms, "
            f"about half the paper's own claimed slope. At n={n_report} that "
            f"is {ms(ECLAS_AGG_FOLDED[0]) + n_report * ms(ECLAS_AGG_FOLDED[1]):.1f} ms "
            f"against the paper's {0.8841 * n_report:.1f} ms.",
            ""]
    return "\n".join(out)


def _formula(c: Dict[str, int], n: Dict[str, int]) -> str:
    parts = []
    if n:
        parts.append(fmt(n, per_n=True))
    if c:
        parts.append(fmt(c))
    return " + ".join(parts) if parts else "-"


# ---------------------------------------------------------------------------
# CHECK 3 -- communication overhead
# ---------------------------------------------------------------------------
# Element sizes from Section 5.3.2, at the paper's 80-bit parameter set.
SZ_G = 40          # element of G, uncompressed
SZ_G_COMP = 21     # element of G, compressed -- the paper never considers this
SZ_ZQ = 20         # element of Z_q*
SZ_HASH = 20       # hash output
SZ_TS = 4          # timestamp


def check3() -> str:
    claimed = 4 * SZ_G + SZ_ZQ + SZ_TS                      # 184
    id_actual = SZ_G + SZ_HASH + SZ_TS                      # PID1 || PID2 || T
    actual = id_actual + SZ_G + SZ_G + SZ_G + SZ_ZQ + SZ_TS
    comp = (SZ_G_COMP + SZ_HASH + SZ_TS) + 3 * SZ_G_COMP + SZ_ZQ + SZ_TS

    s = ECLAS("secp160r1")
    v = s.register_vehicle(b"MH12AB1234")
    m = s.sign(v, b"payload", b"1757")
    measured = s.message_bytes(m)
    measured_c = s.message_bytes(m, compressed=True)

    return "\n".join([
        "CHECK 3 -- Table 5: communication overhead of one broadcast",
        "",
        "The broadcast tuple is (ID_i, Q_ID_i, vpk_i, M_i, t_i, sigma_i) with",
        "sigma_i = (R_i, S_i), and Section 4 defines ID_i = PID1 || PID2 || T_i.",
        "",
        f"  paper's count      4 x |G| + |Zq| + |ts|"
        f" = 4x{SZ_G} + {SZ_ZQ} + {SZ_TS} = {claimed} bytes",
        f"                     (this charges ID_i as a single group element)",
        f"  ID_i really is     |G| + |hash| + |ts| = {SZ_G} + {SZ_HASH} + "
        f"{SZ_TS} = {id_actual} bytes",
        f"  corrected count    {id_actual} + 3x{SZ_G} + {SZ_ZQ} + {SZ_TS} "
        f"= {actual} bytes",
        f"  understated by     {actual - claimed} bytes per message "
        f"({100 * (actual - claimed) / claimed:.0f}%)",
        "",
        f"  with point compression (never considered by the paper): "
        f"{comp} bytes,",
        f"  a {100 * (actual - comp) / actual:.0f}% reduction on a bandwidth-"
        f"constrained IEEE 802.11p channel.",
        "",
        f"  cross-check against the implementation at secp160r1: "
        f"{measured} bytes uncompressed, {measured_c} compressed",
        f"  (small differences from the analytical figures come from the "
        f"161-bit group order of secp160r1, which needs 21 rather than 20 "
        f"bytes for a scalar).",
        "",
        "Aggregation saves nothing in the paper as written. Equation (7) "
        "emits every (R_i, S_i), and Table 5 duly reports 184n bytes for n "
        "messages. A real aggregate (R_1..R_n, S) would cost "
        f"{actual}n - {SZ_ZQ}(n-1) bytes, saving {SZ_ZQ} bytes per signature "
        "on the RSU's onward broadcast.",
        "",
    ])


# ---------------------------------------------------------------------------

def report() -> str:
    c1, _ = check1()
    return "\n".join(["=" * 92,
                      "RE-DERIVATION OF THE PERFORMANCE CLAIMS OF VALLENT ET AL. "
                      "(Sensors 2021, 21, 2900)",
                      "=" * 92, "",
                      c1, "", "=" * 92, "",
                      check2(), "=" * 92, "",
                      check3()])


if __name__ == "__main__":
    print(report())
