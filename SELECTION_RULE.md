# Selection rule

**Written 2026-11-21, before the code that implements it.** That order is the
point. The previous population was not a rule at all — it was whatever fitted
into part one of a split upload — and the manuscript's description of it was
written afterwards, from the variable names.

Every field claim below is cited to the codebook by page. Where the codebook
does not settle something, this document says so rather than guessing.

## Sources, pinned

| | |
|---|---|
| Release | `globalterrorismdb_0522dist.csv`, 209,706 rows, 193,242,016 bytes |
| | sha256 `70de6efbd817d4f4119237664b058e80de29afc744a7d076ae8984cc3c9ecbc9` |
| | converted from `globalterrorismdb_0522dist.xlsx`, sha256 `4f372d99…38c2b07` |
| Supplement | `globalterrorismdb_2021Jan-June_1222dist.csv`, 4,960 rows, sha256 `91a67d34…14e1e934` |
| Codebook | `Codebook.pdf`, 63 pp., **August 2021**, sha256 `8010a574…605f70ff` |

**Caveat to resolve before submission.** The codebook on hand is the August
2021 edition; the release is `0522dist` (May 2022). Field semantics are
unlikely to have moved, but the matching edition should be obtained and the
citations re-checked against it. Until then every page reference below reads
"Codebook, Aug 2021, p. N".

---

## The rule

### Step 1 — chemical in any weapon slot

`weaptype1 == 2 OR weaptype2 == 2 OR weaptype3 == 2 OR weaptype4 == 2`

Matched on the numeric code, not the text field. Codebook p. 28:

> **Up to four weapon types are recorded for each incident.** This field
> records the general type of weapon used in the incident.
>
> **2 = Chemical** — A weapon produced from toxic chemicals that is contained
> in a delivery system and dispersed as a liquid, vapor, or aerosol. **This
> category includes chemical weapons delivered via explosive device.**

Two consequences, both load-bearing.

**Any-slot, not slot 1.** The codebook records up to four. Filtering on
`weaptype1` alone silently drops incidents where chemical is recorded as a
secondary weapon. Both counts are reported; any-slot is primary and
`weaptype1`-only is a sensitivity arm.

**Explosives-delivered chemical belongs in the population.** The codebook puts
it there in terms. The earlier instinct to exclude the Iraq/Syria chlorine
VBIEDs from the *population* was wrong. What remains correct is narrower: for
rows where the chemical is delivered by an explosive device, deaths in `nkill`
include blast and crush deaths, so those rows must carry a flag and the
lethality outcome must be reported with and without them. That is an outcome
question, not an inclusion question, and conflating the two is how the
original defect 1 was produced from the other end.

### Step 2 — window 1970–2020

The 2021 supplement covers January–June only. A half-year cannot enter a
year-indexed series, and the original pipeline never appended it in any case.
Reported as a count; excluded from analysis.

**1993 is missing, not zero.** Codebook p. 4:

> incidents of terrorism from 1993 are not present in the GTD because they
> were lost prior to START's compilation of the GTD … the number of 1993 cases
> for which sources were identified is only 15% of estimated attacks. As a
> consequence, we exclude all 1993 attacks from the GTD data to prevent users
> from misinterpreting the low frequency in 1993 as an actual count.

No interpolation, no smoothing, and any year term treats 1993 as absent.

### Step 3 — inclusion criteria

`crit1 == 1 AND crit2 == 1 AND crit3 == 1`

Codebook p. 16 — and note what the zero means:

> 1 = "Yes" The incident meets Criterion 1.
> 0 = "No" The incident does not meet Criterion 1 **or there is no indication
> that the incident meets Criterion 1.**

So the criteria flags conflate "does not meet" with "cannot tell". Applying
them is a defensible definitional choice and it is also a filter on how well
an incident was documented. Reported both ways.

### Step 4 — `doubtterr != 1`

Codebook p. 17:

> 1 = "Yes" There is doubt as to whether the incident is an act of terrorism.
> 0 = "No" There is essentially no doubt …
>
> Note: This field is presently only systematically available with incidents
> occurring after 1997. If this variable was not included in the data
> collection process at the time the case was coded, "-9" is recorded.

**Checked rather than assumed.** On the 425 any-slot chemical rows the values
are `0`: 365, `1`: 57, `-9`: **3**. Pre-1997: 87 / 8 / 3. So the retrospective
reclassification the codebook describes did reach this subset, and the worry
that the sample mixes two inclusion standards is close to void here — three
rows. Those three are reported individually and retained (unknown is not
doubt).

**This step is not outcome-neutral and must be reported as such.** Lethality
among `doubtterr == 1` is 0.281 against 0.236 for `doubtterr == 0` on the
any-slot population. A definitional filter that moves the outcome is the same
name-versus-rule problem this project is about, now inside its own inclusion
rule, and it is disclosed rather than buried.

### Step 5 — `individual != 1`

Codebook p. 8: unaffiliated individuals were moved out of `gname` into their
own flag. If the construct of interest is group behaviour, lone actors are a
different unit. 13 rows on the any-slot population. Reported both ways.

### Step 6 — riot-control exclusion, on `weapdetail`

Regex on the `weapdetail` free text:
`tear ?gas|cs gas|cn gas|pepper spray|riot control|smoke bomb|smoke grenade|mace|capsaicin`

**Why not on the subtype field.** The original screen tested
`weapsubtype1_txt`, which on chemical rows takes only `Poisoning`,
`Explosive` and null. It matched nothing and removed zero rows — a stated
selection criterion that never executed. The codebook's weapon-subtype list
(p. 29) contains no riot-control category, so there is no field-level route to
this exclusion and a text screen is the only option.

**And the text screen has its own defect, which is reported, not hidden.**
`weapdetail` population differs by era, so a text screen removes a different
fraction of each era and can manufacture part of a time trend. The script
reports N by era before and after this step, and the full list of matched
strings and removed event IDs is printed so a reader can judge the screen
rather than trust it.

Also recorded: whether the subtype semantics differ by slot. `weapsubtype1`
describes slot 1, so on rows where chemical sits in slot 2–4 that field
describes a *different weapon*. Any subtype read must take `weapsubtype{k}`
for the `k` where `weaptype{k} == 2`.

### Step 7 — `nkill` not null

Required for the outcome. The rows lost are listed, not silently dropped.

### Not a step — `success`

Codebook p. 26 defines success by the tangible effects of the attack, not by
whether anyone was hurt. On this population `success == 1` runs at a far
higher lethality than `success == 0`, so filtering on it is close to
filtering on the outcome. **`success` is therefore not an inclusion criterion
and not a predictor.** It is a stratifier, reported both ways, with the choice
stated. The original manuscript never stated it at all.

---

## Outcome

Primary: **victim deaths**, `(nkill − nkillter) >= 1`.

Codebook p. 49 gives `nkillter` as the number of perpetrator fatalities and
describes the imputation behaviour when one of the two is missing. Counting a
perpetrator's death as a lethal outcome of an attack is a measurement error,
small but one-directional, and it costs one line to remove.

Secondary, reported alongside throughout: `nkill >= 1`.

**Not used as a severity measure: `nwound`.** For chemical incidents it counts
presentations, not toxicologically affected persons, and the ratio between
them varies by orders of magnitude across incidents. It is reported
descriptively and never as an outcome.

---

## What is not built

**No agent-class variable.** The GTD has no chemical-agent field. The original
`agent_label` was manufactured by a three-line function whose nerve-agent
branch could not fire. The only honest version of this construct is
`agent_named ∈ {0,1}` — an *ascertainment indicator*, named as one, used as
evidence about the data rather than as a covariate — and even that is reported
with the warning that it is a property of the record, not of the event.

**`suicide` — the claim I inherited was wrong, and this is the correction.**
This document first said the variable "runs at or near 100% lethality" and is
outcome-definitional. That figure came from an adviser's calculation at a
different filter stage and I wrote it down without computing it. On the
derived population it is **8 rows at 0.625** against 0.249 for the rest.
Elevated, plainly, but not definitional and not a basis for dropping the
variable on logical grounds.

So the disposition changes: `suicide` is **retained and reported**, with its
cell counts shown (8 rows is too few to carry any claim), and the reason for
caution is stated as small-n and plausible confounding rather than as
outcome-definition. The original manuscript's §4.5 left the suicide question
open on the strength of an AUC delta; this version settles it by counting.

Recording the error because it is the project's own thesis in miniature: a
number arrived with a name attached, the name sounded right, and it went into
a rules document without being checked against the data it described.

**None of the thirteen hand-entered rows**, in any form. They were typed from
secondary sources, none of their citations verified, and four name state
perpetrators the source excludes by design. They appear in the paper as a
disclosed appendix table and in no computation.

---

## Flags carried on every row

| flag | meaning |
|---|---|
| `eventid` | **column 1 of every file.** Without it nothing is auditable |
| `chem_is_primary` | `weaptype1 == 2` |
| `chem_slot` | which of slots 1–4 carries the chemical code |
| `chem_delivered_by_explosive` | the chemical slot's subtype is Explosive |
| `doubtterr_unknown` | `doubtterr == -9` |
| `riot_text_match` | matched the step-6 regex (so a reader can re-include) |
| `era` | pre-1997 / 1997–2011 / 2012–2020 |

---

## Reported in parallel, always

Four sensitivity pairs, in the main text, not an appendix:
`doubtterr` applied / not; `success == 1` / all; `chem_delivered_by_explosive`
in / out; `nkill >= 1` / `(nkill − nkillter) >= 1`. Plus era-stratified base
rates, and N by era before and after step 6.

## Still to settle against the matching codebook edition

- The weapon-subtype code list for Chemical, by code and label.
- Whether `weaptype` slots are ordered by severity or unordered.
- The collection-history dates (PGIS → CETIS, START in-house, automated
  ingestion). These are stated in the field's folklore; this project will not
  assert them without the page.
- Whether GTD excludes plots and threats, and how `success == 0` relates to
  that — relevant to whether this population is comparable to any CBRN count
  in the literature.
