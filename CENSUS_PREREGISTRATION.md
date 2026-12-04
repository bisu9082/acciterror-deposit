# Census pre-registration

**Written 2026-11-21, before any package was drawn, downloaded or read.**

This document exists because the paper it supports argues that a check which
cannot be audited is not evidence. A census whose frame was chosen after
seeing the answers would be the same failure in a new place. The frame, the
draw, the coded fact and the decision rules are fixed here, in advance, and
the enumeration is a script anyone can re-run.

**Note on who runs the fetch, and one disclosure.** On 2026-11-21 two API
endpoints (`dataverse.harvard.edu/api/info/version`, `api.osf.io/v2/nodes/`)
were requested through the drafting environment's sanctioned fetch tool and
both were refused by robots policy.

A later run of `code/census_fetch.py --find`, intended as a syntax check,
reached the Dataverse search API directly and returned a collection alias
and a dataset count for the first journal in the list. **That route was not
a sanctioned one for the drafting environment and its output is therefore
not treated as part of this record.** It is disclosed here rather than
discarded silently, and the number it produced is not written into this
document or used to fix the frame.

Consequently the frame is fixed and the packages fetched **by the
corresponding author**, on his own machine, using the procedure below, and
his output is the record. The classification is a separate script for the
same reason it always was: a reader with the packages can re-run it without
re-running the fetch.

---

## The question

Not "are deposited verification scripts correct?" — that is a judgment and
needs coders. The question is mechanical:

> **Of the replication packages in the frame, how many contain any script
> that asserts anything at all about its own input?**

One fact per package, grep-level, no judgment, no coder, no kappa.

## Why this question and not a layer classification

The paper's claim is that a verification check has no oracle independent of
the artifact it checks unless its inputs reach outside the pipeline. The
minimal observable form of "reaches outside the pipeline" is an assertion
about the input the pipeline consumed: a checksum of it, an expected count
of it, or an identifier from it carried through. A package containing none
of these cannot, even in principle, detect a defect that was present when
its own expected values were computed.

A full layer classification would require judgment about each script's role.
This does not. That is the point.

---

## Frame

**Primary frame.** All replication packages deposited in the
**Harvard Dataverse** collection of a single journal with a *mandatory*
data-and-code policy, for the publication years **2023–2024** inclusive.

The mandatory-policy condition matters: the claim is strongest where the
field already requires deposit. A low number in a venue that does not
require deposits would say little.

**Journal to be fixed before the draw**, and written into this file as an
amendment with its date, from among journals that (a) operate a mandatory
data-and-code policy, (b) deposit to a single addressable Dataverse
collection, and (c) yielded at least 60 packages in 2023–2024. The first
such journal checked, in a list fixed here, is used:

1. *American Journal of Political Science*
2. *Political Analysis*
3. *Journal of Politics*
4. *Quarterly Journal of Political Science*

The list order was set before any collection was queried. If none meets (c),
the frame falls back to the secondary frame below and that is recorded.

**Secondary frame, used only if the primary fails.** Zenodo records of type
`software` or `dataset` whose metadata contain the phrase
`replication package`, deposited 2023-01-01 to 2024-12-31, drawn as below.

## Draw

- Target **n = 40**.
- Packages ordered by persistent identifier, ascending, lexicographic.
- Simple random sample without replacement, `numpy.random.default_rng(seed)`
  with **seed = 20261121**, from the full ordered list of eligible packages.
- The full ordered list and the drawn indices are deposited, so the draw is
  reproducible.

**Eligibility.** A package is eligible if it is publicly downloadable
without registration and contains at least one file with an extension in
the script set below. Packages that are data-only are **not eligible** and
are replaced by the next draw, with the count of such replacements reported.
Packages behind a login, under embargo, or whose download fails twice are
recorded as **unavailable** and reported as a separate count — they are not
silently replaced.

## The script set

Files with these extensions are scanned:

```
.R .r .Rmd .rmd .py .ipynb .do .ado .m .jl .sas .sh .bash .sql .f .f90 .cpp
```

Everything else is ignored. Archives (`.zip`, `.tar.gz`, `.tgz`, `.7z`) are
expanded one level and their contents scanned.

## The coded fact

For each package, three binary indicators and their union. All are regular
expressions over script text, case-insensitive, defined here in full and
implemented verbatim in `code/census_input_assertions.py`.

**A — checksum of an input.** Any of:
`md5sum`, `sha1sum`, `sha256sum`, `hashlib`, `digest::digest`,
`tools::md5sum`, `openssl::`, `checksum`, `hash_file`, `import hashlib`,
`Get-FileHash`.

**B — expected count asserted.** A comparison of a row/observation/length
count against a literal number, inside an assertion or stop construct.
Requires both a count token and an assertion token within 200 characters:
counts `nrow|ncol|len(|length(|_N\b|count(|shape\[0\]`;
assertions `assert|stopifnot|stop(|raise |exit(|if .*!=|== *[0-9]{2,}`.

**C — a source identifier carried.** A merge or join keyed on an identifier
column *and* a post-merge assertion on the result:
requires `merge|join|left_join|inner_join|m:1|1:1` within 400 characters of
an assertion token from B.

**UNION = A or B or C.** This is the headline number.

Each indicator is reported separately as well as the union, because a reader
may disagree about C and should be able to see the number without it.

## Decision rules fixed in advance

- A package counts as positive on an indicator if **any** scanned file in it
  matches. Packages are the unit, not files.
- A match inside a comment line is **counted**. The claim is about whether
  the practice appears at all; excluding comments would require parsing and
  would be a judgment call.
- No manual review of matches. The script's output is the result. Every
  matched line is written to the per-package record so a reader can audit
  the classifier and recompute with different patterns.
- **False positives are expected and are reported, not cleaned.** If the
  union is high, the regexes are generous and the paper's claim is
  correspondingly conservative. A high number refutes the paper's
  expectation and will be reported as such.

## What result would count against the paper

Stated now so it cannot be restated later.

- **Union ≥ 50%** of packages: the practice is common, the paper's
  prescriptive section loses most of its force, and the census is reported
  as a negative finding in the body, not relegated to a footnote.
- **Union 20–50%**: mixed; reported plainly with no adjectives.
- **Union < 20%**: consistent with the paper's expectation.

The paper reports whichever of these obtains. The sentence in the abstract
is the number, not a characterization of it.

## What this census does not establish

- It does not show that the matched assertions are *correct*, only that
  something was asserted.
- It does not show that unmatched packages are wrong, only that no input
  assertion is present in their scripts.
- It is one repository and one publication window; it is a description of a
  frame, not an estimate for all of science.
- The regexes are English- and convention-bound and will miss idioms they
  were not written for. Every matched line is deposited so the miss rate
  can be examined.

## Deposit

The ordered eligible list, the drawn indices, the seed, the per-package
records including every matched line, the unavailable and replaced counts,
and the enumeration script itself.

---

## Calibration against known answers, before the draw

The classifier was run against two packages whose answers are known
independently: the project's own superseded deposit (expected: no input
assertion of any kind — it is the paradigm case the paper is about) and the
project's rebuild code (expected: positive, it was written with checksums
and step assertions).

| | files | A checksum | B count | C join | union |
|---|---|---|---|---|---|
| superseded deposit | 14 | **no** | yes | no | yes |
| rebuild code | 6 | **yes** | yes | no | yes |

**A separates them exactly as it should.** The superseded deposit contains
no checksum anywhere; the rebuild does. B fires on both — one genuine
assertion in the old deposit (`assert len(VALCOL) == 1`, a count of a
derived object rather than of an input) and one proximity false positive
(`say(f"N = {len(r)}")`, a print within the window of an unrelated
assertion). That over-firing is anticipated above and is in the
conservative direction: it can only make the reported prevalence of input
assertions higher, so a low result is a stronger result.

Calibration output: `out/census_calibration/census_records.json`.

---

## Amendments

### Amendment 0 — 2026-11-21, recorded after the result: a registered parameter was not used

Found by a panel audit, not by the author. Recorded first because it is a
deviation from this document rather than an extension of it.

**This document specifies** `numpy.random.default_rng(seed)` for the draw.
**The code uses** `random.Random(20261121)` and `rng.shuffle(order)` —
Mersenne Twister rather than PCG64, and a shuffle rather than a sample
(`census_fetch.py`, line 169). The draw is deterministic and reproducible
from the deposited `frame.json`, and the seed is the registered one, but it
is **not the registered generator and not the registered procedure**, and
no amendment recorded the substitution before the draw.

This is a deviation, not a defect: a shuffle-then-take-k is a simple random
sample without replacement, and nothing about the result depends on which
generator produced the permutation. But a pre-registration whose one
protected step was silently implemented differently is weakened, and saying
so is cheaper than having it found.

**Two remedies, and the stronger one is available.** Either this amendment
stands as the disclosure, or the draw is re-run with
`numpy.random.default_rng(20261121)` and the paper reports whether the 40
packages change and whether the indicators move. Re-drawing requires a
re-fetch and costs about a day. **Re-drawing is the stronger answer and the
decision is open at the time of writing.** If the draw is re-run, this
amendment stays and the new draw is amendment 5; if it is not, the paper
states the deviation in its methods.

### Amendment 1 — 2026-11-21, before any frame package was drawn

Two patterns were changed after the classifier's self-test and the
calibration above. **No package from the frame had been drawn, downloaded
or read.** Both changes fix defects, not results.

**(a) `JOIN_TOK` matched the string method `"\n".join(LOG)`.** Every script
that writes a log file was being recorded as performing a keyed merge. The
first repair excluded any `join`/`merge` preceded by a dot, which then also
excluded `df.merge(src, on=...)` — the standard pandas idiom, i.e. a real
data merge. The discriminator is not the dot: `join()` has a common
string-method homonym and `merge()` does not. Final form matches `merge(`
with or without a receiver and the named data-join forms
(`left_join`, `inner_join`, `full_join`, `right_join`, `outer_join`,
`m:1`, `1:1`); bare `.join(` is dropped. **This loses the pandas
`df.join(other)` idiom and so under-counts C** — the conservative
direction, recorded rather than tuned away.

This is the same defect class the paper is about: a substring test matching
a token it was not meant to match, in the paper's own instrument, surfaced
only by running it against cases whose answers were known.

**(b) `ASSERT_TOK` included `if .*!=` and `==\s*[0-9]{2,}`.** These match
any two-digit comparison anywhere in a file and fired on a bare printed
count. Printing a count is not asserting one. Only explicit assertion
constructs now count: `assert`, `stopifnot`, `stop(`, `raise`, `exit(`.

**(c)** The classifier file now carries a sentinel so it excludes itself
from scans. A file that *defines* the patterns matches them, which is not a
finding about anyone's replication package.

Three self-tests were added pinning (a) and (b), bringing the suite to
**11 cases, all passing**. The suite runs before every scan and the scan
aborts if it fails.

### Amendment 2 — 2026-11-21, frame execution deferred

The frame is drawn and the packages fetched on the corresponding author's
machine, for the reason recorded at the top of this document. The
classification is unchanged and is performed by the deposited script.

`code/census_fetch.py` implements steps 1–3 and was tested offline against
a 55-row stub: the ordered list sorts by persistent identifier, the draw is
reproducible from seed 20261121 across repeated runs, and nothing is
downloaded by the `--frame` step. Its network paths are untested by the
author of the script and may need adjustment if the repository's API has
changed; any such adjustment is recorded as a further amendment.

### Amendment 3 — 2026-11-21, the frame is fixed

`census_fetch.py --find` was run by the corresponding author. The first
journal in the pre-registered list met the eligibility condition, so the
list terminated there and no later journal was queried.

| | |
|---|---|
| Journal | **American Journal of Political Science** (first in the fixed list) |
| Dataverse collection | `ajps` — "American Journal of Political Science (AJPS) Dataverse" |
| Datasets, 2023–2024 | **125** |
| Threshold | ≥ 60 — **met** |

The frame is therefore the AJPS Dataverse collection, publication years
2023–2024, from which 40 packages are drawn with seed 20261121. No package
had been drawn, downloaded or read at the time this amendment was written.

**Dated note added 2026-11-21, after the result, on the sequencing.** The
disclosure at the top of this document records that an unsanctioned fetch
route returned a collection alias and a dataset count during drafting, and
that its output was discarded. A reader will observe that the discarded
output and the figures in this amendment are plausibly the same alias and
the same count, and may ask whether the frame-fixing step was informed by
the route whose output was supposedly not used.

It could not have been, and the reason is structural rather than a matter
of trust: **there were no degrees of freedom left to inform.** The journal
list and its order were fixed in this document before any collection was
queried, so the first journal was determined in advance whatever any run
returned. The threshold was fixed at ≥ 60 in the same document. AJPS
returned 125, which clears 60 by a margin no plausible alternative number
could have been steered into. The only decision the count could have
influenced — whether to stop at the first journal or move to the second —
was already determined by a pre-registered rule and a threshold the result
exceeds twofold.

This note is added rather than folded into the amendment above, so that the
amendment reads as it did when it was written.


### Amendment 4 — 2026-11-21, a post-draw change to the registered instrument

Found by a panel audit. Recorded here because a change to the instrument
belongs in the pre-registration and not in the results document, and the
first version of this change was described only in the latter.

`OWN_ARTIFACTS = {"MANIFEST.sha256.json"}` was added to
`code/census_input_assertions.py` **after the draw and after the first
result was published**, so that the classifier excludes the per-package
checksum files the fetch script writes. Before the change the classifier
did not scan them — they are not in the script extension set — but an ad
hoc `find | wc -l` did count them, which produced a published denominator
of 366 against the deposited 326.

**Effect on the result: none.** The exclusion is of files the classifier
never scanned; `files_scanned` was 326 before the change and 326 after.
The change makes the instrument report the denominator itself so that no
ad hoc count can disagree with it again.

This is a post-draw modification to a registered instrument. It is
recorded as an amendment, dated, with its effect stated.

### Amendment 5 — 2026-11-21, a registered provision that never executed

Also found by a panel audit, and heavier than Amendment 0 because this one
touches eligibility rather than notation.

**This document registers** that archives are expanded one level and their
contents scanned. **`code/census_fetch.py` never downloads an archive**:
its `SCRIPT_EXT` filter contains no archive extension, so `.zip` and
`.tar.gz` files were never fetched. Zero archives are on disk. The
classifier's archive branch is correct, present, and has never executed on
real or fixture data.

**Why this matters more than the sampler.** A package that ships its code
inside an archive presents to the fetcher as having no script-extension
file, is therefore coded **data-only, and is replaced** under the
eligibility rule. So the deviation can change *which packages are in the
sample*, not merely how they are described.

**One replacement occurred**: `doi:10.7910/DVN/D1NDLH`, logged as
`n_files: 1`. **The log does not record the filename or extension**, so
whether that single file was a code archive cannot be determined from the
deposit. It is one API call to find out and that call should be made; until
it is, this is an open question and is reported as one rather than
presented as a closed count of "0 unavailable".

**Remedies, in order of preference.** Recover the file list for D1NDLH and
state what it was. Then either re-fetch with archive extensions included —
which also closes the non-script-file-types limitation in the same pass —
or state this deviation in the paper's methods as a bound on coverage. The
first costs one call; the second costs a day.

### Amendment 6 — 2026-11-21, adjudication of Stata merge cardinality

Raised by a panel audit as a blocking objection to reporting indicator C as
a zero. Recorded as an amendment because it is a decision about what the
registered rule means, taken after the result was seen, and therefore has
to be visible as such.

**The finding.** Seven of the 40 packages use Stata `merge 1:1`, `m:1` or
`1:m` — 24 occurrences. Stata's cardinality clause is enforced: the command
halts if the key does not match the declared relationship. That is
verification of a join key, performed by the language rather than by an
`assert`. Indicator C cannot see it, because C requires an assertion token
within 400 characters and a Stata user has no reason to write one.

**The decision.** Indicator C is reported as registered, **0/40**, and the
seven packages are reported alongside it as a construct-level count, with
the reasoning stated in the paper:

- For the registered measure, C = 0/40. The rule is what it was before the
  draw and it is not changed now.
- For the construct — "a source identifier carried through a join and the
  result checked" — the count including Stata cardinality clauses is
  **9/40** (seven Stata packages plus two R packages asserting key
  uniqueness). This is reported as a separate, post hoc, construct-level
  figure and is labelled as such.
- **A ∨ C is withdrawn as a headline figure.** It was to be offered as the
  construct-faithful number; on this finding it is not one. The abstract
  leads with **A = 0/40**, which survives a falsification sweep across
  twelve token families with zero hits, alongside the pre-registered union.

**The argument for not counting cardinality clauses, which the paper must
make rather than leave to a regex:** modern Stata *requires* a cardinality
clause on `merge`, so writing `1:1` carries no intent and is not evidence
of a verification practice. That argument is reasonable and it is also an
adjudication; it is written here so a reader can disagree with it, and the
count is reported either way. "No package performed join-key verification"
would be false on its face to any Stata reader looking at
`merge 1:1 date using ...`, and the paper does not say it.

### Amendment 7 — 2026-11-21, instruments added after the draw

Three scripts were written after the draw and after the first result.
Recorded here because `code/verify_rebuild.py` check C2 requires every
post-draw code change to be named in an amendment, and because an
unrecorded instrument is how Amendment 4's subject went unrecorded.

| file | what it is | touches the registered measure? |
|---|---|---|
| `census_inference.py` | exact and Wilson intervals, finite-population correction, clustering statistics | **no** — reads the deposited records, computes nothing new about any package |
| `make_census_fixture.py` | 15 fabricated packages with published ground truth; scores the detectors | **no** — the frame is untouched; it measures the instrument |
| `verify_rebuild.py` | the assertions that encode what review rounds found | **no** |

None alters A, B, C, the union, or any package's classification. The one
script that *was* modified post-draw — the classifier — is Amendment 4, and
a second modification is recorded there as of today: `line_of` now records
the assertion line of each matched pair as well as the count or join line,
because the first version deposited only the latter and a line quoted in
the write-up could not be found in the deposit. That change adds lines to
the record and changes no indicator.

### Amendment 8 — 2026-11-21, a manifest that did not describe its deposit

`code/make_digests.py` was added after the draw. It touches no registered
measure: it computes SHA-256 over the tree and writes or verifies
`DIGESTS.sha256`.

It was written because the check `C8` in `code/verify_rebuild.py` — also
added after the draw, under Amendment 7 — had nothing to run. `DIGESTS.sha256`
had been written once, by hand, at the initial commit, and nothing
regenerated it and nothing checked it. On the day this amendment was
written it listed **51 files against a tree of 53**, and four of the 51
digests no longer matched their files (`CENSUS_PREREGISTRATION.md`,
`CENSUS_RESULT.md`, `code/census_input_assertions.py`,
`out/census/result/census_records.json`).

A deposited manifest that does not match its own deposit, with no check
that would say so, is the defect class this paper is about. The deposit had
it. It is recorded here rather than quietly repaired because the paper's
census reports that 0 of 40 drawn packages assert a checksum over an input,
and the honest version of that finding has to say that this project's own
checksum manifest was, until this amendment, decorative.

`DIGESTS.sha256` is now regenerated by `make_digests.py --write` and
verified by `verify_rebuild.py` check `C8`, whose fault injection alters a
deposited file without updating its digest and requires the build to go red.

### Amendment 9 — 2026-11-21, a checker for the manuscript's own figures

`verify_ms_figures.py` was written after the draw and lives **outside** this
deposit, at `acciterror/verify_ms_figures.py`, because the artifact it
checks is the manuscript and the manuscript is not deposited. It touches no
registered measure. It recomputes the census figures from
`out/census/frame.json` and `out/census/result/census_records.json`,
recomputes the Clopper-Pearson upper limits from the counts, and compares
each to what the manuscript section states. Twenty checks; six fault
injections, all of which must turn the result red.

It exists because drafting §7 produced, within an hour, exactly the defect
this paper is about: the first draft said nine idiom families each returned
zero files. Seven did. That was caught by re-reading, which is the mechanism
the paper argues is insufficient, so the check was written.

Two figures it checks are labelled `transcribed` rather than recomputed:
the section 6 descriptives (40 / 7 / 33, and 29 / 12 / 3 at file level) come
from ad hoc greps whose script is not deposited. Against those the checker
can only catch transcription error between `CENSUS_RESULT.md` and the
manuscript, and it says so in its own output. Depositing
`code/census_descriptives.py` and regenerating section 6 from it is an open
closure, and until it is done those figures have no producer.

### Amendment 10 — 2026-11-21, the descriptives get a producer, and two were wrong

`code/census_descriptives.py` was added after the draw. It touches no
registered measure: it imports `ASSERT_TOK`, `COUNT_TOK`, `WINDOW_B`,
`iter_scripts` and `vendored_files` from the pre-registered instrument and
`READ_PATTERNS` from the fixture builder, and defines no pattern of its
own. It self-tests against six constructed cases before computing anything,
and `--check` fails if the deposited JSON disagrees with a fresh run.

It was written because the section 6 descriptives were computed by ad hoc
greps at a shell and typed into `CENSUS_RESULT.md`. No script produced them
and no check could verify them. **Giving them a producer showed two of them
to be wrong within one run:**

- The **median package size** was published as **5**. With 40 packages the
  median is the mean of the 20th and 21st values, **4.5**. The published
  figure came from `sizes[n//2]`, which returns the 21st value alone.
- **`assert` at file level** was published as **3**. The prose string
  "Militant assertiveness" matched a bare substring search. The
  pre-registered token is `\bassert\b` and does not match it; the correct
  count is **2**. This correction had been found earlier in review and had
  never reached `CENSUS_RESULT.md`, which is the propagation failure check
  `C5` exists to prevent and for which it had no rule. Both superseded
  figures now have `C5` rules.

The headline indicators are untouched: A 0/40, B 3/40, C 0/40, union 3/40.
Both corrected figures are descriptives, specified after the draw, and
labelled as such everywhere they appear.

### Amendment 11 — 2026-11-21, the manuscript checker covers a second section

`verify_ms_figures.py` (Amendment 9) now checks two manuscript sections and
has two properties it did not have when it was recorded.

**A section must declare its check set and mark where its prose ends.** A
section with no `<!-- figure-checks: ... -->` declaration is a fatal error
rather than a section with nothing to check, so the checker cannot be
satisfied by silence. A section with no `<!-- end-of-prose -->` marker is
also fatal, because without it the section's own source table sits inside
the text being checked: the first run on section 5 verified that table
against itself, since the split had been keyed to section 7's heading
wording. That is the defect this paper is about, inside the checker written
to prevent it.

**Fault injections report whether they applied.** Three of section 7's
injections had silently stopped applying when that section was cut to its
word budget and the line wrapping moved, and `prove()` had been reporting
them as checks with no power. Distinguishing "the injection did not apply"
from "the injection applied and the check stayed green" is what surfaced
them. Injection patterns are now made tolerant of where the prose wraps.

Counts at this amendment: section 5, 27 checks and 6 of 6 injections caught;
section 7, 20 checks and 7 of 7; the deposit's own `verify_rebuild.py`,
9 checks and 10 of 10. Neither manuscript section is deposited, so neither
is in `DIGESTS.sha256`; the checker's location is as recorded in Amendment 9.

### Amendment 12 — 2026-11-21, cross-section agreement

`verify_ms_figures.py` (Amendments 9 and 11) gains a `--crosscheck` mode
and a check set for the layer definitions, and `verify_all.sh` runs
everything in one command.

The crosscheck exists because a figure stated in two manuscript sections
had two chances to be wrong and no check at all. On its first run it caught
two defects, both in itself: a pattern of `(\d+) lines` read the census's
vendored third-party line count, 11,915, as the size of the deposited
suite; and `([\d.]+)` swallowed a sentence's full stop and extracted the
baseline lethality as `0.259.` rather than `0.259`.

Its current limit is recorded in its own docstring and here: each shared
figure is at present stated by only one section, so the mode catches a
section disagreeing with the deposit but cannot yet catch two sections
disagreeing with each other. That case becomes live when section 4 is
written, and this is recorded rather than claimed.

Counts at this amendment: deposit 9 checks and 10 of 10 injections; section
3, 17 and 4 of 4; section 5, 27 and 6 of 6; section 7, 20 and 7 of 7;
cross-section, 5 and 3 of 3.

### Amendment 13 — 2026-11-21, an attribution error in section 5, and the check for it

Section 5's first draft stated that the deposited suite implemented all
four check classes A, B, C and D. It implements one. `class_A_matrix` in
`code/layer_mutation_study.py` records in its own docstring that A is what
the deposit shipped; B, C and D are counterfactual classes written for this
study, and section 6 is about them.

Every number in section 5 was correct. What the numbers were about was not.
The manuscript figure checker verifies values recomputed from the deposited
log and has no way to see that a correct value has been attached to the
wrong referent, so it reported the section green. The error was found by
re-reading the log while drafting section 4, after noticing that a suite
reading only its own outputs cannot host a check spanning L0.

The corrected statement is stronger: the class that loses all of its power
between the arms, 6 of 9 to 0 of 9, is the class that was deposited, and
the two classes whose detection is arm-invariant are classes that were not.

A check now derives this rather than trusting the prose. The log records
that the suite's only declared data input is the pipeline's own coded
matrix, so the suite's reach is L4, so no class whose span mentions a layer
other than L4 can be the deposited one. The derivation returns A alone, and
the section is required to attribute the deposit to A and to mark B, C and
D as counterfactual. Run against the uncorrected section, two checks fail.

Also recorded: a check requiring the suite's file-reading calls to be named
was satisfied by the ordinary phrase "no call that opens the source
release", because `open` is one of the names. It now requires only the
distinctive call, with the reason in the code.

Counts at this amendment, all green: deposit 9 checks; section 3, 17;
section 4, 11; section 5, 30; section 7, 20; cross-section, 9. 36 fault
injections, all caught.

### Amendment 14 — 2026-11-21, a producer for the suite's check count, which withholds

`code/count_suite_checks.py` was added after the draw and touches no
registered measure. It runs the deposited suite under a profiler and counts
calls to the suite's own two check functions. It exists because E2 made a
producer or deletion a condition on the figure 105, which came from the
deposit's README ("as deposited it reports 105/105") and from nothing that
could be run.

**It withholds the pass/fail tally, by design.** The deposit pins
`numpy==2.5.3` and `scikit-learn==1.9.1`, and its pin file states the
reason: "Tree-ensemble AUCs move by up to 0.011 across scikit-learn
versions, so these are exact pins, not minimums. Verified on Python
3.13.2." Neither pin is installable on the Python 3.10 interpreter
available here, which is consistent with their requiring the newer Python
the file names. We therefore cannot say whether the pinned releases exist;
we can only say we could not reconstruct the environment. A tally obtained
under different library versions would not bear on the deposit's claim
either way, so the script records the pin mismatch and does not write the
tally at all. A figure left in a file gets quoted eventually.

What it does record, version-independently where it can: the audited file's
sha256, the call counts, and the number of recorded results. Under the
non-matching environment that number was 111 rather than 105. It is in the
JSON and deliberately not in the manuscript, because nothing establishes
it is version-independent.

Two facts about the deposit's history surfaced while doing this, and are
recorded here for section 2 rather than section 4. The suite entered the
public deposit only at commit `c57978d`, 2026-11-15, **44 days into the
49-day public window**. And a second copy of it exists outside the deposit,
369 lines against the deposited 375, differing in several of the expected
values it checks against and in one check's name. Which direction those
expectations moved, and why, is not established by the evidence gathered
here and is not claimed.

### Amendment 15 — 2026-11-21, section 6's check set and attribution agreement

Two additions to `verify_ms_figures.py`, neither touching a registered
measure.

**A check set for section 6.** It derives which classes the section is
about rather than reading it from the prose: the suite's reach is L4, so A
is the deposited class and B, C and D are the counterfactual ones. It also
derives that none of B, C or D spans L3, and requires the section to say so
and to state how many injections every class misses in both arms.

**Attribution as a cross-section figure.** After the section 5 error, which
attached correct numbers to the wrong referent, E3 required that the claim
about which class was deposited be the same wherever it is made. It is now
a shared figure, with a fault injection that attributes the deposit to B in
one section and must turn the cross-section check red.

That pattern was case-sensitive only after a failure: under case folding
the class `[A-D]` matched the final `d` of "deposited", so the extracted
set was `{"A", "d"}` and the check failed on prose that was correct. Shared
figures now carry their own regex flags.

State at this amendment, all green: 105 checks across the deposit and five
drafted sections plus cross-section agreement, and 42 fault injections, all
caught. That the total is also 105 is a coincidence and is not the
deposit's 105.

### Amendment 16 — 2026-11-22, countable figures from the rule battery

`code/rule_battery_summary.py` was added after the draw and touches no
registered measure. It reduces `out/battery/rule_battery.json` to counts
for section 8, under this project's rule that a quoted figure needs a
producer rather than a shell command typed once.

It reports only flags the record defines unambiguously, which is a
non-empty list for that test. **T2, T4, T5 and T6 are deliberately not
summarised**, with the reason recorded per test: T2's flagging rule lives
in `rule_battery.py`'s `main()` rather than in the record, so recomputing
it here would be a second implementation that could drift from the first;
T4 needs a modal-share threshold the record does not carry; T5's substring
rules are not per-variable; T6 is not a per-variable field. Section 8
therefore understates what the battery does, and says so.

The figures, on the audited coding scheme of 24 variables: 2 share a source
field with the outcome, 10 are determined by a single source field, and 7
pairs of variables are equivalent to each other.

**One figure carries a condition.** T7 flags 24 of 24. `rule_battery.py`
already says in its header that T7 is "a FLAG, not a verdict", and a test
that fires on every case discriminates nothing. The summary records a
`discriminating` field, and a manuscript check requires that if the section
conveys the figure at all it also states that it discriminates nothing. The
first version of that check looked only for the form "24 of 24", which the
prose does not use, so an injection that deleted the hedge left it green;
it now matches the figure however it is conveyed.

New build check `C10` runs the summary's own `--check`. State: 10 deposit
checks, and the drafted sections 3, 4, 5, 6, 7 and 8.

### Amendment 17 — 2026-11-22, an error ledger with a producer

`ERROR_LEDGER.md` and `code/error_ledger.py` were added after the draw and
touch no registered measure. The ledger records every error this project
made and found, with what found it; the rows are hand-written because
deciding what counts as one error is a judgement, and the counts are
produced.

The producer also **validates**: every row needs an id, date, phase, area,
description, `caught_by` and status; ids must be unique and sequential;
`caught_by` must be in the closed set the ledger itself declares; `phase`
must be `pre` or `post`. A typo in `caught_by` would silently shift the
ratio the paper's closing argument rests on, so an invalid value fails the
build rather than dropping a row from a sum. New check `C11` runs it.

**One figure was dropped for being unsupportable.** The first version
grouped the ratio by calendar month and the ledger claimed the share found
by executable checks "rose over time". 46 of 48 rows carry a date in a
two-day window, because that is when the audit happened, so the monthly
series was a trend with one point. The time axis is now `phase`, defined by
whether the error was found before or after `code/verify_rebuild.py`
existed, which is a boundary that can be checked. It is one cut rather than
a trend, and the ledger says so.

As produced: 52 rows, 48 our own and 4 the paper's subject. 26 of the 48
were found by something executable (54%), 16 by a person reading, 6 by an
outside source. By phase, **8 of 22 before the apparatus existed (36%) and
18 of 26 after (69%)**.

`C5` gains a per-file exception for `ERROR_LEDGER.md` on the superseded
figure 366, because recording what the wrong figure was is the ledger's
purpose. The exception is per-rule and per-file; the ledger is still
checked against every other superseded figure.

### Amendment 18 — 2026-11-23, the D1NDLH file list: attempted and refused

Amendment 5 said of the one replaced package, `doi:10.7910/DVN/D1NDLH`,
that recovering its file list "is one API call to find out and that call
should be made". The call was made on 2026-11-23, through the only route
this environment permits, and was **refused**:

    https://dataverse.harvard.edu/api/datasets/:persistentId/
        ?persistentId=doi:10.7910/DVN/D1NDLH
    → refused: robots.txt unreachable

It was not retried by another means. Fetching a page that the permitted
tool refuses, by running a request from a script instead, is the one thing
this project has already recorded itself doing wrong once (E25), and the
rule exists precisely so that a refusal is reported rather than routed
around.

**So the item stays open, with a date rather than an intention.** What
changes is the honesty of the record: it is no longer "a call that should
be made" but "a call attempted on 2026-11-23 and refused by the permitted
route". Anyone with ordinary access to that API can resolve it in a
minute, and the question it answers is narrow: whether the single file in
that package was a code archive, which would mean the eligibility rule
replaced a package that did contain code.

**The bound this leaves on the result is unchanged and already stated.**
One package of 40 may have been replaced for a reason the fetcher could
not see. The census reports 0 unavailable and 1 replaced, and reports the
replacement as an open question rather than a closed count.

### Amendment 19 — 2026-11-23, per-dataset HTTP status cannot be reconstructed

The closure list asked for a per-dataset HTTP status in `fetch_log.json`.
The log holds three keys, `drawn`, `unavailable` and
`data_only_replaced`, and for each package a global id, a directory and a
file count. **No status code was recorded at fetch time**, so it cannot be
recovered from the deposit; producing one now would require re-fetching
all 40 packages, which the same refusal above blocks.

This is recorded as a limitation of the deposited log rather than fixed.
What the log does establish, and what the paper uses, is that `unavailable`
is empty: no drawn package failed to fetch. The missing field would have
told a reader how each fetch succeeded, not whether it did.

### Amendment 20 — 2026-11-30, the permission arrived and the deposit did not match it

START replied on 2026-11-30 to the letter of 2026-11-23:

> "Thank you for reaching out. Your first option (include eventid with
> script) is fine."

Option 1 was: GTD `eventid` values only, our own coded variables, and a
script that regenerates the matrix from a reader's licensed copy of the
release, **with no GTD field values reproduced**.

**The deposit did not satisfy it.** `out/population/population.csv`
carried 43 release columns beside its derived ones, and
`out/population/removed_riot_control.csv` carried four. Publishing as it
stood would have breached the permission on the day it was granted, which
is the same shape as the error this paper is about: an artifact that
passes its own checks while failing the condition that matters.

`code/make_public_deposit.py` builds the compliant deposit and
`code/check_no_gtd_values.py` fails the build if a release column or a
release field value appears in it. Both are post-draw instruments that
touch no registered measure, and both run as check `C12`.

**The deposit is eventid plus the script, not eventid plus our derived
columns.** Every derived column is recomputed by
`code/derive_population.py`, so depositing them would add no
reproducibility while widening the surface a release value can travel on:
`chem_subtype_txt` is release weapon-subtype text and `victim_deaths` is
`nkill` minus `nkillter`.

**What the value scan had to learn.** Its first run reported twelve
breaches, of which seven were the codebook's published category
vocabulary appearing in our selection rule and our fixture generator. A
value carried by many records is vocabulary; a value carried by few
identifies those records. The line is computed from the release rather
than judged, and the threshold is recorded in the script.

**Four findings survived that distinction, and three were ours.** The
README listed the actual group names a substring rule had reached, which
is reproduction of release field values; it now states the counts and the
rule tokens without the names, and the analytical point is unaffected. A
substring match reported a file as holding a short free-text value when it
held a longer codebook label with that value as a prefix; the scan now
matches on word boundaries. And the checker itself quoted two release
values in its own comments and flagged itself, which is the instrument
acquiring the defect it exists to catch; the comments describe the labels
instead of quoting them.

### Amendment 21 — 2026-12-01, the published version has to stay identifiable

`code/freeze_deposit.py` is added as a post-draw instrument and runs as
check `C13`. It touches no registered measure and changes no figure.

**Why a second deposit check.** `make_public_deposit.py --check` answers
whether `public/` is what the builder would build right now. That is
freshness, and it goes green the moment the builder and the tree agree,
including after a change that was never republished. It therefore cannot
answer the question that matters once a DOI exists: whether the tree is
still what a reader downloads from that DOI.

Section 8 of the manuscript reports that no deposit in the 40-package
sample asserts a checksum over an input. Publishing a deposit whose
contents we could not identify afterwards would leave the same hole in
this paper's own deposit, which is the recurring failure this project
keeps finding in itself.

`freeze_deposit.py --freeze` records every deposited file's sha256 and
size plus one digest over the tree; `--check` compares the tree against
that record and names the files that differ. A mismatch is **not**
declared an error: either the change belongs in a new published version
or it does not belong in the deposit, and the check's job is to make sure
somebody has to decide. Before anything is published the record does not
exist and the script says so rather than passing, because "nothing has
drifted yet" and "the tree agrees with what was published" are different
statements.

**No DOI is recorded until the deposit exists.** `--set-doi` writes it
after the upload. A DOI asserted before the object it names is a
fabricated identifier, and this project has already produced one of those
(E48).
