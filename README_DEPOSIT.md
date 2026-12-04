# Public deposit

Built by `code/make_public_deposit.py`. Do not edit by hand.

## What is here, and what is not

This deposit contains GTD **eventid** values and the scripts that
regenerate the analysis matrix. It contains **no GTD field values**.

To reproduce the study population you need your own licensed copy of
`globalterrorismdb_0522dist`, obtainable from START at
https://www.start.umd.edu/gtd. With it, `code/derive_population.py`
rebuilds the full matrix; `data/population_eventids.csv` lists the
45 identifiers the rule selects, so you can
confirm you have reproduced the same set.

## Why it is shaped this way

The authors first deposited a matrix that reproduced GTD field values
without permission, and withdrew it. On 2026-11-30 START confirmed in
writing that a deposit of eventid values together with a regeneration
script is acceptable. This deposit is built to that permission, and
`code/check_no_gtd_values.py` fails the build if a release field value
appears in it.

## Citation and copyright

> START (National Consortium for the Study of Terrorism and Responses to
> Terrorism). (2022). Global Terrorism Database, 1970-2020 [data file].
> https://www.start.umd.edu/gtd
>
> Copyright University of Maryland 2022.
