# Mid-Semester Submission: Research in Information Security

**Topic 6.** T. F. Vallent, D. Hanyurwimfura, C. Mikeka, *"Efficient Certificate-Less
Aggregate Signature Scheme with Conditional Privacy-Preservation for Vehicular Ad Hoc
Networks Enhanced Smart Grid System"*, **Sensors 2021, 21(9), 2900**. DOI:
10.3390/s21092900

**Team:** 3 members. **Deliverables in this folder:** report, presentation, code, results.

---

## 0. How to read this document

This is the complete A-to-Z account of the mid-semester work: what the paper says, what
we did, what we found, and how to reproduce every claim. It is written so that a reader
who has never seen the paper can follow it end to end.

If you only have five minutes, read Section 2 (Summary of findings) and Section 6.1 (the
root cause). If cryptography is not your field, read `EXPLAINED.md` first: it covers the
same ground with no background assumed.

**What this work claims, and what it does not.** The scheme is universally forgeable, and
we demonstrate that with running code. That is not a claim that the design is unsound. Its
setting, its split of the trusted authority into two mutually exclusive parts, its
pairing-free direction and its aggregate structure are all sound, and the end-semester
repair keeps every one of them. The defect is a single missing binding between the
vehicle's public key and the KGC's contribution, and closing it costs nothing at runtime.
Section 1.4 of the report sets out what the scheme gets right before anything is attacked.

**Reproduce everything with one command:**

```
cd code
python3 run_all.py
```

No third-party packages are needed. Python 3.8 or newer, standard library only. The run
takes a few seconds and rewrites every file in `results/`.

---

## 1. What this folder contains

```
Mid_Submission/
  README.md                     this document
  report/
    Mid_Report.md               the formal submission report, source
    Mid_Report.pdf              the formal submission report, for printing
  EXPLAINED.md                  plain-language explanation, no background assumed
  PRESENTING.md                 speaker guide for the deck
  presentation/
    Mid_Presentation.html       the mid-semester slide deck (current, 16 slides)
    Mid_Presentation.pptx       earlier 14-slide version of the same deck
  code/
    curve.py                    elliptic curve arithmetic + operation counters
    eclas.py                    reference implementation of the paper's scheme
    attacks.py                  the five attacks, executable
    cost_model.py               re-derivation of the paper's Tables 3, 4 and 5
    tests.py                    28 unit and regression tests (21 run here;
                                the 7 ECLAS+ tests skip, see End_Submission)
    figures.py                  regenerates the figure (needs matplotlib)
    run_all.py                  reproduces every result into ../results/
    requirements.txt            no dependencies for anything except figures.py
  results/
    00_curve_selftest.txt       curve arithmetic verification
    01_reference_correctness.txt  proof that our ECLAS implementation is faithful
    02_attacks.txt              output of the five attacks
    03_cost_model.txt           corrected cost and communication tables
    06_tests.txt                full test-suite output
    fig_cost_model_corrected.png  the efficiency claim, recounted
```

---

## 2. Summary of findings

We implemented the scheme, verified our implementation is faithful, and then attacked
it.

**The scheme is universally forgeable.** An attacker who has never registered with the
system, holds no key of any kind, and solves no hard problem can produce messages that
every RSU and every vehicle will accept, under any identity of its choosing, including
the identity of a specific victim. The forgery costs three scalar multiplications, about
12 milliseconds in our unoptimised Python implementation.

Five attacks, all executable in `code/attacks.py`, all succeeding:

| ID | Attack | Property destroyed |
|----|--------|--------------------|
| A1 | Universal forgery by public key substitution | message authentication (SF-1), non-repudiation, Sybil resistance |
| A2 | Targeted impersonation of a named vehicle | impersonation resistance (SF-6), traceability (SF-3) |
| A3 | Pseudo-identity binding failure | traceability (SF-3); refutes the Section 5.2 anonymity argument |
| A4 | Unlinkability failure via the static public key | unlinkability (SF-4) |
| A5 | Aggregate coalition forgery | aggregate unforgeability, which the paper never proves |

Beyond security, the paper's own numbers do not survive checking:

- Individual verification is **understated**. Equation (6) performs three scalar
  multiplications; Table 4 charges two. Corrected, ECLAS verification costs 1.3316 ms
  against 0.8841 ms as claimed, which makes it about **50 percent slower** than Kamil et
  al. [23] at 0.8859 ms, which is the exact comparison the paper uses to claim
  superiority. **The headline efficiency result reverses.**
- Signing is **overstated**: one scalar multiplication, not two (0.4421 ms, not 0.8841
  ms).
- Communication overhead is **understated**: 208 bytes per message, not 184, because
  `ID_i = PID1 || PID2 || T_i` is charged as a single group element.
- **Three of the eighteen rows of Table 4 are internally inconsistent**: the number
  printed does not follow from the formula printed in the same cell.
- Equation (9) omits a term that equations (1) and (5) include, so **honestly generated
  aggregate signatures fail aggregate verification**. The scheme as printed does not
  work.

**Prior work check.** We searched for an existing cryptanalysis of this paper and found
none. The one later paper we found that engages with it (Future Internet 15(8):266,
2023) criticises it on efficiency grounds only. We cannot prove nobody has done this,
but we found no published break.

---

## 3. Background: what the paper is trying to do

### 3.1 The setting

A **VANET** (Vehicular Ad hoc Network) is the wireless network formed by vehicles
talking to each other and to roadside infrastructure. In this paper it is combined with
a **smart grid**: electric vehicles negotiate charging and discharging with the grid, so
the messages carry economic value, not just traffic warnings.

Four kinds of entity:

- **OBU.** On-Board Unit, the computer in a vehicle. Limited compute. Broadcasts a
  status message every 100 to 300 ms.
- **RSU.** Road Side Unit, roadside infrastructure. More powerful than an OBU but still
  constrained. Must verify roughly 600 to 2000 messages per second.
- **KGC.** Key Generation Centre. Issues partial private keys. Holds master key `alpha`.
- **TRA.** Tracing Authority. Issues pseudo-identities and can reverse them to real
  identities. Holds master key `beta`.

KGC and TRA together form the Trusted Authority (TA), and are assumed honest but
curious.

### 3.2 The security requirements the paper sets itself

Section 1 lists them; Table 2 scores schemes against them as SF-1 to SF-6.

- **SF-1 Message integrity and authentication.** A receiver can tell a genuine message
  from a tampered or invented one.
- **SF-2 Anonymity (privacy).** An eavesdropper cannot learn a vehicle's real identity.
- **SF-3 Traceability and revocability.** The TRA, and only the TRA, can reverse a
  pseudonym to a real identity when a vehicle misbehaves.
- **SF-4 Unlinkability.** An eavesdropper cannot tell that two messages came from the
  same vehicle.
- **SF-5 No key escrow.** The KGC, despite holding the master key, cannot sign on a
  vehicle's behalf.
- **SF-6 Resistance to common attacks.** Replay, modification, impersonation,
  man-in-the-middle, stolen verifier table.

Together SF-2 plus SF-3 are called **conditional privacy preservation**: anonymous to
everyone, reversible by the authority.

### 3.3 Why certificate-less, and why aggregate

**Certificate-less** cryptography (Al-Riyami and Paterson, 2003) sits between
certificate-based PKI and identity-based cryptography. In PKI every public key needs a
certificate, which costs bandwidth and management. In identity-based cryptography the
KGC knows every private key, which is the **key escrow** problem. Certificate-less
splits the private key in two: the KGC contributes a **partial private key** derived
from the identity, and the user contributes a **secret value** the KGC never sees.
Neither party alone can sign. No certificates are transmitted.

The price is that a certificate-less public key carries no certificate, so **nothing
proves the public key in a message belongs to the claimed identity.** Defending against
an attacker who substitutes public keys is therefore the central security obligation of
any certificate-less scheme. That obligation is the one this paper fails.

**Aggregate** signatures compress n signatures from n signers on n messages into one
short object that can be checked in a single test. In a VANET an RSU collects many
signatures and forwards one aggregate, saving bandwidth and verification time.

---

## 4. The ECLAS scheme, algorithm by algorithm

Notation follows the paper. `P` is the generator of a prime-order group `G` on an
elliptic curve over `F_p`; `q` is the order of `P`; `||` is concatenation and `XOR` is
exclusive-or. Scalars live in `Z_q*`.

### Setup

KGC picks master key `alpha` in `Z_q*` and publishes `Ppub = alpha*P`. TRA picks master
key `beta` in `Z_q*` and publishes `Tpub = beta*P`. Three hash functions `H1`, `H2`,
`H3` map into `Z_q*`. Public parameters: `{P, p, q, E, G, H1, H2, H3, Ppub, Tpub}`.

### Pseudo-Identity Generation (TRA)

1. Vehicle `V_i` with real identity `RID_i` picks random `k_i`, computes `PID1 = k_i*P`,
   and sends `(RID_i, PID1)` to the TRA over a secure channel.
2. TRA computes `PID2 = RID_i XOR H1(beta*PID1 || T_i || Tpub)`, where `T_i` is the
   validity period.
3. The pseudo-identity is `ID_i = (PID1 || PID2 || T_i)`, sent to the vehicle and to the
   KGC.
4. To trace, the TRA recovers `RID_i = PID2 XOR H1(beta*PID1 || T_i || Tpub)`.

### Partial Private Key Extraction (KGC)

5. KGC picks random `d_i`, sets `Q_ID_i = d_i*P`, and computes

   ```
   psk_i = d_i + H2(ID_i || Q_ID_i) * alpha   mod q
   ```

6. The vehicle checks `psk_i*P = Q_ID_i + H2(ID_i || Q_ID_i)*Ppub`.

**Note what `H2` binds: the identity and the KGC's own point. Not the vehicle's public
key. This is the flaw.**

### Vehicle Key Generation

7. Vehicle picks secret value `x_i`, sets `vpk_i = x_i*P`, and forms the full private
   key `sk_i = x_i + psk_i`.

**Note that this happens once per vehicle in the paper's text, not once per
pseudo-identity. This is the second flaw.**

### Sign

8. Pick random `r_i`, set `R_i = r_i*P`.
9. `h_i = H3(M_i || ID_i || Q_ID_i || vpk_i || R_i || t_i)`     ... equation (1)
10. `S_i = h_i*r_i + sk_i mod q`                                 ... equation (2)
11. Signature `sigma_i = (R_i, S_i)`; broadcast `(ID_i, Q_ID_i, vpk_i, M_i, t_i,
    sigma_i)`.

### Individual Verify

12. `h_i0 = H2(ID_i || Q_ID_i)`                                  ... equation (4)
13. `h_i  = H3(M_i || ID_i || Q_ID_i || vpk_i || R_i || t_i)`    ... equation (5)
14. Accept if

    ```
    S_i*P = h_i*R_i + vpk_i + Q_ID_i + h_i0*Ppub                 ... equation (6)
    ```

    Correctness: `S_i*P = (h_i*r_i + x_i + psk_i)*P
    = h_i*R_i + vpk_i + Q_ID_i + h_i0*Ppub`, since `psk_i*P = Q_ID_i + h_i0*Ppub`.

### Aggregate and Aggregate Verify

15. RSU computes `S = sum_i S_i`, and equation (7) outputs the aggregate.
16. Accept if

    ```
    S*P = sum_i h_i*R_i + sum_i vpk_i + sum_i Q_ID_i + sum_i h_i0*Ppub   ... eq. (10)
    ```

---

## 5. What we did

Five steps, in this order.

1. **Read and formalise.** Transcribe all eight algorithms into precise notation and
   record every point where the paper is ambiguous or self-contradictory. Seven such
   points, recorded as D1 to D7 (Section 8).
2. **Implement faithfully.** Build a reference implementation with no dependencies, on
   two curves, and prove it correct: honest signing verifies, tampering is rejected,
   aggregation verifies, tracing recovers the real identity. This matters. Without it,
   an "attack" might just be our own bug. See `results/01_reference_correctness.txt`.
3. **Attack.** Work out the algebra of the verification equation, find the cancellation,
   and turn each attack into runnable code with a pass/fail verdict.
4. **Instrument, do not hand-count.** Rather than recounting Table 4 by eye, we put
   operation counters inside the curve arithmetic and read the counts back out of a real
   execution. The corrected table is derived from code, not from us squinting at
   equations.
5. **Test.** Pin every finding as a unit test, so a marker can run the suite and watch
   each claim pass.

### 5.1 What we deliberately did NOT do

Stated for honesty, and because the choices are defensible:

- **No C or Rust implementation.** Pure Python is 10 to 100 times slower than optimised
  C. Since every scheme is measured with the same arithmetic on the same machine, the
  relative comparison is sound, and the analytical model in `cost_model.py` uses the
  paper's own constants so it is directly comparable with the paper's own table.
- **No network simulation (NS-3, SUMO).** The verification cost is linear in the number
  of messages, with R-squared above 0.998 in our measurements, so the throughput
  question is answered by arithmetic rather than simulation.
- **No formal proof of a repaired scheme.** That is the end-semester deliverable.

---

## 6. Findings, part one: security

### 6.1 The root cause, in one paragraph

Verification, equation (6), is

```
S*P = h*R + vpk + Q_ID + h0*Ppub          with   h0 = H2(ID || Q_ID)
```

Write `A = vpk + Q_ID + h0*Ppub`. This bundle is the only thing carrying the KGC's
authority; if the attacker learns the discrete logarithm of `A`, he can sign. Now: the
scheme certifies nothing about `vpk`. The paper says so itself, in its Stolen Verifier
Table argument: *"both the TA side ... and the user side ... do not require a check
list."* A verifier therefore accepts whatever `vpk` arrives in the packet. And `h0`
depends on `ID` and `Q_ID` only, **not** on `vpk`. So the attacker may choose `vpk`
**last**:

```
vpk* = w*P - Q_ID - h0*Ppub               (every term is public)
```

which forces `A = w*P` for a `w` he chose himself. Verification collapses to `S*P = h*R
+ w*P`, satisfied by `R = r*P` and `S = h*r + w`. There is no circularity, because
`vpk*` is fixed before `h = H3(... || vpk* || R || t)` is evaluated.

### 6.2 A1: universal forgery

**Attacker model:** an outsider. Not registered. No partial private key. No master key.
Knows only the published parameters.

**Procedure:**

1. Invent a pseudo-identity `ID*`. `PID1` must be a group element; `PID2` and `T` are
   arbitrary strings. Nobody can check that the TRA ever issued it, because the scheme
   has no mechanism for it.
2. Pick any point `Q*`. Compute `h0 = H2(ID* || Q*)`.
3. Pick random `w`. Set `vpk* = w*P - Q* - h0*Ppub`.
4. Pick random `r`. Set `R = r*P`.
5. Compute `h = H3(M* || ID* || Q* || vpk* || R || t*)`.
6. Set `S = h*r + w mod q`.
7. Broadcast `(ID*, Q*, vpk*, M*, t*, (R, S))`.

**Verification:** `h*R + vpk* + Q* + h0*Ppub = h*r*P + w*P = S*P`. Accepted.

**Cost:** three scalar multiplications and two hashes. Measured at about 12 ms in our
implementation on secp256r1; microseconds in optimised C.

**Consequences.** Message authentication is gone. So is non-repudiation, since any
vehicle can now say "somebody forged that". So is Sybil resistance, since the attacker
can mint unlimited identities. And the forged identity is **permanently anonymous**: its
`PID2` was never produced by the TRA, so tracing it yields meaningless bytes and there
is nobody to prosecute.

### 6.3 A2: targeted impersonation and framing

The same forgery, but reusing a victim's `ID_i` and `Q_ID_i`, both of which the victim
broadcasts in clear in every message. Only `vpk` is substituted, and no verifier can
tell.

Our run produces an accepted vehicle-to-grid transaction attributed to a pseudo-identity
that the TRA traces to `MH12AB1234`, the victim's actual real identity. In a system
where charging transactions carry money, this is fraud that lands on an innocent party,
and the victim has no way to repudiate it.

### 6.4 A3: the pseudonym binds nothing

Section 5.2 argues:

> *"Without knowledge of the TRA's master private key beta, no other party can know the
> vehicle's real identity RID_i, since it requires beta to calculate
> H1(beta.PID1||T_i||Tpub)."*

This is false for the one party that matters. `PID1 = k*P` is chosen by the **vehicle**,
so

```
beta * PID1  =  beta * k * P  =  k * (beta*P)  =  k * Tpub
```

and `k` is the vehicle's own value while `Tpub` is public. The mask is a Diffie-Hellman
value shared between the vehicle and the TRA, not a TRA secret. Our run confirms the two
masks are byte-identical.

Two consequences:

- `PID2` authenticates nothing. Combined with A1, an attacker mints a pseudo-identity
  whose `PID2` decodes to any real identity he likes and produces accepted messages
  under it. Our run frames `KA05XY9999`.
- `k` sits on the OBU as a **de-anonymisation trapdoor**. Anyone who extracts it from a
  single compromised vehicle can reverse that vehicle's pseudonyms without `beta`.

### 6.5 A4: unlinkability is not achieved

Section 4 step 3 generates `x_i` once, per **vehicle**: *"The vehicle, V_i, randomly
selects a secret value x_i ... and then calculates its corresponding public key vpk_i =
x_i.P."* And `vpk_i` is broadcast in every single message.

Rotating the pseudo-identity changes `ID_i` and `Q_ID_i` but leaves `vpk_i` unchanged. A
passive eavesdropper just groups messages by the `vpk` field.

Our experiment: 5 vehicles, 4 pseudonyms each, 5 messages per pseudonym, giving 100
messages under 20 distinct pseudo-identities. Clustering on `vpk` alone recovers exactly
5 groups, one per vehicle, with no errors. No keys, no computation.

Table 2 of the paper marks SF-4 as satisfied for ECLAS, and marks Alazzawi et al. [47]
and Bayat et al. [53] as failing it. That column is wrong.

### 6.6 A5: the aggregate is forgeable too

Aggregate verification checks only the **sum** `S = sum_i S_i`, with no per-signature
randomisers. Let the honest vehicle's bundle be `A_1 = vpk_1 + Q_1 + h_10*Ppub`, whose
discrete logarithm the attacker does not know. The attacker takes a second slot in the
aggregate and sets

```
vpk_2 = w*P - A_1 - Q_2 - h_20*Ppub
```

so that `A_1 + A_2 = w*P`. He then produces `S = h_1*r_1 + h_2*r_2 + w` with `r_1, r_2`
of his own choosing. The aggregate verifies.

The forged aggregate carries the honest vehicle's **genuine, unmodified** `ID`, `Q_ID`
and `vpk`, next to a message it never signed. Our run confirms the RSU accepts it, and
that the honest slot alone is not a valid individual signature.

Note the asymmetry with the individual case: an aggregate transmits no individual `S_i`,
so the usual small-exponent randomiser test cannot be bolted on. The repair has to be
structural. Note also that **the paper never proves aggregate unforgeability at all**.
Theorems 1 and 2 concern individual signatures only.

### 6.7 Corrected version of the paper's Table 2

| Feature | Paper's claim | Our finding | Evidence |
|---------|---------------|-------------|----------|
| SF-1 Integrity and authentication | yes | **no** | A1 |
| SF-2 Anonymity | yes | yes against a passive outsider, but see SF-4 | n/a |
| SF-3 Traceability and revocability | yes | **no** | A1, A2, A3 |
| SF-4 Unlinkability | yes | **no** | A4 |
| SF-5 No key escrow | yes | literally true, but vacuous: anyone at all can forge | A1 |
| SF-6 Resistance to common attacks | yes | **no** (impersonation, modification) | A1, A2 |

On SF-5 we are being precise rather than generous: the KGC alone genuinely cannot
compute `sk_i = x_i + psk_i` without `x_i`. But the property is supposed to stop the KGC
producing accepted messages, and via A1 the KGC can do that as easily as anyone else. A
property that holds only against an attacker who chooses not to use the easy attack is
not a security property.

---

## 7. Findings, part two: the security proof

The scheme is broken, so the proof must be wrong. Where?

**The gap that matters.** In the Type-1 game, the `Public-Key-replacement(ID, pk')` query
is simulated as: *"When A1 executes the query with (ID, pk'), where Q'_ID = d'.P, vpk'_i
= x'_i.P ... then F sets ... x_i = x'_i."* The simulator receives the discrete logarithm
`x'_i` of the replaced public key. **A real Type-1 adversary is under no obligation to
know it.** Our A1 attacker sets `vpk* = w*P - Q* - h0*Ppub` and never learns `x* =
dlog(vpk*)`, and does not need it. The model assumes away exactly the capability the
attack uses.

Five further defects:

1. **Theorem 2 mixes three different problems.** It is stated under ECDL. The proof then
   says *"F is given a ECCDH problem instance, (P, Q) to compute x, y in Z_q* so that Q
   = xyP"*. An ECCDH instance is `(P, xP, yP)` with the task of computing `xyP`, not
   this. It concludes by *"deriv[ing] the value of y as an output of ECDL problem"*.
2. **The Type-1 Create query is algebraically wrong.** It sets `Q_ID = a.Ppub + b.P`,
   `psk = b`, `h2 = a`, and asserts the consistency check `psk*P = Q_ID + h2*Ppub`. But
   `Q_ID + h2*Ppub = a*Ppub + b*P + a*Ppub = 2a*Ppub + b*P`, whereas `psk*P = b*P`. The
   sign is wrong: it should be `Q_ID = b*P - a*Ppub`.
3. **The sign simulation is distinguishable.** It sets `R = P` for every simulated
   signature, that is `r = 1` always. Real signatures have uniformly random `R`. An
   adversary that looks at `R` tells the simulation from the real game immediately, so
   the simulation is not sound.
4. **`H1` is never modelled.** It does not appear in the parameter list handed to the
   adversary (`{P, p, q, E, G, H2, H3, Ppub, Tpub}`) and gets no oracle. But `H1` is the
   entire protection on the pseudonym-to-identity binding, so anonymity and traceability
   are never proved, which is consistent with A3 breaking them.
5. **Equation (13) omits the forking factor.** Extracting `r` needs two signatures on
   the same `R` with different hash values, which requires rewinding. The stated
   probability `(1 - q_h*q_c/q)(1 - q_h^2/q)(1/q_c)*e` has no forking-lemma term.

And structurally: Section 3.2 borrows its adversarial model from Zhang et al. [52], a
paper on certificate-less **key agreement**. There is no EUF-CMA game for an aggregate
signature anywhere in the paper.

---

## 8. Findings, part three: the paper as printed does not run

Seven places where the text is ambiguous or self-contradictory. Each is recorded in the
docstring of `code/eclas.py` as D1 to D7, with the minimal choice we made.

| ID | Defect | Effect |
|----|--------|--------|
| D1 | Equation (2) and the partial key reduce `mod p`; the group order is `q` | verification fails whenever `p != q` |
| D2 | Equation (9) omits `Q_ID` that equations (1) and (5) include | **honest aggregate signatures are rejected** |
| D3 | Equation (7) emits every `(R_i, S_i)`, which is not an aggregate | aggregation compresses nothing |
| D4 | `H1 : G -> Z_q*` in Section 4, `{0,1}* -> Z_q*` in Table 1 | type error; Section 4 applies it to a concatenation |
| D5 | The trace equation appears in **four** mutually inconsistent forms | only one is self-consistent |
| D6 | Hash functions are never instantiated, and `||` is not length-prefixed | latent ambiguity in the hash inputs |
| D7 | The byte encoding of `RID` for the XOR is unspecified | implementation-defined |

D2 is the serious one and is pinned as a test. `results/01_reference_correctness.txt`
shows honest aggregates verifying under the corrected hash and being **rejected** under
equation (9) as printed.

On D5, the four forms are: Section 4 generation `PID2 = RID XOR H1(beta*PID1||T||Tpub)`;
Section 4 revocation `RID = PID2 XOR H1(beta||T||Tpub)`; Section 5.2 anonymity `RID = ID
XOR H1(beta*PID1||T||Tpub)`; Section 5.2 traceability, labelled revocation but actually
generation, `PID2 = RID XOR H1(beta*PID1||T||Tpub)`.

---

## 9. Findings, part four: the performance claims

### 9.1 Table 4 is internally inconsistent

Each cell of Table 4 gives a formula and a number. Evaluating each formula against the
paper's own Table 3 constants, three of eighteen cells disagree with themselves:

| Row | Formula gives | Paper prints |
|-----|---------------|--------------|
| Horng et al. [27], aggregate verify | 12.6330 + 4.8480n | 12.6330 + 4.4198n |
| Cui et al. [13], aggregate verify | 0.8840 + 4.8553n | 6.2973n |
| Xiong et al. [55], individual verify | 20.4642 | 19.2262 |

The Horng discrepancy is explained: 4.4198 = TH + Te.sm, so `Te.sm` (0.0138) was
substituted for `Te.m` (0.4420). We could not reconstruct the other two.

Separately, the running text of Section 5.3.1 contradicts Table 4 twice for Horng et
al.: the text says *"2Tbp + Te.m + TH ~ 17.481 ms"* and *"2Tbp + nTe.m + nTH ~ 12.633 +
4.4198n"*, but 17.481 and 12.633 only follow from **3** Tbp, which is what Table 4 says.

### 9.2 The ECLAS row is wrong, and the error reverses the conclusion

Rather than recount by hand, we instrumented the implementation and read the counters
back from a real execution:

```
sign             {'Te_m': 1, 'Th': 1}
individual       {'Te_m': 3, 'Te_a': 3, 'Th': 2}
aggregate (n=10) {'Te_m': 21, 'Te_a': 39, 'Th': 20}
```

| Phase | Table 4 says | Actually | Table 4 (ms) | Actually (ms) |
|-------|--------------|----------|--------------|---------------|
| Message signing | 2Te.m + Th | Te.m + Th | 0.8841 | **0.4421** |
| Individual verify | 2Te.m + Th | 3Te.m + 3Te.a + 2Th | 0.8841 | **1.3316** |
| Aggregate verify | 2nTe.m + nTh | (2n+1)Te.m + (4n-1)Te.a + 2nTh | 0.8841n | **0.8914n + 0.44** |

Signing performs exactly one scalar multiplication, `R_i = r_i*P`; everything else is
arithmetic mod q, which Section 5.3 explicitly excludes from the count. Table 4 charges
two, overstating it.

Individual verification, equation (6), performs three: `S_i*P`, `h_i*R_i` and
`h_i0*Ppub`, plus three point additions and two hashes. Table 4 charges two scalar
multiplications, no additions and one hash, understating it.

**Why this matters.** The paper's argument for superiority rests on beating Kamil et al.
[23]. Table 4 lists Kamil at 0.8859 ms for individual verification. Corrected, ECLAS
costs 1.3316 ms, about **50 percent slower**. The claim that ECLAS "has all over
computation efficiency compared to the rest of the scheme except [13]" does not survive
a correct count of its own equations.

There is an interesting nuance worth stating fairly: the correction **helps** ECLAS on
signing, where it becomes the cheapest scheme in the table at 0.4421 ms against Cui's
0.4439 ms. It is verification that collapses, and verification is what dominates in a
VANET, because every vehicle verifies every message it hears.

### 9.3 The comparison is done at an obsolete security level

Table 3's constants come from He et al. [17], measured at **80-bit security**. NIST SP
800-57 Part 1 Rev. 5 disallowed 80-bit security after 2013. Any deployment today needs
at least 112-bit, in practice 128-bit. Our implementation runs on both secp160r1
(80-bit, matching the paper) and secp256r1 (128-bit, realistic) so the comparison can be
redone honestly. That is part of the end-semester work.

### 9.4 Communication overhead is understated

Section 5.3.2 charges ECLAS `4 x 40 + 20 + 4 = 184` bytes, treating `ID_i` as one group
element. Section 4 defines `ID_i = PID1 || PID2 || T_i`, which is 40 + 20 + 4 = 64
bytes.

| | Bytes |
|---|---|
| Paper's count | 184 |
| Corrected | **208** |
| Understated by | 24 (13 percent) |
| With point compression, which the paper never considers | **132** |

Point compression transmits a point as one coordinate plus a sign bit, 21 bytes instead
of 40, at the cost of one field square root at the receiver. On a bandwidth-constrained
IEEE 802.11p channel a 37 percent reduction is not a rounding error.

And aggregation saves no bandwidth at all as written, because equation (7) emits every
`(R_i, S_i)`; Table 5 duly reports 184n bytes for n messages, exactly n independent
messages.

---

## 10. How to reproduce every claim

```
cd code
python3 run_all.py          # everything, a few seconds
python3 attacks.py          # just the five attacks
python3 cost_model.py       # just the corrected tables
python3 tests.py            # just the tests (21 run, 7 ECLAS+ tests skip)
python3 eclas.py            # just the reference-implementation self-test
python3 figures.py          # redraw the figure (needs matplotlib)
```

Output is written to `../results/`. Every number quoted in this document and in the
report comes from those files.

**The single most convincing demonstration**, and the one to run live in the
presentation:

```
$ python3 attacks.py
  [BROKEN ] A1  Universal forgery by public key substitution
  ...
  5 of 5 attacks succeeded.
```

---

## 11. Division of work

| Member | Owns | Should be able to defend in the viva |
|--------|------|--------------------------------------|
| A, cryptanalysis | Sections 4, 6, 7; `attacks.py` | why `vpk` cancels the KGC term; why there is no circularity; what a Type-1 adversary is allowed to do and why the paper's model is too weak |
| B, implementation | Sections 5, 10; `curve.py`, `eclas.py`, `tests.py` | why we instrument rather than hand-count; why Jacobian coordinates; the seven deviations D1 to D7 and why each choice is minimal |
| C, analysis and writing | Sections 2, 3, 8, 9; `cost_model.py`; report and deck | the corrected Tables 2, 4 and 5; why the Kamil comparison reverses; why 80-bit security is obsolete |

Everyone should be able to state the root cause in Section 6.1 from memory. It is one
sentence and it carries the whole project.

---

## 12. What comes next (end-semester)

1. **ECLAS+**, a repaired scheme. Four targeted changes: bind `vpk` into the KGC's
   implicit certificate; move the pseudonym randomness to the TRA; per-pseudonym key
   material; one consistent hash and a real aggregate.
2. **A security argument** for ECLAS+ against a properly stated Type-1 adversary that is
   not required to reveal the secret value of a replaced public key.
3. **Benchmarks** at 128-bit security, with the small-exponent randomiser test that
   secure batch verification requires.
4. **Optimisations**: fold the `Ppub` terms into one scalar multiplication, use
   multi-scalar multiplication for the `R_i` sum, and use point compression.

---

## 13. References

1. T. F. Vallent, D. Hanyurwimfura, C. Mikeka. "Efficient Certificate-Less Aggregate
   Signature Scheme with Conditional Privacy-Preservation for Vehicular Ad Hoc Networks
   Enhanced Smart Grid System." *Sensors* 21(9):2900, 2021. DOI: 10.3390/s21092900
2. S. S. Al-Riyami, K. G. Paterson. "Certificateless Public Key Cryptography."
   *ASIACRYPT 2003*, LNCS 2894, pp. 452-473.
3. D. He, S. Zeadally, B. Xu, X. Huang. "An Efficient Identity-Based Conditional
   Privacy-Preserving Authentication Scheme for Vehicular Ad Hoc Networks." *IEEE TIFS*
   10(12):2681-2691, 2015. (Reference [17] of the paper; source of Table 3.)
4. J. Cui, J. Zhang, H. Zhong, R. Shi, Y. Xu. "An Efficient Certificateless Aggregate
   Signature Without Pairings for Vehicular Ad Hoc Networks." *Information Sciences*
   451:1-15, 2018. (Reference [13].)
5. I. A. Kamil, S. O. Ogundoyin. "An Improved Certificateless Aggregate Signature Scheme
   Without Bilinear Pairings for Vehicular Ad Hoc Networks." *JISA* 44:184-200, 2019.
   (Reference [23]; the comparison baseline that reverses.)
6. NIST SP 800-57 Part 1 Rev. 5, "Recommendation for Key Management: Part 1, General",
   May 2020. (80-bit security disallowed after 2013.)
7. M. Bellare, G. Neven. "Multi-Signatures in the Plain Public-Key Model and a General
   Forking Lemma." *ACM CCS 2006*, pp. 390-399.
