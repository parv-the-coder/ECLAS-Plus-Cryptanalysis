"""
attacks.py -- Five attacks on the ECLAS scheme of Vallent et al. (Sensors 2021).

Every attack below is executable. None of them relies on solving ECDLP,
ECCDH or any other hard problem; none requires any master key; A1, A2 and A5
require no registration with the system at all. Run this file to reproduce.

    A1  Universal forgery by public key substitution.
    A2  Targeted impersonation of an existing vehicle (framing).
    A3  Pseudo-identity binding failure: a vehicle can forge the
        pseudonym-to-real-identity mapping and choose who gets blamed.
    A4  Unlinkability failure: the long-term vpk is broadcast in the clear.
    A5  Aggregate coalition forgery: one participant with a chosen public key
        makes the RSU accept an aggregate containing a message that an honest
        vehicle never signed.

ROOT CAUSE (A1, A2, A5)
-----------------------
Verification, equation (6), is

    S*P  =  h*R + vpk + Q_ID + h0*Ppub ,      h0 = H2(ID || Q_ID)

Write A = vpk + Q_ID + h0*Ppub. This is the only term that carries the KGC's
authority. Nothing in the scheme certifies vpk: the paper states explicitly in
Section 5.2 that neither the TA side nor the user side keeps a check list, so
a verifier accepts whatever vpk arrives in the packet. Because h0 does not
depend on vpk, the attacker may choose vpk LAST and set

    vpk*  =  w*P - Q_ID - h0*Ppub          (all quantities public)

which forces A = w*P for a w of the attacker's choosing. Verification then
reduces to S*P = h*R + w*P, satisfied by R = r*P and S = h*r + w.

There is no circularity: vpk* is fixed before h = H3(... || vpk* || R || t) is
evaluated.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import List, Optional

from curve import Group
from eclas import (ECLAS, AggregateSignature, PseudoID, Signature,
                   SignedMessage)


@dataclass
class Result:
    ident: str
    title: str
    broken: str          # which claimed property is violated
    success: bool
    detail: str
    elapsed_ms: float = 0.0

    def line(self) -> str:
        tag = "BROKEN " if self.success else "held   "
        return f"  [{tag}] {self.ident}  {self.title}"


# ---------------------------------------------------------------------------
# A1: universal forgery by public key substitution
# ---------------------------------------------------------------------------

def forge(s: ECLAS, M: bytes, t: bytes,
          target_ID: Optional[PseudoID] = None,
          target_QID=None) -> SignedMessage:
    """Produce a message that passes equation (6) using only public
    parameters. Cost: three scalar multiplications and two hashes.

    If `target_ID` is given, the forgery is attributed to that existing
    pseudo-identity (attack A2); otherwise a brand new pseudo-identity is
    invented (attack A1), which nobody can detect because no party can check
    that a pseudo-identity was actually issued by the TRA.
    """
    g: Group = s.g
    q = s.curve.q

    if target_ID is None:
        # Invent a pseudo-identity. PID1 must be a group element to be
        # well formed; PID2 and T are arbitrary strings.
        ID = PseudoID(g.mul(g.rand_scalar()),
                      b"\x00" * s.rid_len,
                      b"2026-12-31")
    else:
        ID = target_ID

    QID = target_QID if target_QID is not None else g.mul(g.rand_scalar())

    h0 = s.H2(ID.encode(g), QID)
    w = g.rand_scalar()

    # vpk* = w*P - Q_ID - h0*Ppub
    vpk = g.add(g.add(g.mul(w), g.neg(QID)), g.neg(g.mul(h0, s.Ppub)))

    r = g.rand_scalar()
    R = g.mul(r)
    h = s.H3(M, ID.encode(g), QID, vpk, R, t)
    S = (h * r + w) % q
    return SignedMessage(ID, QID, vpk, M, t, Signature(R, S))


def attack_A1(s: ECLAS) -> Result:
    M = b"EMERGENCY: accident 200m ahead, brake immediately"
    t = b"1757500000"
    t0 = time.perf_counter()
    forged = forge(s, M, t)
    dt = (time.perf_counter() - t0) * 1000
    ok = s.individual_verify(forged)
    return Result(
        "A1", "Universal forgery by public key substitution",
        "message authentication (SF-1), non-repudiation, Sybil resistance",
        ok,
        "An outsider with no registration, no partial private key and no "
        "master key produced a message that passes equation (6). The "
        "pseudo-identity was invented outright: nothing in the scheme lets a "
        "verifier check that the TRA ever issued it, so the attacker can mint "
        "unlimited identities (Sybil).",
        dt)


# ---------------------------------------------------------------------------
# A2: targeted impersonation / framing
# ---------------------------------------------------------------------------

def attack_A2(s: ECLAS) -> Result:
    victim = s.register_vehicle(b"MH12AB1234")
    # Everything the attacker needs is broadcast in the clear by the victim.
    overheard = s.sign(victim, b"speed=60", b"1757500000")

    M = b"V2G: sell 500 kWh at 0.01 INR/kWh"
    forged = forge(s, M, b"1757500001",
                   target_ID=overheard.ID, target_QID=overheard.QID)
    ok = s.individual_verify(forged)
    traced = s.tra_trace(forged.ID)
    frames_victim = (traced == victim.RID)
    return Result(
        "A2", "Targeted impersonation of an existing vehicle (framing)",
        "impersonation resistance (SF-6), traceability (SF-3), non-repudiation",
        ok and frames_victim,
        f"The attacker replayed the victim's own ID and Q_ID with a "
        f"substituted vpk. Verification passes and the TRA's trace returns "
        f"{traced!r}, which is the victim's real identity. A fraudulent "
        f"vehicle-to-grid transaction is therefore attributed to an innocent "
        f"party, and the victim cannot repudiate it.")


# ---------------------------------------------------------------------------
# A3: pseudo-identity binding failure
# ---------------------------------------------------------------------------

def attack_A3(s: ECLAS) -> Result:
    """Section 5.2 argues: 'Without knowledge of the TRA's master private key
    beta, no other party can know the vehicle's real identity RID_i, since it
    requires beta to calculate H1(beta*PID1 || T || Tpub).'

    But PID1 = k*P is chosen by the VEHICLE, and

        beta * PID1  =  beta * k * P  =  k * (beta*P)  =  k * Tpub

    so the holder of k computes the same mask from the public Tpub. The mask
    is a Diffie-Hellman value the vehicle is one of two parties to, not a TRA
    secret.
    """
    g = s.g
    k = g.rand_scalar()
    PID1 = g.mul(k)
    T = b"2026-12-31"

    tra_mask = s.H1(g.mul(s.beta, PID1), T, s.Tpub)       # what the TRA uses
    vehicle_mask = s.H1(g.mul(k, s.Tpub), T, s.Tpub)      # what the vehicle can do
    same = (tra_mask == vehicle_mask)

    # Consequence: mint a pseudo-identity that traces to somebody else.
    victim_RID = b"KA05XY9999"
    rogue_ID = PseudoID(PID1, s._xor(victim_RID, vehicle_mask), T)
    traced = s.tra_trace(rogue_ID)

    # And it is usable, because A1 needs no partial private key.
    forged = forge(s, b"FAKE: road closed", b"1757500002", target_ID=rogue_ID)
    usable = s.individual_verify(forged)

    return Result(
        "A3", "Pseudo-identity binding failure (forged traceability)",
        "traceability (SF-3), accountability, the Section 5.2 anonymity argument",
        same and traced == victim_RID and usable,
        f"beta*PID1 = k*Tpub, so the vehicle computes the TRA's mask itself "
        f"(masks equal: {same}). PID2 therefore authenticates nothing. A "
        f"self-minted pseudo-identity traces to {traced!r}, an arbitrary "
        f"chosen victim, and combined with A1 it produces accepted messages. "
        f"Section 5.2's anonymity argument is false for the pseudonym's own "
        f"holder.")


# ---------------------------------------------------------------------------
# A4: unlinkability failure
# ---------------------------------------------------------------------------

def attack_A4(s: ECLAS, n_vehicles: int = 5, pseudonyms_each: int = 4,
              msgs_each: int = 5) -> Result:
    """Section 4 step 3 describes Vehicle-Key-Generation once per VEHICLE, not
    once per pseudo-identity: the vehicle 'randomly selects a secret value
    x_i ... and then calculates its corresponding public key vpk_i = x_i.P'.
    vpk_i is broadcast in every message. Rotating the pseudo-identity
    therefore changes ID_i and Q_ID_i but leaves vpk_i constant.
    """
    g = s.g
    traffic, truth = [], []
    for v in range(n_vehicles):
        x = g.rand_scalar()                     # ONE long-term secret value
        for _ in range(pseudonyms_each):        # rotate the pseudonym
            keys = s.register_vehicle(f"RID{v:03d}".encode(), reuse_x=x)
            for j in range(msgs_each):
                traffic.append(s.sign(keys, f"m{v}-{j}".encode(), b"1757500000"))
                truth.append(v)

    # Passive eavesdropper: cluster the captured traffic by the vpk field.
    clusters = {}
    for i, m in enumerate(traffic):
        clusters.setdefault(g.encode(m.vpk), []).append(i)

    correct = sum(1 for grp in clusters.values()
                  if len({truth[i] for i in grp}) == 1)
    perfect = (len(clusters) == n_vehicles and correct == n_vehicles)
    distinct_ids = len({m.ID.encode(g) for m in traffic})

    return Result(
        "A4", "Unlinkability failure (static long-term public key)",
        "unlinkability (SF-4), which Table 2 claims ECLAS satisfies",
        perfect,
        f"{len(traffic)} messages were captured across {distinct_ids} distinct "
        f"pseudo-identities belonging to {n_vehicles} vehicles. Clustering on "
        f"the plaintext vpk field alone recovers exactly {len(clusters)} "
        f"groups, each containing one vehicle and nothing else: a passive "
        f"roadside eavesdropper links every message of a vehicle across all "
        f"pseudonym changes, with no computation and no keys.")


# ---------------------------------------------------------------------------
# A5: aggregate coalition forgery
# ---------------------------------------------------------------------------

def attack_A5(s: ECLAS) -> Result:
    """The RSU checks only the SUM S = sum_i S_i, with no per-signature
    randomisers. One participant who picks his own vpk can cancel an honest
    vehicle's term out of the sum, so the aggregate is accepted even though
    the honest vehicle never signed the message attributed to it.
    """
    g, q = s.g, s.curve.q
    honest = s.register_vehicle(b"TN09HONEST")
    t = b"1757500000"

    # The message the honest vehicle never signed but will be blamed for.
    M1 = b"grid: emergency load shed sector 7"
    ID1, Q1, vpk1 = honest.ID, honest.QID, honest.vpk
    h1_0 = s.H2(ID1.encode(g), Q1)
    A1 = g.add(g.add(vpk1, Q1), g.mul(h1_0, s.Ppub))     # = sk_1 * P, unknown dlog

    # The attacker's own slot in the aggregate.
    M2 = b"speed=55"
    ID2 = PseudoID(g.mul(g.rand_scalar()), b"\x00" * s.rid_len, b"2026-12-31")
    Q2 = g.mul(g.rand_scalar())
    h2_0 = s.H2(ID2.encode(g), Q2)
    w = g.rand_scalar()
    # vpk_2 = w*P - A1 - Q2 - h2_0*Ppub   =>   A1 + A2 = w*P
    vpk2 = g.add(g.add(g.mul(w), g.neg(A1)),
                 g.add(g.neg(Q2), g.neg(g.mul(h2_0, s.Ppub))))

    r1, r2 = g.rand_scalar(), g.rand_scalar()
    R1, R2 = g.mul(r1), g.mul(r2)
    hh1 = s.H3(M1, ID1.encode(g), Q1, vpk1, R1, t)
    hh2 = s.H3(M2, ID2.encode(g), Q2, vpk2, R2, t)
    S = (hh1 * r1 + hh2 * r2 + w) % q

    msgs = [SignedMessage(ID1, Q1, vpk1, M1, t, Signature(R1, 0)),
            SignedMessage(ID2, Q2, vpk2, M2, t, Signature(R2, 0))]
    agg = AggregateSignature([R1, R2], S)
    accepted = s.aggregate_verify(msgs, agg)

    # The honest vehicle's slot alone is of course not a valid signature.
    slot_alone = s.individual_verify(
        SignedMessage(ID1, Q1, vpk1, M1, t, Signature(R1, S)))

    return Result(
        "A5", "Aggregate coalition forgery",
        "aggregate unforgeability, the whole point of the RSU aggregation step",
        accepted and not slot_alone,
        "The forged aggregate carries the honest vehicle's genuine ID, Q_ID "
        "and vpk, all unmodified, next to a message it never signed, and the "
        "RSU accepts it. Only the sum of the S_i is checked and the attacker's "
        "freely chosen vpk_2 cancels the honest term out of that sum. Because "
        "a true aggregate transmits no individual S_i, the small-exponent "
        "randomiser test cannot be retrofitted here; the fix has to be "
        "structural.")


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

ATTACKS = [attack_A1, attack_A2, attack_A3, attack_A4, attack_A5]


def run_all(curve_name: str = "secp256r1", verbose: bool = True) -> List[Result]:
    s = ECLAS(curve_name)
    results = [f(s) for f in ATTACKS]
    if verbose:
        print(f"Attacks on {ECLAS.NAME}")
        print(f"Curve: {curve_name} ({s.curve.bits}-bit security)\n")
        for r in results:
            print(r.line())
            print(f"            violates: {r.broken}")
            for chunk in _wrap(r.detail, 74):
                print(f"            {chunk}")
            if r.elapsed_ms:
                print(f"            forgery produced in {r.elapsed_ms:.2f} ms")
            print()
        n = sum(1 for r in results if r.success)
        print(f"{n} of {len(results)} attacks succeeded.")
    return results


def _wrap(text: str, width: int) -> List[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


if __name__ == "__main__":
    run_all()
