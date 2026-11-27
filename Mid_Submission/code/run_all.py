"""
run_all.py -- One command that reproduces every result in this submission.

    python3 run_all.py            full run
    python3 run_all.py --quick    skip the long benchmark sweep

Everything printed here is also written to ../results/ as a text file, so the
report can quote it and a marker can diff it against a fresh run.
"""

from __future__ import annotations

import io
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"


def section(title: str) -> None:
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78 + "\n")


def capture(fn, path: Path) -> str:
    buf = io.StringIO()
    with redirect_stdout(buf):
        fn()
    text = buf.getvalue()
    RESULTS.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(text, end="")
    return text


def main() -> int:
    quick = "--quick" in sys.argv
    t0 = time.time()
    RESULTS.mkdir(parents=True, exist_ok=True)

    import curve
    import cost_model
    import attacks
    import eclas

    section("STEP 0  environment and curve arithmetic")
    capture(curve.self_test, RESULTS / "00_curve_selftest.txt")

    section("STEP 1  reference implementation of ECLAS is correct")

    def _ref():
        for cname in ("secp160r1", "secp256r1"):
            s = eclas.ECLAS(cname)
            v = s.register_vehicle(b"MH12AB1234")
            m = s.sign(v, b"speed=80;lane=2", b"1757500000")
            ms = [s.sign(v, f"m{i}".encode(), b"1757500000") for i in range(4)]
            agg = s.aggregate(ms)
            print(f"{cname}:")
            print(f"  partial private key check   : "
                  f"{s.check_partial_key(v.ID, v.QID, v.psk)}")
            print(f"  individual verify           : {s.individual_verify(m)}")
            print(f"  aggregate verify (corrected): "
                  f"{s.aggregate_verify(ms, agg)}")
            print(f"  aggregate verify as Eq.(9)  : "
                  f"{s.aggregate_verify_as_printed(ms, agg)}   "
                  f"<-- defect D2, honest signatures rejected")
            print(f"  TRA trace recovers RID      : "
                  f"{s.tra_trace(v.ID) == b'MH12AB1234'}")
            print()
    capture(_ref, RESULTS / "01_reference_correctness.txt")

    section("STEP 2  attacks on ECLAS")
    capture(lambda: attacks.run_all("secp256r1"),
            RESULTS / "02_attacks.txt")

    section("STEP 3  re-derivation of the performance claims")
    capture(lambda: print(cost_model.report()),
            RESULTS / "03_cost_model.txt")

    try:
        import verify_fixes
        section("STEP 4  the same attacks re-run against ECLAS+")
        capture(lambda: verify_fixes.run_all("secp256r1"),
                RESULTS / "04_verify_fixes.txt")

        section("STEP 5  measured performance")
        import benchmark

        def _bench():
            d = benchmark.main(quick=quick)
            print()
            print(benchmark.summary(d))
        capture(_bench, RESULTS / "05_benchmark.txt")
    except ImportError:
        print("\n(ECLAS+ is part of the end-semester submission and is not "
              "present in this folder.)")

    section("STEP 6  figures")
    import figures
    figures.main()

    section("STEP 7  test suite")
    import unittest
    import tests
    buf = io.StringIO()
    runner = unittest.TextTestRunner(stream=buf, verbosity=2)
    result = runner.run(unittest.defaultTestLoader.loadTestsFromModule(tests))
    (RESULTS / "06_tests.txt").write_text(buf.getvalue())
    print(buf.getvalue()[-1200:])

    section("DONE")
    print(f"elapsed {time.time() - t0:.1f} s")
    print(f"all output written to {RESULTS}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
