# Presenting the end-semester talk

Speaker script for `presentation/End_ppt_final.html`. It has 19 slides and runs about 20
minutes, plus questions.

**Who says what**

| | Slides | Time | Covers |
|---|---|---|---|
| **Presenter 1 (lead)** | 1–6, then 18–19 | ~7:45 | opening, recap of the break, root cause, closing |
| **Presenter 2** | 7–12 | ~6:40 | the ECLAS+ design and the security analysis |
| **Presenter 3** | 13–17 | ~5:10 | measurements, throughput, limitations |

Presenter 2 should be whoever is most comfortable with the maths, because slides 8 and 11
draw the hardest questions. Presenter 3 should be whoever can explain the benchmark.

---

## Before you start

- **Open the deck in Chrome or Firefox:** `presentation/End_ppt_final.html`. It is one
  self-contained file, so you can copy it to any laptop. Fonts load from Google Fonts when
  you are online and fall back to system fonts when you are offline. Both look fine.
- **Keys:** `→` or `Space` next · `←` back · `F` fullscreen · `O` grid of all slides ·
  `Home`/`End` first or last.
- **Optional live demo:** open a terminal in `End_Submission/code` beforehand. Then
  `python3 attacks.py` takes about 1 second and `python3 verify_fixes.py` about 5 seconds.
- **Every number on the slides** is in `End_Submission/results/` as a committed text file.
  If someone questions a number, open the file rather than arguing from memory.

---

## Say it simply

The examiner may not specialise in this area. Say the plain phrase first, then the
technical term.

| Technical term | Say this instead |
|---|---|
| KGC | the key authority |
| TRA | the tracing authority |
| pseudo-identity, pseudonym | a temporary ID |
| `vpk` | the car's own public key, the one nobody checks |
| `Q_ID`, `psk` | the keys the authority gives the car |
| `h0` | the authority's hash, its fingerprint on the car's keys |
| implicit certificate | the authority's stamp, built into the maths |
| scalar multiplication | one elliptic-curve multiplication, the expensive step |
| Type-1 adversary | an attacker who swaps in his own public key |
| Type-2 adversary | a dishonest key authority |
| reduction | a proof that breaking the scheme means solving a known hard problem |
| random oracle model | a standard proof setting that treats hashes as perfectly random |
| aggregate verification | checking many signatures in one go |
| batch verification | checking many separate signatures together, with random weights |
| multi-scalar multiplication | doing many multiplications at once, sharing the work |

Three habits:

1. **One idea per sentence.** Stop, then give the next idea.
2. **Say what a slide is for before going into detail.** For example: "This slide shows
   the fix." Then show the equation.
3. **Point at the screen** when you say "this term" or "this number".

---

## Numbers to remember

Everyone should know these without notes.

| What | Number |
|---|---|
| Attacks on ECLAS that succeed | **5 of 5** |
| Attacks blocked by ECLAS+ | **5 of 5** |
| Cost of forging an ECLAS message | **3 scalar multiplications**, about 7 ms in our Python |
| Extra cost of the repair at sign / verify | **zero**: still 1 and 3 scalar multiplications |
| Model against measurement | within **1.8%** (under 3% across repeated runs) |
| Aggregate verification speed-up, measured | **5.07×** (4.9×–5.1× across runs) |
| Aggregate verify, paper's constants | ECLAS **0.8914n + 0.44** ms → ECLAS+ **0.4476n + 0.88** ms |
| 2000 signatures (paper's own target) | ECLAS **1783 ms** (fails) → ECLAS+ **896 ms** aggregate, **924 ms** batch |
| Message size | 184 claimed → **208** real → **132** bytes in ECLAS+ (−37%) |
| Tests | **28**, all pass |

---

## ▌ Presenter 1 (lead): slides 1–6 · about 6:30

### 1 · Title · *20 sec*

**Point:** Say in one breath what the talk is about.

> "Good morning. We are presenting our end-semester work on Topic 6.
>
> At mid-semester we showed that a 2021 signature scheme for connected cars can be forged
> by anyone. Today we present ECLAS+, our repaired version. It blocks every attack we
> found, it costs nothing extra to sign or verify a message, and it checks large batches
> of messages about five times faster."

---

### 2 · Where we left off · *50 sec*

**Point:** Recap the three mid-semester findings, then state this semester's question.

> "First, a quick recap of where we stopped.
>
> One: the scheme is forgeable. A complete outsider, with no registration and no keys,
> can make messages that every receiver accepts, under any name they like.
>
> Two: the paper has a security proof, but the proof quietly assumes the attacker reveals
> a secret it never has to reveal. That is why the proof missed the attack.
>
> Three: the paper says it is the fastest scheme in its comparison. When you count the
> operations in its own verification equation correctly, it is about 50 percent slower
> than the scheme it claims to beat.
>
> So this semester's question was: can we fix it without losing what makes it attractive?
> The answer is yes, and the fix costs nothing."

---

### 3 · How ECLAS works · *1 min* ⚑ the rest of the talk depends on this

**Point:** The car has three kinds of key, and one of them is never checked.

> "To follow the attack and the fix, you only need this slide.
>
> A car has three pieces. On the left are two keys from the key authority. The car can
> check them against the authority's public key, so they are trustworthy.
>
> In the middle, in red, is the car's own public key, `vpk`. The car makes it up itself
> and sends it in every message. **Nobody checks it.**
>
> On the right is the signing key. It is the car's secret plus the authority's part, so
> neither side alone can sign. That is the main promise of certificate-less cryptography.
>
> At the bottom: the car signs a message, and the receiver checks one equation, equation
> (6). Notice that `vpk` appears in it, in red."

---

### 4 · The root cause · *1 min 45 sec* ⚑ **the most important slide in the talk**

**Point:** One sentence carries the whole project. Say it slowly.

> "This is the whole problem on one slide.
>
> On the left is equation (6). Everything inside the bracket, which we call A, is the
> authority's contribution. It is what should stop strangers signing.
>
> Three facts. First, nobody checks `vpk`. Second, the authority's hash, `h0`, does not
> include `vpk`. Third, `vpk` is just added on.
>
> So the attacker chooses `vpk` last. On the right: pick any number `w`, and set `vpk`
> equal to `w` times P, minus the other two terms. Everything there is public. Now the
> bracket A collapses to `w` times P, a value the attacker knows. Signing becomes trivial,
> and the receiver accepts.
>
> A common question is whether this is circular, because the hash `h` includes `vpk`. It
> is not. `vpk` is fixed first and the hash is computed afterwards.
>
> In one sentence: **the scheme never certifies the car's public key, and that unchecked
> key is the term that cancels the authority out of the check.**"

**If asked "does the attacker solve a hard problem?":** "No. Three multiplications, no
keys, no registration."

---

### 5 · Five attacks · *50 sec*

**Point:** It is not one bug. Five properties fail, and every attack runs.

> "From that one gap, and two smaller ones, we built five attacks.
>
> A1, anyone can forge. A2, the attacker uses a real car's temporary ID, so the tracing
> authority blames that innocent car. A3, a car can compute the tracing authority's
> so-called secret mask itself. A4, the car's public key never changes, so a listener can
> follow one car across all its temporary IDs. A5, one bad car in a group signature can
> cancel out an honest car and attach a message the honest car never signed.
>
> At the bottom is the real output of our code: five of five attacks succeed."

*(Optional: run `python3 attacks.py` live instead of pointing at the box.)*

---

### 6 · Why the proof missed it · *1 min 45 sec* ⚑ examiners like this slide

**Point:** A broken scheme can still have a "proof". Show the exact line where the
paper's proof goes wrong, list the other five problems briefly, then hand over.

**What is on the slide:**
- **Left box:** the quoted line from the paper's Theorem 1, and why it is the key mistake.
- **Right list:** five more problems with the proofs, numbered 1 to 5.
- **Bottom line:** "This semester: repair it, prove it properly, measure it." This is
  your handoff.

**Say:**

> "The paper has a security proof. So the natural question is: how did a proof miss an
> attack this simple? This slide answers that.
>
> First, how such a proof works. You assume an attacker exists who can forge. Then you
> build a helper program, called the *simulator*, which runs that attacker and uses its
> forgery to solve a hard maths problem. If the hard problem cannot be solved, the
> attacker cannot exist. For this to mean anything, the simulator must handle
> *everything* a real attacker is allowed to do.
>
> One thing the attacker is allowed to do is *replace a car's public key*. That is the
> Type-1 attacker, and it is exactly what our attack does.
>
> *[point at the left box]* Here is how the paper's proof handles a key replacement. In
> its words: the simulator 'sets `x_i` equal to `x'_i`'. So when the attacker hands over a
> new public key, the proof also hands the simulator **the secret number behind that new
> key**.
>
> But a real attacker does not have to know that secret, and ours does not. We build the
> fake key as `w·P` minus `Q_ID` minus `h0·Ppub`. We know `w`, but the secret behind the
> whole key also contains the authority's master key, which we never learn. So our
> attacker is simply **outside the situation the proof covers**. The proof assumed away
> exactly the ability the attack uses.
>
> *[point at the right list]* Checking the proofs line by line, we found five more
> problems. Briefly:
>
> One: Theorem 2 says it relies on one hard problem, the discrete logarithm, but the proof
> starts from a different one and describes it wrongly.
>
> Two: there is a sign error. The simulated keys it hands out fail the paper's own key
> check, so the attacker can tell it is in a simulation.
>
> Three: every simulated signature uses `R = P`. In a real signature `R` is random, so
> again the simulation is easy to spot.
>
> Four: the hash `H1`, which protects the temporary IDs, is never part of the proof. So
> the privacy claims are never actually proved, and our attack A3 breaks exactly that
> part.
>
> Five: the final probability formula leaves out a factor that this kind of proof always
> loses. And there is no security definition at all for group signatures, which is what
> attack A5 breaks.
>
> So this semester we did three things: repair the scheme, prove the repair properly, and
> measure it. [Presenter 2] will now explain the repair."

**Handoff:** say Presenter 2's name, then step back.

**Short version, if you are running long (about 50 sec):** keep the first three
paragraphs and the paragraph about our attacker. For the right side, say only: *"We found
five more problems. For example, every simulated signature uses `R = P`, which a real
signature never does, so the attacker can tell it is being simulated."*

#### Understand it yourself (do not read this out)

**1. The main defect, in more detail.** In Theorem 1 the attacker replaces a key by giving
`pk' = (Q'_ID, vpk'_i)` with `Q'_ID = d'·P` and `vpk'_i = x'_i·P`. The simulator then
"sets `Q_ID = Q'_ID`, `vpk_i = vpk'_i`, `psk_i = ⊥` and `x_i = x'_i`" and stores
`(ID, d', Q', vpk', x')`. It needs `x'` later to answer signing queries and to extract a
secret from the forgery. That only works if the attacker *gives* `x'`. Our attacker sets
`vpk* = w·P − Q_ID − h0·Ppub`. Its secret is `dlog(vpk*) = w − d − h0·α`, which needs the
master key `α`. Nobody in the game except the KGC can supply it. And when you fork our
forgery, you only get back `w`, a number the attacker chose itself. That solves no hard
problem, so the reduction gives nothing.

**2. Theorem 2 mixes up problems.** The theorem says "ECDL is intractable". The proof says
"F is given an ECCDH problem instance `(P, Q)` to compute `x, y` so that `Q = xyP`". Real
ECCDH is "given `xP` and `yP`, compute `xyP`". The proof's version is neither problem, and
at the end it says it outputs `y` "as an output of ECDL problem".

**3. The sign error.** The Create oracle sets `Q_ID = a·Ppub + b·P`, `psk = b` and
`h2 = a`. The vehicle's own check is `psk·P = Q_ID + h2·Ppub`. Substituting gives
`b·P = b·P + 2a·Ppub`, which is false. It needs `Q_ID = b·P − a·Ppub`, and then
`b·P − a·Ppub + a·Ppub = b·P` holds. The paper states the key "is valid". It is not.

**4. Why `R = P` matters.** A real signature has `R = r·P` with a fresh random `r`. If
`R = P` then `r = 1`, which no honest signer would produce over and over. An attacker who
sees the same `R` on every answer knows it is being simulated, and can behave differently.
A proof whose simulation can be detected proves nothing. ECLAS+ fixes this: pick `S` and
`h3` at random, set `R = h3⁻¹·(S·P − vpk − Q − h0·Ppub)`. Then `R` is uniformly random,
just like a real one.

**5. `H1` not modelled.** The proof's setup gives the attacker
`{P, p, q, E, G, H2, H3, Ppub, Tpub}`, with no `H1`. There is no anonymity or traceability
game either. So SF-2 and SF-3 in Table 2 rest on the informal argument in Section 5.2, and
attack A3 shows that argument is false: `β·PID1 = k·Tpub`, so the car can compute the mask.

**6. Equation (13) and the missing aggregate game.** A forking-lemma proof runs the
attacker twice and needs both runs to succeed, so the success probability drops to about
`ε²/q_h` (Pointcheval–Stern; Bellare–Neven). Equation (13) is linear in `ε`, so it
overstates how strong the proof is. Separately, the security model comes from a paper on
certificate-less *key agreement*. It has no unforgeability game for *aggregate*
signatures, so "aggregate unforgeability" is asserted, never defined or proved.

**Questions on this slide, and short answers**

- *"So is the whole proof wrong, or just one line?"* The decisive problem is one line: the
  key-replacement simulation. The other five make the proof unsound even for attacks it
  does cover. You cannot rely on it at all.
- *"Isn't requiring the attacker to give `x'` a normal modelling choice?"* It gives a weaker model than
  the standard one. In the Al-Riyami–Paterson model, which the paper itself cites, a
  Type-1 attacker may replace a key with *any* value without revealing its secret. The scheme's own setting needs that, because a verifier accepts
  any `vpk` it receives.
- *"How does your proof avoid this?"* We define the Type-1 attacker without the `x'`
  requirement, use a simulation that cannot be detected, and say clearly where we only
  have a bound (Proposition 3). Presenter 2 covers this on slide 11.

---

## ▌ Presenter 2: slides 7–12 · about 6:40

### 7 · A repair, not a replacement · *45 sec*

**Point:** We changed as little as possible, on purpose.

> "Our repaired scheme is called ECLAS+. The design rule was to change as little as
> possible. We keep the same curve, the same three hash functions, the same signature
> shape, and still no pairings.
>
> Why? A small repair shows exactly where the defect was. It also keeps the speed
> comparison fair, because we are comparing like with like.
>
> There are four security changes, F1 to F4, and three performance changes, P1 to P3,
> plus point compression. Each one comes next."

---

### 8 · F1, one hash input · *1 min 20 sec* ⚑

**Point:** The whole security repair is one extra input to one hash.

> "This is the main fix. The authority's hash used to cover the ID and `Q_ID`. Now it
> also covers `vpk`. That is the only change.
>
> Why does it work? The attack needs `vpk` to equal `w·P` minus `Q_ID` minus `h0` times
> `Ppub`. But now `h0` depends on `vpk`. To choose `vpk` you need `h0`, and to get `h0`
> you need `vpk`. The trick has become circular.
>
> The best the attacker can do is guess `h0` and hope. The chance is one in `q`, which on
> our curve is 2 to the minus 256. We ran that search: zero hits in 2000 tries, and zero
> in 1500 for the group attack.
>
> And the cost? Nothing when signing or verifying. The only change is the order of
> registration: the car makes its key first and gives the public part to the authority.
>
> In certificate-less terms, `vpk` is now inside the authority's implicit certificate."

---

### 9 · F2 and F3 · *1 min 10 sec*

**Point:** Two privacy fixes, and we are careful about what each one does.

> "Two fixes for privacy.
>
> F2, on the left. Before, the car picked the random number inside its temporary ID, so
> it could compute the tracing authority's mask itself. Now the tracing authority picks
> that number and keeps it. Tracing still works, using only the authority's own key.
>
> We are careful here. F2 alone does not stop someone inventing a temporary ID that points
> at a victim. What stops that is F1: an invented ID has no valid key from the authority,
> so its messages are never accepted, and nothing is ever traced.
>
> F3, on the right. Before, a car used the same public key under every temporary ID, so a
> listener linked all 20 of a car's messages. Now every temporary ID has fresh keys. The
> car stores one 32-byte seed and derives the rest. The best a listener can now link is
> the 5 messages sent under one temporary ID, which is the minimum possible."

---

### 10 · F4 and the performance changes · *1 min 10 sec*

**Point:** A real aggregate, and three tricks that make checking it cheap.

> "F4 fixes a mistake in the paper's text. The hash in its group-check equation leaves
> out one term, so honest group signatures fail. We use one consistent hash everywhere.
>
> Then three speed changes. P1: the paper multiplies by `Ppub` once per car. We add the
> numbers first and multiply once. n multiplications become one.
>
> P2: we compute the sum of `h`-times-`R` with a method that shares most of the work
> across all the terms. That is why we measure about five times faster when simple
> operation counting predicts about two.
>
> P3, on the right: when an RSU checks many separate signatures together, we multiply each
> one by a small random number. Then a bad signature cannot hide behind a good one. A
> compressed group signature cannot use this, because it does not send the separate
> values. Its protection comes from F1."

---

### 11 · Security analysis · *1 min 30 sec* ⚑ expect questions here

**Point:** State what is proved and what is argued. Do not overclaim.

> "First, we state the attacker correctly. A Type-1 attacker may replace any public key
> with anything, and **does not have to know its secret**. That is the sentence the
> original proof left out.
>
> The table shows four cases. A dishonest key authority, and a Type-1 attacker who leaves
> the target's key alone: for both we give a full reduction. Forging would mean solving
> the elliptic-curve discrete logarithm problem.
>
> Third row: an attacker who replaces the target's key. Here we give a random-oracle
> bound. The attacker wins with probability at most `q_h` over `q`. In the original
> scheme that probability is 1. We say clearly that this is a bound, not a full
> reduction.
>
> Last row: for the group attack we give the same argument, but not a complete
> group-signature proof.
>
> Two technical points at the bottom. Our simulated signatures look exactly like real
> ones, unlike the original's `R = P`. And the forking lemma recovers the secret, which
> solves the hard problem."

---

### 12 · All five blocked · *45 sec*

**Point:** It runs. Show the output, then the security table.

> "Here is our code's output against ECLAS+. All five attacks are blocked, and honest
> traffic still passes: individual checks, group checks, batch checks and tracing.
>
> On the right is the paper's own security table. The first column is what the paper
> claimed, the second is what we found, and the last is ECLAS+. Every row is now green.
> Aggregate unforgeability says 'argued', because that is what we can honestly claim.
>
> So it is secure again. What does that cost? [Presenter 3] will show the measurements."

*(Optional: run `python3 verify_fixes.py` live, about 5 seconds.)*

---

## ▌ Presenter 3: slides 13–17 · about 5:10

### 13 · Measuring honestly · *1 min 10 sec*

**Point:** We found and fixed a measurement problem. Telling the story builds trust.

> "Before showing any timings, here is a problem we had to fix.
>
> Our first benchmark timed all the small operations first and the full operations
> later. On a server it matched our model to about 2 percent. On our laptop it was off by
> up to 20 percent.
>
> The clue: the same hash, on the same input, was timed 1.8 times slower at the start of
> the run than later. The laptop speeds up its processor after it has been working for a
> while. So anything timed early looked too slow.
>
> The fix: in every round we time all eight quantities side by side, in a rotating order,
> and take the median of 60 rounds. Any speed change then affects both sides of the
> comparison equally and cancels out.
>
> One caveat: our code is pure Python, so the absolute times are slow. Every scheme uses
> the same code on the same machine, so the comparison between them is fair."

---

### 14 · The model checks out · *1 min*

**Point:** Measurement confirms our corrected operation counts, and the repair costs
nothing.

> "We predict sign and verify time from the basic operations, then measure them. On both
> curves the prediction is within 1.8 percent. That confirms our recount of the paper's
> table: verification really needs three multiplications, not two.
>
> Second, compare ECLAS and ECLAS+ row by row. They are the same. **The security repair
> is free.**
>
> Third, moving from the paper's 80-bit security, which NIST has not allowed since 2013,
> to modern 128-bit security costs about 2.2 times more per multiplication. We measured
> both."

---

### 15 · Measured against n · *50 sec*

**Point:** Five times faster.

> "This graph is measured on the 128-bit curve as the number of signatures grows to 200.
> Red is ECLAS checking one at a time. Orange is ECLAS checking as a group. The two
> almost overlapping lines at the bottom are ECLAS+ group and batch checking.
>
> Per signature, ECLAS+ is 5.07 times faster. Repeating the run gives between 4.9 and 5.1
> times. Every line is almost perfectly straight, so cost grows linearly with n."

---

### 16 · The throughput requirement · *1 min 20 sec* ⚑ strong slide, take your time

**Point:** By the paper's own numbers, ECLAS fails its own requirement, and ECLAS+ meets
it.

> "The paper states its own requirement: an RSU must verify 600 to 2000 messages per
> second.
>
> We take the paper's own timing constants and compute 2000 signatures. The dashed line is
> the one-second budget. ECLAS, as the paper claims it: 1768 milliseconds. Over budget.
> Counted correctly: 1783. Still over budget, by almost a factor of two. The paper plots
> this itself in its Figure 3 and does not mention it.
>
> ECLAS+: 896 milliseconds for group checking, 924 for batch checking. **Within budget.**
>
> Bottom right: the paper says a message is 184 bytes, but it counts the temporary ID as
> one point when it is really three fields. The correct figure is 208. With point
> compression, ECLAS+ needs 132 bytes, 37 percent less."

---

### 17 · Limitations · *50 sec*

**Point:** Say them before the examiner does.

> "We list our limitations ourselves. The main ones:
>
> The replaced-key case is a bound, not a full reduction. We think a full one is possible
> by forking twice, and we leave that as future work. We do not give a complete
> group-signature proof. Our times are from Python, so they are not deployment numbers.
> We did not simulate a real radio network. Revocation and nonce reuse are noted but not
> solved.
>
> Now [Presenter 1] will close."

---

## ▌ Presenter 1 (lead): slides 18–19 · about 1:15

### 18 · Conclusion · *1 min*

**Point:** Repeat the one sentence and four numbers. Then stop.

> "To close.
>
> The scheme never certified the car's public key, and that unchecked key is what cancels
> the authority out of the check. Binding it into the authority's hash costs one hash
> input and fixes everything.
>
> Four numbers: five of five attacks blocked. Zero extra cost to sign or verify. Five
> times faster group verification. And 132 bytes per message instead of 208.
>
> Everything you have seen is reproduced by one command, shown here, in about 45
> seconds."

### 19 · Thank you · *15 sec*

> "Thank you. We are happy to take questions."

---

## Questions you should expect

Answer briefly and plainly. If one presenter is stuck, another may add to the answer.
That is normal. **Bold** marks who should answer first.

### On the repair (Presenter 2)

**"Why not just give `vpk` a normal certificate?"**
That is the PKI approach, which certificate-less cryptography exists to avoid: certificates
cost bandwidth and management. F1 gives the same binding inside a hash the scheme already
computes, at zero cost.

**"Doesn't F1 bring back key escrow? The authority now sees `vpk`."**
No. Escrow means the authority knows your *secret* key. It sees only the public `vpk` and
never `x`. Theorem 1 covers exactly this: a dishonest authority still cannot sign for you
unless it solves the discrete logarithm problem.

**"Could the attacker change `Q_ID` instead of `vpk`?"**
`Q_ID` was already an input to `H2`, so the same circularity applies. The attacker would
need `h0` before choosing `Q_ID`, and `h0` depends on `Q_ID`.

**"Why is Proposition 3 not a full reduction?"**
In that case the attacker controls `vpk`, and we never learn its secret, so the standard
one-step extraction does not work. We give the honest random-oracle bound. A full
reduction looks possible: put the challenge into `Ppub`, fork once on `H2` and again on
`H3`. Because F1 fixes `vpk` before `h0` is chosen, two forgeries give the authority's key
`alpha`. We sketch this in the report's limitations but did not write it out.

**"Why does the batch check use only 16-bit random numbers?"**
That is the standard small-exponent test. A forger slips through with probability about
2^-16 per batch, and the small numbers keep it cheap. You can raise it to 64 or 80 bits for
more safety at slightly higher cost.

**"If a batch fails, which signature was bad?"**
The batch only says that something failed. The RSU then checks smaller groups or each
signature separately, which is the standard approach.

### On the proof (Presenter 1 or 2)

**"Is your attack new?"**
We found no published cryptanalysis of this scheme. The technique, public-key substitution,
is a known pattern in this family of schemes. Our result is that this scheme claims to resist
it, gives a proof, and the proof has a specific gap that we identify.

**"What is the random oracle model, and is it acceptable?"**
It treats hash functions as perfectly random. It is the standard setting for this kind of
scheme, and the original paper uses it too, so the comparison is fair.

### On the measurements (Presenter 3)

**"Python timings: aren't they meaningless?"**
Not for comparison. Every scheme runs on the same arithmetic on the same machine, so the
ratios are fair. For comparison with the paper we use the paper's own constants. The
measurements only confirm that our operation counts are correct.

**"Why 5 times measured but about 2 times analytically?"**
The analytical model has no unit cheaper than a full multiplication, so it cannot show the
saving from sharing work across many multiplications (P2). The measurement can.

**"How do you know your measurements are reliable?"**
Three checks. The model matches measurement to within 1.8 percent. Repeated runs stay within
3 percent. And the hash time, which should not change between curves, now matches closely,
where before the fix it differed by 1.8 times.

**"Your laptop and the paper's machine are different. Is that a problem?"**
That is why the throughput result uses the paper's own constants, not our times. Our machine
only confirms the operation counts.

**"What does point compression cost?"**
One square root in the field at the receiver, which is cheap compared with one scalar
multiplication. It saves 19 bytes per point.

### On the bigger picture (Presenter 1)

**"After all this, what is left of the original paper?"**
Most of it: the problem it chose, the split between two authorities, avoiding pairings, the
temporary-ID lifecycle and the group-signature structure. We add one hash input, change who
picks one random number, give fresh keys per temporary ID, and make one hash consistent.

**"What would you do next?"**
Write out the double-forking proof for Proposition 3, prove group-signature security in
full, port the code to C for deployment numbers, and run a network simulation.

**"Have you contacted the authors?"**
Answer honestly. If you have not: *"Not yet. That would be the right next step now that the
repair is written up."*

---

## Practical notes

- **Running long?** Shorten slides 7, 10 and 15. Never shorten 4, 8, 11 or 16.
- **Running short?** Run the two commands live on slides 5 and 12.
- **Only two presenters?** Presenter 1 takes 1–6 and 18–19; the other takes 7–17.
- **If you lose your place:** press `O` for the slide grid and click.
- **The `.pptx` in `presentation/`** contains the same results in an older layout. Present
  from the HTML deck.
- **Before the day:** run `cd code && python3 run_all.py` once on the presenting laptop. It
  takes about 45 seconds and confirms everything still works there.
