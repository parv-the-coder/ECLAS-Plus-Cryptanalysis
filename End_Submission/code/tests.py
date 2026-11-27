"""
tests.py -- Correctness and regression tests.

Run with:   python3 -m unittest tests -v
       or:  python3 tests.py

These tests do three jobs:
  1. confirm the reference implementation of ECLAS is faithful and correct
     (so that the attacks are attacks on the scheme, not on our code);
  2. pin every finding as an executable regression, so a reader can see the
     claim fail or pass rather than take our word for it;
  3. confirm ECLAS+ is correct and blocks the attacks, where it is present.
"""

from __future__ import annotations

import unittest

from curve import CURVES, Group, counting, self_test as curve_self_test
from eclas import ECLAS, Signature, SignedMessage
import attacks
import cost_model

try:
    from eclas_plus import ECLASPlus
    import verify_fixes
    HAVE_PLUS = True
except ImportError:                                  # mid-submission folder
    HAVE_PLUS = False

CURVE = "secp256r1"


class TestCurve(unittest.TestCase):
    def test_arithmetic(self):
        curve_self_test()

    def test_generator_order(self):
        for c in CURVES.values():
            g = Group(c)
            self.assertTrue(g.is_on_curve(c.G))
            self.assertIsNone(g._mul_raw(c.q, c.G))

    def test_msm_matches_naive(self):
        g = Group(CURVES[CURVE])
        ks = [g.rand_scalar() for _ in range(6)]
        Ps = [g.mul(g.rand_scalar()) for _ in range(6)]
        naive = None
        for k, P in zip(ks, Ps):
            naive = g._add_raw(naive, g._mul_raw(k, P))
        self.assertEqual(g.msm(list(zip(ks, Ps))), naive)

    def test_compression_saves_space(self):
        g = Group(CURVES[CURVE])
        self.assertLess(g.point_size(True), g.point_size(False))


class TestECLASCorrectness(unittest.TestCase):
    """The scheme must work before we are entitled to say we broke it."""

    def setUp(self):
        self.s = ECLAS(CURVE)
        self.v = self.s.register_vehicle(b"MH12AB1234")
        self.t = b"1757500000"

    def test_partial_key_check_equation(self):
        self.assertTrue(self.s.check_partial_key(self.v.ID, self.v.QID,
                                                 self.v.psk))

    def test_sign_then_individual_verify(self):
        m = self.s.sign(self.v, b"speed=80", self.t)
        self.assertTrue(self.s.individual_verify(m))

    def test_verify_rejects_modified_message(self):
        m = self.s.sign(self.v, b"speed=80", self.t)
        bad = SignedMessage(m.ID, m.QID, m.vpk, b"speed=180", m.t, m.sig)
        self.assertFalse(self.s.individual_verify(bad))

    def test_aggregate_verify(self):
        ms = [self.s.sign(self.v, f"m{i}".encode(), self.t) for i in range(5)]
        self.assertTrue(self.s.aggregate_verify(ms, self.s.aggregate(ms)))

    def test_conditional_traceability(self):
        self.assertEqual(self.s.tra_trace(self.v.ID), b"MH12AB1234")

    def test_works_on_both_curves(self):
        for cname in CURVES:
            s = ECLAS(cname)
            v = s.register_vehicle(b"RID")
            self.assertTrue(s.individual_verify(s.sign(v, b"m", self.t)))


class TestPaperDefects(unittest.TestCase):
    """Each defect reported in the write-up, pinned as a test."""

    def setUp(self):
        self.s = ECLAS(CURVE)
        self.v = self.s.register_vehicle(b"MH12AB1234")
        self.t = b"1757500000"

    def test_D2_equation_9_rejects_honest_aggregate(self):
        """Equation (9) omits Q_ID that equations (1) and (5) include."""
        ms = [self.s.sign(self.v, f"m{i}".encode(), self.t) for i in range(3)]
        agg = self.s.aggregate(ms)
        self.assertTrue(self.s.aggregate_verify(ms, agg))
        self.assertFalse(self.s.aggregate_verify_as_printed(ms, agg))

    def test_signing_uses_one_scalar_multiplication(self):
        """Table 4 charges 2 Te.m for signing; the algorithm performs 1."""
        with counting() as c:
            self.s.sign(self.v, b"m", self.t)
        self.assertEqual(c.Te_m, 1)
        self.assertEqual(c.Th, 1)

    def test_individual_verify_uses_three_scalar_multiplications(self):
        """Table 4 charges 2 Te.m + 1 Th; equation (6) needs 3 Te.m, 3 Te.a,
        2 Th."""
        m = self.s.sign(self.v, b"m", self.t)
        with counting() as c:
            self.s.individual_verify(m)
        self.assertEqual((c.Te_m, c.Te_a, c.Th), (3, 3, 2))

    def test_table4_rows_are_internally_inconsistent(self):
        _, bad = cost_model.check1()
        self.assertEqual(bad, 3, "expected exactly three inconsistent rows")

    def test_communication_overhead_exceeds_184_bytes(self):
        s = ECLAS("secp160r1")
        v = s.register_vehicle(b"MH12AB1234")
        m = s.sign(v, b"payload", b"1757")
        self.assertGreater(s.message_bytes(m), 184)
        self.assertLess(s.message_bytes(m, compressed=True),
                        s.message_bytes(m))


class TestAttacks(unittest.TestCase):
    def setUp(self):
        self.s = ECLAS(CURVE)

    def test_A1_universal_forgery(self):
        self.assertTrue(attacks.attack_A1(self.s).success)

    def test_A2_targeted_framing(self):
        self.assertTrue(attacks.attack_A2(self.s).success)

    def test_A3_pseudonym_binding(self):
        self.assertTrue(attacks.attack_A3(self.s).success)

    def test_A4_unlinkability(self):
        self.assertTrue(attacks.attack_A4(self.s).success)

    def test_A5_aggregate_coalition(self):
        self.assertTrue(attacks.attack_A5(self.s).success)

    def test_forgery_needs_no_registration(self):
        """The forger touches no secret of the system."""
        f = attacks.forge(self.s, b"anything", b"1757500000")
        self.assertTrue(self.s.individual_verify(f))


@unittest.skipUnless(HAVE_PLUS, "eclas_plus not present in this folder")
class TestECLASPlus(unittest.TestCase):
    def setUp(self):
        self.s = ECLASPlus(CURVE)
        self.pool = self.s.register_vehicle(b"MH12AB1234", pool=4)
        self.t = b"1757500000"

    def test_sign_verify(self):
        m = self.s.sign(self.pool[0], b"speed=80", self.t)
        self.assertTrue(self.s.individual_verify(m))

    def test_aggregate_and_batch(self):
        ms = [self.s.sign(k, f"m{i}".encode(), self.t)
              for i, k in enumerate(self.pool)]
        self.assertTrue(self.s.aggregate_verify(ms, self.s.aggregate(ms)))
        self.assertTrue(self.s.batch_verify(ms))

    def test_batch_catches_one_bad_signature(self):
        ms = [self.s.sign(k, f"m{i}".encode(), self.t)
              for i, k in enumerate(self.pool)]
        ms[2] = SignedMessage(ms[2].ID, ms[2].QID, ms[2].vpk, ms[2].M, ms[2].t,
                              Signature(ms[2].sig.R,
                                        (ms[2].sig.S + 1) % self.s.curve.q))
        self.assertFalse(self.s.batch_verify(ms))

    def test_traceability_preserved(self):
        for k in self.pool:
            self.assertEqual(self.s.tra_trace(k.ID), b"MH12AB1234")

    def test_pseudonyms_share_no_public_value(self):
        g = self.s.g
        for fld in (lambda k: g.encode(k.vpk), lambda k: g.encode(k.QID)):
            self.assertEqual(len({fld(k) for k in self.pool}), len(self.pool))

    def test_signing_cost_unchanged(self):
        with counting() as c:
            self.s.sign(self.pool[0], b"m", self.t)
        self.assertEqual((c.Te_m, c.Th), (1, 1))

    def test_all_attacks_blocked(self):
        for chk in verify_fixes.run_all(CURVE, verbose=False):
            self.assertTrue(chk.blocked, f"{chk.ident} not blocked")


if __name__ == "__main__":
    unittest.main(verbosity=2)
