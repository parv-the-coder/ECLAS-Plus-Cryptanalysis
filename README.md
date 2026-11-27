# ECLAS+: Breaking and Repairing a Certificateless Aggregate Signature Scheme

Security research project for *Research in Information Security* (M.Tech CSE, IIIT
Hyderabad, 2026). We studied a published signature scheme for vehicular
networks, broke it with five executable attacks, and designed and evaluated a repaired
scheme, ECLAS+.

**Paper under study:** T. F. Vallent, D. Hanyurwimfura, C. Mikeka, *"Efficient
Certificate-Less Aggregate Signature Scheme with Conditional Privacy-Preservation for
Vehicular Ad Hoc Networks Enhanced Smart Grid System"*, *Sensors* 21(9):2900, 2021.
[doi:10.3390/s21092900](https://doi.org/10.3390/s21092900)

**Authors:** Parv Shah, Jewel Joseph, Shubham Kumar.

---

## Repository layout

```
Mid_Submission/     part 1: the cryptanalysis (five attacks, proof defects, cost re-derivation)
End_Submission/     part 2: ECLAS+, its security analysis, and measurements (self-contained)
make_decks.js       generator for both .pptx slide decks (node make_decks.js)
```

Each folder contains:

| | |
|---|---|
| `README.md` | the complete A-to-Z account: the paper, the method, every finding, how to reproduce |
| `report/` | the formal report, as Markdown source and as a PDF |
| `presentation/` | the slide deck (HTML, plus a .pptx) |
| `EXPLAINED.md`, `PRESENTING.md` | plain-English guide, and the speaker script |
| `code/` | everything, runnable with one command, pure Python standard library |
| `results/` | the output of that command, already committed |

`End_Submission/` repeats everything it needs from `Mid_Submission/`, so it stands alone.
Start with [`End_Submission/README.md`](End_Submission/README.md) or the
[end-semester report](End_Submission/report/End_Report.pdf).

---

## The one-line summary

**The scheme is universally forgeable.** An attacker who has never registered, holds no
key material and solves no hard problem can produce messages that every road side unit
and every vehicle will accept, under any identity including a chosen victim's, at a cost
of three scalar multiplications. Four further attacks follow, and the paper's headline
efficiency claim reverses under a correct count of its own verification equation.

The end-semester work presents **ECLAS+**, which blocks all five attacks at zero runtime
cost and is about 5x faster per signature at aggregate verification.

**The root cause, in one sentence:** the scheme never certifies the vehicle's public key,
and the uncertified public key is the term that cancels the KGC's contribution out of
the verification equation.

---

## Mid-semester: what is in it

Five executable attacks, a corrected security-feature table, a corrected cost model
derived from instrumented execution, the precise defect in the security proof that
admitted the attack, and seven points at which the scheme as printed is internally
inconsistent, one of which stops honest aggregate signatures from verifying.

```
cd Mid_Submission/code
python3 run_all.py
```

Python 3.8 or newer, no third-party packages, a few seconds.

## End-semester: what is in it

**ECLAS+**: four security changes and three performance changes, keeping the same group,
hash functions, signature shape and pairing-free structure so the comparison stays
honest. A security analysis under a correctly stated Type-1 adversary, with a full ECDLP
reduction where one exists and an explicitly labelled random-oracle bound where it does
not. Measurements on two curves that validate the corrected operation counts to within
2 percent.

```
cd End_Submission/code
python3 run_all.py
```

About 45 seconds. `matplotlib` is optional and only regenerates the committed figures.

---

## The two commands worth running live in a presentation

```
$ python3 attacks.py
  5 of 5 attacks succeeded.

$ python3 verify_fixes.py
  5 of 5 checks passed.
```

---

## Division of work

| Member | Owns |
|--------|------|
| A | cryptanalysis and the security argument: `attacks.py`, `verify_fixes.py` |
| B | implementation: `curve.py`, `eclas.py`, `eclas_plus.py`, `tests.py` |
| C | evaluation and writing: `cost_model.py`, `benchmark.py`, both reports and decks |

Each folder's `README.md` ends with a table of what each member should be able to defend
in a viva. Everyone should be able to state the root cause above from memory.
