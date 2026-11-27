# ECLAS+, explained simply

This is a plain-English guide to our end-semester project. You do not need to know any
cryptography. Short sentences, simple words, one idea at a time.

Read this first. Then the formal report (`report/End_Report.pdf`) will be much easier to
follow.

---

## 1. The whole project in one minute

Cars can send each other short messages, like "I am braking" or "accident ahead". Electric
cars can also sell electricity to the power grid. Every message needs a **digital
signature**, so that the receiver knows it is real.

A 2021 paper proposed a signature scheme for this, called **ECLAS**.

**Last semester** we found that ECLAS is badly broken. Anyone, even a total stranger,
can fake a message from any car. We built five working attacks.

**This semester** we fixed it. Our fixed version is called **ECLAS+**. It has three
results:

- It **blocks all five attacks**.
- It costs **nothing extra**. Signing and checking one message take exactly the same time
  as before.
- It checks big groups of messages about **5 times faster** than the original.

The main fix is very small. We added **one extra item to one hash**.

---

## 2. A quick reminder: what was broken?

### The setting

Each car has some keys:

- **Keys from the authority** (`Q_ID` and `psk`). A trusted office, the *key authority*
  (KGC), gives these to the car. The car can check that they are real.
- **The car's own key** (`vpk`). The car makes this up by itself. It is sent with every
  message.

To sign, the car needs both kinds of key together. So the office alone cannot sign for the
car, and the car alone cannot sign without the office. That is the clever idea of the
scheme.

### The crack, as a story

Think of a passport.

- The passport office stamps your name and number. Good.
- But the office **does not stamp your photo**.
- So anyone can glue in their own photo, and the border guard still says "stamp is fine".

In ECLAS, the car's own key `vpk` is like the photo. **Nobody checks it.** The authority's
"stamp" (a hash called `h0`) covers the ID and `Q_ID`, but **not** `vpk`.

So an attacker chooses a special `vpk` that **cancels out** the authority's part of the
check. Then the attacker can sign anything. It takes only three multiplications, about 7
milliseconds on our laptop.

### The five attacks (from last semester)

| Attack | In simple words |
|---|---|
| **A1** | A stranger fakes a message from a made-up car. Everyone accepts it. |
| **A2** | A stranger fakes a message from a **real** car. The police then blame that innocent car. |
| **A3** | A car can work out the tracing office's "secret" mask by itself. |
| **A4** | A car's key never changes, so anyone listening can follow one car everywhere. |
| **A5** | In a group of signatures, one bad car can "cancel out" an honest car and attach a fake message to it. |

### Why the paper's proof did not catch it

The paper has a security proof. But in the proof, when an attacker swaps in a new key,
the proof assumes the attacker **also hands over the secret behind that key**. A real
attacker never has to do that. So the proof assumed away the exact trick the attack uses.

---

## 3. What we did this semester

We had three jobs:

1. **Repair** the scheme, changing as little as possible.
2. **Prove** the repair is secure, and be honest about what we could and could not prove.
3. **Measure** the speed, carefully and fairly.

Why change as little as possible? If we redesigned everything, nobody could tell which
change mattered. A small repair shows **exactly** where the problem was. It also keeps the
speed comparison fair.

So ECLAS+ keeps the same curve, the same hash functions, the same signature shape, and
still uses no pairings (pairings are a slow kind of maths the original was right to
avoid).

---

## 4. The four security fixes (F1 to F4)

### F1: Stamp the photo too (fixes A1, A2, A5)

**The change:**

```
before:  h0 = H2(ID || Q_ID)
after:   h0 = H2(ID || Q_ID || vpk)
```

We added `vpk` to the authority's hash. That is the whole fix.

**Why it works.** The attacker's trick was:

1. Look at `h0`.
2. Then choose a `vpk` that cancels everything out.

But now `h0` **depends on** `vpk`. To choose `vpk`, you need `h0` first. To get `h0`, you
need `vpk` first. It is a chicken-and-egg problem. The attacker is stuck.

**Can the attacker just guess?** Yes, but the chance of a correct guess is about 1 in
2^256. That number has 78 digits. We tried 2000 guesses (and 1500 more for A5) and got
**zero** hits, as expected.

**What does it cost?** Nothing when signing or checking. The only change is the order of
setup: the car makes its own key **first**, then gives the public part to the authority.

### F2: Let the office pick the secret number (fixes A3)

Every temporary ID contains a random number. Before, **the car** picked it. Because of how
the maths works, that let the car compute the tracing office's "secret" mask itself.

Now **the tracing office** picks that number and keeps it. The car never sees it. The
office can still trace a car using only its own master key.

*Careful point:* F2 alone does not stop someone from inventing a fake temporary ID that
points at a victim. **F1** stops that. A fake ID has no valid key from the authority, so
its messages are always rejected. A rejected message is never traced, so nobody gets
blamed.

### F3: New keys for every temporary ID (fixes A4)

Before, a car changed its temporary ID but kept the **same** key `vpk`. It is like changing
your name badge but always wearing the same bright yellow jacket. Anyone can follow you.

Now every temporary ID gets **fresh keys**. To save memory, the car stores only one
32-byte "seed" and computes each new key from it when needed.

In our test, a listener could link **20** messages to one car before. Now the best they
can do is **5**, which is just the messages sent under one temporary ID. You cannot do
better than that.

### F4: One consistent hash, and a real group signature

The paper's text has a small mistake. The hash used to check a **group** of signatures
leaves out one item, `Q_ID`, that the normal hash includes. Because of this, even honest
group signatures fail the check.

We use the **same hash everywhere**, so honest groups pass. We also make the group
signature truly short: all the `R` values plus **one** combined `S`.

---

## 5. The three speed improvements (P1 to P3)

When a roadside unit (RSU) gets many messages, it checks them together. Here is how we
made that faster.

### P1: Add first, multiply once

In school maths: `3×5 + 4×5 = (3+4)×5`. One multiplication instead of two.

The original does one expensive multiplication by `Ppub` **for every car**. We add up the
small numbers first and multiply **once**. For 100 cars, that saves 99 multiplications.
This is the biggest single saving.

### P2: Share the work

We need to compute many multiplications and add them up. A clever method (Straus's
method) does them **all at once** and shares most of the steps. Think of doing everyone's
shopping in one trip instead of one trip per person.

This is why we **measure** about 5 times faster, while simple counting predicts only about
2 times. The paper's counting method has no way to show this saving.

### P3: Random weights for batch checking

Sometimes an RSU checks many **separate** signatures together (a "batch"). The danger:
one wrong signature might be cancelled by another wrong one, like +5 and −5 adding to 0.

So we multiply each signature by a **small random number** before adding. Now the errors
cannot cancel, because the attacker does not know the random numbers in advance.

### Bonus: Point compression

A point on the curve is two numbers, `x` and `y`. But if you know `x`, you can work out `y`
up to its sign. So we send `x` plus one small bit. That is **21 bytes instead of 40**.

---

## 6. The security proof, in simple words

### What is a "proof" here?

A **reduction** works like this: "If someone can break our scheme, then we can use them to
solve a famous maths problem that nobody can solve." The famous problem here is the
**elliptic-curve discrete logarithm problem (ECDLP)**. So breaking the scheme is at least as
hard as ECDLP.

### First: describe the attacker correctly

The original proof's mistake was in describing the attacker. We describe it properly:

> A Type-1 attacker can replace any car's public key with **anything**, and **does not
> have to know the secret behind it**.

### What we proved, and what we only argued

| Situation | What we give | How strong |
|---|---|---|
| A dishonest key authority (Type-2) | A full reduction to ECDLP | Strong (full proof) |
| An outside attacker who does not replace the target's key | A full reduction to ECDLP | Strong (full proof) |
| An outside attacker who **does** replace the target's key | Chance of winning ≤ `q_h / q` (almost zero). In the original it was 1 (always wins). | A bound in the random oracle model, not a full reduction |
| The group attack (A5) | The same chicken-and-egg argument | An argument, not a complete proof |

We say clearly which results are full proofs and which are only arguments. The original
paper said "proved" for everything, and its proofs were wrong. Being honest about the
limits is part of good research.

### Two technical details we got right

- **Fake signatures that look real.** Inside a proof, you must be able to make fake
  signatures that look exactly like real ones. The original always used the same value
  (`R = P`), which is easy to spot. Ours picks values at random, so they look exactly like
  real ones.
- **Getting the secret out.** If an attacker forges twice with the same `R` but different
  hashes, simple algebra recovers the secret key, and that solves the hard problem. This
  is called the **forking lemma**.

---

## 7. How we measured speed, and the laptop problem

### The goal

We wanted to check our claim that the paper counted its operations wrong. So we:

1. Timed the basic operations (one multiplication, one addition, one hash).
2. Used them to **predict** how long signing and checking should take.
3. **Measured** signing and checking for real.
4. Compared the two.

If the prediction and the measurement match, our operation counts are correct.

### The problem we found

Our first attempt matched within 2% on a server, but was off by **20%** on our laptop.
Why?

**The laptop speeds up after it starts working.** It is like timing runners on a cold
morning: whoever runs first runs slower. We had timed all the small operations first,
while the laptop was still "cold", so they looked too slow. The clue: the **same hash on
the same data** was timed 1.8 times slower early in the run than later.

### The fix

In every round we time **all eight things side by side**, in a changing order. We repeat
this 60 times and take the middle value (the median). Now any speed change affects
everything equally and cancels out.

**Result: the prediction now matches the measurement within 1.8%** on both curves.

### One honest warning

Our code is written in Python, which is slow. So the absolute times (milliseconds) are
much bigger than a real car's computer would show. But every scheme runs on the **same
code on the same laptop**, so comparing them is fair. For comparison with the paper we use
the **paper's own timing numbers**.

---

## 8. The results, in numbers

### Security

| | ECLAS (original) | ECLAS+ (ours) |
|---|---|---|
| Attacks that work | 5 of 5 | **0 of 5** |
| Honest messages still accepted? | yes | **yes** |
| Tracing still works? | yes | **yes** |

### Speed of one message (it is free)

| | ECLAS | ECLAS+ |
|---|---|---|
| Signing | 1 multiplication + 1 hash | **the same** |
| Checking one message | 3 multiplications + 3 additions + 2 hashes | **the same** |

Measured on the 128-bit curve: signing takes 1.398 ms (ECLAS) and 1.409 ms (ECLAS+).
Checking takes 4.498 ms and 4.541 ms. Practically identical.

### Speed of checking many messages

| | Time per signature (measured, 128-bit curve) |
|---|---|
| ECLAS, one at a time | 5.019 ms |
| ECLAS, as a group | 3.690 ms |
| **ECLAS+, as a group** | **0.727 ms** |
| **ECLAS+, as a batch** | **0.725 ms** |

**ECLAS+ is 5.07 times faster** (between 4.9 and 5.1 times across repeated runs).

### The paper's own target: 2000 messages per second

The paper says an RSU must check up to **2000 messages every second**. Using the paper's
**own** timing numbers:

| | Time for 2000 messages | Fits in 1 second? |
|---|---|---|
| ECLAS, as the paper claims | 1768 ms | ❌ no |
| ECLAS, counted correctly | 1783 ms | ❌ no, almost 2× too slow |
| **ECLAS+, group** | **896 ms** | ✅ yes |
| **ECLAS+, batch** | **924 ms** | ✅ yes |

So the original **fails its own requirement**, and the paper never mentions it. ECLAS+
meets it.

### Message size

| | Bytes per message |
|---|---|
| ECLAS, as the paper counts it | 184 |
| ECLAS, counted correctly | 208 |
| **ECLAS+** (with point compression) | **132**, which is 37% smaller |

The paper counted the temporary ID as one item, but it is really three items glued
together. That is why the real number is 208, not 184.

---

## 9. What we did NOT do (limitations)

Good research says what it did not do. Here is our list:

1. **One case has a bound, not a full proof.** When the attacker replaces the target's
   key, we give a "chance of winning is almost zero" bound, not a full reduction. We think
   a full proof is possible using the forking trick twice, but we did not write it out.
2. **No complete proof for group signatures.** We show the group attack fails, but we do
   not give a full proof for every possible group attack.
3. **Timing depends on the hardware.** Our interleaving fix solved it on our laptop.
   Anyone repeating our work should use the same method.
4. **Python, not C.** Our milliseconds are not real-car numbers. A C version would be
   needed for that.
5. **No network simulation.** We did not simulate radio signals, traffic and lost
   messages.
6. **Revocation not fixed.** The paper's "blocked car list" uses real names, which RSUs
   cannot see. We point this out but do not fix it.
7. **Reusing a random number is dangerous.** If a car ever signs two messages with the
   same random number `r`, its secret key leaks. This is the same as in the well-known
   Schnorr signatures. A known fix (deterministic nonces, as in RFC 6979) exists, but we did
   not add it.

---

## 10. How to run everything

You need Python 3.8 or newer. Nothing else (matplotlib only redraws the graphs).

```
cd End_Submission/code
python3 run_all.py          # everything, about 45 seconds
```

Or run each part:

```
python3 attacks.py          # 5 attacks on ECLAS     → "5 of 5 attacks succeeded."
python3 verify_fixes.py     # same attacks on ECLAS+ → "5 of 5 checks passed."
python3 cost_model.py       # re-counts the paper's speed tables
python3 benchmark.py        # timings and graphs
python3 tests.py            # 28 tests, all pass
```

All results are saved in `End_Submission/results/`.

---

## 11. The one sentence to remember

> **The scheme never checked the car's own public key, and that unchecked key is what
> cancels the authority out of the check. Adding it to the authority's hash costs one hash
> input and fixes everything.**

If you remember only one thing, remember this sentence.

---

## 12. Glossary

| Word | Simple meaning |
|---|---|
| **VANET** | A network where cars talk to each other and to roadside units. |
| **RSU** | Roadside unit, a box by the road that receives and checks car messages. |
| **OBU** | On-board unit, the small computer inside the car. |
| **Digital signature** | Proof that a message really came from who it says, and was not changed. |
| **Certificate-less** | A way to avoid certificates by splitting a key between the car and an authority. |
| **KGC** | Key Generation Centre, the authority that gives each car part of its key. |
| **TRA** | Tracing Authority, the office that can find a car's real identity if needed. |
| **Pseudonym / temporary ID** | A fake name a car uses so strangers cannot identify it. |
| **`vpk`** | The car's own public key, made by the car itself. |
| **Hash** | A function that turns any data into a short fingerprint. |
| **Scalar multiplication** | The expensive basic operation on an elliptic curve. |
| **Elliptic curve** | The mathematical object this kind of cryptography is built on. |
| **ECDLP** | The hard maths problem everyone believes cannot be solved quickly. |
| **Reduction** | A proof that breaking the scheme would solve a known hard problem. |
| **Random oracle model** | A standard proof setting where hashes are treated as perfectly random. |
| **Type-1 attacker** | An outsider who can swap in fake public keys. |
| **Type-2 attacker** | A dishonest key authority. |
| **Aggregate signature** | Many signatures squeezed into one short signature. |
| **Batch verification** | Checking many separate signatures together, faster than one by one. |
| **Unlinkability** | Nobody can tell that two messages came from the same car. |
| **Traceability** | The authority can find the real car behind a bad message. |
| **Key escrow** | When an authority knows your secret key. Bad. |
| **Forking lemma** | A proof trick: run the attacker twice and use the two answers to find a secret. |
| **Point compression** | Sending a curve point as `x` plus one bit instead of `x` and `y`. |
| **Nonce** | A random number used once. Reusing it can leak secrets. |
