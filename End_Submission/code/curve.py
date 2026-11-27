"""
curve.py -- Elliptic curve arithmetic for the ECLAS cryptanalysis project.

Pure Python, standard library only. No external dependencies, so every script
in this submission runs on a clean Python 3.8+ install.

Design notes
------------
1.  Points are stored in AFFINE form in the public API (a 2-tuple of ints, or
    None for the point at infinity) because that is what the paper's equations
    talk about. Internally, scalar multiplication uses JACOBIAN coordinates so
    that we perform exactly one modular inversion per scalar multiplication
    instead of one per point doubling. Without this the benchmarks are
    unusably slow in pure Python.

2.  Every PROTOCOL-LEVEL operation is counted by a global counter. This is how
    cost_model.py derives operation counts: we do not count operations by hand
    and hope we did not miss one, we instrument the real code and read the
    counters back. This is what lets us show that the paper miscounted its own
    verification equation.

    Counted operations, matching the notation of Table 3 of the paper:
        Te_m   scalar multiplication  k*P  with a full-size scalar
        Te_sm  scalar multiplication  d*P  with a SMALL scalar (batch
               verification randomisers, "small exponent test")
        Te_a   point addition         P + Q
        Th     hash function evaluation

    Internal Jacobian doublings and additions inside a single scalar
    multiplication are deliberately NOT counted, because Table 3 already
    prices a whole scalar multiplication as one unit (Te_m = 0.4420 ms).

3.  Two curves are provided:
        secp160r1  -- 80-bit security. This is the security level the paper
                      implicitly works at (it borrows timings from He et al.
                      [17], which uses an 80-bit parameter set).
        secp256r1  -- 128-bit security. NIST SP 800-57 Part 1 Rev. 5
                      disallowed 80-bit security after 2013, so this is the
                      level any deployment today would actually use.
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Operation counter
# ---------------------------------------------------------------------------

@dataclass
class OpCounter:
    """Counts protocol-level operations. See design note 2 above."""
    Te_m: int = 0      # full-size scalar multiplication
    Te_sm: int = 0     # small-scalar multiplication (batch randomisers)
    Te_a: int = 0      # point addition
    Th: int = 0        # hash evaluation
    enabled: bool = False

    def reset(self) -> None:
        self.Te_m = self.Te_sm = self.Te_a = self.Th = 0

    def as_dict(self) -> dict:
        return {"Te_m": self.Te_m, "Te_sm": self.Te_sm,
                "Te_a": self.Te_a, "Th": self.Th}

    def __str__(self) -> str:
        return (f"{self.Te_m} Te.m + {self.Te_sm} Te.sm + "
                f"{self.Te_a} Te.a + {self.Th} Th")


COUNTER = OpCounter()


class counting:
    """Context manager: `with counting() as c:` counts ops inside the block."""

    def __enter__(self) -> OpCounter:
        COUNTER.reset()
        COUNTER.enabled = True
        return COUNTER

    def __exit__(self, *exc) -> None:
        COUNTER.enabled = False


# ---------------------------------------------------------------------------
# Curve definition
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Curve:
    name: str
    p: int          # prime field modulus
    a: int          # curve coefficient a
    b: int          # curve coefficient b
    Gx: int         # generator x
    Gy: int         # generator y
    q: int          # order of the generator (the paper calls this q)
    bits: int       # security level in bits
    field_bytes: int = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "field_bytes", (self.p.bit_length() + 7) // 8)

    @property
    def G(self):
        return (self.Gx, self.Gy)


SECP160R1 = Curve(
    name="secp160r1",
    p=0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF7FFFFFFF,
    a=0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF7FFFFFFC,
    b=0x1C97BEFC54BD7A8B65ACF89F81D4D4ADC565FA45,
    Gx=0x4A96B5688EF573284664698968C38BB913CBFC82,
    Gy=0x23A628553168947D59DCC912042351377AC5FB32,
    q=0x0100000000000000000001F4C8F927AED3CA752257,
    bits=80,
)

SECP256R1 = Curve(
    name="secp256r1",
    p=0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF,
    a=0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFC,
    b=0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B,
    Gx=0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
    Gy=0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5,
    q=0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551,
    bits=128,
)

CURVES = {c.name: c for c in (SECP160R1, SECP256R1)}


# ---------------------------------------------------------------------------
# Group operations
# ---------------------------------------------------------------------------
# A point is either None (the point at infinity, written O in the paper) or a
# 2-tuple (x, y) of integers reduced mod p.

class Group:
    """Group operations on one curve."""

    def __init__(self, curve: Curve):
        self.c = curve
        self.p = curve.p
        self.q = curve.q
        self.a = curve.a
        self.b = curve.b
        self.G = curve.G

    # -- field helpers ----------------------------------------------------

    def _inv(self, x: int) -> int:
        return pow(x, self.p - 2, self.p)

    # -- validity ---------------------------------------------------------

    def is_on_curve(self, P) -> bool:
        if P is None:
            return True
        x, y = P
        return (y * y - (x * x * x + self.a * x + self.b)) % self.p == 0

    # -- Jacobian internals (uncounted) -----------------------------------
    # Jacobian (X, Y, Z) represents affine (X/Z^2, Y/Z^3).

    def _j_double(self, P):
        X1, Y1, Z1 = P
        if Y1 == 0 or Z1 == 0:
            return (0, 1, 0)
        p = self.p
        # "dbl-2001-b" style formulas, valid for a = -3 curves and general a.
        YY = (Y1 * Y1) % p
        S = (4 * X1 * YY) % p
        ZZ = (Z1 * Z1) % p
        M = (3 * X1 * X1 + self.a * ZZ * ZZ) % p
        X3 = (M * M - 2 * S) % p
        Y3 = (M * (S - X3) - 8 * YY * YY) % p
        Z3 = (2 * Y1 * Z1) % p
        return (X3, Y3, Z3)

    def _j_add(self, P, Q):
        X1, Y1, Z1 = P
        X2, Y2, Z2 = Q
        if Z1 == 0:
            return Q
        if Z2 == 0:
            return P
        p = self.p
        Z1Z1 = (Z1 * Z1) % p
        Z2Z2 = (Z2 * Z2) % p
        U1 = (X1 * Z2Z2) % p
        U2 = (X2 * Z1Z1) % p
        S1 = (Y1 * Z2 * Z2Z2) % p
        S2 = (Y2 * Z1 * Z1Z1) % p
        if U1 == U2:
            if S1 != S2:
                return (0, 1, 0)          # P == -Q
            return self._j_double(P)      # P == Q
        H = (U2 - U1) % p
        I = (2 * H) % p
        I = (I * I) % p
        J = (H * I) % p
        r = (2 * (S2 - S1)) % p
        V = (U1 * I) % p
        X3 = (r * r - J - 2 * V) % p
        Y3 = (r * (V - X3) - 2 * S1 * J) % p
        Z3 = (((Z1 + Z2) * (Z1 + Z2) - Z1Z1 - Z2Z2) * H) % p
        return (X3, Y3, Z3)

    def _to_jac(self, P):
        return (0, 1, 0) if P is None else (P[0], P[1], 1)

    def _to_aff(self, P):
        X, Y, Z = P
        if Z == 0:
            return None
        zi = self._inv(Z)
        zi2 = (zi * zi) % self.p
        return ((X * zi2) % self.p, (Y * zi2 % self.p) * zi % self.p)

    # -- counted public API ------------------------------------------------

    def add(self, P, Q):
        """Affine point addition. Counted as one Te.a.

        Adding the point at infinity is a no-op that performs no field
        arithmetic, so it is not counted, for the same reason `neg` is not
        counted. This matters for the accumulator in `ECLAS._agg_verify`,
        which starts at infinity: counting its first step would report
        4n point additions for equation (10) where the equation performs
        4(n-1) + 3 = 4n - 1.
        """
        if COUNTER.enabled and P is not None and Q is not None:
            COUNTER.Te_a += 1
        return self._add_raw(P, Q)

    def _add_raw(self, P, Q):
        if P is None:
            return Q
        if Q is None:
            return P
        return self._to_aff(self._j_add(self._to_jac(P), self._to_jac(Q)))

    def neg(self, P):
        """Point negation. Free (a sign flip); not counted, matching Table 3
        which prices no such operation."""
        return None if P is None else (P[0], (-P[1]) % self.p)

    def mul(self, k: int, P=None, small: bool = False):
        """Scalar multiplication k*P (P defaults to the generator G).

        Counted as Te.m, or Te.sm when `small` is set, matching the paper's
        distinction between a full-size scalar and a small batch-verification
        randomiser.
        """
        if COUNTER.enabled:
            if small:
                COUNTER.Te_sm += 1
            else:
                COUNTER.Te_m += 1
        return self._mul_raw(k, self.G if P is None else P)

    def _mul_raw(self, k: int, P):
        k %= self.q
        if k == 0 or P is None:
            return None
        # width-4 windowed method in Jacobian coordinates
        W = 4
        Pj = self._to_jac(P)
        table = [(0, 1, 0), Pj]
        for _ in range(2, 1 << W):
            table.append(self._j_add(table[-1], Pj))
        digits = []
        while k:
            digits.append(k & ((1 << W) - 1))
            k >>= W
        R = (0, 1, 0)
        for d in reversed(digits):
            for _ in range(W):
                R = self._j_double(R)
            if d:
                R = self._j_add(R, table[d])
        return self._to_aff(R)

    def msm(self, pairs, small: bool = False):
        """Multi-scalar multiplication: sum_i k_i * P_i, computed with
        Straus's algorithm (simultaneous windowed method) so that the
        doublings are shared across all terms instead of repeated per term.

        This is the optimisation used by ECLAS+ batch verification. For
        honest accounting we still charge the counter one scalar
        multiplication and one point addition per term, because the
        analytical cost model of Table 3 has no cheaper unit to charge; the
        real saving shows up in the MEASURED timings, which is exactly the
        point we make in the report.
        """
        pairs = [(k % self.q, P) for k, P in pairs if P is not None and k % self.q]
        if COUNTER.enabled:
            n = len(pairs)
            if small:
                COUNTER.Te_sm += n
            else:
                COUNTER.Te_m += n
            COUNTER.Te_a += max(0, n - 1)
        if not pairs:
            return None
        W = 4
        mask = (1 << W) - 1
        tables = []
        for _, P in pairs:
            Pj = self._to_jac(P)
            t = [(0, 1, 0), Pj]
            for _ in range(2, 1 << W):
                t.append(self._j_add(t[-1], Pj))
            tables.append(t)
        top = max(k.bit_length() for k, _ in pairs)
        nwin = (top + W - 1) // W
        R = (0, 1, 0)
        for w in range(nwin - 1, -1, -1):
            for _ in range(W):
                R = self._j_double(R)
            shift = w * W
            for (k, _), t in zip(pairs, tables):
                d = (k >> shift) & mask
                if d:
                    R = self._j_add(R, t[d])
        return self._to_aff(R)

    # -- randomness --------------------------------------------------------

    def rand_scalar(self) -> int:
        return secrets.randbelow(self.q - 1) + 1

    # -- encoding ----------------------------------------------------------

    def encode(self, P, compressed: bool = False) -> bytes:
        """Serialise a point. Uncompressed is 2*field_bytes, which is what the
        paper charges (40 bytes on a 160-bit curve). Compressed is
        field_bytes + 1, which the paper never considers."""
        n = self.c.field_bytes
        if P is None:
            return b"\x00" * (n + 1 if compressed else 2 * n)
        x, y = P
        if compressed:
            return bytes([2 + (y & 1)]) + x.to_bytes(n, "big")
        return x.to_bytes(n, "big") + y.to_bytes(n, "big")

    def point_size(self, compressed: bool = False) -> int:
        n = self.c.field_bytes
        return (n + 1) if compressed else (2 * n)


# ---------------------------------------------------------------------------
# Hashing
# ---------------------------------------------------------------------------

def _tobytes(x, group: Group) -> bytes:
    if isinstance(x, bytes):
        return x
    if isinstance(x, str):
        return x.encode()
    if isinstance(x, int):
        return x.to_bytes((x.bit_length() + 7) // 8 or 1, "big")
    if isinstance(x, tuple) or x is None:
        return group.encode(x)
    raise TypeError(f"cannot hash {type(x)}")


def make_hash(group: Group, domain: bytes):
    """Return a hash function {0,1}* -> Z_q* with domain separation.

    The paper specifies three hash functions H1, H2, H3, all into Z_q*. We
    instantiate them with SHA-256 under distinct domain separation tags. The
    paper gives H1 the domain G in Section 4 but {0,1}* in Table 1; we use
    {0,1}* since Section 4 applies it to a concatenation of a group element, a
    validity period and another group element. This is documented as
    deviation D4 in the report.
    """
    def H(*parts) -> int:
        h = hashlib.sha256()
        h.update(domain)
        for part in parts:
            bs = _tobytes(part, group)
            h.update(len(bs).to_bytes(4, "big"))   # length prefix: no ambiguity
            h.update(bs)
        if COUNTER.enabled:
            COUNTER.Th += 1
        v = int.from_bytes(h.digest(), "big") % group.q
        return v if v else 1
    return H


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

def self_test() -> None:
    for c in CURVES.values():
        g = Group(c)
        assert g.is_on_curve(c.G), f"{c.name}: generator not on curve"
        assert g._mul_raw(c.q, c.G) is None, f"{c.name}: q*G != O"
        k = g.rand_scalar()
        l = g.rand_scalar()
        kG, lG = g._mul_raw(k, c.G), g._mul_raw(l, c.G)
        assert g.is_on_curve(kG) and g.is_on_curve(lG)
        assert g._add_raw(kG, lG) == g._mul_raw((k + l) % c.q, c.G), \
            f"{c.name}: additive homomorphism broken"
        assert g.msm([(k, c.G), (l, kG)]) == \
            g._add_raw(g._mul_raw(k, c.G), g._mul_raw(l, kG)), \
            f"{c.name}: msm disagrees with naive sum"
        assert g._add_raw(kG, g.neg(kG)) is None, f"{c.name}: P + (-P) != O"
        print(f"  [ok] {c.name} ({c.bits}-bit security) arithmetic verified")


if __name__ == "__main__":
    print("curve.py self-test")
    self_test()
    print("all curve arithmetic checks passed")
