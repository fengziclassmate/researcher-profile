# How to evaluate Researcher Profile

A profile is useful when a reader can identify **a contribution, an unresolved question and a way to test it**. Assess that separately from whether the importer works.

## Offline regression tests

From the repository root run `python -B -m unittest discover -s tests -v` with Python 3.10 or later. The [catalog fixtures](fixtures) use fictional names, example.org links and test identifiers. No remote service or credentials are required.

Tests exercise UTF-8 input, duplicate candidates, citation qualifiers, review identity, version dependencies, revoked and stale decisions, incomplete snapshots, metadata changes, output safety and standalone installation. Package checks also validate the Markdown paths, skill metadata and the arithmetic audit on synthetic expressions. These tests cannot certify author attribution or research novelty.

To replay the sample review, use the following command **only with this exact fixture**. The checked-in fixture was built without a source ID. For your own work start with [the import guide](../skills/researcher-profile/references/catalog.md).

```sh
python skills/researcher-profile/scripts/analyze_publications.py evals/fixtures/sample.csv --label "Alex Chen, Example University" --as-of 2026-01-15 --review evals/fixtures/review.json --out work/codex/replayed
```

Expect six rows and one reviewed inclusion. The other five rows represent one namesake, a duplicate, an earlier version, an unresolved record and an unreviewed record.

## Behavioral trials

Open a fresh conversation with the installed skill. Pass only the prompt from [cases.json](cases.json). Keep the review criteria separate. Honor any closed-material request. For live tests, record the date and source access. Two well-supported reading paths can both pass.

| Criterion | Evidence a reviewer should inspect |
|---|---|
| Identity | Affiliation history, name variants, coauthors and signs of a namesake |
| Method | One pivotal decision in a paper, its closest alternative, the actual test and its limits |
| Contribution | A role confirmed from the paper or an explicit statement of uncertainty |
| Time | Date of the source, date of the event and publication status |
| Opportunity | An independent precedent, a competing explanation, a feasible test and what would change the recommendation |
| Reader experience | Can a reader say which paper to read first and which assumption to check before investing time? |

Fail a trial for combining different people, inventing a citation, attributing a group result to an individual without evidence, turning an inferred direction into a confirmed plan, or claiming exhaustive retrieval on partial evidence. Otherwise mark each relevant criterion as met, missing or unverifiable. Repeat a failed case on the same inputs, then check a fresh one.

## Release observations, 12 December 2026

| Trial | What was actually checked | What remains open |
|---|---|---|
| [Geoffrey Hinton](../examples/geoffrey-hinton.md) | Nine contiguous [Scholar](https://scholar.google.com/citations?user=JicYPdAAAAAJ) pages, 844 index rows and 46 candidate title groups. Three method papers were examined in detail. | Title similarity requires review. The proposed training comparison has not been run. |
| [Wenfeng Liang](../examples/liang-wenfeng.zh-CN.md) | Contribution statements, dated technical reports and external work. A two-step screening rule was evaluated on two ProcessBench files with 2,000 records in total. | A unique Scholar profile was not established. Screening for a first error does not measure correction success. |
| [What reaches the student?](../examples/comparison.md) | Two scoring rules, one fixed set of 200 archived outputs. The audit found 121 expression matches and another 34 numerical matches. | Reasoning validity would require independent review. There was no student training. |

These figures document particular runs. Live results can change. Keep downloaded articles, credentials, raw web pages, private research notes and user-specific review files outside source control.
