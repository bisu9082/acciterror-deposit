# Error ledger

Every error this project made and found, with what found it. Hand-written,
because deciding what counts as one error and what found it is a judgement.
**The counts are not hand-written**: `code/error_ledger.py` parses the table
below and produces them, and `verify_rebuild.py` check `C11` fails the build
if the deposited counts disagree with a fresh parse.

Scope: errors in **our own** work, from 2026-09 to the present. Defects in
the original pipeline that this paper is about are in the table too, marked
`subject`, because the paper's claim is partly about how they were found.

**`caught_by` is a closed set**, and the distinction is the point:

| value | meaning |
|---|---|
| `apparatus` | an executable check that existed **before** the error |
| `injection` | a fault injection, that is, the apparatus tested on itself |
| `producer` | writing a producer for a figure that had none |
| `panel` | an editor persona reading the files |
| `reread` | one of us reading again, with nothing executable involved |
| `external` | a primary source or registry contradicting us |
| `ku` | Ku |

`apparatus`, `injection` and `producer` are the ones that scale. `reread`
and `panel` do not: they depend on attention, which is what failed in the
first place.

---

| id | date | phase | area | what was wrong | caught_by | status |
|---|---|---|---|---|---|---|
| E01 | 2026-09-14 | pre | bibliography | 41 bib entries held 16 errors: 2 nonexistent papers, 9 real papers with invented author lists, 5 wrong DOIs or pages | external | fixed |
| E02 | 2026-09-14 | pre | bibliography | the first audit pass used web search and produced one false negative and one false positive, the latter because a search summary misattributed authorship | external | fixed |
| E03 | 2026-11-15 | pre | subject | the 203-row matrix was not the output of the filter it described: 190 rows are the first 190 of 347 chemical rows, 157 never read | reread | subject |
| E04 | 2026-11-15 | pre | subject | 13 rows typed by hand as literals, none resolving to a chemical row in the release | reread | subject |
| E05 | 2026-11-15 | pre | subject | a riot-control screen that removed zero rows; a year window named in a comment with no year condition | reread | subject |
| E06 | 2026-11-15 | pre | subject | no identifier carried at any stage, so no row could be traced to a source record | reread | subject |
| E07 | 2026-11-20 | pre | provenance | we asserted none of the 13 rows resolve anywhere; a composite key cannot establish absence, and one collides with 14 unrelated rows | panel | fixed |
| E08 | 2026-11-20 | pre | provenance | counting the whole matrix inflated the early window, 190 against 185; five hand-entered rows are 2006-2007 | reread | fixed |
| E09 | 2026-11-21 | pre | selection | step 1 produced 425 against an expected 435: the step table was for the combined release, the loader read one file | apparatus | fixed |
| E10 | 2026-11-21 | pre | coding | `suicide` described as at or near 100% lethality, inherited from an adviser at a different filter stage; 8 rows at 0.625 | apparatus | fixed |
| E11 | 2026-11-21 | pre | coding | the `agent_named` proxy does not vary, 97% populated; reported as failed rather than rebuilt | apparatus | withdrawn |
| E12 | 2026-11-21 | pre | fixture | fixture counts off by one at every step; fixed by re-deriving by hand, not by copying code output | reread | fixed |
| E13 | 2026-11-21 | pre | injection | a fault injection hardcoded to absolute row 96,445 truncated nothing on a 30-row fixture, so it was a no-op | apparatus | fixed |
| E14 | 2026-11-21 | pre | battery | T2 measured whether a branch fires, not whether it decides; v22's second branch fires twice and decides nothing | apparatus | fixed |
| E15 | 2026-11-21 | pre | battery | T3's first discriminator demoted the known defect it was written for | apparatus | fixed |
| E16 | 2026-11-21 | pre | census | `JOIN_TOK` matched the string method in `"\n".join(LOG)`, the project's own defect class inside its own instrument; over-corrected once by excluding `df.merge(` | apparatus | fixed |
| E17 | 2026-11-21 | pre | census | the published file count was 366: the instrument counted its own 40 MANIFEST files as corpus. True count 326 | panel | fixed |
| E18 | 2026-11-21 | pre | census | the sampler deviated from the registered generator, `numpy.random.default_rng` against `random.Random` | panel | amended |
| E19 | 2026-11-21 | pre | census | `[:10]` and `[:3]` caps on recorded lines violated the registered "every matched line" | panel | fixed |
| E20 | 2026-11-21 | pre | census | a registered archive provision never executed, because the fetcher never downloads an archive | panel | amended |
| E21 | 2026-11-21 | pre | census | `assert` counted in 3 files against a true 2: a bare substring matched the prose "Militant assertiveness" | panel | fixed |
| E22 | 2026-11-21 | pre | census | 11,915 lines of vendored third-party code sat inside the denominator | panel | fixed |
| E23 | 2026-11-21 | pre | census | "returns nothing across all 366 files" was false; our read detector missed `readRDS`, `read_rds`, `st_read`, `readOGR`, and three descriptives were wrong in the direction favouring the paper | panel | fixed |
| E24 | 2026-11-21 | pre | fixture | we expected B true on fixture case 02 because a `stopifnot` was present; B needs a count token and `md5sum` is not one. The instrument was right | apparatus | fixed |
| E25 | 2026-11-21 | pre | conduct | `census_fetch.py --find` was run as a syntax check and reached Dataverse via urllib, a route not permitted here; disclosed, output unused | reread | disclosed |
| E26 | 2026-11-21 | pre | process | the census was run and its result judged without the standing panel | ku | fixed |
| E27 | 2026-11-21 | post | writeup | four quoted lines in the census write-up were not verbatim: three carried annotations added inside the code fence, one truncated a string literal | apparatus | fixed |
| E28 | 2026-11-21 | post | check | C1 searched for interval words, so deleting the numeric bound left it green | injection | fixed |
| E29 | 2026-11-21 | post | check | C7 was a four-term OR, so deleting the disclosure passed on another term | injection | fixed |
| E30 | 2026-11-21 | post | deposit | `DIGESTS.sha256` listed 51 files against a tree of 53, with four stale digests, in a paper reporting that 0 of 40 deposits assert a checksum | producer | fixed |
| E31 | 2026-11-21 | post | census | `_near` paired each count token with the first assertion and broke, so `stopifnot(L == 1)`, quoted as a headline positive, was absent from the deposit | apparatus | fixed |
| E32 | 2026-11-21 | post | descriptive | the median package size was published as 5 against a true 4.5: an ad hoc `sizes[n//2]` returns the 21st value of 40 | producer | fixed |
| E33 | 2026-11-21 | post | descriptive | `assert` at file level was still published as 3 after E21 was found: the correction never reached the result document, and C5 had no rule for it | producer | fixed |
| E34 | 2026-11-21 | post | check | the section 5 figure checker verified the section's own source table against itself, because the prose/table split was keyed to another section's heading | injection | fixed |
| E35 | 2026-11-21 | post | injection | three section 7 injections had silently stopped applying when the section was cut to budget and the wrapping moved | apparatus | fixed |
| E36 | 2026-11-21 | post | check | `norm()` rewrites spelled numbers, so a hand-written pattern for "same two in both" could never match the normalised text | apparatus | fixed |
| E37 | 2026-11-21 | post | check | match windows crossed sentence boundaries, so a phrase belonging to check D satisfied the check for C, and check B's sentence satisfied the arm 2 total | injection | fixed |
| E38 | 2026-11-21 | post | check | a check we had just written ended in `or True` and could not fail | reread | fixed |
| E39 | 2026-11-21 | post | check | the cross-section check read "11,915 lines", the census's vendored line count, as the size of the deposited suite | apparatus | fixed |
| E40 | 2026-11-21 | post | check | `([\d.]+)` swallowed a sentence's full stop and extracted the baseline lethality as "0.259." | apparatus | fixed |
| E41 | 2026-11-21 | post | check | per-layer injection counts had no leading word boundary, so the digit inside "L3" satisfied a pattern looking for 3 near L4 | injection | fixed |
| E42 | 2026-11-21 | post | process | a patch script printed "patched" without checking that its replacement had matched, twice in two rounds | injection | fixed |
| E43 | 2026-11-21 | post | writeup | section 5 attributed all four check classes to the deposited suite. It implements one. Every number was right and the referent was wrong | reread | fixed |
| E44 | 2026-11-21 | post | check | a check requiring the suite's reading calls to be named was satisfied by the ordinary phrase "no call that opens the source release" | reread | fixed |
| E45 | 2026-11-21 | post | check | the T7 hedge check matched one wording only, so the requirement was unreachable; and its own injection deleted the figure, which satisfies the check legitimately | injection | fixed |
| E46 | 2026-11-22 | post | check | section 2's figure checks tested presence only, and both 203 and 13 appear twice, so altering one occurrence left them green | injection | fixed |
| E47 | 2026-11-22 | post | check | the replacement extraction patterns expected markdown emphasis that `norm()` had already stripped | apparatus | fixed |
| E48 | 2026-11-22 | post | bibliography | we supplied `10.1038/d41586-018-05779-6` from memory for a replication-policy paper. It resolves to "'I speak for the trees': Could this monkey be Dr Seuss's Lorax?". Dropped, not repaired | external | dropped |
| E49 | 2026-11-22 | post | writeup | the novelty claim as first written said no one had fault-injected a deposited verification script. Two searches refuted it; narrowed | external | fixed |
| E50 | 2026-11-22 | post | process | the first commit of the manuscript repository swept in 430 files and 94 MB of superseded material while its message described a narrower scope | reread | fixed |
| E51 | 2026-11-22 | post | journal | the editor persona was wrong in four places, each time because a search summary was used instead of the primary document: article type, 6,000 against 6,500 words, unstructured against structured abstract, double against single anonymous review | external | fixed |
| E52 | 2026-11-22 | post | writeup | section 2 carried an anonymisation note built on double-anonymised review, which this journal does not use | external | fixed |
| E53 | 2026-11-21 | post | registration | the census band was registered on the point estimate, so the union's 7.5% met it while its exact upper limit of 20.4% did not; a decision rule stated on a point estimate cannot fail | panel | amended |
| E54 | 2026-11-21 | post | subject | the audited deposit pinned `numpy==2.5.3` and `scikit-learn==1.9.1` and stated the pins were exact; the environment could not be reconstructed on the interpreter available here, so the deposit's own report of complete agreement cannot be checked either way | producer | subject |
| E55 | 2026-11-22 | post | check | the section 10 figure check tested presence only, and the injected count appears twice ("with 9 injected defects" and "so 9 is a demonstration"), so altering one left it green. Third recurrence of this class | injection | fixed |
| E56 | 2026-11-22 | post | injection | the C11 injection pinned `"n_own_errors": 48` and silently stopped applying when two rows were added, so the check was reported as having no power when the injection had not been applied | injection | fixed |
| E57 | 2026-11-22 | post | process | a panel note mapped section 8's item 8 to E51, the editor-persona errors; item 8 is about the pinned environment, E54. The mapping was hand-written and only became answerable once the id check existed | apparatus | fixed |
| E58 | 2026-11-22 | post | journal | the journal's submission limit of four new articles per year per author was read as a cap across all submissions anywhere, and Ku was asked how many papers he had submitted in 2026. It is this journal's own limit on submissions to it, so with none submitted to it the limit is not engaged. A journal-specific clause read as a general one, from the primary document rather than a summary | ku | withdrawn |
| E59 | 2026-11-22 | post | check | the first version of the presence-check sweep cross-referenced repeated figures against literal digits in the checker's source. Every well-written check computes its figure from the deposit at run time and holds no digits, so it matched nothing and reported zero candidates: a false all-clear | reread | fixed |
| E60 | 2026-11-22 | post | check | the sweep counted occurrences in the prose span but indexed them over the whole file, so it perturbed numbers in the draft header and the sources table, which sit outside the checked region by design, and reported them as unprotected prose figures | apparatus | fixed |
| E61 | 2026-11-22 | post | check | the sweep counted occurrences with one regex and located them with another, so for some tokens the two disagreed and it crashed on an index the counter had promised | apparatus | fixed |
| E62 | 2026-11-22 | post | check | the justification check's allowed set initially admitted every pairwise difference of the deposit's integers, which made almost any number admissible: a permissive check written to fix a permissive check | reread | fixed |
| E63 | 2026-11-22 | post | check | the figure check for the injected count was presence-only and section 5 states "9 injections" twice, so altering the first left it green. Confirmed directly after the sweep reported it and we doubted the report | injection | open |
| E64 | 2026-11-22 | post | check | the figure checker's normaliser rewrote the English pronoun "one" as the numeral 1, so "Every one of the 60 call sites" became "Every 1 of the 60" and a hand-written pattern could never match. Third pattern this map has broken. "one" removed from the map | apparatus | fixed |
| E65 | 2026-11-22 | post | check | the disclosure section quoted a measurement of itself, so editing the sentence changed the measured object and the count oscillated 13 then 9 then 7. Chased for two iterations before the cause was named. The sweep now excludes that section and records why | apparatus | fixed |
| E66 | 2026-11-22 | post | process | the word limit was re-derived by hand every round and the editor persona kept a budget table across eight revisions; the total passed the journal's limit twice with nothing saying so. A limit that is remembered is a limit that will be exceeded on the round nobody checks. `word_budget.py` now enforces it | reread | fixed |
| E67 | 2026-11-22 | post | process | `verify_all.sh` ran the deposit's manifest check before the two producers that write summaries into the deposit, so C8 failed on files the same run had just written. An ordering artifact reported as a defect | apparatus | fixed |
| E68 | 2026-11-23 | post | process | two counters for one quantity: the per-section word count and the assembler's body count differed by ten words. The assembled manuscript is now the authoritative total, since it is what gets submitted | apparatus | fixed |
| E69 | 2026-11-23 | post | check | the detection-matrix checks matched one cell at a time, so the first "2 of 9" in a check's sentence satisfied the check and the second was alterable; four such occurrences. Replaced by a per-row check reading both arms from the same sentence | injection | fixed |
| E70 | 2026-11-23 | post | check | an unanchored letter in that new check matched the C of "Check", so check A's sentence was read as check C's and the check failed against correct prose | apparatus | fixed |
| E71 | 2026-11-23 | post | check | the sweep treated section cross-references as figures, perturbing "§7 asks" and "§8 relies on" and reporting them as unprotected, which pushed a filtering judgement onto whoever read the output every round | reread | fixed |
| E72 | 2026-11-23 | post | process | the word budget's table reserve was a 250-word guess that the budget then had to fit inside. Drafting the two tables measured it at 137. A budget that fits because its reserve was guessed generously is not a budget | reread | fixed |
| E73 | 2026-11-23 | post | injection | an injection kept the name of a check that had been replaced, so prove() reported it as having no power when the name simply no longer existed | apparatus | fixed |
| E74 | 2026-11-23 | post | injection | a bulk regex update of the ledger figures rewrote both the pattern and the replacement of one fault injection to the same number, making it a no-op. An injection that changes nothing has no power, and prove() said so | injection | fixed |
| E75 | 2026-11-30 | post | permission | START's permission of that morning allows eventid values and a regeneration script with no release field values reproduced. The working tree's deposited population matrix carried 43 release columns and the exclusions file four, so the deposit breached the permission on the day it was granted. The same shape as this paper's subject: a tree that passed all twelve of its own checks while failing the condition that mattered | reread | fixed |
| E76 | 2026-11-30 | post | check | the first compliance check had no line between a release value and the release codebook's published vocabulary, so it reported twelve breaches of which seven were category labels carried by hundreds of records. A check whose output has to be adjudicated by hand every run is a check nobody will run | reread | fixed |
| E77 | 2026-11-30 | post | check | that check matched values as raw substrings, so a short free-text value was reported as present in a file that in fact held a longer codebook label beginning with it. Word boundaries, not substrings | reread | fixed |
| E78 | 2026-11-30 | post | check | the compliance checker quoted three release values in its own comments as examples of vocabulary, and its own value scan flagged the checker. The instrument had acquired the defect it exists to catch. The examples are now described rather than quoted, which is a fix and not an exemption | apparatus | fixed |
| E79 | 2026-11-30 | post | deposit | the deposit builder cleared its output directory with rmtree, which this filesystem does not permit, so the build left the previous tree in place and the un-redacted README, carrying release group names, stayed in the deposit for one run. The builder now writes in place and reports files it no longer generates rather than deleting them | reread | fixed |
| E80 | 2026-12-01 | post | injection | the fault-injection harness copies the tree once per injection into the system scratch directory, and that filesystem had 144K free, so all thirteen injections died inside the copy. The run reported a copy error, which reads as a broken tree rather than as what it was: the claim that each check has power over its own defect went untested and the run did not say so. The harness now measures the tree, chooses a scratch filesystem with room, and when there is none says in those words that it could not run and that this is neither a pass nor a failure | apparatus | fixed |
| E81 | 2026-12-01 | post | injection | the generated public deposit was excluded from the per-injection copy on the reasoning that nothing can depend on a generated tree, and that reasoning was written into a comment as the justification without being checked against the list of injections. C12's injection writes to a file inside it. An assertion about what a check covers, made rather than measured, in the apparatus of a paper about exactly that | apparatus | fixed |
| E82 | 2026-12-01 | post | injection | an injection whose target file was absent raised instead of reporting that it did not apply, so one bad exclusion aborted the harness and hid twelve working injections behind a traceback. A harness that stops at the first unapplied injection reports less than it measured | reread | fixed |
| E83 | 2026-12-01 | post | injection | C13's injection edited a file inside the public deposit, but C12 runs first and its freshness check rebuilds that directory in place, so the rebuild repaired the tamper before C13 could see it and prove() reported C13 as having no power. The power was real; two checks were coupled through a directory and the injection was written as though they were not. An injection that passes through another check's side effect measures that side effect, not the check it names | injection | fixed |
| E84 | 2026-12-01 | post | deposit | the upload bundle's manifest tells the reader to compare the archive's sha256 against what the repository stored, and two builds of identical content produced two different digests because the archive recorded each file's modification time. A checksum that changes without the content changing reports noise as drift, and a reader who sees that once stops comparing. The archive is now written with fixed entry timestamps and sorted names | reread | fixed |
| E85 | 2026-12-02 | post | process | the manuscript folder's .gitignore ignores everything and re-admits a whitelist, and the whitelist stopped keeping up. Three commits reported a commit hash each while the files their own messages described were ignored, and MS_TABLES.md had never been tracked at all because the pattern !/MS_S*.md does not match it, in a paper whose word budget counts that file. A step that reports success while not doing the thing, over a record that describes a tree it does not match, which is E30 again in the working repository rather than the deposit | reread | fixed |
| E86 | 2026-12-05 | post | process | the new tracking check was proved by creating a stray file in the live deposit tree, on a filesystem where this process can create files but cannot unlink them. The check caught the file, which is what the test was for, and then the build could not be returned to green without an outside deletion. A proof that leaves the thing it proved in a failing state is not a proof anyone can run twice. Fault injection already works on a copy for exactly this reason; the rule now covers ad hoc checks too | reread | fixed |
| E87 | 2026-12-05 | post | author | I read the co-authors' ORCID employment records as settling the affiliation string and the registry's display name as settling a byline, and wrote both into the title page for three days. The ORCID check established that each identifier names the person it is recorded against, which is E48's rule applied to people, and that is all it established. The corresponding author, who knows the affiliations, confirmed the shorter institute string and the one-word byline, both differing from the registry. A check's finding was carried past what the check measured, which is E43's shape: right values, wrong referent | ku | fixed |
| E88 | 2026-12-05 | post | check | the check for the author's written confirmation matched an exact sentence against wrapped prose, so a line break inside that sentence made it report the confirmation missing when it sat two lines above. A requirement reported unmet while it is met costs the same trust as one reported met while unmet | reread | fixed |
| E89 | 2026-12-05 | post | permission | asked for commands to push these repositories to GitHub, and nothing in the project would have stopped it. The deposit repository tracks out/population/population.csv with 43 release columns, so a public push republishes what the withdrawn deposit was withdrawn for, into a history that deleting the file later does not clear. The compliance check covers public/, which is a different object from the tree around it, and the distinction existed nowhere outside one person's head | reread | fixed |
| E90 | 2026-12-05 | post | permission | the push-safety check read git ls-tree HEAD. A push sends the history, so the check measured a different object from the one that leaves, and the manuscript repository passed it and was pushed: 455 objects and 42.7 MB against a HEAD of 49 text files, because this repository's first commit tracked the whole folder before its scope was corrected. In that history sits data/raw_results.csv, 203 rows carrying gname, nkill, nwound, year and country, which is the withdrawn deposit's matrix. The remote is private, so nothing was republished. The check now reads every blob in every reachable commit. E89's own text, written minutes earlier, says that deleting a file does not clear the history | reread | fixed |
| E91 | 2026-12-05 | post | process | handed over a hand-typed git sequence for a repository whose real index is never maintained: git_on_mount.sh commits through a separate GIT_INDEX_FILE, so every working file looks untracked to plain git. The orphan checkout aborted for that reason, the lines were separated by newlines rather than &&, so the next one ran anyway, git commit saw an empty index against a populated HEAD and committed the deletion of all 51 files, and git push sent that deletion to the remote. The working tree survived only because nothing in the sequence touched it. A repository with non-standard tooling needs tooling, not instructions; git_on_mount.sh already said so and reset_history.sh now covers this operation | ku | fixed |
| E92 | 2026-12-05 | post | check | with that empty-tree HEAD in place, the push-safety check reported 'not a git repository, or no HEAD' about a repository that had both. The tree was empty, which is a different fact and sends the reader to look for a broken checkout instead of a bad commit. The check now separates the three cases and names the commit | reread | fixed |
| E93 | 2026-12-05 | post | process | told the author not to use Zenodo's GitHub integration, when the real constraint is that the integration reads public repositories only. That rules it out for the private manuscript repository and rules it IN for a public deposit repository, which is what the deposit is for. I stated a conclusion where the condition belonged, and the author had to push back to recover the option | ku | fixed |
| E94 | 2026-12-05 | post | check | the deposit-repository builder looked for the licensed release one directory too high, so the value scan did not run and the script reported a partial pass for a tree it was about to make public. A column-name check cannot see a release value travelling under a different column name, which is the reason the value scan exists. The release is now required, not used when convenient | reread | fixed |
| E95 | 2026-12-05 | post | check | submission_check.py reported all five required statements present and nothing open while the assembled manuscript carried a note in their place saying they were drafted elsewhere. It reads STATEMENTS_DRAFT.md. Drafted and submitted are two facts about two files and only one of those files is submitted, which is this project's subject arriving in the checker that was supposed to clear the submission | reread | fixed |
| E96 | 2026-12-05 | post | deliverable | the assembled manuscript had no reference list. The prose carried citation keys and the References heading carried a pointer to the audit file. Eleven verified entries existed and none of them was in the document that would have been uploaded | reread | fixed |
| E97 | 2026-12-05 | post | deliverable | the sections printed 1, 2, 3, 4, 5, 7, 6, 8, 9, 10, because the census is Results and the counterfactual section is Discussion while their numbers ran the other way. A reader meeting section 6 after section 7 reads it as an assembly error | reread | fixed |
| E98 | 2026-12-05 | post | check | the new deliverable check's cited-works pattern required a single surname, so it silently skipped the corporate author and reported fewer works than the text cites while naming none of the ones it had not looked at. A check that undercounts without saying which items it skipped is worse than one that does not run | reread | fixed |
| E99 | 2026-12-05 | post | check | a paragraph added to answer the true-by-definition objection restated two figures that no check covered, and the presence sweep went from 0 unprotected to 2 in the same run it was written. New prose is the ordinary way unprotected figures enter, and the sweep is why that costs one run instead of a review round | apparatus | fixed |
| E100 | 2026-12-05 | post | injection | the injection for the check that every cited ledger id exists used E99 as its id-that-does-not-exist. The ledger reached 99 rows in the same round, E99 became real, and the injection swapped one valid id for another. prove() reported no power, correctly. A sentinel drawn from the same sequence the data grows along is a sentinel with an expiry date nobody wrote down | injection | fixed |
| E101 | 2026-12-05 | post | check | the check that every ledger id cited in the manuscript exists scanned the prose for ids of exactly two digits. The ledger passed 99 rows in this round, so a cited E100 would have been dropped from the set being verified without any output saying so. The loud half of the same assumption, an injection that stopped applying, was reported; the quiet half was not, and a check that silently narrows what it verifies is the more dangerous of the two | injection | fixed |
| E102 | 2026-12-05 | post | check | the deposit-repository builder reported its file count by walking the destination including the .git directory, so a 36-file tree was reported as 105 and the next run of it sent me looking for files that had appeared in a public repository. Nothing was wrong with the tree. A count labelled files that is not a count of files is the paper's subject appearing in the paper's own tooling | reread | fixed |
| E103 | 2026-12-05 | post | check | the push-safety check printed its preprint warning on every repository it passed, including the deposit repository, which holds the apparatus and no prose of the article at all. A true sentence attached to the wrong object is E43's shape, and a warning that fires where it does not apply is how a reader learns to skip warnings. It now prints only where a manuscript is | reread | fixed |

---

## What the ledger is for

Three things, and the third is the one that matters.

1. **Section 9 quotes its counts from here**, through the producer, so the
   disclosure cannot drift from the record.
2. **Section 8 cites our own failures**, and each citation carries the
   ledger id so the two cannot drift: item 5 is E30, item 6 is E53, item 8
   is E54. A cross-section check requires every id cited in section 8 to
   appear in section 9's disclosure, and every id cited anywhere in the
   manuscript to exist here.

   **Two rows were added because of that check.** E53, the band registered
   on a point estimate, and E54, the pinned environment that cannot be
   rebuilt, were both cited in section 8 and neither had a row. A panel
   note had also mapped item 8 to E51, the editor-persona errors, which is
   simply wrong: item 8 is about the environment. The mapping was written
   by hand and the check is what made it answerable.
3. **The ratio is the finding.** An error log whose recent entries were
   all found by someone reading is a transcript of supervision, not
   evidence of rigour. What this project has to show is that the share
   found by something executable rose once there was something executable.

**The time axis is `phase`, not `date`, and that is a limitation.** Most
rows carry a date in a two-day window, because that is when the audit
happened, so a monthly trend cannot be computed from the dates and the
producer does not compute one. `phase` is instead a boundary that can be
checked: `pre` means the error was found before `code/verify_rebuild.py`
existed, `post` means after. The boundary is the file's first commit. It is
coarse, it is one cut rather than a trend, and it is the strongest claim the
record actually supports.

## What is not in here

Errors in the original pipeline beyond those marked `subject`, which are
the paper's subject and are enumerated in section 2 and in
`GTD_AUDIT_20261115.md`. Judgements we still think are wrong but cannot
demonstrate. And anything found after this file's last edit, by
construction; the producer records the file's digest so a stale summary
fails the build.
