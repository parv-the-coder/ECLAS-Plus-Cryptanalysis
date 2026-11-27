"""
eclas.py -- Reference implementation of the ECLAS scheme of

    T. F. Vallent, D. Hanyurwimfura, C. Mikeka,
    "Efficient Certificate-Less Aggregate Signature Scheme with Conditional
     Privacy-Preservation for Vehicular Ad Hoc Networks Enhanced Smart Grid
     System", Sensors 2021, 21(9), 2900.  https://doi.org/10.3390/s21092900

The eight algorithms of Section 4 are implemented as published. Where the
paper is literally unimplementable or internally contradictory we make the
minimal possible choice and record it below as a numbered deviation. Every
deviation is discussed in the report; none of them is what breaks the scheme.

DEVIATIONS FROM THE TEXT AS PRINTED
-----------------------------------
D1  Equation (2) writes  S_i = h_i*r_i + sk_i mod p  and the partial private
    key is  psk_i = d_i + H2(...)*alpha mod p. The generator P has prime
    order q, not p, so scalars must be reduced mod q. Reducing mod p makes
    verification fail whenever p != q. We use mod q throughout.

D2  Equation (9), inside Aggregate Verify, computes
        h_i = H3(M_i || ID_i || vpk_i || R_i || t_i)
    but equations (1) and (5), inside Sign and Individual Verify, compute
        h_i = H3(M_i || ID_i || Q_ID_i || vpk_i || R_i || t_i).
    Q_ID_i is present in one and absent in the other. Honestly generated
    signatures therefore fail aggregate verification. We provide BOTH:
    `aggregate_verify_as_printed` reproduces equation (9) verbatim and is
    demonstrated to reject valid signatures; `aggregate_verify` uses the
    consistent hash and is what the rest of the analysis uses.

D3  Equation (7) defines the "aggregate signature" as
        sigma = (R_1,S_1),(R_2,S_2),...,(R_n,S_n)
    which is the list of all individual signatures and compresses nothing,
    even though the surrounding text computes S = sum_i S_i. We implement
    the evidently intended object, sigma = (R_1,...,R_n, S).

D4  Section 4 declares H1 : G -> Z_q* while Table 1 declares H1 : {0,1}* ->
    Z_q*. Section 4 then applies H1 to the concatenation of a group element,
    a validity period and a second group element, so we use {0,1}* -> Z_q*.

D5  The pseudo-identity trace equation is stated in three mutually
    inconsistent forms:
        Sec. 4  generation:   PID2  = RID  XOR H1(beta*PID1 || T || Tpub)
        Sec. 4  revocation:   RID   = PID2 XOR H1(beta      || T || Tpub)
        Sec. 5.2 anonymity:   RID   = ID   XOR H1(beta*PID1 || T || Tpub)
        Sec. 5.2 traceability: PID2 = RID  XOR H1(beta*PID1 || T || Tpub)
                               (labelled as revocation, but it is generation)
    Only the first is self-consistent with a working trace. We implement it.

D6  The paper does not instantiate H1, H2, H3. We use SHA-256 with domain
    separation and length-prefixed inputs, so that concatenation is
    unambiguous. Note that the paper's own `||` concatenation is NOT
    length-prefixed, which is a separate latent weakness we note in the
    report but do not exploit.

D7  The byte encoding of the real identity RID for the XOR in D5 is
    unspecified. We fix it to the scalar field width, zero padded.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

from curve import CURVES, Group, make_hash

Point = Optional[Tuple[int, int]]


# ---------------------------------------------------------------------------
# Data carried on the wire
# ---------------------------------------------------------------------------

@dataclass
class PseudoID:
    """ID_i = (PID1 || PID2 || T_i), Section 4 step 2."""
    PID1: Point
    PID2: bytes
    T: bytes            # validity period of the pseudo-identity

    def encode(self, g: Group) -> bytes:
        return g.encode(self.PID1) + self.PID2 + self.T

    def wire_bytes(self, g: Group, compressed: bool = False) -> int:
        return g.point_size(compressed) + len(self.PID2) + len(self.T)


@dataclass
class Signature:
    """sigma_i = (R_i, S_i), equation (3)."""
    R: Point
    S: int


@dataclass
class SignedMessage:
    """The tuple broadcast by a vehicle: (ID_i, Q_ID_i, vpk_i, M_i, t_i, sigma_i)."""
    ID: PseudoID
    QID: Point
    vpk: Point
    M: bytes
    t: bytes
    sig: Signature


@dataclass
class AggregateSignature:
    """sigma = (R_1,...,R_n, S). See deviation D3."""
    Rs: List[Point]
    S: int


@dataclass
class VehicleKeys:
    """Everything a registered vehicle holds for one pseudo-identity."""
    RID: bytes
    ID: PseudoID
    QID: Point
    psk: int            # partial private key from the KGC
    x: int              # secret value chosen by the vehicle
    vpk: Point          # x*P
    sk: int             # full private key, x + psk


# ---------------------------------------------------------------------------
# The scheme
# ---------------------------------------------------------------------------

class ECLAS:
    """The scheme of Vallent et al., Section 4."""

    NAME = "ECLAS (Vallent et al., Sensors 2021)"

    def __init__(self, curve_name: str = "secp256r1", seed_master: bool = False):
        self.curve = CURVES[curve_name]
        self.g = Group(self.curve)
        self.rid_len = (self.curve.q.bit_length() + 7) // 8

        # ---- Setup, Section 4 step 1 ----
        # KGC master key alpha and public key Ppub = alpha*P
        self.alpha = self.g.rand_scalar()
        self.Ppub = self.g.mul(self.alpha)
        # TRA master key beta and public key Tpub = beta*P
        self.beta = self.g.rand_scalar()
        self.Tpub = self.g.mul(self.beta)

        self.H1 = make_hash(self.g, b"ECLAS-H1")
        self.H2 = make_hash(self.g, b"ECLAS-H2")
        self.H3 = make_hash(self.g, b"ECLAS-H3")

    # -- public system parameters, as published to everyone ---------------

    @property
    def params(self) -> dict:
        return {"P": self.g.G, "p": self.curve.p, "q": self.curve.q,
                "Ppub": self.Ppub, "Tpub": self.Tpub}

    # ------------------------------------------------------------------
    # 2. Pseudo-Identity-Generation  (TRA)
    # ------------------------------------------------------------------

    def tra_issue_pseudo_id(self, RID: bytes, PID1: Point, T: bytes) -> PseudoID:
        """TRA side. The vehicle supplies RID and PID1 = k*P over a secure
        channel; the TRA returns ID_i = (PID1 || PID2 || T_i) with
            PID2 = RID XOR H1(beta*PID1 || T_i || Tpub).

        NOTE: PID1 is chosen by the VEHICLE. Since beta*PID1 = k*Tpub and the
        vehicle knows k, the vehicle can recompute this mask itself. That is
        attack A3.
        """
        mask = self.H1(self.g.mul(self.beta, PID1), T, self.Tpub)
        return PseudoID(PID1, self._xor(RID, mask), T)

    def tra_trace(self, ID: PseudoID) -> bytes:
        """TRA recovers the real identity. Stateless: needs only beta."""
        mask = self.H1(self.g.mul(self.beta, ID.PID1), ID.T, self.Tpub)
        return self._xor(ID.PID2, mask).lstrip(b"\x00")

    def _xor(self, data: bytes, mask_int: int) -> bytes:
        n = self.rid_len
        d = data.rjust(n, b"\x00")[-n:]
        m = (mask_int % (1 << (8 * n))).to_bytes(n, "big")
        return bytes(a ^ b for a, b in zip(d, m))

    # ------------------------------------------------------------------
    # 2. Partial-Private-Key-Extraction  (KGC)
    # ------------------------------------------------------------------

    def kgc_extract(self, ID: PseudoID) -> Tuple[Point, int]:
        """KGC side: Q_ID = d*P, psk = d + H2(ID || Q_ID) * alpha mod q.

        NOTE: H2 binds ID and Q_ID but NOT the vehicle public key vpk. That
        omission is what makes attacks A1 and A2 possible.
        """
        d = self.g.rand_scalar()
        QID = self.g.mul(d)
        h0 = self.H2(ID.encode(self.g), QID)
        psk = (d + h0 * self.alpha) % self.curve.q          # D1: mod q
        return QID, psk

    def check_partial_key(self, ID: PseudoID, QID: Point, psk: int) -> bool:
        """Vehicle-side check: psk*P =? Q_ID + H2(ID || Q_ID)*Ppub."""
        h0 = self.H2(ID.encode(self.g), QID)
        return self.g.mul(psk) == self.g.add(QID, self.g.mul(h0, self.Ppub))

    # ------------------------------------------------------------------
    # 3. Vehicle-Key-Generation
    # ------------------------------------------------------------------

    def register_vehicle(self, RID: bytes, T: bytes = b"2026-12-31",
                         reuse_x: Optional[int] = None) -> VehicleKeys:
        """Full registration flow: pseudo-identity, partial private key, then
        the vehicle's own key pair.

        `reuse_x` models the paper's text, in which Vehicle-Key-Generation is
        described once per VEHICLE rather than once per pseudo-identity, so a
        single long-term vpk is broadcast in every message. That is attack A4.
        """
        k = self.g.rand_scalar()
        PID1 = self.g.mul(k)
        ID = self.tra_issue_pseudo_id(RID, PID1, T)
        QID, psk = self.kgc_extract(ID)
        assert self.check_partial_key(ID, QID, psk), "KGC produced a bad partial key"
        x = self.g.rand_scalar() if reuse_x is None else reuse_x
        vpk = self.g.mul(x)
        sk = (x + psk) % self.curve.q
        return VehicleKeys(RID, ID, QID, psk, x, vpk, sk)

    # ------------------------------------------------------------------
    # 4. Sign,  equations (1)-(3)
    # ------------------------------------------------------------------

    def sign(self, keys: VehicleKeys, M: bytes, t: bytes) -> SignedMessage:
        r = self.g.rand_scalar()
        R = self.g.mul(r)                                    # 1 x Te.m
        h = self.H3(M, keys.ID.encode(self.g), keys.QID, keys.vpk, R, t)
        S = (h * r + keys.sk) % self.curve.q                 # D1: mod q
        return SignedMessage(keys.ID, keys.QID, keys.vpk, M, t, Signature(R, S))

    # ------------------------------------------------------------------
    # 5. Individual Verify,  equations (4)-(6)
    # ------------------------------------------------------------------

    def individual_verify(self, m: SignedMessage) -> bool:
        """S_i*P =? h_i*R_i + vpk_i + Q_ID_i + h_i0*Ppub.

        Operation count: 3 scalar multiplications (S*P, h*R, h0*Ppub),
        3 point additions and 2 hashes. The paper's Table 4 charges
        2 Te.m + 1 Th for this equation, which is one scalar multiplication,
        three point additions and one hash short.
        """
        g = self.g
        h0 = self.H2(m.ID.encode(g), m.QID)
        h = self.H3(m.M, m.ID.encode(g), m.QID, m.vpk, m.sig.R, m.t)
        lhs = g.mul(m.sig.S)
        rhs = g.add(g.add(g.add(g.mul(h, m.sig.R), m.vpk), m.QID),
                    g.mul(h0, self.Ppub))
        return lhs == rhs

    # ------------------------------------------------------------------
    # 6. Aggregate,  equation (7)
    # ------------------------------------------------------------------

    def aggregate(self, msgs: Sequence[SignedMessage]) -> AggregateSignature:
        S = sum(m.sig.S for m in msgs) % self.curve.q
        return AggregateSignature([m.sig.R for m in msgs], S)   # D3

    # ------------------------------------------------------------------
    # 7. Aggregate Verify,  equations (8)-(10)
    # ------------------------------------------------------------------

    def aggregate_verify(self, msgs: Sequence[SignedMessage],
                         agg: AggregateSignature) -> bool:
        """Equation (10) with the hash of equation (5), i.e. with Q_ID
        included so that the scheme is at least self-consistent."""
        return self._agg_verify(msgs, agg, include_QID_in_H3=True)

    def aggregate_verify_as_printed(self, msgs: Sequence[SignedMessage],
                                    agg: AggregateSignature) -> bool:
        """Equation (10) with the hash exactly as printed in equation (9),
        i.e. with Q_ID omitted. Demonstrated to reject honest signatures."""
        return self._agg_verify(msgs, agg, include_QID_in_H3=False)

    def _agg_verify(self, msgs, agg, include_QID_in_H3: bool) -> bool:
        g = self.g
        acc = None
        for m, R in zip(msgs, agg.Rs):
            idb = m.ID.encode(g)
            h0 = self.H2(idb, m.QID)
            if include_QID_in_H3:
                h = self.H3(m.M, idb, m.QID, m.vpk, R, m.t)
            else:
                h = self.H3(m.M, idb, m.vpk, R, m.t)
            acc = g.add(acc, g.mul(h, R))
            acc = g.add(acc, m.vpk)
            acc = g.add(acc, m.QID)
            acc = g.add(acc, g.mul(h0, self.Ppub))
        return g.mul(agg.S) == acc

    # ------------------------------------------------------------------
    # Communication cost of one broadcast message
    # ------------------------------------------------------------------

    def message_bytes(self, m: SignedMessage, compressed: bool = False) -> int:
        """Size of the signature-carrying fields of one broadcast, following
        the paper's own accounting convention in Section 5.3.2 (the payload
        M_i is excluded; only the authentication overhead is counted).

        The paper charges 4 x 40 + 20 + 4 = 184 bytes by treating ID_i as a
        single group element. ID_i is actually PID1 || PID2 || T_i.
        """
        g = self.g
        pt = g.point_size(compressed)
        scalar = (self.curve.q.bit_length() + 7) // 8
        return (m.ID.wire_bytes(g, compressed)   # PID1 + PID2 + T
                + pt                             # Q_ID
                + pt                             # vpk
                + pt                             # R
                + scalar                         # S
                + len(m.t))                      # t


if __name__ == "__main__":
    print("eclas.py self-test")
    for cname in ("secp160r1", "secp256r1"):
        s = ECLAS(cname)
        v = s.register_vehicle(b"MH12AB1234")
        m = s.sign(v, b"speed=80;lane=2", b"1757500000")
        assert s.individual_verify(m), "honest individual verification failed"
        ms = [s.sign(v, f"m{i}".encode(), b"1757500000") for i in range(4)]
        agg = s.aggregate(ms)
        assert s.aggregate_verify(ms, agg), "honest aggregate verification failed"
        assert s.tra_trace(v.ID) == b"MH12AB1234", "trace failed"
        printed_ok = s.aggregate_verify_as_printed(ms, agg)
        print(f"  [ok] {cname}: sign/verify/aggregate/trace all correct")
        print(f"       equation (9) as printed accepts honest aggregate: {printed_ok}")
    print("eclas.py self-test passed")
