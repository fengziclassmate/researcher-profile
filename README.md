[English](README.md) / [简体中文](README.zh-CN.md)

# ![Researcher Profile](docs/cover.svg)

**Start with a name and affiliation.** Follow the decisions behind a researcher's papers, check who did what, and find a question you can test with the resources you have.

[![Offline tests](https://github.com/fengziclassmate/researcher-profile/actions/workflows/checks.yml/badge.svg)](https://github.com/fengziclassmate/researcher-profile/actions/workflows/checks.yml) [Examples](#choose-a-question) / [Installation](#install-in-codex) / [Local catalogs](#work-with-your-own-catalog) / [MIT](LICENSE)

## Install in Codex

Paste this into Codex to install the skill for your user account.

```text
$skill-installer install https://github.com/fengziclassmate/researcher-profile/tree/main/skills/researcher-profile
```

In a new conversation, try a researcher you know.

```text
$researcher-profile Geoffrey Hinton, University of Toronto
```

Then ask *“Which step in that research could I test on my laptop? Find one paper that already tried something similar.”*

<details>
<summary>Install in just one project, update an existing copy, or troubleshoot discovery</summary>

Download the [source ZIP](https://github.com/fengziclassmate/researcher-profile/archive/refs/heads/main.zip) and extract it. Copy only [skills/researcher-profile](skills/researcher-profile) into your project's `.agents/skills/`. Open that project in Codex. Check for `.agents/skills/researcher-profile/SKILL.md` with the adjacent `references`, `scripts` and `agents` folders.

Choose one installation scope. A user copy and a project copy can both appear in the selector. If an installation already exists, compare it with the new folder, preserve local changes and replace the complete skill folder in the same location. If discovery is stale, reopen the project or restart Codex. [Codex skill locations](https://developers.openai.com/codex/skills/)

</details>

Reports use your agent's web access. When Google Scholar is unavailable, the skill checks other primary sources and states the gap. You can also restrict it to files you provide. No additional skills or dedicated API key are needed for a report. The optional local tools require Python 3.10+.

## Choose a question

| Try this | What the example uncovers |
|---|---|
| [Geoffrey Hinton / Toronto](examples/geoffrey-hinton.md) | When a handwritten 3 is deliberately labeled 8, does it matter which 3 gets that label? Trace three choices of negative examples. |
| [Wenfeng Liang / DeepSeek](examples/liang-wenfeng.zh-CN.md) (中文) | Separate a founder’s decisions from team contributions. How often do the first two steps contain the first annotated error in a solution with a correct answer? |
| [Hinton and Liang / Distillation](examples/comparison.md) | Find out what a student model actually receives, then reproduce a 200-answer audit without a GPU. |

### A result you can check

A teacher can give a mathematically equivalent answer in a different form. How much does that change a score? We ran two grading rules on 200 archived SVAMP responses. **121** matched the normalized reference expression. A further **34** matched its numerical value only.

![Of 200 archived answers, 121 matched the expression, 34 others matched its value, 38 had a different value and 7 were unscored.](docs/svamp.svg)

Those 34 cases need a closer look before claiming that the reasoning was correct. [See the scoring rules, limitations and reproducible script](examples/comparison.md#reproduce-the-audit).

## What to expect

- **A research path.** Pivotal papers, the obstacles they tackled, evidence for direct reuse, the researcher's own role and a short reading order.
- **A dated outlook.** Confirmed projects and resources, separate from conditional forecasts. A new index entry can be an older paper.
- **A decision about your idea.** The closest independent work, one reason to narrow or drop an idea, the first feasible test and a result that would change your mind.

Ask for a full catalog when you want item-level records. For a focused question the skill follows the relevant papers. For an update, supply the earlier report or snapshot. The coverage note distinguishes the records retrieved from the papers examined in depth. The examples are dated investigations, and their proposed experiments are leads for further checking.

## Work with your own catalog

Optional, offline, standard-library Python. From the **repository root**, start with the fictional six-row sample. To use your own export, substitute your CSV, label, stable source name, capture date and a new output directory.

```sh
python skills/researcher-profile/scripts/analyze_publications.py evals/fixtures/sample.csv --label "Alex Chen, Example University" --source-id lab-cv --as-of 2026-01-15 --out work/codex/first
```

Open `work/codex/first/catalog.md` to inspect all six records. Zero reviewed inclusions is expected on a first import. Edit a copy of **your own** `review-template.json` to record evidence. Use `catalog.json` to compare later snapshots. The tool also accepts saved Scholar HTML and JSON arrays. [Import, review and update guide](skills/researcher-profile/references/catalog.md)

## Reproduce or contribute

Run `python -B -m unittest discover -s tests -v` from the repository root. The offline tests use synthetic records. Scientific usefulness is assessed separately with [behavioral trials](evals/evaluation.md). [Contributing](CONTRIBUTING.md) / [Release notes](https://github.com/fengziclassmate/researcher-profile/releases)

The [MIT license](LICENSE) covers original project files. Linked publications and datasets retain their own terms.
