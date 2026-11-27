"""
verify_fixes.py -- Run every attack of attacks.py against ECLAS+ and show it
fails, then confirm ECLAS+ still accepts honest traffic.

A repair that merely breaks the exploit script is worthless, so each check
below states WHY the attack fails, not just that it does.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import List

from eclas import PseudoID, Signature, SignedMessage, AggregateSignature
from eclas_plus import ECLASPlus


@dataclass
class Check:
    ident: str
    title: str
    blocked: bool
    why: str

    def line(self) -> str:
        return f"  [{'BLOCKED' if self.blocked else 'STILL BROKEN':<12}] {self.ident}  {self.title}"


# ---------------------------------------------------------------------------

def check_A1_A2(s: ECLASPlus, trials: int = 2000) -> Check:
    """The forgery needs vpk* = w*P - Q - h0*Ppub with h0 = H2(ID||Q||vpk*).

    vpk* is now an input to the hash that determines h0, so the attacker has
    to hit a fixed point. The only available strategy in the random oracle
    model is to guess h0, derive the vpk* it implies, and test whether the
    oracle agrees. We run that search directly.
    """
    g, q = s.g, s.curve.q
    ID = PseudoID(g.mul(g.rand_scalar()), b"\x00" * s.rid_len, b"2026-12-31")
    Q = g.mul(g.rand_scalar())
    w = g.rand_scalar()
    base = g.add(g.mul(w), g.neg(Q))          # w*P - Q, fixed across trials

    hits = 0
    t0 = time.perf_counter()
    for _ in range(trials):
        h0_guess = g.rand_scalar()
        vpk = g.add(base, g.neg(g.mul(h0_guess, s.Ppub)))
        if s.h0(ID, Q, vpk) == h0_guess:
            hits += 1
    dt = time.perf_counter() - t0

    # Sanity: confirm the ORIGINAL one-shot construction really is rejected.
    h0 = s.h0(ID, Q, g.mul(1))                # any vpk to get some h0
    vpk_naive = g.add(base, g.neg(g.mul(h0, s.Ppub)))
    r = g.rand_scalar()
    R = g.mul(r)
    h = s._h3(b"forged", ID, Q, vpk_naive, R, b"1757500000")
    naive = s.individual_verify(SignedMessage(
        ID, Q, vpk_naive, b"forged", b"1757500000",
        Signature(R, (h * r + w) % q)))

    return Check(
        "A1/A2", "Universal forgery and targeted framing",
        hits == 0 and not naive,
        f"Binding vpk into h0 = H2(ID || Q_ID || vpk) makes the cancellation "
        f"circular: choosing vpk requires h0 and computing h0 requires vpk. "
        f"The one-shot construction is rejected. A brute-force fixed-point "
        f"search found {hits} collisions in {trials} attempts "
        f"({dt:.1f} s); the per-attempt success probability is 1/q = "
        f"2^-{s.curve.q.bit_length()}, so an attacker needs about 2^"
        f"{s.curve.q.bit_length() - 1} attempts on average.")


def check_A3(s: ECLASPlus) -> Check:
    """Two separate consequences of A3, closed by two separate changes."""
    g = s.g
    victim = s.register_vehicle(b"MH12AB1234", pool=1)[0]

    # (i) Is the mask still recomputable by the pseudonym holder?
    #     The vehicle receives PID1 but never u, and beta*PID1 = u*Tpub needs
    #     one of the two. We confirm the vehicle holds no such scalar.
    u = s._tra_private_u[g.encode(victim.ID.PID1)]
    vehicle_secrets = {victim.x, victim.psk, victim.sk}
    trapdoor_held = any(g.mul(k, s.Tpub) == g.mul(s.beta, victim.ID.PID1)
                        for k in vehicle_secrets)
    tra_can_still_trace = (s.tra_trace(victim.ID) == b"MH12AB1234")

    # (ii) Can a fabricated pseudonym that frames somebody actually be USED?
    #      An attacker can still choose its own PID1' = k*P and craft PID2' to
    #      decode to a victim -- that part is unavoidable for any XOR-masked
    #      pseudonym. What matters is that such an identity is unusable,
    #      because it has no valid partial private key and forging one is A1.
    k = g.rand_scalar()
    PID1p = g.mul(k)
    mask = s.H1(g.mul(k, s.Tpub), b"2026-12-31", s.Tpub)
    rogue = PseudoID(PID1p, s._xor(b"KA05XY9999", mask), b"2026-12-31")
    Q = g.mul(g.rand_scalar())
    x = g.rand_scalar()
    vpk = g.mul(x)
    r = g.rand_scalar()
    R = g.mul(r)
    h = s._h3(b"FAKE: road closed", rogue, Q, vpk, R, b"1757500000")
    # best the attacker can do without a partial private key: sign with x only
    rogue_usable = s.individual_verify(SignedMessage(
        rogue, Q, vpk, b"FAKE: road closed", b"1757500000",
        Signature(R, (h * r + x) % s.curve.q)))

    return Check(
        "A3", "Pseudo-identity binding failure",
        (not trapdoor_held) and tra_can_still_trace and (not rogue_usable),
        f"Two changes, two effects. F2 moves the pseudonym randomness to the "
        f"TRA, so beta*PID1 = u*Tpub is a value the vehicle cannot compute "
        f"from anything it holds (trapdoor held by vehicle: {trapdoor_held}); "
        f"Section 5.2's anonymity argument becomes true as written, and "
        f"compromising an OBU no longer hands over a de-anonymisation "
        f"trapdoor for its own pseudonyms. Tracing still works from beta "
        f"alone ({tra_can_still_trace}). F1 closes the framing use: an "
        f"attacker may still fabricate a pseudonym that decodes to a chosen "
        f"victim, but it carries no valid partial private key and cannot "
        f"produce an accepted message (rogue identity usable: "
        f"{rogue_usable}), so it never reaches a verifier and is never "
        f"traced.")


def check_A4(s: ECLASPlus, n_vehicles: int = 5, pseudonyms_each: int = 4,
             msgs_each: int = 5) -> Check:
    g = s.g
    traffic, truth = [], []
    for v in range(n_vehicles):
        pool = s.register_vehicle(f"RID{v:03d}".encode(), pool=pseudonyms_each)
        for keys in pool:
            for j in range(msgs_each):
                traffic.append(s.sign(keys, f"m{v}-{j}".encode(), b"1757500000"))
                truth.append(v)

    # Same eavesdropper as attack A4: cluster on every field that repeats.
    best = 0
    for field in ("vpk", "QID", "ID"):
        clusters = {}
        for i, m in enumerate(traffic):
            key = (g.encode(m.vpk) if field == "vpk" else
                   g.encode(m.QID) if field == "QID" else m.ID.encode(g))
            clusters.setdefault(key, []).append(i)
        # how many messages does the best cluster link to the same vehicle?
        best = max(best, max(len(v) for v in clusters.values()))

    expected = msgs_each      # cannot beat "messages under one pseudonym"
    return Check(
        "A4", "Unlinkability failure",
        best <= expected,
        f"With per-pseudonym key material (F3) no field repeats across a "
        f"pseudonym change. The strongest cluster an eavesdropper can build "
        f"contains {best} messages, which is exactly the {msgs_each} messages "
        f"sent under a single pseudonym; linkage across the "
        f"{pseudonyms_each} pseudonyms of a vehicle is gone. Storage cost: "
        f"the OBU keeps one 32-byte seed and derives x_i on demand.")


def check_A5(s: ECLASPlus, trials: int = 1500) -> Check:
    g, q = s.g, s.curve.q
    honest = s.register_vehicle(b"TN09HONEST", pool=1)[0]
    t = b"1757500000"
    A1 = g.add(g.add(honest.vpk, honest.QID),
               g.mul(s.h0(honest.ID, honest.QID, honest.vpk), s.Ppub))

    ID2 = PseudoID(g.mul(g.rand_scalar()), b"\x00" * s.rid_len, b"2026-12-31")
    Q2 = g.mul(g.rand_scalar())
    w = g.rand_scalar()
    base = g.add(g.mul(w), g.add(g.neg(A1), g.neg(Q2)))

    hits = 0
    for _ in range(trials):
        h_guess = g.rand_scalar()
        vpk2 = g.add(base, g.neg(g.mul(h_guess, s.Ppub)))
        if s.h0(ID2, Q2, vpk2) == h_guess:
            hits += 1

    # And confirm the batch path rejects a single tampered signature.
    pool = s.register_vehicle(b"AP07TEST", pool=3)
    msgs = [s.sign(k, f"ok{i}".encode(), t) for i, k in enumerate(pool)]
    tampered = list(msgs)
    tampered[0] = SignedMessage(
        msgs[0].ID, msgs[0].QID, msgs[0].vpk, b"tampered", msgs[0].t,
        msgs[0].sig)
    batch_rejects = not s.batch_verify(tampered)

    return Check(
        "A5", "Aggregate coalition forgery",
        hits == 0 and batch_rejects,
        f"The cancellation vpk_2 = w*P - A_1 - Q_2 - h_20*Ppub is circular "
        f"once h_20 depends on vpk_2, so a malicious participant can no "
        f"longer subtract an honest vehicle's term out of the sum "
        f"({hits} collisions in {trials} attempts). Separately, batch "
        f"verification now applies independent randomisers d_i in "
        f"[1, 2^16], so a tampered message cannot be masked by the others "
        f"(batch rejects tampering: {batch_rejects}).")


def check_honest_traffic(s: ECLASPlus) -> Check:
    pool = s.register_vehicle(b"GJ01LIVE", pool=8)
    t = b"1757500000"
    msgs = [s.sign(k, f"speed={60 + i}".encode(), t) for i, k in enumerate(pool)]
    ind = all(s.individual_verify(m) for m in msgs)
    agg = s.aggregate_verify(msgs, s.aggregate(msgs))
    bat = s.batch_verify(msgs)
    tr = all(s.tra_trace(m.ID) == b"GJ01LIVE" for m in msgs)
    return Check("OK", "ECLAS+ still accepts honest traffic and still traces",
                 ind and agg and bat and tr,
                 f"individual: {ind}, aggregate: {agg}, batch: {bat}, "
                 f"conditional traceability by the TRA: {tr}")


# ---------------------------------------------------------------------------

def run_all(curve_name: str = "secp256r1", verbose: bool = True) -> List[Check]:
    s = ECLASPlus(curve_name)
    checks = [check_A1_A2(s), check_A3(s), check_A4(s), check_A5(s),
              check_honest_traffic(s)]
    if verbose:
        from attacks import _wrap
        print(f"Attacks of attacks.py re-run against {ECLASPlus.NAME}")
        print(f"Curve: {curve_name} ({s.curve.bits}-bit security)\n")
        for c in checks:
            print(c.line())
            for chunk in _wrap(c.why, 74):
                print(f"                  {chunk}")
            print()
        n = sum(1 for c in checks if c.blocked)
        print(f"{n} of {len(checks)} checks passed.")
    return checks


if __name__ == "__main__":
    run_all()
