# rebuild/ — the re-derivation

Clean work area. Nothing here derives from the frozen pipeline. The old
`data/analysis_main.py`, `data/raw_results_fixed.csv` and both manuscripts are
read-only inputs to the evidence, never sources of code or numbers.

The order is **rules first, then code, then the matrix.** Pointing the old
pipeline at a new N would produce a complete, internally consistent, fully
passing result set that is wrong the same way — which is the finding this
whole exercise rests on.

Target: a MethodsX Method article. It is independent of the START
determination, its central exhibit is already built, and its review is
technical. The Research Integrity and Peer Review paper follows.

---

## Stage 1 — evidence frozen. Done 2026-11-21.

`code/prove_truncation.py` — the truncation proof as a runnable artifact.
Until today it existed only in a session log, which is not evidence.

```
python3 prove_truncation.py --gtd globalterrorismdb_0522dist.csv \
                            --matrix raw_results_fixed.csv
python3 prove_truncation.py ... --prove     # fault injection
```

**Result: 13 claims, all hold, exit 0. Fault injection 5/5 killed, negative
control survived, exit 0.** Output at `out/truncation_proof.json`.

### What it establishes

| claim | result |
|---|---|
| chemical rows in the release | 347 |
| matrix rows | 203 = 190 + 13 |
| matrix rows 0–189 vs the release's first 190 chemical rows, in file order | **0 mismatches** on (year, country, nkill, nwound) |
| last row read | eventid 201005110007, 2010, Afghanistan, **absolute row 96,445** |
| first row never read | eventid 201006110005 |
| chemical rows never read | **157**, all 2010–2020 |
| rows 190–202 resolving to a chemical row | **0** |
| rows naming a Syrian state force, any weapon type, anywhere | **0** |
| rows with nkill = 1429 | **0** |
| UK chemical rows in 2018 | **0** |
| 1970–2009 | release 185, matrix 185 — complete |
| 2010 | release 8, matrix holds the first 5; only file position separates them |

### The contract it keeps

Inputs enumerated explicitly — **no glob**, which is the defect being proved.
SHA-256 verified before reading, exit 2 on mismatch. No network. Every claim
asserted, not printed; exit 3 on failure. `--prove` injects five faults and
exits 4 if any survives.

Pinned: `globalterrorismdb_0522dist.csv`,
`70de6efb…c3c9ecbc9`, 193,242,016 bytes, 209,706 rows (from
`globalterrorismdb_0522dist.xlsx`, `4f372d99…38c2b07`). Matrix
`raw_results_fixed.csv`, `8aeceb3d…a39ee4b5`.

### Two things the assertions caught in their own author

Worth recording, because they are the argument in miniature.

**The composite key cannot establish absence.** The first draft asserted that
none of the thirteen rows resolves anywhere in the release. One does:
`(2006, iraq, 0, 4)` collides with **fourteen** unrelated rows — thirteen
explosives, one firearms, none chemical, none Al-Qaeda in Iraq. The claim was
restated as *not a chemical row of the release*, and the three key-independent
checks (no Syrian state force anywhere, no 1429-fatality row, no UK 2018
chemical row) now carry the absence argument. The collision is reported, not
suppressed: with no eventid, no key available to a reader can settle what
those rows are. That is why eventid is a must-have and not a nicety.

**Counting the whole matrix inflated the early window.** The first draft
counted `year <= 2009` across all 203 rows and got 190 against the expected
185. Five of the thirteen hand-entered rows are dated 2006–2007. The count had
to be restricted to the GTD-derived portion.

Both were caught by assertions in the script rather than by reading it. The
original pipeline had no assertions at either layer.

---

## Stage 3 — codebook fixed. Done 2026-11-21.

`Codebook.pdf`, **August 2021**, 63 pp., sha256 `8010a574…605f70ff`. It was on
disk all along, in `milmere/data/`.

**Caveat:** the release is `0522dist` (May 2022) and this codebook is August
2021. The matching edition must be obtained and these citations re-checked.

| field | what the codebook says | p. |
|---|---|---|
| `weaptype` | "**Up to four weapon types are recorded for each incident.**" So any-slot, not slot 1 | 28 |
| code 2 | "**2 = Chemical** … **This category includes chemical weapons delivered via explosive device.**" | 28 |
| `specificity` | "**1 = event occurred in city/village/town and lat/long is for that location**", rising to 5 = unknown | 23–24 |
| `doubtterr` | 1 = doubt, 0 = no doubt; "only systematically available with incidents occurring after 1997 … '-9' is recorded" | 17 |
| `crit1–3` | 0 = "does not meet Criterion 1 **or there is no indication that** the incident meets" it | 16 |
| `nkillter` | Number of Perpetrator Fatalities | 49 |
| 1993 | "incidents of terrorism from 1993 are not present in the GTD because they **were lost** … we exclude all 1993 attacks … to prevent users from misinterpreting the low frequency in 1993 as an actual count" | 4 |

Two things this settles.

**`specificity` runs the other way.** 1 is the most precise. The frozen
manuscript's §4.5 reads it backwards, so its indirect check is evidence *for*
the reading it argued against. Confirmed from the codebook, not inferred.

**Explosives-delivered chemical belongs in the population.** The codebook puts
it there in terms. The earlier instinct to exclude the Iraq/Syria chlorine
VBIEDs was wrong as an *inclusion* question. What survives is narrower and
still real: those rows' `nkill` includes blast deaths, so they carry a flag
and the outcome is reported with and without them.

And one worry that turned out not to bite: `doubtterr == -9` is **3 rows** on
the chemical population, not a pre-1997 wasteland. The retrospective
reclassification the codebook describes reached this subset. Those three are
retained — unknown is not doubt — and flagged.

---

## Stage 2 — population re-derived. Done 2026-11-21.

`SELECTION_RULE.md` was written first, in prose, with codebook citations.
`code/derive_population.py` implements it and nothing else.

```
python3 derive_population.py --gtd <0522dist.csv> --supp <2021.csv> --out <dir>
python3 derive_population.py ... --prove
```

**Result: 7/7 steps assert, exit 0. Fault injection 5/5 killed, negative
control survived, exit 0.**

| step | rule | N |
|---|---|---|
| 1 | chemical in any weapon slot (`weaptype1..4 == 2`) | 435 |
| 2 | 1970–2020 (the 2021 supplement is Jan–June only) | 425 |
| 3 | `crit1 & crit2 & crit3 == 1` | 392 |
| 4 | `doubtterr != 1` (−9 retained) | 368 |
| 5 | `individual != 1` | 358 |
| 6 | riot-control screen on `weapdetail` | 313 |
| 7 | `nkill` present | **301** |

Outputs in `out/population/`: `population.csv` (eventid in column 1),
`eventids.csv`, `removed_riot_control.csv`, `derivation.json`,
`MANIFEST.sha256`.

### What the population looks like

| | |
|---|---|
| lethality, `nkill >= 1` | 83 / 301 = 0.276 |
| lethality, victim deaths `nkill − nkillter >= 1` | **78 / 301 = 0.259** (5 rows differ) |
| chemical slot | 1: 248, 2: 48, 3: 5 |
| delivered by explosive | 54 |
| `doubtterr == -9` retained | 3 |
| 1993 rows | 0 — missing, not zero |

**The attribution result, model-free, on a defensible population for the
first time:**

| | n | share | lethality |
|---|---|---|---|
| `gname` Unknown | 146 | 48.5% | **0.137** |
| `gname` named | 155 | 51.5% | **0.374** |

A 2.7× gap. Every adversary-capability variable is defined only on the right
half of that table, and which half a row lands in tracks how much was found
out about it, which tracks the casualty count used as the outcome.

**The riot screen does not fire evenly across eras**, as feared: it removes
19 of 85 pre-1997 rows (22%), 7 of 97 in 1997–2011 (7%), and 19 of 164 in
2012–2020 (12%). A text screen on a field whose population varies by era
manufactures part of any time trend. Matched strings: `tear gas` 34,
`pepper spray` 12, `mace` 1, `smoke bomb` 1 — all 45 event IDs deposited.

Era rates are non-monotone: pre-1997 0.273, 1997–2011 **0.144**, 2012–2020
0.324. Widening from slot 1 to any slot *raises* lethality (0.194 → 0.259).

### A fourth thing the assertions caught

Step 1 failed on the first run: 425 against a published 435. The step table
had been written for the combined release while the loader read only the main
file — and step 2 exists precisely to exclude the 2021 supplement, so the
supplement has to be in scope at step 1 to be excluded at step 2. Document and
code disagreed; the code lost.

### And a fifth, worse, caught by computing rather than by an assertion

`SELECTION_RULE.md` first said `suicide` "runs at or near 100% lethality" and
is outcome-definitional, and dropped it on that basis. That figure came from
an adviser's calculation at a different filter stage and went into a rules
document without being computed. On the derived population `suicide` is
**8 rows at 0.625** against 0.249 for the rest. Elevated, too few to carry
anything, and not definitional. The variable is retained and reported with its
cell counts, and the rule document now records the error.

This one is the project's own thesis in miniature. A number arrived with a
name attached, the name sounded right, and it was written down as a rule
without being checked against the data it described.

---

## Stage 4 — model-free evidence. Done 2026-11-21.

`code/evidence_attribution.py`, run against `population.csv`
(sha256 `6ee43a5f…9f478c6a`, pinned). Fixed seed 20261121, 20,000
permutations. No model. Output `out/evidence/attribution_evidence.json`.

### The headline holds, and it is not an artefact of reading one field

| definition of unattributed | n | share | lethality unattr | lethality attr | ratio |
|---|---|---|---|---|---|
| `gname` only | 146 | 48.5% | 0.137 | 0.374 | 2.73× |
| all `gname` fields | 146 | 48.5% | 0.137 | 0.374 | 2.73× |
| + `guncertain1` | 173 | 57.5% | 0.139 | 0.422 | 3.04× |

`gname2`/`gname3` change nothing, which is worth stating because a reviewer
will check. Treating coder-flagged uncertain attributions as unattributed
widens the gap.

### Inference with the cluster as the unit

| clustering | clusters | largest | N_effective | diff (attr − unattr) | p |
|---|---|---|---|---|---|
| country | 58 | 76 | **~11** | +0.237 | 0.0027 |
| country × group × 5yr | 148 | 25 | ~40 | +0.237 | 0.0020 |

N_effective of roughly 11 against N = 301 is the number that should appear in
any later model. Afghanistan alone is 76 rows.

### And here is the part that cuts against the claim

Stratification does not leave the result where the pooled figure puts it. The
weighted mean across strata stays near +0.20 in every stratification, so
pooling is not manufacturing the effect — but the heterogeneity is severe and
in places the sign reverses.

| stratification | stratum | n | diff |
|---|---|---|---|
| era | 2012–2020 | 145 | **+0.425** |
| | pre-1997 | 66 | +0.056 |
| | 1997–2011 | 90 | **−0.024** |
| decade | 2010s | 151 | +0.362 |
| | 1990s | 44 | +0.261 |
| | 2000s | 58 | +0.072 |
| | 1970s | 30 | −0.018 |
| | **1980s** | 15 | **−0.389** |
| country | Afghanistan | 76 | **+0.466** |
| | United States | 16 | +0.143 |
| | (other) | 171 | +0.136 |
| | **Iraq** | 38 | **−0.008** |
| success | 1 | 232 | +0.260 |
| | 0 | 69 | −0.023 |
| chem in slot 1 | no | 53 | +0.574 |
| | yes | 248 | +0.129 |

So the honest statement is **not** "the comparison is biased toward context by
construction, everywhere." It is:

> Across the population the attributed and unattributed strata differ sharply
> in lethality (+0.237, cluster-permutation p ≈ 0.002), the difference
> survives weighting across every stratification tried, and it is **strongly
> heterogeneous** — concentrated in 2012–2020 and in Afghanistan, absent in
> 1997–2011 and in Iraq, and reversed in the 1980s.

The structural half of the argument is untouched by any of this, because it is
definitional rather than empirical: **48.5% of the population has no named
perpetrator, so every adversary-capability variable is undefined for half the
rows.** The lethality gap is a consequence worth reporting, not the proof.

Both outcome definitions agree: +0.237 on victim deaths, +0.256 on
`nkill >= 1`.

### A proxy that failed, reported as failed

`agent_named` was implemented as "`weapdetail` is populated" and it is useless:
**97.0%** of rows are populated (98.5% pre-1997, 97.9% in 2012–2020), so it
discriminates nothing. The nine empty rows sit at 0.556 lethality, which is
noise at that n. The ascertainment indicator has to be built from something
else — whether a *substance* is named in the text, not whether the field
exists — or dropped. Recorded here rather than quietly rebuilt, because a
proxy that does not vary is exactly the kind of thing that passes a
recomputation check unnoticed.

---

## Stage 5 — synthetic fixture. Done 2026-11-21.

`code/make_fixture.py` builds `fixture/MOCK_NOT_GTD.csv`: 30 fabricated rows
with the release's column names, dtypes and code values, and no GTD content
whatsoever. sha256 `e60c9398…2a5f3596`.

```
python3 derive_population.py --fixture fixture/MOCK_NOT_GTD.csv --out <dir>
python3 derive_population.py --fixture fixture/MOCK_NOT_GTD.csv --prove
```

**Result: 7/7 steps assert on the fixture, exit 0. Fault injection 5/5 killed
on the fixture and 5/5 on the release.** A reviewer with no GTD licence can
now execute every step, watch each screen fire, and run the injections.

The fixture is a test, not only an input: each step is built to remove a
known non-zero number of rows (25 → 23 → 21 → 19 → 18 → 15 → 14), so a step
that silently stops working shows up. The counts are published in
`MOCK_NOT_GTD.json` and asserted by the generator.

**Labelled in six places** — filename, first data column (`MOCK_NOT_GTD = 1`),
README first line, a `warning` field in the JSON, an event-ID range of
9999… that cannot collide, and invented country names (Atlantis, Borduria,
Syldavia, Ruritania). The two modes cannot be confused in either direction:
`--fixture` refuses a file without the `MOCK_NOT_GTD` column *and* refuses
the real release on checksum; the normal path refuses the fixture on
checksum. Both refusals were tested.

### Two more caught, both mine

**The fixture's published counts were wrong by one at every step.** I wrote
24 chemical rows; the table contains 25. Fixed by re-deriving the
enumeration by hand — 10 + 3 + 2 + 2 + 2 + 1 + 1 + 3 + 1 — and *not* by
copying the code's output into the expectations, which would have made the
test agree with whatever the code did.

**A fault injection that was a no-op.** The truncation injection cut at
absolute row 96,445, a figure taken from the real release. On a 30-row
fixture that truncates nothing, so the injection reported "survived" on the
fixture while reporting "killed" on the release. An injection whose strength
depends on the size of the input is not an injection. Now proportional: cut
to 60% of rows, killed in both modes.

That second one is worth keeping in the paper. A test suite can contain a
check that passes for the wrong reason, and the only way it surfaced was
running the same suite against a second input.

---

## Stage 7 — layer taxonomy and mutation study. Done 2026-11-21.

`code/layer_mutation_study.py`. Layers were defined from the data-flow graph
and written down before any defect was assigned to one: **L0** source release,
**L1** ingest, **L2** selection, **L3** coding, **L4** matrix, **L5**
estimates, **L6** report. A check is assigned to the highest layer its inputs
reach; the rule is published and applied mechanically.

### Part 1 — what the deposited suite reads, from its source

Static analysis of `repo/code/verify_manuscript.py`: 375 lines, 60 check call
sites, **two file-reading calls**, and exactly one data input —
`mat_coded_public.csv`. Input span **{L4}**. Blind set **L0–L3**.

That was computable from four lines of `argparse` before a single defect was
known. The suite even states it in its own docstring: *"Everything here is
computed from `data/mat_coded_public.csv` alone."* The inference was
available and nobody drew it.

### Part 2 — the mutation study, and a prediction that failed

Ten injections (one negative control, two at L1, two at L2, two at L3, three
at L4) against four check classes with declared input spans: **A** matrix-
internal recomputation {L4}, **B** selection-count assertions {L1–L2},
**C** ingest row-count and checksum {L0–L1}, **D** provenance join {L0+L4}.

The prediction was a strictly triangular detection matrix. **It did not
happen**, and chasing down why produced the actual finding.

The study has two arms, and the difference between them is the whole result.

| | A {L4} | B {L1–L2} | C {L0–L1} | D {L0+L4} |
|---|---|---|---|---|
| **Arm 1** — published values fixed *before* the defect | **6/9** | 4/9 | 2/9 | 2/9 |
| **Arm 2** — published values computed *from* the defective run | **0/9** | **0/9** | 2/9 | 2/9 |

Arm 1 is a journal holding a paper while someone later corrupts the data.
Arm 2 is a defect that was present when the numbers were first computed —
the normal case for a defect in one's own pipeline, and what happened here.

In arm 1 the matrix-level suite catches upstream defects, which looks like a
refutation of the layer claim. It is not. It catches them because the
published values predated them, and the recomputation therefore had something
independent to disagree with. In arm 2 that independence is gone and the same
suite catches **nothing at all** — not the truncation, not the no-op screen,
not the inverted predicate, not the outcome leak, not the constant column,
not even a perturbed cell.

Note that **B also collapses to 0/9** in arm 2. Asserting N at each selection
step does not help either, if the asserted N was itself read off the defective
run. Only **C** and **D** fire, and both fire for the same reason: their
inputs reach *outside* the pipeline, to the source file's checksum and to a
join key that must resolve against the source.

### The claim, restated as the study supports it

Not "a verification suite is blind above the layer it reads." That version is
near-definitional and arm 1 appears to contradict it. The supported version:

> A recomputation check compares an artifact to numbers derived from that
> same artifact. It can detect a defect only if the published values were
> fixed before the defect entered. For a defect present when the numbers were
> first computed, recomputation detects nothing, **at any layer**. Only a
> check whose inputs reach outside the pipeline — a source checksum, a join
> key resolving to the source — can fire.

The two L4 near-misses isolate the mechanism inside a single layer. Both
insert the same thirteen foreign rows. The one whose published values were
recomputed from the mutated matrix survives class A; the one whose published
values were left alone is caught. Same layer, same defect, opposite outcome.
The predictor is not layer. It is whether the artifact was made to agree with
itself.

Which is what the manuscript said about its own data in a sentence it did not
follow through: *the coding was internally consistent and wrong in the same
way every time.*

### Part 4 — the counterfactual set

Every injection in the study is caught by four assertions, none more than a
few lines: source row count and SHA-256 at ingest; N asserted after every
documented selection step **against a figure fixed independently**; a join key
on every row resolving to the source; per-predicate removal counts, required
non-zero where the rule says the predicate removes something. The deposit had
none of them. The rebuild has all four.

Output: `out/layers/layer_mutation_study.json`.

---

## Stage 6 — the rule battery, instead of a second coder. Done 2026-11-21.

The editors asked for two non-author coders and a kappa. That measures
whether two people agreed about a judgment. It does not make the judgment
right and a reader cannot re-run it.

`code/rule_battery.py` decides mechanically instead. It reads the coding
function's **source** (AST data-flow, tracing every returned variable back
through local variables to the source fields it consumes) and the **matrix
that function produced**.

| test | what it decides | kind |
|---|---|---|
| T1 outcome dependence | does the rule read a field the outcome reads? | decision |
| T2 branch coverage | does every OR branch ever *decide* a case alone? | decision |
| T3 single-field identity | is the variable a function of one source field? | decision |
| T4 variation | does it vary? | decision |
| T5 substring exposure | enumerate what each substring rule matched | decision |
| T6 derived duplication | does one coded variable determine another? | decision |
| T7 name–field support | do the name's concepts appear in the fields read? | **flag** |

Six decisions, one flag. The flag is reported for the reader, not scored.

### Validation — run blind against the superseded rules

The battery was pointed at the original `code_acciterror`, whose four defects
took months to find by other means. **It found all four**, and two of them
twice by independent routes:

| known defect | caught by |
|---|---|
| 1. `v22` computed from the outcome | **T1** (reads `nkill`) and **T2** (second branch decides 0 cases) |
| 2. `v14` a region dummy named "instability" | **T3** (= f(country), 32 groups, 180 rows) and **T7** |
| 3. substring `'army'` matching non-state groups | **T5** |
| 4. `v01` from a manufactured agent label | **T3** (= f(`agent_label`), 100% coverage) |

T7, the test expected to be weakest, produced the sharpest single line in the
whole rebuild, from the name and the AST alone, with no data:

```
[FLAG] v14_region_instability   name promises ['instability']
       but the rule reads only ['region_txt']
```

### What it found that months of manual audit did not

- **`v24_wmd_signaling` is outcome-dependent too** (T1). It was removed as a
  derivative of `v22`, not because anyone saw it reads `nkill` directly.
- **`v16`, `v17`, `v19` are each functions of `year` and of `gname`** — three
  "organisational" and "state" variables determined by the year of the
  attack. Never reported anywhere.
- **`v01` ≡ `v03` ≡ `v04`** are mutually equivalent (T6); `v05` determines
  `v07` and `v19`; `v16` determines `v17` and `v19`. The earlier drafts
  discussed some of this as substantive collinearity.
- **Seven variables are near-constant** (≥95% one value), including four that
  carried analytical weight.
- The substring exposure, by rule token rather than by the groups it
  reached: `'army'` matched three distinct organisations, one of them a
  state force; `'force'` matched three, again including a state force;
  `'liberation'` matched two. Naming them would reproduce release field
  values, which START's permission does not allow, and the point stands
  without the names: a substring rule written for one organisation
  silently reaches others.

### And it corrected the manuscript

The manuscript says the agent branch of `v22` **never fires**. It fires
twice. What it never does is *decide*: `branch2 ∧ ¬branch1 = 0`, so it
contributes no positive case. The manuscript's conclusion survives; its
stated reason does not.

The two rows where it fires are the Syrian Arab Army (1,429) and Syrian Arab
Air Force (92) rows — so the agent branch's only activity anywhere in the
dataset comes from rows that are not in the source database.

### Two measures that had to be fixed first

**T2 measured the wrong thing.** Bare firing counts called `v22` "ok"
because its second branch fires twice. The right measure is marginal: does a
branch ever decide a case *alone*. The distinction is the difference between
"never fires" (false) and "never decides" (true).

**T3's first discriminator demoted the known defect.** A rows-per-value
threshold rated `v14` = f(country) as weak evidence, because 55 countries
over 203 rows is 3.7 rows each. Functional dependence is vacuous for a
source value appearing once, so the discriminator is now consistency across
source values with **≥2 rows**, and how many rows those groups cover. `v14`
goes back to strong: consistent across 32 multi-row groups covering 180 rows.

Both were caught by running the battery against defects whose answers were
already known. A test battery validated only on data where the answer is
unknown cannot be calibrated at all.

Output: `out/battery/rule_battery.json`.

---

## Next

| stage | what | blocked by |
|---|---|---|
| 4 | model-free evidence: attribution × lethality, `agent_named`, `suicide` 10/10, the `success` boundary, era rates, riot-screen before/after by era, victim-death recode | 2, 3 |
| 5 | synthetic fixture: ~30 mock GTD-schema rows, `MOCK_NOT_GTD`, so a reviewer with no licence runs the whole pipeline | 2 |
| 6 | 24-rule register, all 24, + two non-author blind coders | Ku: find the coders |
| 7 | layer taxonomy and the mutation study | 2–5 |
| 8 | deposit: DOI, tagged release, three-way licence | **G2** START, **G3** release obtainable |

Gates outside this directory: **G1** the written authorship and accountability
answers, **G2** START's determination, **G3** whether a third party can still
obtain this release, **G4** the four removed authors' written agreement.
G1 blocks submission anywhere. G3 decides whether the Scientific Data route
exists at all.
