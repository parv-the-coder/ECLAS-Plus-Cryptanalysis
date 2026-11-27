---
title: "Cryptanalysis of an Efficient Certificate-Less Aggregate Signature Scheme for VANET-Enhanced Smart Grids"
subtitle: "Mid-Semester Report, Research in Information Security (Topic 6)"
date: "September 2026"
---

# Abstract

We analyse the ECLAS scheme of Vallent, Hanyurwimfura and Mikeka (*Sensors* 21(9):2900,
2021), a pairing-free certificate-less aggregate signature scheme for vehicular ad hoc
networks connected to a smart grid.

We show that the scheme is universally forgeable. An attacker who has never registered
with the system, holds no key of any kind and solves no hard problem can produce
messages that every road side unit and every vehicle will accept. The attacker can do
this under any identity, including the identity of a chosen victim. The forgery costs
three scalar multiplications.

We present four further attacks: targeted impersonation with framing, failure of the
binding between a pseudonym and a real identity, complete failure of unlinkability, and
forgery of the aggregate signature. All five attacks are implemented and reproduce on
every run.

We also identify the exact step in the paper's security proof that lets a broken scheme
appear secure. The proof simulates public key replacement on the assumption that the
adversary supplies the discrete logarithm of the substituted key. The standard model
does not require this, and our attack does not need it.

Separately from security, we re-derive the paper's performance analysis. Instrumenting a
reference implementation shows that the paper undercounts its own verification equation
by one scalar multiplication, three point additions and one hash. Corrected, ECLAS
verification costs 1.3316 ms against the 0.8841 ms claimed. That makes it about 50
percent slower than Kamil et al. at 0.8859 ms, which is the scheme ECLAS claims to beat.
The paper's headline efficiency result therefore reverses. We further show that three of
the eighteen cells of Table 4 are internally inconsistent, that the communication
overhead is understated by 13 percent, and that equation (9) omits a term present in
equations (1) and (5), with the result that honestly generated aggregate signatures fail
aggregate verification.

We found no previously published cryptanalysis of this scheme.

**Keywords:** certificate-less cryptography, aggregate signatures, VANET, public key
substitution, conditional privacy, cryptanalysis.

# 1. Introduction

## 1.1 Setting

A vehicular ad hoc network lets vehicles exchange safety and traffic information with
each other and with roadside infrastructure. When that network is joined to a smart
grid, the same channel also carries electricity trading between electric vehicles and
the grid. Messages therefore carry money as well as safety information.

Both roles impose the same requirement. A receiver must be able to confirm that a
message is authentic, while the sender stays anonymous to everyone except an authority
that can reveal misbehaviour. This combination is called conditional privacy
preservation.

On-board units broadcast every 100 to 300 ms, so a road side unit may need to verify 600
to 2000 signatures per second. Signature schemes for this setting are judged on
verification throughput as much as on security. Aggregate signatures, which compress
many signatures into one verifiable object, are the standard tool.

## 1.2 Certificate-less cryptography and its one obligation

Certificate-less public key cryptography, introduced by Al-Riyami and Paterson, sits
between certificate-based PKI and identity-based cryptography. In PKI every public key
needs a certificate, which costs bandwidth and management effort. In identity-based
cryptography the key generation centre knows every private key, which is the key escrow
problem.

Certificate-less cryptography splits the private key in two. The key generation centre
(KGC) contributes a partial private key derived from the identity, and the user
contributes a secret value the KGC never sees. Neither party alone can sign, and no
certificates are transmitted.

The structural cost of this design is that a certificate-less public key travels with
nothing attesting that it belongs to the claimed identity. Defending against an attacker
who substitutes public keys is therefore the defining security obligation of any
certificate-less scheme. It is formalised as the Type-1 adversary. This is the
obligation the paper fails.

## 1.3 The scheme under study

Vallent et al. propose ECLAS, a certificate-less aggregate signature scheme over an
elliptic curve group. It avoids bilinear pairings and map-to-point hashing. The paper
claims conditional privacy through time-limited pseudo-identities, freedom from key
escrow, and better computational efficiency than five comparable schemes. Theorems 1 and
2 assert security against Type-1 and Type-2 adversaries in the random oracle model,
under the elliptic curve discrete logarithm assumption.

## 1.4 What the scheme gets right

A cryptanalysis is most useful when it is clear about what survives. Four elements of this
design are sound, and our end-semester repair keeps all four.

**The setting is well chosen.** Most VANET signature papers consider safety beacons alone.
This paper observes that once the network is joined to a smart grid, the same channel
carries electricity trading between vehicles and the grid, so messages carry money as well
as safety information. That observation is what makes non-repudiation a concrete
requirement rather than an abstract one, and it is the reason the attacks below matter.

**The authority is correctly split.** The TRA holds the tracing key and the KGC holds the
issuing key, as "two mutually exclusive principle parts". Neither alone can both
de-anonymise a vehicle and sign on its behalf. This is a genuine separation of duties, and
ECLAS+ leaves it unchanged.

**Avoiding pairings is the right instinct.** By the paper's own Table 3 a pairing costs
4.211 ms against 0.4420 ms for a scalar multiplication. For an on-board unit that margin
matters, and our re-derivation vindicates the choice on the signing side: corrected, ECLAS
is the cheapest signer in its own comparison table, at 0.4421 ms against 0.4439 ms for Cui
et al.

**The design is repairable.** The defect we identify is one missing hash input. The key
split, the pseudonym lifecycle and the aggregate structure all survive the repair
unchanged, at zero runtime cost. A scheme that can be corrected without altering its
architecture was substantially right to begin with.

Public key substitution is also the recurring failure mode across this family of schemes,
and several published designs have been broken and repaired on exactly this point, as
Section 1.6 notes. The result below is an instance of a known pattern rather than an
isolated lapse.

## 1.5 Contributions

1. A faithful reference implementation of all eight algorithms, on two curves, with no
   external dependencies, whose correctness is demonstrated before any attack is
   attempted (Section 3).
2. A universal forgery against ECLAS requiring no registration, no key material and no
   hard-problem solution (Section 4.2).
3. Four further attacks: targeted framing, failure of pseudonym binding, failure of
   unlinkability and forgery of the aggregate (Sections 4.3 to 4.6).
4. Identification of the precise defect in the security proof that admits the attack,
   together with five further defects in the same proof (Section 5).
5. A re-derivation of the performance analysis from instrumented execution, showing that
   the paper's central efficiency claim reverses (Section 6).
6. Seven documented points at which the scheme as printed is internally inconsistent.
   One of them prevents honest aggregate signatures from verifying (Section 7).

## 1.6 Related work

Certificate-less signatures begin with Al-Riyami and Paterson. Au et al. later formalised
the malicious-KGC model. Pairing-free constructions begin with He et al. and have been
attacked and repaired repeatedly. Cheng et al. and Kamil and Ogundoyin are examples of
the cryptanalysis-and-repair cycle inside this same family of schemes. Public key
substitution is the recurring failure mode, which makes our result an instance of a known
pattern rather than an isolated curiosity.

We searched for an existing cryptanalysis of Vallent et al. and found none. The later
work we located that discusses it (*Future Internet* 15(8):266, 2023) criticises it on
efficiency grounds only and does not examine its security.

# 2. Preliminaries

## 2.1 Notation

`E` is a non-singular elliptic curve over the prime field `F_p`. `G` is the cyclic group
generated by a point `P` of large prime order `q`. Scalars lie in `Z_q*`. We write `||`
for concatenation and `XOR` for exclusive-or.

| Symbol | Meaning |
|----------------------------------|-------------------------------------------------|
| `alpha`, `Ppub = alpha*P` | KGC master key and public key |
| `beta`, `Tpub = beta*P` | TRA master key and public key |
| `RID_i` | real identity of vehicle `V_i` |
| `ID_i = (PID1 \| PID2 \| T_i)` | pseudo-identity, valid for period `T_i` |
| `Q_ID_i`, `psk_i` | KGC point and partial private key |
| `x_i`, `vpk_i = x_i*P` | vehicle secret value and public key |
| `sk_i = x_i + psk_i` | full private key |
| `sigma_i = (R_i, S_i)` | signature |

## 2.2 Hardness assumptions

**ECDL.** Given `Q` in `G`, find `x` in `Z_q*` such that `Q = x*P`.

**ECCDH.** Given `x*P` and `y*P` with `x` and `y` unknown, compute `xy*P`.

## 2.3 Adversary model for certificate-less signatures

**Type-1 adversary, the dishonest user.** Does not hold the master key. May replace the
public key of any user with a value of its own choosing. Wins by forging a signature
that verifies under some identity whose partial private key it has not extracted.

**Type-2 adversary, the malicious KGC.** Holds the master key `alpha`. May not replace
public keys. Wins by forging a signature for a user whose secret value it has not
extracted.

One point matters for everything that follows. A Type-1 adversary that replaces a public
key is not required to know the corresponding secret value. Substituting an arbitrary
group element is a legitimate move.

# 3. The ECLAS scheme and our reference implementation

## 3.1 The eight algorithms

**Setup.** The KGC publishes `Ppub = alpha*P`. The TRA publishes `Tpub = beta*P`. Three
hash functions `H1`, `H2` and `H3` map into `Z_q*`.

**Pseudo-Identity Generation.** Vehicle `V_i` picks `k_i` and sends `(RID_i, PID1 =
k_i*P)` to the TRA over a secure channel. The TRA returns

```
PID2 = RID_i XOR H1(beta*PID1 || T_i || Tpub),    ID_i = (PID1 || PID2 || T_i)
```

and can later recover `RID_i = PID2 XOR H1(beta*PID1 || T_i || Tpub)`.

**Partial Private Key Extraction.** The KGC picks `d_i`, sets `Q_ID_i = d_i*P` and
computes

```
psk_i = d_i + H2(ID_i || Q_ID_i) * alpha   mod q
```

The vehicle checks `psk_i*P = Q_ID_i + H2(ID_i || Q_ID_i)*Ppub`.

**Vehicle Key Generation.** The vehicle picks `x_i`, sets `vpk_i = x_i*P` and forms
`sk_i = x_i + psk_i`.

**Sign.** Pick `r_i` and set `R_i = r_i*P`. Then

```
h_i = H3(M_i || ID_i || Q_ID_i || vpk_i || R_i || t_i)          (1)
S_i = h_i*r_i + sk_i   mod q                                    (2)
sigma_i = (R_i, S_i)                                            (3)
```

The vehicle broadcasts `(ID_i, Q_ID_i, vpk_i, M_i, t_i, sigma_i)`.

**Individual Verify.** Compute `h_i0 = H2(ID_i || Q_ID_i)` (4) and `h_i` as in (5), then
accept if

```
S_i*P = h_i*R_i + vpk_i + Q_ID_i + h_i0*Ppub                    (6)
```

**Aggregate and Aggregate Verify.** The RSU forms `S = sum_i S_i` (7) and accepts if

```
S*P = sum_i h_i*R_i + sum_i vpk_i + sum_i Q_ID_i + sum_i h_i0*Ppub    (10)
```

## 3.2 Implementation and validation

We implemented all eight algorithms in Python with no third-party dependencies
(`code/eclas.py`), over secp160r1 (80-bit security, matching the paper's parameter set)
and secp256r1 (128-bit security). Group arithmetic uses Jacobian coordinates internally,
so a scalar multiplication costs one modular inversion rather than one per doubling.

Before attacking, we established that the implementation is correct. The partial key
check equation holds. Honest signatures verify. Modified messages are rejected. Honest
aggregates verify. The TRA recovers the correct real identity. All of this holds on both
curves, and the output is in `results/01_reference_correctness.txt`.

This step matters. Without it, an apparent attack could be an artefact of our own code
rather than a property of the scheme.

The implementation also carries operation counters at the level of the paper's Table 3
notation (`Te.m`, `Te.sm`, `Te.a`, `Th`). Section 6 uses these to derive operation counts
from execution rather than by hand.

# 4. Cryptanalysis

## 4.1 The structural defect

Equation (6) can be written

```
S*P = h*R + A,      where   A = vpk + Q_ID + h0*Ppub    and    h0 = H2(ID || Q_ID)
```

`A` is the only term that carries the KGC's authority. An adversary who knows the
discrete logarithm of `A` can sign. Three facts combine.

First, no party certifies `vpk`. The paper states this itself when arguing resistance to
the stolen verifier table attack: "both the TA side, which comprises of TRA and KGC and
the user side, which comprises of RSUs and OBUs on the vehicle do not require a check
list." A verifier therefore accepts whatever `vpk` arrives in the packet.

Second, `h0` does not depend on `vpk`. `H2` is evaluated on `ID` and `Q_ID` only.

Third, `vpk` enters equation (6) additively with coefficient one.

The adversary may therefore fix `vpk` after `h0` is determined, and choose it so that `A`
becomes a point whose discrete logarithm the adversary already knows.

## 4.2 Attack A1: universal forgery by public key substitution

**Attacker.** An outsider. Not registered. Holds no partial private key, no secret value
and no master key. Knows only the published parameters.

**Procedure.** To forge on message `M*` at time `t*`:

1. Choose a pseudo-identity `ID*`. `PID1` must be a group element. `PID2` and `T` are
   arbitrary strings. No verifier can check that the TRA ever issued it, because the
   scheme provides no mechanism to do so.
2. Choose any point `Q*` in `G` and compute `h0 = H2(ID* || Q*)`.
3. Choose a random `w` in `Z_q*` and set `vpk* = w*P - Q* - h0*Ppub`.
4. Choose a random `r`, set `R = r*P`, compute `h = H3(M* || ID* || Q* || vpk* || R ||
   t*)` and set `S = h*r + w mod q`.
5. Broadcast `(ID*, Q*, vpk*, M*, t*, (R, S))`.

**Why it verifies.**

```
h*R + vpk* + Q* + h0*Ppub = h*r*P + (w*P - Q* - h0*Ppub) + Q* + h0*Ppub
                          = (h*r + w)*P
                          = S*P
```

so equation (6) holds.

**There is no circularity.** `vpk*` depends on `ID*`, `Q*` and `h0`. None of these
depends on `vpk*`. It is fixed before `h` is evaluated. `h` does depend on `vpk*`, but
the adversary computes `h` after fixing `vpk*`, and only then chooses `S`.

**Cost.** Three scalar multiplications (`w*P`, `h0*Ppub`, `r*P`) and two hashes. Measured
at about 12 ms in our unoptimised Python implementation, and microseconds in optimised C.

**Consequences.** Message authentication (SF-1) fails outright. Non-repudiation fails,
because any vehicle can now claim that a message attributed to it was forged. Sybil
resistance fails, because the attacker can mint unlimited identities. Forged identities
are also permanently untraceable: `PID2` was never produced by the TRA, so the trace
computation returns meaningless bytes and no accountable party exists.

## 4.3 Attack A2: targeted impersonation and framing

`ID_i` and `Q_ID_i` are broadcast in clear in every message. An attacker can replay a
victim's values while substituting `vpk`, producing a forgery attributed to the victim.
No verifier can distinguish it, because the only field that differs from a genuine
message is the one that nothing certifies.

Our experiment produces an accepted vehicle-to-grid transaction under a victim's
pseudo-identity. The TRA's trace returns the victim's real identity, `MH12AB1234`. Since
electricity transactions carry money, and the paper's own non-repudiation requirement
exists to settle exactly such disputes, this turns a signature scheme into a mechanism
for shifting liability onto innocent parties.

## 4.4 Attack A3: the pseudo-identity binds nothing

Section 5.2 of the paper argues that only the TRA can reverse a pseudonym, because
computing `H1(beta*PID1 || T || Tpub)` requires `beta`. This is false for the one party
that matters. `PID1 = k*P` is chosen by the vehicle, so

```
beta * PID1 = beta * k * P = k * (beta*P) = k * Tpub
```

The vehicle knows `k`, and `Tpub` is public. The mask is a Diffie-Hellman value shared
between the vehicle and the TRA, not a secret of the TRA. Our implementation confirms
that the two computations agree exactly.

Two consequences follow. First, `PID2` provides no authentication of `RID`. Combined
with A1, an attacker constructs a pseudo-identity that traces to any chosen victim and
produces accepted messages under it. Our run frames `KA05XY9999`. Second, `k` sits on
the on-board unit as a de-anonymisation trapdoor. Anyone who extracts it from a single
compromised vehicle can reverse that vehicle's pseudonyms without `beta`, which is
precisely what conditional privacy is meant to prevent.

## 4.5 Attack A4: unlinkability is not achieved

Section 4 step 3 specifies Vehicle Key Generation once per vehicle, not once per
pseudo-identity: "The vehicle, V_i, randomly selects a secret value x_i ... and then
calculates its corresponding public key vpk_i = x_i.P." That public key is transmitted in
every message. Rotating the pseudo-identity changes `ID_i` and `Q_ID_i` but leaves
`vpk_i` unchanged, so `vpk_i` is a persistent identifier sent in plaintext.

**Experiment.** Five vehicles, four pseudo-identities each, five messages per
pseudo-identity: 100 messages under 20 distinct pseudo-identities. A passive eavesdropper
grouping on the `vpk` field alone recovers exactly five clusters, one per vehicle, with
no errors, no keys and no computation.

Table 2 of the paper records SF-4 as satisfied by ECLAS, and as not satisfied by
Alazzawi et al. and Bayat et al. That entry is wrong for ECLAS.

## 4.6 Attack A5: the aggregate is forgeable

Aggregate verification tests only the sum `S = sum_i S_i`, with no per-signature
randomisers. Let vehicle 1 be honest, with `A_1 = vpk_1 + Q_1 + h_10*Ppub`, whose
discrete logarithm the attacker does not know. The attacker occupies a second slot in the
aggregate and sets

```
vpk_2 = w*P - A_1 - Q_2 - h_20*Ppub        so that     A_1 + A_2 = w*P
```

Choosing `r_1` and `r_2` freely and setting `S = h_1*r_1 + h_2*r_2 + w` makes equation
(10) hold. The resulting aggregate carries vehicle 1's genuine and unmodified `ID`,
`Q_ID` and `vpk` next to a message it never signed, and the RSU accepts it.

Two remarks. First, this differs from the individual case in an important way. An
aggregate transmits no individual `S_i`, so the small-exponent randomiser test used for
batch verification cannot be added to it. Any repair must be structural. Second, the
paper never proves aggregate unforgeability at all. Theorems 1 and 2 address individual
signatures only, so A5 attacks a property that was asserted rather than established.

## 4.7 Corrected security feature table

| Feature | Paper (Table 2) | This work | Evidence |
|------------------------------------|------------|----------------------------|-------------|
| SF-1 Integrity and authentication | satisfied | not satisfied | A1 |
| SF-2 Anonymity | satisfied | satisfied against a passive outsider only | see SF-4 |
| SF-3 Traceability and revocability | satisfied | not satisfied | A1, A2, A3 |
| SF-4 Unlinkability | satisfied | not satisfied | A4 |
| SF-5 No key escrow | satisfied | literally true but vacuous | A1 |
| SF-6 Resistance to common attacks | satisfied | not satisfied | A1, A2 |

On SF-5 we are being precise rather than generous. The KGC alone genuinely cannot compute
`sk_i = x_i + psk_i` without `x_i`, so the literal statement holds. But the purpose of
escrow resistance is to stop the KGC producing accepted messages, and through A1 the KGC
can do that as easily as any outsider. A property that holds only against an attacker who
declines to use the easy attack is not a security property.

# 5. Where the security proof fails

The scheme is broken, so Theorems 1 and 2 must be unsound. We locate the gap precisely.

## 5.1 The decisive defect

The Type-1 game simulates public key replacement as follows: "When A1 executes the query
with (ID, pk'), where Q'_ID = d'.P, vpk'_i = x'_i.P ... then F sets Q_ID = Q'_ID, vpk_i =
vpk'_i, psk_i = perp and x_i = x'_i."

The simulator receives `x'_i`, the discrete logarithm of the substituted public key. A
real Type-1 adversary is under no such obligation. Replacing a public key means supplying
a group element, not a group element together with its discrete logarithm.

Our A1 adversary sets `vpk* = w*P - Q* - h0*Ppub` and never learns `x* = dlog(vpk*)`, nor
does it need to. The forgery is built from `w`, not from `x*`. The proof therefore assumes
away exactly the capability the attack uses. This single modelling choice is the whole of
the gap.

## 5.2 Five further defects

1. **Theorem 2 mixes three different problems.** It is stated under ECDL. The proof then
   says "F is given a ECCDH problem instance, (P, Q) to compute x, y in Z_q* so that Q =
   xyP". An ECCDH instance is `(P, xP, yP)` with the task of computing `xyP`, not this.
   The proof then concludes by "deriv[ing] the value of y as an output of ECDL problem".
2. **The Type-1 Create oracle is algebraically wrong.** It sets `Q_ID = a.Ppub + b.P`,
   `psk = b` and `h2 = a`, then asserts the consistency check `psk*P = Q_ID + h2*Ppub`.
   But `Q_ID + h2*Ppub = a*Ppub + b*P + a*Ppub = 2a*Ppub + b*P`, whereas `psk*P = b*P`.
   The correct assignment is `Q_ID = b*P - a*Ppub`.
3. **The signing simulation is distinguishable from the real game.** It sets `R = P`,
   that is `r = 1`, for every simulated signature. Real signatures carry a uniformly
   random `R`. An adversary that inspects `R` separates the two immediately, so the
   simulation is not sound.
4. **`H1` is never modelled as a random oracle.** It does not appear in the parameter
   list given to the adversary, which is `{P, p, q, E, G, H2, H3, Ppub, Tpub}`, and it
   receives no oracle. Since `H1` is the only protection on the binding between a
   pseudonym and a real identity, anonymity and traceability are never proved. This is
   consistent with A3 breaking both.
5. **The probability bound omits the forking factor.** Extracting `r` requires two
   forgeries on the same `R` with different hash values, obtained by rewinding. Equation
   (13) states its bound with no forking-lemma term.

There is also a structural problem. The adversarial model of Section 3.2 is imported from
Zhang et al., a paper on certificate-less key agreement. No existential unforgeability
game for an aggregate signature appears anywhere in the paper.

# 6. Re-derivation of the performance analysis

## 6.1 Method

Rather than recount Table 4 by inspection, we instrumented the reference implementation
with counters for `Te.m`, `Te.sm`, `Te.a` and `Th`, and read the counts back from a real
execution. The corrected figures below are therefore derived from running code. Absolute
times use the paper's own Table 3 constants, so they are directly comparable with the
paper's own numbers.

For the five compared schemes we do not have implementations. For those we check only
whether each cell's printed number follows from its printed formula.

## 6.2 Table 4 is internally inconsistent

Three of eighteen cells disagree with themselves.

| Row | Formula yields | Paper prints |
|----------------------------------|------------------|------------------|
| Horng et al., aggregate verify | 12.6330 + 4.8480n | 12.6330 + 4.4198n |
| Cui et al., aggregate verify | 0.8840 + 4.8553n | 6.2973n |
| Xiong et al., individual verify | 20.4642 | 19.2262 |

The first is explicable. `4.4198 = TH + Te.sm`, so `Te.sm` at 0.0138 appears to have been
used where the formula specifies `Te.m` at 0.4420. We could not reconstruct the other two.

The running text of Section 5.3.1 also contradicts Table 4 twice for Horng et al. The
text gives "2Tbp + Te.m + TH ~ 17.481 ms" and "2Tbp + nTe.m + nTH ~ 12.633 + 4.4198n",
but both numeric values require three pairings, which is what Table 4 correctly states.

## 6.3 The ECLAS row is wrong

Instrumented counts:

```
sign               Te.m = 1,  Th = 1
individual verify  Te.m = 3,  Te.a = 3,  Th = 2
aggregate (n=10)   Te.m = 21, Te.a = 39, Th = 20
```

| Phase | Table 4 | Corrected | Table 4 (ms) | Corrected (ms) |
|--------------------|--------------|------------------------------------|------------|------------------|
| Message signing | 2Te.m + Th | Te.m + Th | 0.8841 | 0.4421 |
| Individual verify | 2Te.m + Th | 3Te.m + 3Te.a + 2Th | 0.8841 | 1.3316 |
| Aggregate verify | 2nTe.m + nTh | (2n+1)Te.m + (4n-1)Te.a + 2nTh | 0.8841n | 0.8914n + 0.44 |

Signing performs exactly one scalar multiplication, `R_i = r_i*P`. Everything else is
arithmetic modulo `q`, which Section 5.3 explicitly excludes from the count. Table 4
charges two.

Individual verification, equation (6), performs three scalar multiplications, namely
`S_i*P`, `h_i*R_i` and `h_i0*Ppub`, together with three point additions and two hash
evaluations. Table 4 charges two scalar multiplications and one hash, and no additions.

## 6.4 The comparison reverses

The paper's efficiency claim rests on comparison with Kamil et al., listed at 0.8859 ms
for individual verification. Corrected, ECLAS costs 1.3316 ms:

```
1.3316 / 0.8859 = 1.503
```

That is about 50 percent slower, not faster. The claim that ECLAS "has all over
computation efficiency compared to the rest of the scheme except [13]" does not survive a
correct count of the paper's own equations.

![The paper's efficiency claim, recounted. Analytical costs using the paper's own
Table 3 constants.](../results/fig_cost_model_corrected.png)

We record one point in the paper's favour. The correction improves ECLAS at signing,
where at 0.4421 ms it becomes the cheapest scheme in Table 4, ahead of Cui et al. at
0.4439 ms. The reversal is confined to verification. In a VANET, however, verification
dominates, because every vehicle verifies every message it receives while signing only
its own.

## 6.5 Communication overhead

Section 5.3.2 charges `4 x 40 + 20 + 4 = 184` bytes, treating `ID_i` as a single group
element. Section 4 defines `ID_i = PID1 || PID2 || T_i`, which is `40 + 20 + 4 = 64`
bytes.

| Measure | Bytes |
|---------|-------|
| Paper's figure | 184 |
| Corrected | 208 |
| Understatement | 24 (13 percent) |
| With point compression, which the paper does not consider | 132 |

Point compression transmits one coordinate plus a parity bit, so 21 bytes rather than 40,
at the cost of one field square root at the receiver. A 37 percent reduction is material
on an IEEE 802.11p channel.

Aggregation as written also yields no bandwidth saving at all. Equation (7) emits every
`(R_i, S_i)`, and Table 5 accordingly reports `184n` bytes for `n` messages, which is
simply `n` independent messages.

## 6.6 Obsolete security level

Table 3 is imported from He et al. at 80-bit security. NIST SP 800-57 Part 1 Revision 5
disallowed 80-bit security after 2013. Contemporary deployments need at least 112-bit,
and in practice 128-bit. Our implementation supports both secp160r1 and secp256r1, so the
comparison can be repeated at a defensible security level. That forms part of the
end-semester work.

# 7. The scheme as printed does not run

Seven points at which the text is ambiguous or self-contradictory. Each is documented in
`code/eclas.py` together with the minimal resolution we adopted.

| ID | Defect | Effect |
|------|--------------------------------------------------|------------------------------|
| D1 | Equation (2) and the partial key reduce `mod p`, but the group order is `q` | verification fails when `p` differs from `q` |
| D2 | Equation (9) omits `Q_ID`, which is present in (1) and (5) | honest aggregates are rejected |
| D3 | Equation (7) emits every `(R_i, S_i)`, which is not an aggregate | no compression |
| D4 | `H1 : G -> Z_q*` in Section 4 against `{0,1}* -> Z_q*` in Table 1 | type inconsistency |
| D5 | The trace equation appears in four mutually inconsistent forms | only one is self-consistent |
| D6 | Hashes are never instantiated, and `||` is not length-prefixed | latent input ambiguity |
| D7 | The byte encoding of `RID` for the XOR is unspecified | implementation-defined |

D2 is the substantive one, and it is pinned as a regression test. Honest aggregates verify
under the corrected hash and are rejected under equation (9) as printed.

# 8. Reproduction

All results are reproduced by a single command:

```
cd code
python3 run_all.py
```

Python 3.8 or newer, with no third-party packages. Output is written to `results/`.
The one exception is the figure in Section 6.4, which is redrawn with matplotlib if it
is installed and otherwise left as the committed PNG; nothing else depends on it.
Individual components can be run separately: `attacks.py` for the five attacks,
`cost_model.py` for the corrected tables, `tests.py` for the test suite, and `eclas.py` for
the implementation self-test.

# 9. Conclusions and end-semester plan

ECLAS is universally forgeable by an unregistered outsider at the cost of three scalar
multiplications, and four other claimed security properties fail alongside it. The proof
admits this because its public key replacement oracle assumes the adversary discloses the
discrete logarithm of the substituted key. Independently of security, the paper's
efficiency claim reverses under a correct count of its own verification equation, and the
scheme as printed does not verify honest aggregate signatures.

One sentence carries the result. The scheme never certifies the vehicle's public key, and
the uncertified public key is the term that cancels the KGC's contribution out of the
verification equation.

We want to be precise about what this does and does not say. It is not a claim that the
design is unsound. The setting, the two-authority split, the pairing-free direction and the
aggregate structure of Section 1.4 all stand, and we keep them. The defect is a single
missing binding between the vehicle's public key and the KGC's contribution, together with
a proof whose public key replacement oracle assumes that binding away. Both are correctable,
and the correction is free.

For the end-semester submission we will develop ECLAS+, applying four targeted changes:
binding `vpk` into the KGC's implicit certificate, moving the pseudonym randomness to the
TRA, per-pseudonym key material, and one consistent hash with a genuine aggregate. This
will be accompanied by a security argument against a correctly stated Type-1 adversary,
benchmarks at 128-bit security with randomised batch verification, and the algebraic and
encoding optimisations the original overlooks.

# References

1. T. F. Vallent, D. Hanyurwimfura, C. Mikeka. Efficient Certificate-Less Aggregate
   Signature Scheme with Conditional Privacy-Preservation for Vehicular Ad Hoc Networks
   Enhanced Smart Grid System. *Sensors* 21(9):2900, 2021.
2. S. S. Al-Riyami, K. G. Paterson. Certificateless Public Key Cryptography. *ASIACRYPT
   2003*, LNCS 2894, pages 452 to 473.
3. D. He, S. Zeadally, B. Xu, X. Huang. An Efficient Identity-Based Conditional
   Privacy-Preserving Authentication Scheme for Vehicular Ad Hoc Networks. *IEEE TIFS*
   10(12):2681 to 2691, 2015. Reference 17 of the paper, and the source of Table 3.
4. J. Cui, J. Zhang, H. Zhong, R. Shi, Y. Xu. An Efficient Certificateless Aggregate
   Signature Without Pairings for Vehicular Ad Hoc Networks. *Information Sciences*
   451:1 to 15, 2018. Reference 13.
5. I. A. Kamil, S. O. Ogundoyin. An Improved Certificateless Aggregate Signature Scheme
   Without Bilinear Pairings for Vehicular Ad Hoc Networks. *JISA* 44:184 to 200, 2019.
   Reference 23, and the comparison baseline that reverses.
6. L. Cheng, Q. Wen, Z. Jin, H. Zhang, L. Zhou. Cryptanalysis and Improvement of a
   Certificateless Aggregate Signature Scheme. *Information Sciences* 295:337 to 346,
   2015. Reference 20.
7. M. Bellare, G. Neven. Multi-Signatures in the Plain Public-Key Model and a General
   Forking Lemma. *ACM CCS 2006*, pages 390 to 399.
8. NIST SP 800-57 Part 1 Revision 5. Recommendation for Key Management, Part 1, General.
   May 2020.
