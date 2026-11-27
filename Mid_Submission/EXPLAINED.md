# ECLAS, explained simply

A plain-language companion to the mid-semester submission. No cryptography background
assumed. If you can follow "a number times a point", you can follow all of this.

Read this before `report/Mid_Report.pdf`. The report is the formal version; this is the
version that makes the formal version easy.

---

## 1. The one-minute version

A 2021 paper proposes a way for cars to sign the messages they broadcast, so that
receivers can trust them without learning who sent them. We studied it for a semester.

**The idea is good and the architecture is sound.** But the scheme forgets to tie one
number to the driver who owns it. Because of that, a complete stranger with no
registration, no keys and no secret knowledge can produce messages that every receiver
accepts, under any identity they like, including yours.

We built the scheme from scratch, proved our build was correct, then broke it five
different ways. We also found the exact line in the paper's security proof that let a
broken scheme look secure, and we re-counted its speed table and found the headline
efficiency claim reverses.

**The fix costs nothing.** Add one extra input to a hash the scheme already computes, and
all five attacks close. That is what we build next semester, as ECLAS+.

---

## 2. The setting: cars that talk

### Why cars broadcast at all

Modern vehicles broadcast short safety messages constantly — "I am braking", "I am at
this position doing this speed" — every 100 to 300 milliseconds. Nearby cars and roadside
units listen. This network is called a **VANET**: a vehicular ad hoc network.

Now connect that network to the **electricity grid**. Electric vehicles can sell power
back to the grid as well as draw it. The paper's setting is exactly this: the same radio
channel that carries "I am braking" also carries "I delivered 12 kWh, please pay me".

**This framing is the paper's, and it is a genuinely good one.** Most VANET papers only
think about safety messages. Once money rides on the same channel, the stakes change
completely.

### What a signature has to do here

Three things at once, and they pull against each other:

| Requirement | Meaning |
|---|---|
| **Authenticity** | A receiver must be certain the message is genuine and unmodified. |
| **Privacy** | Nobody should be able to tell which car sent it, or follow a car around. |
| **Accountability** | If someone misbehaves, one trusted authority must be able to unmask them. |

Privacy and accountability sound contradictory. The standard answer is
**conditional privacy**: anonymous to everyone, reversible by one authority only.

### And it has to be fast

A roadside unit may receive 600 to 2000 messages per second. Every one needs verifying.
So these schemes are judged on verification speed as much as on security. The usual trick
is an **aggregate signature**: squash many signatures into one object you can check in a
single shot.

---

## 3. Three ways to do public-key cryptography

To understand what the paper is doing, you need the family tree.

In public-key cryptography everyone has a **private key** (secret, used to sign) and a
**public key** (published, used by others to verify). The hard problem is always the same:
*how does a stranger know that this public key really belongs to this person?*

**Option 1 — PKI (certificates).**
An authority issues you a signed certificate: "this public key belongs to Alice". You
attach it to every message.
*Cost:* certificates are big and have to be managed, revoked, distributed. On a radio
channel with 2000 messages a second, that hurts.

**Option 2 — Identity-based (IBC).**
Your public key *is* your identity — your name, your licence plate. No certificate needed,
because there is nothing to bind: the key is the name.
*Cost:* a central authority has to derive your private key from your identity, which means
the authority **knows your private key**. It can sign as you, forever. This is called the
**key escrow problem**.

**Option 3 — Certificate-less (CL-PKC).** ← what this paper uses
Split the private key in two.
- The authority (the **KGC**) gives you a **partial private key** derived from your identity.
- You separately invent your own **secret value** that the KGC never sees.
- Your real private key is the two combined.

Now the KGC cannot sign as you (it lacks your secret value), and you carry no certificate.
Best of both. **The paper is right to want this.**

### But option 3 charges a price

Your secret value has a public counterpart that you broadcast — call it `vpk`. And here is
the catch:

> **Nothing certifies `vpk`.** There is no certificate. So what stops an attacker from
> simply making up their own `vpk` and claiming it is yours?

Answering that is the **defining obligation** of any certificate-less scheme. The attacker
who tries it is called a **Type-1 adversary**, and defending against them is the single
hardest part of the design.

**This is the obligation the paper fails.**

---

## 4. What the paper actually built

The scheme is called **ECLAS**. Eight algorithms. The pieces that matter:

**Two separate authorities** (a genuinely good design choice):
- The **TRA** issues pseudonyms and alone can reverse them. Holds secret `beta`.
- The **KGC** issues partial private keys. Holds secret `alpha`.

Neither one alone can both unmask a car *and* sign for it. That separation of duties is
one of the parts we keep.

**The identity a car uses** is a *pseudonym* `ID`, valid for a limited time, issued by the
TRA, which only the TRA can trace back to the real licence plate.

**The keys a car ends up with:**

```
Q_ID, psk     from the KGC   (partial private key, tied to the pseudonym)
x,    vpk     invented by the car itself   (vpk = x * P is broadcast publicly)
sk = x + psk  the full private key
```

**Signing a message** `M` at time `t`:

```
pick a random r,  set R = r * P
h = H3(M || ID || Q_ID || vpk || R || t)        a hash
S = h * r + sk                                   one number
signature = (R, S)
```

The car broadcasts `(ID, Q_ID, vpk, M, t, R, S)`.

**Verifying it** — this one equation is the whole story:

```
          S * P  =  h * R  +  vpk  +  Q_ID  +  h0 * Ppub            ... equation (6)

where     h0 = H2(ID || Q_ID)
```

If the left side equals the right side, accept.

---

## 5. The crack

### First, the analogy

Think of equation (6) as a **balance scale** that has to come out level.

On the right-hand side there are four weights. Three of them are issued or derived by the
authority — you cannot choose them freely. **One of them, `vpk`, is a weight you write on
the form yourself, and nobody weighs it.**

So the attacker does this: decide what the left side should be (they pick a number `w` they
know), then choose `vpk` so that the right side lands on exactly that value:

> `vpk` = (what I want) − (the other three weights)

The scale balances. The signature verifies. The attacker never needed any key.

### Now the actual reason, in three facts

Three things are each individually harmless. Together they are fatal.

| # | Fact | Why it matters |
|---|---|---|
| 1 | **Nothing certifies `vpk`.** | The paper says so itself, and presents it as a feature: no verifier table to steal. A verifier accepts whatever `vpk` arrives in the packet. |
| 2 | **`h0` does not depend on `vpk`.** | `h0 = H2(ID ‖ Q_ID)` — `vpk` is not an input. So `h0` is fixed *before* `vpk` is chosen. |
| 3 | **`vpk` is added with coefficient one.** | It is a free additive term. Changing it shifts the right side by exactly that amount. |

Because of (1) the attacker may choose `vpk`. Because of (2) they can choose it *after*
everything else is settled. Because of (3) they can choose it to land anywhere they want.

### The attack, written out

An outsider — never registered, holds nothing — wants to forge message `M*`:

```
1. Invent a pseudonym ID*.          Nobody can check the TRA ever issued it.
2. Pick any point Q*.               Compute h0 = H2(ID* || Q*).
3. Pick a random number w.          Set  vpk* = w*P - Q* - h0*Ppub.     <-- the move
4. Pick a random r.                 Set  R = r*P.
5. Compute h = H3(M* || ID* || Q* || vpk* || R || t*).
6. Set S = h*r + w.                 Broadcast everything.
```

Why it passes:

```
h*R + vpk* + Q* + h0*Ppub
   = h*r*P + (w*P - Q* - h0*Ppub) + Q* + h0*Ppub      the last four terms cancel
   = (h*r + w) * P
   = S * P                                             equation (6) holds
```

**Cost: three scalar multiplications.** No registration, no keys, no hard problem solved.
About 13 milliseconds in our unoptimised Python, microseconds in real code.

### "But doesn't the hash `h` depend on `vpk`? Isn't that circular?"

This is the first question everyone asks, and the answer is no.

`vpk*` is computed from `ID*`, `Q*` and `h0` — none of which depend on `vpk*`. So `vpk*`
is **fixed first**. Only then is `h` computed, and only then is `S` chosen. Nothing ever
loops back.

---

## 6. The five attacks, in plain words

All five come from the same missing binding.

**A1 — Universal forgery.** The one above. A stranger produces messages that everyone
accepts, under any identity they invent. Authentication fails, non-repudiation fails, and
they can mint unlimited fake identities (a Sybil attack). The fake identities are also
permanently untraceable, because the TRA never issued them.

**A2 — Framing a specific victim.** A car's `ID` and `Q_ID` travel in the clear in every
message. Copy a victim's, substitute your own `vpk`, and you produce an accepted
*vehicle-to-grid payment* that the authority traces back to **the victim**. In our run it
traces to `MH12AB1234`. Money moves; blame lands on an innocent driver, who cannot
plausibly deny it.

**A3 — The pseudonym binds nothing.** The paper argues only the TRA can reverse a pseudonym,
because doing so needs its secret `beta`. But the mask is `beta * PID1`, and `PID1 = k * P`
where `k` is chosen *by the car*. So:

```
beta * PID1  =  beta * k * P  =  k * (beta * P)  =  k * Tpub
```

`k` is the car's own number and `Tpub` is public. **The car can compute the TRA's "secret"
mask itself.** Two consequences: the pseudonym authenticates nothing, and `k` sits inside
every on-board unit as a trapdoor that de-anonymises that car to anyone who extracts it.

**A4 — Cars are trackable anyway.** The scheme generates the secret `x` **once per car**,
not once per pseudonym. So `vpk` never changes, and it is broadcast in plaintext in every
single message. Rotating your pseudonym changes `ID` and `Q_ID` but leaves `vpk` sitting
there like a licence plate.

Our experiment: 5 cars, 4 pseudonyms each, 5 messages each — 100 messages under 20
pseudonyms. Group them by the `vpk` field alone and you recover exactly 5 clusters, one per
car, perfectly, **with no keys and no computation**. The paper's Table 2 claims
unlinkability is satisfied. It is not.

**A5 — The aggregate is forgeable too.** When a roadside unit batches signatures, it only
checks that the *sum* adds up. An attacker who occupies one slot in the batch picks their
`vpk` so that an honest car's contribution cancels out of the sum. The batch is then
accepted carrying that honest car's **genuine, unmodified** identity and keys, next to a
message it never signed.

This one is worse than it looks: a true aggregate transmits no individual `S` values, so
the usual repair (adding small random multipliers) cannot be bolted on. The fix has to be
structural.

---

## 7. Why the security proof did not catch this

The paper has a proof. The scheme is broken. So the proof must have a gap. We found it.

A Type-1 adversary's whole power is **replacing a public key**. The proof simulates that
step like this:

> "When A1 executes the query with (ID, pk′), where Q′_ID = d′·P, **vpk′ = x′·P** … then F
> sets … **x = x′**."

Read what that assumes: when the attacker substitutes a public key, they also **hand over
the secret number behind it**.

A real attacker is under no such obligation. Replacing a public key means supplying *a
point on the curve* — not a point plus its secret. Our A1 attacker sets
`vpk* = w*P - Q* - h0*Ppub` and **never learns** the secret behind `vpk*`, and never needs
to, because the forgery is built from `w` instead.

**That single modelling choice is the entire gap.** The proof assumes away precisely the
capability the attack uses.

To be fair to the authors: this is the step that most often goes wrong in certificate-less
proofs, and several published schemes in this same family have been broken and repaired on
exactly this point. It is a known trap, not a careless one.

We document five further problems in the same proof (a theorem stated under one hard
problem but proved with another, an algebraic sign error in one oracle, a simulation that
is trivially distinguishable from reality because it always sets `R = P`, a hash function
that is never modelled at all, and a probability bound missing its rewinding factor). The
first one above is the decisive one.

---

## 8. The speed claim

Separately from security, we re-derived the paper's performance analysis.

Instead of counting operations by reading the equations, we put **counters inside our
elliptic-curve code** and read the counts out of a real execution. Then we multiplied by
the paper's own timing constants, so the numbers are directly comparable to the paper's.

What equation (6) actually costs:

| Phase | Paper's Table 4 | What the code performs |
|---|---|---|
| Signing | `2 Te.m + Th` = 0.8841 ms | `Te.m + Th` = **0.4421 ms** |
| Individual verify | `2 Te.m + Th` = 0.8841 ms | `3 Te.m + 3 Te.a + 2 Th` = **1.3316 ms** |

Verification needs **three** scalar multiplications (`S*P`, `h*R`, `h0*Ppub`), three point
additions and two hashes. The table charges two multiplications, one hash and no additions.

**The comparison reverses.** The paper's headline is that ECLAS beats Kamil et al., listed
at 0.8859 ms. Corrected, ECLAS costs 1.3316 ms — about **50% slower** than the scheme it
claims to beat.

**But the correction also helps the paper.** At signing, 0.4421 ms makes ECLAS the
*cheapest signer in its own table*, ahead of Cui et al. at 0.4439 ms. The pairing-free
instinct was right. It is the arithmetic in Table 4 that is not.

We also found that three of Table 4's eighteen cells print a number that does not follow
from the formula printed in the same cell, and that communication overhead is understated
by 13% (208 bytes, not 184) because the pseudonym is charged as one group element when the
paper's own definition makes it three fields.

---

## 9. What we actually built

Everything is in `code/`, with no third-party dependencies, and runs in a few seconds:

```
cd code
python3 run_all.py
```

| File | What it is |
|---|---|
| `curve.py` | Elliptic-curve arithmetic, with operation counters built in |
| `eclas.py` | The paper's eight algorithms, with all seven ambiguities documented |
| `attacks.py` | The five attacks, each printing its own verdict |
| `cost_model.py` | The re-derived Tables 3, 4 and 5 |
| `tests.py` | 28 tests; every finding is pinned so it cannot quietly stop being true |
| `figures.py` | Redraws the cost figure |

**The order matters.** We validated our implementation *before* attacking it: honest
signatures verify, tampered messages are rejected, honest aggregates verify, tracing
recovers the right licence plate — on two different curves. Without that step, an
"attack" might just be a bug in our own code.

We hold ourselves to the same standard we apply to the paper. While preparing this
submission we found that one of our own operation counters was over-counting a single
point addition. We fixed it and re-ran everything.

---

## 10. What comes next: ECLAS+

Four targeted changes. **The architecture stays exactly as the paper designed it.**

| | Change | Closes |
|---|---|---|
| **F1** | Put `vpk` inside the hash: `h0 = H2(ID ‖ Q_ID ‖ vpk)` | A1, A2, A5 |
| **F2** | Move the pseudonym randomness to the TRA, so the car cannot recompute the mask | A3 |
| **F3** | Fresh key material per pseudonym, derived from one seed | A4 |
| **F4** | One consistent hash, and an aggregate that actually compresses | D2 |

**F1 is one extra input to a hash that is already being computed.** Once `h0` depends on
`vpk`, choosing `vpk` changes `h0`, which changes what `vpk` would have to be — the
attacker's move becomes circular and collapses.

All five attacks close at **zero runtime cost**, and aggregate verification comes out
roughly five times faster per signature than the original.

That a scheme can be repaired this cheaply is the strongest evidence that it was mostly
right to begin with. We are changing a binding, not a design.

---

## 11. The honest summary

**What the paper gets right:**
- Spotting that VANET + smart grid means messages carry money, which raises the stakes on
  non-repudiation in a way most of the literature ignores.
- Splitting the trusted authority into two mutually exclusive parts, so neither can both
  unmask a driver and sign for them.
- Going pairing-free. The instinct is correct and our own recount confirms the signing
  side is the cheapest in its comparison table.
- Producing a design whose flaw is one missing binding rather than a broken foundation.

**What it gets wrong:**
- It never ties the car's public key to the authority's contribution, which makes the
  scheme universally forgeable.
- Its proof assumes the attacker reveals a secret that a real attacker keeps.
- Its performance table undercounts its own verification equation, reversing the headline
  comparison.
- As printed, equation (9) drops a term, so honest aggregate signatures fail to verify.

**What we are not saying:** that the paper is worthless, or that the idea is wrong. The
idea is good. One binding is missing. We found it, measured what it costs, and are
building the repair.

---

## 12. Glossary

| Term | Meaning |
|---|---|
| **VANET** | Vehicular ad hoc network — cars and roadside units exchanging messages by radio |
| **V2G** | Vehicle-to-grid — electric cars selling power back to the electricity grid |
| **RSU** | Roadside unit — the infrastructure node that receives and verifies messages |
| **OBU** | On-board unit — the computer in the car that signs messages |
| **KGC** | Key Generation Centre — issues partial private keys. Holds master secret `alpha` |
| **TRA** | Tracing Authority — issues pseudonyms and alone can reverse them. Holds `beta` |
| **Pseudonym (`ID`)** | A temporary identity standing in for the real licence plate |
| **`vpk`** | The car's own public key — the number nothing certifies. The whole story |
| **`Ppub`** | The KGC's public key, `alpha * P`. Published to everyone |
| **Aggregate signature** | Many signatures compressed into one object, verified in a single check |
| **Type-1 adversary** | An attacker who substitutes public keys. The one CL-PKC must stop |
| **Type-2 adversary** | A malicious KGC. Holds the master key but may not replace public keys |
| **ECDL** | Elliptic Curve Discrete Logarithm — given `Q = x·P`, find `x`. Assumed hard |
| **Key escrow** | When an authority knows your private key and could sign as you |
| **Unlinkability** | Nobody can tell that two different messages came from the same car |
| **Non-repudiation** | You cannot later deny having sent a message you signed |
| **Sybil attack** | One attacker pretending to be many different participants |
| **Scalar multiplication** | `k * P` — the expensive elliptic-curve operation, ~0.44 ms |
| **Random oracle model** | A proof technique that idealises hash functions as perfectly random |
| **Forking lemma** | A proof technique: rewind the attacker to get two signatures and solve for a secret |
