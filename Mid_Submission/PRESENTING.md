

## Say it simply

The evaluator may not work in cryptography. Use the right-hand column out loud. Use the
left-hand column only after you have explained it once.

| Technical term | Say this instead |
|---|---|
| KGC | the key authority |
| TRA | the tracing authority |
| pseudo-identity, pseudonym | a temporary ID |
| `vpk` | the car's own public key — the one nobody checks |
| `Q_ID`, `psk` | the keys the authority gives the car |
| scalar multiplication | one elliptic-curve multiplication |
| Type-1 adversary | an attacker who swaps in his own public key |
| universal forgery | anyone can fake any message |
| unlinkability | you cannot follow one car from message to message |
| non-repudiation | you cannot later deny you sent it |
| Sybil attack | one attacker pretending to be many cars |
| aggregate verification | checking many signatures in one go |
| random oracle model | a standard proof setting that treats hashes as perfectly random |
| ECDL problem | the hard maths problem the security is supposed to rest on |

Three habits that make a talk easy to follow:

1. **Say the name before the symbol.** "The car's own public key, `vpk`" — not just "`vpk`".
2. **One idea per sentence.** Full stop, then the next idea.
3. **Say what a slide is for before showing its detail.** "This slide shows the one check
   every receiver does." Then show the equation.

---


## ▌ Presenter 1 — slides 1–7 · 7:50

---

### 1 · Title — *20 sec*

**Point:** Say in one breath what the talk is about.

**Say:**

> "We studied a 2021 paper from the journal *Sensors*. It proposes a way for cars to sign the
> messages they broadcast.
>
> We built the scheme ourselves, tested its claims, and found that one missing link lets
> anyone fake any message. We also found that fixing it costs nothing."

---

### 2 · Four claims — *60 sec*

**Point:** List what the paper promises, so the rest of the talk has something to test.

**Say:**

> "The paper makes four claims.
>
> One: privacy with accountability. Cars use temporary IDs, and only one authority can trace
> a temporary ID back to a real car.
>
> Two: the authority cannot sign for you. It does not know the car's full private key.
>
> Three: no pairings. It uses only ordinary elliptic-curve maths, which is much cheaper.
>
> Four: it is faster than the five schemes it compares itself against.
>
> It also claims all six security properties are satisfied.

---

### 3 · What this paper gets right — *70 sec* ⚑ this sets your tone

**Say:**

> "Before we break anything, here is what this paper gets right. We keep all four of these.
>
> First, the problem it picks. Most papers on car networks think only about safety messages.
> This one noticed that when you connect cars to the electricity grid, the same channel also
> carries payments. That is why our attacks actually matter.
>
> Second, it splits the authority in two. One authority traces cars. A different one issues
> keys. Neither alone can both identify a driver and sign in their name. That is a good design
> and we keep it exactly as it is.
>
> Third, it avoids an expensive operation called a pairing. A pairing takes about ten times
> longer than the operation they use instead. That is the right instinct — and when we
> re-checked their numbers, their signing step really is the fastest in their own table.
>
> Fourth, the problem we found is one missing input to a hash. Everything else survives. A
> design you can repair that cheaply was mostly right to begin with."

**Then:** *"And this kind of mistake is common. Several published schemes in this same family
were broken and repaired on exactly this point. It is a known trap, not carelessness."*

---

### 4 · The one obligation — *70 sec*

**Say:**

> "There are three ways to do public-key cryptography.
>
> The first uses certificates. Every public key carries a signed certificate saying who it
> belongs to. It works, but certificates are large, and these cars send messages several times
> a second.
>
> The second is identity-based. Your public key is just your name, so no certificate is
> needed. But then a central authority has to compute your private key, which means it knows
> your key and can sign as you forever.
>
> The third is what this paper uses. Split the private key. The authority gives you one half.
> You invent the other half yourself and never show it to anyone. Now the authority cannot
> sign as you, and no certificates are sent. You get the benefit of both.


**Then show the quote:**

> "The paper actually presents this as an advantage — there is no list for an attacker to
> steal. That part is true. But it also means a receiver accepts whatever public key arrives
> in the message."


---

### 5 · How ECLAS works — *80 sec* ⚑ everything after this depends on it


**Say** — take the three boxes left to right:

> "Two parties contribute key material.
>
> On the left, the authority gives the car two values. They are tied to the car's temporary
> ID, and the car can *check* them against the authority's public key. So these are
> effectively certified.
>
> In the middle, the car invents its own secret number and publishes the matching public key.
> We call it `vpk`. **The car makes this one up itself, sends it in every message, and nobody
> checks it.** Please remember this one.
>
> On the right, the two halves combine into the signing key. Neither the authority nor the
> car can produce it alone. That is the promise from the last slide, and it does hold."

**Then the two equations:**

> "To sign, the car picks a random number, hashes the message together with its ID and its
> keys, and sends out two values.
>
> To verify, the receiver does the check on the right. If the left side equals the right side,
> the message is accepted. That single equation is the whole talk."

**Set up the next slide:**

> "Notice `vpk` appears in both, in red. Keep your eye on it."


---

### 6 · How we worked — *50 sec*


**Say:**

> "Five steps. We wrote out all eight algorithms, implemented them, and only then attacked
> them.
>
> Step three is the one that matters. Before attacking anything, we proved our own code was
> correct. Honest signatures pass. Changed messages are rejected. Tracing returns the right
> car. On two different curves.

**Then, and this is worth saying out loud:**

---

### 7 · The main finding — *2 min* ⚑ **the most important slide in the talk**

**Beat 1 — what this equation is.** *[point at the equation]*

> "This is the check that every receiver runs, on every message.
>
> Left side, right side. If the two are equal, the message is accepted. That is all
> verification means here."

---

**Beat 2 — the one term nobody checks.** *[point at each term as you name it]*

> "Now look only at the right side. It is four things added together.
>
> These three come from the authority. The car cannot change them.
>
> This one is the car's own public key. The car makes it up itself, puts it in the message,
> and **nobody ever checks it**."

*[pause here — two full seconds. Let that sit before you explain why it matters.]*

---

**Beat 3 — the picture.** This is the part that makes the room understand. Do not rush it,
and do not say a single symbol while you say it.

> "Here is what that means, with no maths at all.
>
> Picture a form with four numbers on it. The office will only accept that form if the four
> numbers add up to the right total.
>
> Three of them are filled in by the authority. Stamped, official. You cannot touch them.
>
> The fourth box is blank. You fill that one in yourself — and nobody ever checks it against
> anything.
>
> And you fill it in **last**, after you can already see the other three.
>
> So you write whatever number makes the total come out to the value you wanted in the first
> place. The form adds up. It gets accepted. And you never needed anyone's permission."

**Land this line** — it reframes the whole finding:

> "That is the attack. It is not clever mathematics. It is just being allowed to fill in the
> last box."

---

**Beat 4 — why it really works.** Now you have their intuition, give them the three technical
reasons.

> "Three things have to be true for that trick to work. All three are true here.
>
> One: nothing certifies the car's public key. That is by design — this scheme has no
> certificates at all.
>
> Two: the hash is computed from the ID only. It never looks at the car's public key. So the
> hash is already fixed *before* the car picks that key.
>
> Three: the key is simply added in. Nothing multiplies it. So changing it shifts the total by
> exactly that amount.

---

**Beat 5 — the move, and the objection.**

> "So the attacker sets his public key to exactly the value that makes the other three terms
> cancel out. What is left is a number he chose himself.
>
> He can now sign. He never registered. He holds no keys. He solved no hard problem."

Then answer the objection **before anyone raises it** — someone always does:

> "You may be thinking: the hash includes the public key, so isn't this circular?
>
> It is not. The key is built only from the ID and the authority's public key. Neither of
> those depends on it. So the order is: the key is fixed first. The hash is computed second.
> The signature is chosen last. Nothing loops back."

---

**If you are badly short on time**, this 40-second version keeps the result:

> "Every receiver checks one equation. The right side has four terms. Three come from the
> authority. The fourth is the car's own public key — which the car invents, and nobody
> verifies. Because the hash never looks at that key, the attacker can choose it *last*, and
> choose it so the other three cancel out. What is left is a number he picked himself. He can
> then sign as anybody, with no keys and no hard problem."

---

## ▌ Presenter 2 — slides 8–12 · 6:10
*What the gap allows, shown as running code, and why the proof did not catch it.*

---

### 8 · Attack A1 — *80 sec* ⚑

**Point:** Turn the finding into something concrete and alarming.

**Say:**

> "Here is the attack in six steps.
>
> Invent a temporary ID. Nobody can check whether the authority ever issued it. Pick any
> point. Pick a random number. Then set the car's public key to this one expression. After
> that, sign completely normally.
>
> On the right you can see why it passes. These terms cancel, and what is left is exactly what
> the receiver expects to see."

**Then land the three facts that make it serious:**

> "This costs three elliptic-curve multiplications. The attacker never registered, holds no
> keys, and does not solve any hard problem. It took about thirteen milliseconds in our
> unoptimised Python, and would be microseconds in real code.
>
> So message authenticity fails. And nobody can be held responsible any more, because anyone
> can now claim their messages were faked. And the attacker can create unlimited fake cars.
>
> On top of that, because the authority never issued that ID, the forged message can never be
> traced to anyone at all."

---

### 9 · It runs — *40 sec*

**Point:** Prove this is not just a paper argument.

**Say:**

> "All five attacks are working code. Each one prints its own verdict and which security
> property it breaks.
>
> This output is committed in our repository. It reproduces on every run. And every finding is
> also locked in as a unit test, so it cannot quietly stop being true."

**Strongly recommended:** if you have a terminal, run it live. `cd code && python3 attacks.py`
takes a few seconds and needs nothing installed. It is the most convincing thing you can do
in this talk. Have the window open and already in the right folder.

---

### 10 · The other four attacks — *100 sec*

**Point:** Show the gap has wide consequences. Spend most of your time on A2 and A4 — those
are the ones a non-specialist feels immediately.

**Say:**

> "**A2 — framing an innocent driver.** A car's ID travels in the clear in every message. So
> copy a victim's ID, swap in your own public key, and send a payment message. It is accepted.
> And when the authority traces it, it points at the victim. Money moves, and the blame lands
> on someone innocent who cannot prove otherwise.
>
> **A3 — the temporary ID proves nothing.** The paper says only the tracing authority can undo
> a temporary ID, because you need its secret. But the mask is that secret multiplied by a
> value the car itself chose. Multiplication can be reordered, so the car can compute the same
> mask using its own number and the authority's public key. It never needs the secret at all.
> So the temporary ID authenticates nothing — and anyone who extracts that number from a car
> can un-mask that car permanently.
>
> **A4 — cars can be tracked anyway.** The car's secret is generated once per car, not once
> per temporary ID. So its public key never changes, and it is sent in every message. Changing
> your temporary ID changes everything except the one field that identifies you. We took 100
> messages from 5 cars under 20 different temporary IDs, grouped them by that one field, and
> got exactly 5 groups. No keys, no computation, no errors. The paper claims this property is
> satisfied.
>
> **A5 — batches can be faked too.** When a roadside unit checks many signatures at once, it
> only checks that the total adds up. So an attacker inside the batch can choose his value to
> cancel an honest car's contribution out of that total. The batch is then accepted, carrying
> that honest car's real keys next to a message it never sent."

**Then:**

> "A5 is the one the paper could not have caught with its own tools. Its two theorems only
> cover single signatures. Batch security was assumed, never proved."

---

### 11 · The security table, re-tested — *60 sec*

**Point:** Give the verdict, and show you are precise rather than harsh.

**Say:**

> "This is the paper's own security table with our results beside it. Four rows fail outright.
> Two need care, and I want to be careful about those."

**Spend your time here — this is where you look rigorous:**

> "Take the claim that the authority cannot sign for you. The authority genuinely cannot
> compute the car's full private key. The paper's claim is *literally correct*, and the
> mechanism behind it works.
>
> What our attack shows is that the property stops being *useful*, because there is now a
> cheaper way to reach the same result. Close the missing link and the property becomes
> meaningful again. That is exactly what we do next semester."

---

### 12 · Why the proof missed it — *90 sec*

**Point:** Point at the exact step. This is the most academic slide, so keep the language
plain.

**Say:**

> "The scheme is broken, so the proof must have a gap. We wanted to point at the exact step
> rather than just assert it.
>
> In this kind of proof, the attacker is allowed to swap in his own public key. Here is how
> the paper models that step."

**Read the quote, then explain it plainly:**

> "Look at what it assumes. When the attacker swaps in a public key, this proof also has him
> hand over the secret number behind it.
>
> A real attacker never has to do that. Swapping a public key means supplying one value. It
> does not mean supplying the secret behind it.
>
> Our attacker never learns that secret, and never needs to, because he builds the forgery a
> different way. **That single assumption is the whole gap.**"

**Then be fair immediately:**

> "And in fairness, this is the step that most often goes wrong in this kind of proof. It is a
> known trap."

**Do not read the six small boxes.** Just say:

> "We document five more problems in the same proof, plus a structural one — the attacker
> model is borrowed from a paper on a different topic, so batch security is never even
> defined. The details are in our report."

---

## ▌ Presenter 3 — slides 13–17 · 4:45
*The speed results, the smaller findings, and the repair. You close the talk.*

---

### 13 · The speed claim — *90 sec*

**Point:** Show the second, independent result — and be even-handed about it.

**Say:**

> "This part is separate from security.
>
> Rather than re-count the paper's table by hand, we put counters inside our elliptic-curve
> code and read the counts out of a real run. Then we multiplied by the paper's own timing
> constants, so our numbers are directly comparable with theirs.
>
> Their verification step actually needs three elliptic-curve multiplications, not two, plus
> three additions and two hashes that the table does not charge for."

**Point at the chart:**

> "Their headline claim is that they beat this other scheme, at 0.8859 milliseconds.
> Corrected, they need 1.3316 — about fifty percent *slower* than the scheme they claim to
> beat."

**Then immediately give the other side. This makes you look fair, not weaker:**

> "But the same correction *helps* them on signing. At 0.4421 milliseconds their signing step
> becomes the fastest in their own table. So the instinct to avoid pairings was right. It is
> the arithmetic in the table that is not."

---

### 14 · Three smaller findings — *60 sec*

**Point:** Supporting evidence. Keep it brisk.

**Say:**

> "Three smaller things.
>
> First, one equation drops a term that two other equations include. So the scheme exactly as
> printed rejects honest batch signatures. That is almost certainly a typesetting slip, and we
> lock it in as a test.
>
> Second, three of the eighteen cells in their comparison table print a number that does not
> follow from the formula in the same cell.
>
> Third, the message size is understated by thirteen percent, because the temporary ID is
> counted as one value when their own definition makes it three."

**If asked about the first table row:** *"That one we can explain — the number they printed
matches a different, cheaper constant. They appear to have used the wrong one. The other two
we could not reconstruct."*

---

### 15 · Reproduce — *40 sec*

**Point:** Everything is checkable.

**Say:**

> "Everything reproduces with one command. No third-party packages, a few seconds to run.
>
> The counters live inside the elliptic-curve code, so the corrected table comes out of a real
> execution. We are not asking anyone to trust that we counted correctly. The code counted."

---

### 16 · The fix — *80 sec* ⚑ **finish strong here**

**Point:** End on the contribution, not the criticism.

**Say:**

> "Four changes, and the design stays exactly as the paper built it.
>
> The important one is the first. Put the car's public key inside the hash. Once the hash
> depends on that value, choosing the value changes the hash, which changes what the value
> would have to be. The attacker's move eats itself and stops working. That one change closes
> three of the five attacks.
>
> The second change moves a random number to the authority, so the car cannot recompute the
> mask. The third gives the car fresh key material for each temporary ID. The fourth fixes the
> inconsistent hash and makes the batch step actually compress.
>
> **The first change adds one input to a hash that is already being computed.** All five
> attacks close, at no extra runtime cost. And batch verification comes out about five times
> faster per signature than the original.
>
> That a scheme can be repaired this cheaply is the strongest evidence that it was mostly
> right. We are changing one link, not the design."

**Then read the closing line slowly.** This is the sentence you want them to remember:

> "The scheme never certifies the car's public key — and that uncertified key is exactly the
> term that cancels the authority out of the verification check."

---

### 17 · Thank you — *15 sec*

**Say:**

> "Everything reproduces from one command, all results are committed, and the repair is next
> semester's work. Thank you. We are happy to take questions."

---

## Questions you should expect

Answer in plain language. Every number on the slides is in `results/` as a committed text
file — offer to open it rather than arguing from memory.

**"Is this attack new? Has anyone published it?"**
We searched and found no existing cryptanalysis of this scheme. One later paper from 2023
discusses it, but only on efficiency. It does not examine its security.

**"Isn't this just the standard attack on this type of scheme?"**
The technique is standard, and we say so on slide 3. The result is that this particular
published scheme claims to be secure against it *and gives a proof*. We show the claim fails,
point at the exact step in the proof that allows it, and measure what it costs. Finding a
known attack in a scheme that proved itself immune is a result.

**"Maybe your implementation is just wrong."**
That is exactly why step 3 exists. Before attacking anything, we show that honest signatures
pass, changed messages are rejected, batches verify, and tracing returns the right car — on
two different curves. That output is committed in `results/01_reference_correctness.txt`.

**"Your timings are in Python. Isn't that meaningless?"**
Our millisecond figures are not Python stopwatch timings. We counted the *operations*, then
multiplied by the paper's own published constants. That is the same method the paper uses,
which is what makes the numbers comparable. Python only counts; it never sets the timings.

**"Isn't the attack circular? The hash depends on that value."**
No. The value is built only from the ID and the authority's public key. Neither depends on
it. So it is fixed first, the hash is computed second, and the signature last.

**"Does the attacker need to solve a hard maths problem?"**
No, and that is the headline. Three multiplications, no registration, no keys, no hard
problem.

**"Could you fix the batch attack by adding random multipliers?"**
No. That standard fix needs each individual signature value, and a real batch only sends the
total. There is nothing to randomise. The repair has to change the structure.

**"Isn't that missing term just a typo?"**
Almost certainly, and we say so. We implement it both ways and lock the difference in as a
test, because the scheme *as printed* rejects honest batches, and anyone implementing from
the paper would hit it.

**"Why does the security level matter?"**
Their timing constants come from an 80-bit security setting, which NIST disallowed after
2013. Our code supports both that and a modern 128-bit curve, so next semester we redo the
comparison at a level that is actually defensible.

**"After your analysis, what is left of the paper?"**
The problem it picks, the split of the authority in two, the decision to avoid pairings, the
temporary-ID lifecycle, and the batch structure. We keep all of it. We add one hash input,
change who picks one random number, give fresh keys per temporary ID, and make one hash
consistent.

**"Have you contacted the authors?"**
Answer honestly. If you have not: *"Not yet. That would be the right next step once the
improved scheme is written up."*

---

## Practical notes

- **Only two of you presenting?** Take slides 1–7 and 8–17. Slides 5 and 7 are the hinge, so
  whoever takes them should be most comfortable with the maths.
- **Running long?** Shorten slides 2, 6 and 14. Slide 6 can drop to 25 seconds, because slide
  5 already shows you rebuilt the scheme. Never shorten 5, 7, 8 or 16.
- **Running short?** Expand slide 12, or run the attacks live on slide 9.
- **Someone challenges a number:** it is in `results/` as a committed text file. Offer to open
  it.
- **If you lose your place:** press `O` for the slide grid and click where you need to be.
- **The `.pptx` file in this folder is an older 14-slide version with a harsher tone.** The
  HTML deck is the current one. Present from the HTML.
