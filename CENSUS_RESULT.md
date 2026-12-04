# Census result

**Run 2026-11-21** per `CENSUS_PREREGISTRATION.md`; frame fixed in
amendment 3 before the draw. **Rewritten 2026-11-21 after a panel audit**
that found six factual errors in the first version. This document is the
corrected version, written through rather than patched — the earlier text
is superseded in full. What changed and why is in the final section.

| | |
|---|---|
| Frame | AJPS Dataverse (`ajps`), publication years 2023–2024 |
| Ordered eligible list | 125 datasets |
| Seed | 20261121 |
| Drawn and fetched | **40** |
| Replaced as data-only | 1 (`doi:10.7910/DVN/D1NDLH`) |
| Unavailable | **0** |
| **Script files scanned** | **326** |
| of which vendored third-party | 6 files, 11,915 lines, in 1 package |

**On the denominator.** 326 is the number the deposited classifier reports
and the only denominator used here. A directory listing of the package tree
returns 366, because the fetch script writes one `MANIFEST.sha256.json` per
package; 366 − 326 = 40 = the package count. The first version of this
document published 366 in three places. The classifier now excludes its own
artifacts by name and reports the count itself.

---

## 1. The pre-registered measure

| indicator | packages | point | CP 95% upper | band |
|---|---|---|---|---|
| **A** checksum of an input | **0 / 40** | 0.000 | **0.088** | clears |
| **B** expected count asserted | 3 / 40 | 0.075 | **0.204** | **exceeds** |
| **C** identifier through a join | **0 / 40** | 0.000 | **0.088** | clears |
| **A ∨ C** | **0 / 40** | 0.000 | **0.088** | clears |
| **UNION** (pre-registered headline) | **3 / 40** | 0.075 | **0.204** | **exceeds** |

**The band verdict does not survive an interval, and this has to be said
plainly.** The pre-registration states its decision bands on a point
estimate. For the union the exact (Clopper–Pearson) upper limit is **20.4%**,
which *exceeds* the 20% band; Wilson gives 19.9%, which touches it. The
verdict clears only with a finite-population correction — √((125−40)/124) =
0.828, giving 18.4% — which the pre-registration never mentions. Reporting
the point estimate against the band without the interval would be the
paper's own subject.

**For A, C and A ∨ C the band is cleared by a factor of two on every
interval, with or without the correction.**

## 2. The indicator that carries the headline is the one the companion study disqualifies

All three union positives come from **B**. In the mutation study (rebuild
Stage 7), check class **B — "N asserted after each documented selection
step" — collapses to 0/9 in arm 2**, the arm where the published values
were computed from the already-defective run. Only classes **C** (ingest
checksum) and **D** (join key resolving to the source) fire there.

Census indicator A is Stage 7's class C; census indicator C is Stage 7's
class D. **A ∨ C is therefore the figure that maps onto the construct**, and
it is 0/40 with an upper limit of 8.8%.

The union remains the pre-registered headline and is reported as such. But
the paper's claim is about checks whose inputs reach outside the pipeline,
and the measurement of *that* is A ∨ C.

## 3. 3/40 is an upper bound

Every matched line was read. The three positives fired on B, and the lines
are argument validation and internal consistency inside functions:

```
if(length(cluster)>2){stop("The function only allows max. 2 clusters. You provided more.")}
stopifnot(length(closest.ngb) == length(points))
stopifnot(L == 1)
```

3 / 40 = 7.5%, Clopper-Pearson 95% upper limit **0.2039**. The upper limit
exceeds the 20% band registered before the draw, so the band is not met on
the interval even though it is met on the point estimate.

**Two of 40 packages do assert a count close to a read**, found with a
broader read detector (patterns published below):

```
stopifnot(length(pts.treat.ls) == nrow(rdd.param))
stopifnot(nrow(mc_param_tb) == nrow(mc_results_tb))
stopifnot(nrow(dhsir.fin.df) == nrow(dhs.df))
```

Each is quoted verbatim from the deposited record. Their locations, which
are **not** part of the quoted lines: the first in `borders_align_1990.R`
and `borders_align_col.R` after a `readRDS` of `rdd_meta.rds`; the second in
`mc_inference.R` and `mc_uncertainty.R` after a `readRDS` of a results
object; the third in `dhs_load.R`, a loader script. An earlier version of
this document printed those locations inside the code fence as trailing
comments, which made three annotated lines look like deposited source. The
check `C3` in `code/verify_rebuild.py` now fails the build on any quoted
line that is not findable verbatim in the deposit, and that is how this was
found.

**Those two are a subset of the three, by construction**: each line contains
a count token and an assertion token within 200 characters, so each
necessarily fires indicator B. The union cannot be larger than 3.

Whether a post-read comparison between two loaded objects is an assertion
*about an input* is a judgment the pre-registered measure declines to make.
Hence a bound, not a point.

## 4. The instrument, measured against known answers

`fixture/census/` contains **15 fabricated packages with published expected
codes**, and `code/make_census_fixture.py` scores the detectors against
them. Ground truth is stated **per the pre-registered rule, not per the
construct** — an indicator that failed a case because the rule fires there
would be violating its own registration.

| detector | TP | FP | TN | FN | sensitivity | specificity |
|---|---|---|---|---|---|---|
| A checksum | 2 | 0 | 13 | 0 | **1.000** | **1.000** |
| B count asserted | 5 | 0 | 10 | 0 | **1.000** | **1.000** |
| C join identity | 1 | 0 | 14 | 0 | **1.000** | **1.000** |
| read detector | 14 | 0 | 1 | 0 | **1.000** | **1.000** |

Four cases are **registered blind spots** — the rule and the construct come
apart, and the fixture records that rather than repairing it, because
repairing a rule after seeing the frame is the tuning a pre-registration
exists to prevent:

| case | what it is | why |
|---|---|---|
| 09 argument validation | `if (length(x) > 2) stop(...)` | not an input assertion; B fires by rule |
| 11 Stata `isid` | **is** the C construct | no indicator matches it |
| 12 bare `all.equal` | an identifier-conformity check | returns a value, does not stop; excluded by amendment 1(b) |
| 13 commented-out assertion | counts | registered decision |

One disagreement surfaced on the first run, and it was **the ground truth
that was wrong, not the instrument**: case 02 was written expecting B=True
because a `stopifnot` is present, but B requires a count token and `md5sum`
is not a count. Corrected in the fixture with the reasoning recorded. A
fixture's value is that disagreements are resolved on the merits and the
resolution is written down.

## 5. Misses, searched for directly

| idiom | files | packages |
|---|---|---|
| `md5`, `sha1`, `sha256`, `digest`, `hashlib`, `checksum`, `Get-FileHash` | **0** | 0 |
| Stata `checksum`, `datasignature`, `assert _N`, `assert r(N)` | **0** | 0 |
| Stata `isid`, `cf`, `duplicates report` | **0** | 0 |
| `assertthat`, `assertr`, `checkmate`, `validate::` | **0** | 0 |
| `testthat`, `expect_*`, `tinytest`, `RUnit` | **0** | 0 |
| `identical(` | **0** | 0 |
| `.join(` — the idiom amendment 1(a) knowingly dropped | **0** | 0 |
| `all.equal(` | 1 | 1 |
| `stopifnot` | 29 | 3 |

Each **0** above is 0 / 40: Clopper-Pearson 95% upper limit **0.0881**.
Zero occurrences in 40 drawn packages is consistent with a population rate
up to about 9%, and the write-up claims nothing tighter.

The patterns are listed in full so a reader can extend them. **No claim is
made that the list is exhaustive** — that claim was made in the first
version of this document, in the same sentence shape that had failed a day
earlier, and it is withdrawn.

Two findings from the search:

**The amendment-1(a) under-count of C costs nothing empirically.**
Amendment 1(a) dropped the bare `.join(` idiom and recorded that this
under-counts C. The corpus contains zero occurrences, so the concession was
free.

**One borderline idiom was found, and the registered rule excludes it.**
`Y01YX7/01_preprocessing.R:607` — `all.equal(w_ids, idx_vars$w_id)  #
Check conformity`. That is the C construct expressed with no merge call and
no assertion token; it returns a value and does not stop, so amendment 1(b)
excludes it, correctly and by a rule written before the draw.

**One construct leak in the other direction.**
`JW5B3P/rdd_migrdd.R` asserts key uniqueness —
`stopifnot(nrow(unique(this.df[, c("border.id.org", "emigration")])) ==
length(unique(this.df$border.id.org)))` — which is the C construct, coded as
B because C requires a `merge(` token within 400 characters. So **C = 0/40
is partly an artifact of requiring a join call for a join-key property**,
and the zero is reported with that qualification.

## 6. Descriptives — post hoc, not pre-registered

Produced by `code/census_descriptives.py`, which imports its patterns from
the pre-registered instrument and from the broader read detector rather
than defining any of its own. Re-runnable, and `--check` fails if the
deposited JSON disagrees with a fresh computation.

| | of 40 |
|---|---|
| read a file from disk | **40** |
| contain any occurrence of a pre-registered assertion token | **7** |
| assert a count within 200 characters of a read | 2 |
| **read a file and contain no assertion token** | **33** |

In 33 of 40 packages the scanned scripts contain no assertion
construct. Note that `stop(` is an error-raise rather than an assertion;
counting it inflates the 7, so **33 is conservative** — on a stricter
reading more than 33 packages assert nothing.

File level: of **326** script files, `stopifnot` appears in 29,
`stop(` in 12, `assert` in 2.

**Two figures in the first version of this section were wrong, and giving
them a producer is what found them.**

- The median package size was published as **5**. With 40 packages the
  median is the mean of the 20th and 21st values, **4.5**. The 5 came from
  an ad hoc `sizes[n//2]`, which returns the 21st value alone.
- `assert` at file level was published as **3**. A prose occurrence,
  "Militant **assert**iveness", matched a bare substring search. The
  pre-registered token is `\bassert\b` and does not match it, so the
  correct count is **2**. That correction had been found earlier and never
  reached this document, which is the propagation failure the build check
  `C5` exists to prevent and had no rule for.

## 7. Clustering — the corpus is not 40 comparable packages

| | |
|---|---|
| script files | 326, median **4.5** per package |
| two largest packages | 61 + 61 = **122 / 326 = 37.4%** |
| the three positives hold | 124 / 326 = **38.0%** of all files |
| the two largest are both positive | yes |

Both directions, because only one was stated before. Package-level
any-match is **conservative** in a corpus of comparable packages — one
matching file makes the package positive. It is **anti-conservative here**:
a 61-file package has thirty times the opportunity to match as a two-file
package and carries the same weight. The effective number of independent
positive observations is closer to **2 than 3**.

Four filenames recur across the two large packages (`libraries.R`,
`load_fao.R`, `load_hydrobasins.R`, `postgresql2R_spatial.R`); none is
byte-identical. This is reported as a property of the corpus — concentration
and effective n — and no inference is drawn about any author or group.

## 8. Vendored third-party code

Six `.ado` files, **11,915 lines**, all in one package: Ben Jann's `estout`
3.30, `estadd`, `estpost`, `eststo`, `esttab`, and Hainmueller & Xu's
`ebalance`. Detected mechanically by the `*! version` banner these
distributions use.

They are third-party dependencies, not the depositor's verification
practice. **That package is union-negative, so excluding vendored code
changes no indicator.** It changes the denominator (326 → 320) and any
file-level rate, and is stated either way.

---

## What the paper may say

Abstract, second sentence — both figures pre-registered, frame named:

> In a pre-registered census of 40 replication packages drawn from the
> 2023–2024 deposits of the *American Journal of Political Science*, none
> contained a checksum of an input file and 3 matched any pre-registered
> indicator of an assertion about inputs.

Leading with A is the editorially correct choice *and* the statistically
stronger one: it is the indicator that maps onto the construct, it has the
most generous pattern in the battery, and its upper limit is 8.8% against
the union's 20.4%.

One standing sentence, in the body and in the deposit README:

> The census records a property of script text, not a judgment about any
> package, author or paper. No package is assessed for correctness.
> Identifiers are deposited so the enumeration can be re-run, not so
> packages can be evaluated.

## What it may not say

- That the 37 unflagged packages are wrong. Unaudited by this measure, not
  refuted by it.
- That the three flagged packages are protected. At most two concern a file
  as read, and none is a check against an externally fixed reference value.
- That the idiom list is exhaustive.
- That this generalizes beyond the frame. One journal, two years, one
  repository, one ecosystem — and R and Stata social-science replication is
  among the least checksum-prone ecosystems there is. A frame drawn from
  somewhere workflow managers are normal would plausibly return a higher
  rate. The journal list and the frame were fixed before any collection was
  queried.
- That verification performed *outside* the package — by a journal's own
  replication service — is absent. It is outside this measure's reach and
  the measure is silent on it. The frame was chosen for a mandatory data
  policy, and such policies often come with third-party checking, so this
  is a design-level limitation rather than a clause.

---

## What changed in this rewrite, and why

A panel audit re-ran the instruments against the deposited corpus and found
six factual errors. All six are confirmed. Most were introduced by ad hoc
greps written alongside the write-up rather than by the deposited
classifier.

| | first version | now |
|---|---|---|
| denominator | 366 in three places | **326**, reported by the instrument |
| matched lines deposited | 38 of 51, silently capped | **51**, caps removed |
| packages reading a file | 36 | **40** |
| packages with an assertion construct | 6 | **7** |
| read a file, no assertion | 31 | **33** |
| assert a count near a read | "nothing in 366 files" | **2** |
| intervals | none | reported for every indicator |
| instrument validation | none | 15 constructed cases, sens/spec 1.000 |
| vendored code | unnoticed | 6 files, 11,915 lines, identified |

Two of these are the project's own thesis landing on the project. **The
instrument counted its own bookkeeping as corpus**, inflating a denominator
by exactly the package count. And **a deposit that promised "every matched
line" truncated at three lines per file**, so a line quoted in the write-up
could not be found in the deposit it was quoted from.

The claim withdrawn in the previous version — that no script anywhere
asserts a count on a file as read — has been removed from every place it
appeared, not only from the place it was retracted. It appeared in four.

All of it was computable from a JSON file on disk in ten minutes, and none
of it was found by the author, three panels, or two prior self-audits. The
defence against this class of error was diligence, and diligence is what
failed. That is the paper's argument, and the census instrument is now one
of its instances.
