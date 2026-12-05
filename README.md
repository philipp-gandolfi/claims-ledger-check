# Claims Ledger Check

[![self-check](https://github.com/philipp-gandolfi/claims-ledger-check/actions/workflows/self-check.yml/badge.svg)](https://github.com/philipp-gandolfi/claims-ledger-check/actions/workflows/self-check.yml)

**A GitHub Action that stops a report from saying more than its evidence allows: every cited claim needs a ledger entry, a source and a status that permits the wording.**

Status: `alpha` · Apache 2.0 · Python standard library only

## Use it in a workflow

```yaml
- uses: actions/checkout@v4
- uses: philipp-gandolfi/claims-ledger-check@v1.0.0
  with:
    ledger: evidence/claims-ledger.md
    reports: "reports/*.md"
```

Findings appear as annotations on the lines of the pull request and as a table in the job summary. The example pins the exact release, so a workflow keeps running the version it was tested with.

| Input | Default | Meaning |
|---|---|---|
| `ledger` | required | The claims ledger: a Markdown table with ID, claim, source class, strength, evidence and prohibited wording |
| `reports` | required | Report files or glob patterns, separated by spaces |
| `fail-on` | `error` | Fail the step on `error`, `warning` or `never` |

The outputs `errors` and `warnings` hold the counts.

## Try it locally in one minute

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/philipp-gandolfi/claims-ledger-check?quickstart=1)

**No install:** open a codespace, wait until the terminal is ready (about two minutes), then run `python claims_ledger_check.py --ledger examples/broken/ledger.md --reports examples/broken/report.md`. A codespace runs on the free monthly hours of your own GitHub account.

```sh
git clone https://github.com/philipp-gandolfi/claims-ledger-check
cd claims-ledger-check
python3 claims_ledger_check.py --ledger examples/broken/ledger.md --reports examples/broken/report.md
```

```
examples/broken/ledger.md:12: error ledger.status_conflict: PL-006 is UNR at S2; this class allows at most S1
examples/broken/ledger.md:14: error ledger.missing_source: PL-008 names no evidence
examples/broken/report.md:5: error report.prohibited_wording: the paragraph citing [PL-003] uses prohibited wording: "validated in production"
examples/broken/report.md:7: error report.cites_conflict: [PL-006] has a status the ledger does not allow (line 12)
examples/broken/report.md:9: error report.cites_unsourced: [PL-008] has no source in the ledger (line 14)
examples/broken/report.md:11: error report.unknown_claim: [PL-009] is not in the ledger
6 errors, 0 warnings in 1 report(s)
```

The [clean example](examples/clean/) passes with no finding.

## The ledger

One row per claim, in a Markdown table that people read and edit directly. Columns can have more names and extra columns; the check finds ID, claim, source class, strength, evidence and prohibited wording by their headers.

| Code | Source class | Highest strength |
|---|---|---|
| `VPF` | Verified public fact (needs a public link) | S2 |
| `PA` | Practitioner anecdote | S1 |
| `SBI` | Source-based inference | S2 |
| `ASS` | Design assumption | S1 |
| `HYP` | Falsifiable hypothesis | S2 |
| `NDC` | Normative design choice | S1 |
| `AI-QA` | Synthetic internal quality assurance | S2 |
| `AI-PX` | Synthetic AI proxy assessment | S1 |
| `UNR` | Unresolved claim | S1 |

Strength runs from S0 (no positive claim, state the gap) through S1 (descriptive), S2 (bounded inference) and S3 (needs governed human evidence) to S4 (blocked). Reports cite claims in square brackets: `[PL-003]` or `[PL-003, PL-004]`.

## What the check decides and what a person decides

| The check (formal) | A person (content) |
|---|---|
| Every cited ID exists in the ledger | Whether the source really supports the claim |
| Every cited claim names evidence; a verified public fact has a public link | Whether the source is reliable and still current |
| Source class and strength fit together; S4 is blocked, S3 asks for a person | Whether the claim is classified correctly in the first place |
| The paragraph that cites a claim uses none of its prohibited phrases | Whether a paraphrase says the prohibited thing in other words |
| No ID appears twice; every code is known | Whether a cited unresolved claim is worded as a gap (the check leaves a notice) |

A quoted denial such as "we do not claim it is validated in production" still matches a prohibited phrase. Reword it or accept the finding; the check does not read meaning.

## Run the tests

```sh
python3 -m unittest -v
```

Nine tests cover both examples, each rule and the command line. On every push, GitHub Actions also runs the action itself: it must pass the clean example and fail the broken one with exactly six errors.

## Status: alpha

Tested on the two examples and on the rules above. Interfaces may still change before a 2.0 release. The check is formal by design and does not replace review.

## How this was built

Philipp Gandolfi designed the ledger method (source classes, strength levels, allowed and prohibited wording) for his own research papers, where a short brief must never claim more than the evidence allows. The action was implemented with Claude and accepted against its nine tests and the self-check on GitHub Actions.

## License

Apache 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). The examples are fictional and marked MODEL.

## Contact

Philipp Gandolfi · [philipp.gandolfi@gmail.com](mailto:philipp.gandolfi@gmail.com) · [LinkedIn](https://www.linkedin.com/in/grinderxxi)
