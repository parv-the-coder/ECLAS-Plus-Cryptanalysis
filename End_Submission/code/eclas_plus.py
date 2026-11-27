"""
eclas_plus.py -- ECLAS+, a repaired version of the scheme of Vallent et al.

ECLAS+ keeps the algebraic shape of the original so that the comparison stays
honest: the same elliptic curve group, the same three hash functions, the same
signature form sigma = (R, S) with S = h*r + sk, and no pairings. Four
targeted changes repair the five attacks in attacks.py, and two further
changes recover performance the original left on the table.

SECURITY CHANGES
----------------
F1  Bind the vehicle public key into the KGC's implicit certificate.

        original :  h_i0 = H2(ID_i || Q_ID_i)
        ECLAS+   :  h_i0 = H2(ID_i || Q_ID_i || vpk_i)

    The forgery of A1/A2/A5 sets vpk* = w*P - Q_ID - h_i0*Ppub, which is
    computable only because h_i0 does not depend on vpk. Once vpk is an input
    to H2, choosing vpk requires knowing h_i0, and knowing h_i0 requires
    having already chosen vpk. In the random oracle model the attacker's best
    strategy is to guess h_i0, derive the matching vpk*, and hope the oracle
    agrees: success probability 1/q per attempt. Consequence: the vehicle must
    send vpk to the KGC at registration, so Vehicle-Key-Generation now runs
    BEFORE Partial-Private-Key-Extraction.

F2  Let the TRA, not the vehicle, choose the pseudonym randomness.

        original :  vehicle picks k, sends PID1 = k*P; TRA masks with
                    H1(beta*PID1 || T || Tpub). But beta*PID1 = k*Tpub, so
                    the vehicle recomputes the mask and can make PID2 decode
                    to any real identity it likes (attack A3).
        ECLAS+   :  TRA picks u, sets PID1 = u*P and masks with
                    H1(beta*PID1 || T || Tpub) = H1(u*Tpub || ...). The
                    vehicle learns PID1 but not u, so it cannot recompute the
                    mask. Tracing stays stateless: the TRA needs only beta.

F3  Per-pseudonym key material.

        original :  Section 4 step 3 generates x_i once per VEHICLE, so the
                    same vpk_i is broadcast under every pseudonym (attack A4).
        ECLAS+   :  each pseudonym in the pool carries its own
                    (x_i, vpk_i, Q_i, psk_i). To keep OBU storage small the
                    secret values are derived from one master seed with a
                    KDF, so the vehicle stores 32 bytes plus the public
                    material rather than one scalar per pseudonym.

F4  One consistent hash, and a real aggregate.

        original :  equation (9) drops Q_ID that equations (1) and (5)
                    include, so honest aggregates fail; equation (7) emits
                    every (R_i, S_i) and compresses nothing.
        ECLAS+   :  h_i = H3(M_i || ID_i || Q_i || vpk_i || R_i || t_i [|| w])
                    everywhere, and the aggregate is (R_1..R_n, S).
                    The optional w binds an aggregate to one RSU aggregation
                    round; it is defence in depth against replaying an old
                    aggregate at a different RSU and is not required for
                    unforgeability.

PERFORMANCE CHANGES
-------------------
P1  Fold the Ppub terms. sum_i h_i0*Ppub = (sum_i h_i0)*Ppub, because the
    scalars add mod q before the single scalar multiplication. This turns n
    scalar multiplications into one.

P2  Multi-scalar multiplication. sum_i c_i*R_i is computed with Straus's
    simultaneous windowed method, sharing the doublings across all n terms
    instead of repeating them per term.

P3  Randomised batch verification (the "small exponent test"). Verifying n
    INDIVIDUAL signatures together is not the same problem as verifying one
    compressed aggregate, and the original conflates them. For the batch
    case the verifier draws d_i in [1, 2^t] and checks

        (sum_i d_i*S_i)*P = sum_i (d_i*h_i)*R_i + sum_i d_i*(vpk_i + Q_i)
                            + (sum_i d_i*h_i0)*Ppub

    so that errors cannot cancel between signatures. For the compressed
    aggregate no individual S_i is transmitted and randomisers cannot be
    applied at all; there, security has to come from F1, which it does.
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

from curve import CURVES, Group, make_hash
from eclas import (AggregateSignature, PseudoID, Signature, SignedMessage,
                   VehicleKeys)

Point = Optional[Tuple[int, int]]

BATCH_RANDOMISER_BITS = 16      # t in the small exponent test


class ECLASPlus:
    """ECLAS+ -- see the module docstring for the four security changes."""

    NAME = "ECLAS+ (this work)"

    def __init__(self, curve_name: str = "secp256r1"):
        self.curve = CURVES[curve_name]
        self.g = Group(self.curve)
        self.rid_len = (self.curve.q.bit_length() + 7) // 8

        self.alpha = self.g.rand_scalar()
        self.Ppub = self.g.mul(self.alpha)
        self.beta = self.g.rand_scalar()
        self.Tpub = self.g.mul(self.beta)

        self.H1 = make_hash(self.g, b"ECLASPLUS-H1")
        self.H2 = make_hash(self.g, b"ECLASPLUS-H2")
        self.H3 = make_hash(self.g, b"ECLASPLUS-H3")

        # F2: the TRA keeps the pseudonym randomness to itself. It does not
        # need to store it (tracing uses beta alone); this dict exists only so
        # the test-suite can assert that the vehicle never receives u.
        self._tra_private_u: dict = {}

    # ------------------------------------------------------------------
    # F2: pseudo-identity generation, randomness chosen by the TRA
    # ------------------------------------------------------------------

    def tra_issue_pseudo_id(self, RID: bytes, T: bytes) -> PseudoID:
        u = self.g.rand_scalar()                 # TRA's secret, never released
        PID1 = self.g.mul(u)
        mask = self.H1(self.g.mul(self.beta, PID1), T, self.Tpub)
        pid = PseudoID(PID1, self._xor(RID, mask), T)
        self._tra_private_u[self.g.encode(PID1)] = u
        return pid

    def tra_trace(self, ID: PseudoID) -> bytes:
        mask = self.H1(self.g.mul(self.beta, ID.PID1), ID.T, self.Tpub)
        return self._xor(ID.PID2, mask).lstrip(b"\x00")

    def _xor(self, data: bytes, mask_int: int) -> bytes:
        n = self.rid_len
        d = data.rjust(n, b"\x00")[-n:]
        m = (mask_int % (1 << (8 * n))).to_bytes(n, "big")
        return bytes(a ^ b for a, b in zip(d, m))

    # ------------------------------------------------------------------
    # F1: partial private key now binds vpk
    # ------------------------------------------------------------------

    def h0(self, ID: PseudoID, QID: Point, vpk: Point) -> int:
        """h_i0 = H2(ID_i || Q_ID_i || vpk_i).  The single change that closes
        A1, A2 and A5."""
        return self.H2(ID.encode(self.g), QID, vpk)

    def kgc_extract(self, ID: PseudoID, vpk: Point) -> Tuple[Point, int]:
        d = self.g.rand_scalar()
        QID = self.g.mul(d)
        psk = (d + self.h0(ID, QID, vpk) * self.alpha) % self.curve.q
        return QID, psk

    def check_partial_key(self, ID: PseudoID, QID: Point, vpk: Point,
                          psk: int) -> bool:
        return self.g.mul(psk) == self.g.add(
            QID, self.g.mul(self.h0(ID, QID, vpk), self.Ppub))

    # ------------------------------------------------------------------
    # F3: per-pseudonym key material, derived from one seed
    # ------------------------------------------------------------------

    def _derive_x(self, seed: bytes, index: int) -> int:
        """KDF so the OBU stores 32 bytes instead of one scalar per pseudonym."""
        raw = hashlib.sha256(seed + b"ECLASPLUS-x" +
                             index.to_bytes(4, "big")).digest()
        return (int.from_bytes(raw, "big") % (self.curve.q - 1)) + 1

    def register_vehicle(self, RID: bytes, T: bytes = b"2026-12-31",
                         pool: int = 1,
                         seed: Optional[bytes] = None) -> List[VehicleKeys]:
        """Register one vehicle and issue it a pool of pseudonyms, each with
        its own independent key material.

        Order of operations differs from the original: the vehicle generates
        (x, vpk) FIRST and hands vpk to the KGC, because F1 makes vpk an input
        to the partial private key.
        """
        seed = seed or secrets.token_bytes(32)
        out = []
        for i in range(pool):
            ID = self.tra_issue_pseudo_id(RID, T)          # F2
            x = self._derive_x(seed, i)                    # F3
            vpk = self.g.mul(x)
            QID, psk = self.kgc_extract(ID, vpk)           # F1
            assert self.check_partial_key(ID, QID, vpk, psk)
            out.append(VehicleKeys(RID, ID, QID, psk, x, vpk,
                                   (x + psk) % self.curve.q))
        return out

    # ------------------------------------------------------------------
    # Sign
    # ------------------------------------------------------------------

    def sign(self, keys: VehicleKeys, M: bytes, t: bytes,
             omega: bytes = b"") -> SignedMessage:
        """Cost: one scalar multiplication and one hash -- unchanged from the
        original scheme. The repair is free at signing time."""
        g = self.g
        r = g.rand_scalar()
        R = g.mul(r)
        h = self._h3(M, keys.ID, keys.QID, keys.vpk, R, t, omega)
        S = (h * r + keys.sk) % self.curve.q
        return SignedMessage(keys.ID, keys.QID, keys.vpk, M, t, Signature(R, S))

    def _h3(self, M, ID: PseudoID, QID, vpk, R, t, omega: bytes = b"") -> int:
        return self.H3(M, ID.encode(self.g), QID, vpk, R, t, omega)

    # ------------------------------------------------------------------
    # Individual verify
    # ------------------------------------------------------------------

    def individual_verify(self, m: SignedMessage, omega: bytes = b"") -> bool:
        g = self.g
        h0 = self.h0(m.ID, m.QID, m.vpk)
        h = self._h3(m.M, m.ID, m.QID, m.vpk, m.sig.R, m.t, omega)
        rhs = g.add(g.add(g.add(g.mul(h, m.sig.R), m.vpk), m.QID),
                    g.mul(h0, self.Ppub))
        return g.mul(m.sig.S) == rhs

    # ------------------------------------------------------------------
    # F4 + P1 + P2: aggregate and aggregate verify
    # ------------------------------------------------------------------

    def aggregate(self, msgs: Sequence[SignedMessage]) -> AggregateSignature:
        return AggregateSignature([m.sig.R for m in msgs],
                                  sum(m.sig.S for m in msgs) % self.curve.q)

    def aggregate_verify(self, msgs: Sequence[SignedMessage],
                         agg: AggregateSignature, omega: bytes = b"") -> bool:
        """S*P = sum h_i*R_i + sum vpk_i + sum Q_i + (sum h_i0)*Ppub.

        P1 folds the Ppub terms into a single scalar multiplication; P2
        evaluates sum h_i*R_i with one multi-scalar multiplication.
        """
        g, q = self.g, self.curve.q
        hs, acc_h0, pts = [], 0, None
        for m, R in zip(msgs, agg.Rs):
            hs.append((self._h3(m.M, m.ID, m.QID, m.vpk, R, m.t, omega), R))
            acc_h0 = (acc_h0 + self.h0(m.ID, m.QID, m.vpk)) % q
            pts = g.add(g.add(pts, m.vpk), m.QID)
        rhs = g.add(g.add(g.msm(hs), pts), g.mul(acc_h0, self.Ppub))
        return g.mul(agg.S) == rhs

    # ------------------------------------------------------------------
    # P3: randomised batch verification of n INDIVIDUAL signatures
    # ------------------------------------------------------------------

    def batch_verify(self, msgs: Sequence[SignedMessage],
                     omega: bytes = b"",
                     t_bits: int = BATCH_RANDOMISER_BITS) -> bool:
        """Verify n individual signatures together, with per-signature
        randomisers so that an invalid signature cannot be masked by another.

        This is the operation an RSU actually performs when it has to clear
        600-2000 incoming messages per second. It is NOT the same operation as
        verifying a compressed aggregate, and keeping the two apart is one of
        the corrections ECLAS+ makes to the original presentation.
        """
        g, q = self.g, self.curve.q
        lo, hi = 1, (1 << t_bits)
        deltas = [secrets.randbelow(hi - lo) + lo for _ in msgs]

        s_acc, h0_acc = 0, 0
        hR, dP = [], []
        for d, m in zip(deltas, msgs):
            h = self._h3(m.M, m.ID, m.QID, m.vpk, m.sig.R, m.t, omega)
            s_acc = (s_acc + d * m.sig.S) % q
            h0_acc = (h0_acc + d * self.h0(m.ID, m.QID, m.vpk)) % q
            hR.append(((d * h) % q, m.sig.R))
            dP.append((d, g.add(m.vpk, m.QID)))

        rhs = g.add(g.add(g.msm(hR), g.msm(dP, small=True)),
                    g.mul(h0_acc, self.Ppub))
        return g.mul(s_acc) == rhs

    # ------------------------------------------------------------------
    # Communication
    # ------------------------------------------------------------------

    def message_bytes(self, m: SignedMessage, compressed: bool = True) -> int:
        g = self.g
        pt = g.point_size(compressed)
        scalar = (self.curve.q.bit_length() + 7) // 8
        return m.ID.wire_bytes(g, compressed) + 3 * pt + scalar + len(m.t)


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

def self_test() -> None:
    for cname in ("secp160r1", "secp256r1"):
        s = ECLASPlus(cname)
        pool = s.register_vehicle(b"MH12AB1234", pool=3)
        v = pool[0]
        t = b"1757500000"

        m = s.sign(v, b"speed=80", t)
        assert s.individual_verify(m), "honest individual verify failed"

        msgs = [s.sign(k, f"m{i}".encode(), t) for i, k in enumerate(pool)]
        agg = s.aggregate(msgs)
        assert s.aggregate_verify(msgs, agg), "honest aggregate verify failed"
        assert s.batch_verify(msgs), "honest batch verify failed"

        # a single corrupted signature must be caught by the batch test
        bad = list(msgs)
        bad[1] = SignedMessage(bad[1].ID, bad[1].QID, bad[1].vpk, bad[1].M,
                               bad[1].t,
                               Signature(bad[1].sig.R, (bad[1].sig.S + 1) % s.curve.q))
        assert not s.batch_verify(bad), "batch verify accepted a bad signature"

        assert s.tra_trace(v.ID) == b"MH12AB1234", "trace failed"
        # F3: pseudonyms in the pool share no public value
        assert len({s.g.encode(k.vpk) for k in pool}) == len(pool), \
            "pseudonyms share a public key"
        print(f"  [ok] {cname}: sign, verify, aggregate, batch, trace, "
              f"per-pseudonym keys")


if __name__ == "__main__":
    print("eclas_plus.py self-test")
    self_test()
    print("eclas_plus.py self-test passed")
