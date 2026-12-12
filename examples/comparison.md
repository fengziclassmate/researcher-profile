# What does the student actually learn from its teacher?

```text
$researcher-profile Compare Geoffrey Hinton (University of Toronto) and
Wenfeng Liang (DeepSeek). Which claim about distillation can I check on a laptop?
```

**Start with what reaches the student.** A probability distribution can show that the teacher considers a 3 more like an 8 than a 1. A written solution can show one way to reach an answer. These are different observations. To evaluate either, first decide what counts as a match.

## A reading path across four papers

| Read | What reaches the student? | What to check |
|---|---|---|
| [Hinton, Vinyals & Dean, 2015](https://arxiv.org/pdf/1503.02531#page=2) | Temperature-softened class probabilities, optionally combined with hard labels. | Which information survives about classes that lost? |
| [Kim & Rush, 2016](https://aclanthology.org/D16-1139/) | A sequence produced by a translation teacher. | What alternatives disappear when training against one output? |
| [Hsieh et al., 2023](https://aclanthology.org/2023.findings-acl.507/) | Labels and generated explanations as separate training tasks. | Does the scoring rule distinguish the expression from its value? |
| [DeepSeek-R1 technical report, §2.4](https://arxiv.org/html/2501.12948v1#S2.SS4) | The team fine-tuned smaller Qwen and Llama models on approximately 800,000 curated samples. | Which claims come from supervised training and which from reinforcement learning? |

This is a comparison by supervision signal. It does not establish a direct four-paper dependency. Hinton coauthored the first paper. Liang is a corresponding author of the [R1 journal paper](https://doi.org/10.1038/s41586-025-09422-z). The [technical report](https://arxiv.org/pdf/2501.12948v2) lists many contributors. I could not assign the distillation procedure to Liang individually.

## Reproduce the audit

The external work by Hsieh and colleagues makes a smaller question answerable. **How many archived teacher outputs yield the right number even though the expression differs?** The test runs on a CPU. It uses their archived SVAMP split, independently of the DeepSeek and Hinton experiments.

1. Download [datasets.zip from the pinned Google Research commit](https://raw.githubusercontent.com/google-research/distilling-step-by-step/ef944263c9ddfd40a9888557f3e7d17513fd1a7e/datasets.zip) (about 41 MB). Keep it zipped and save it in the repository root.
2. Run this command with Python 3.10 or later. The [script](audit_svamp.py) checks the archive digest and reads two files in memory.

```sh
python examples/audit_svamp.py datasets.zip
```

![121 normalized expression matches, 34 additional numeric matches, 38 different values and 7 unscored responses.](../docs/svamp.svg)

**What we did.** We paired the 200 test labels with the 200 responses in file order, following the [data loader](https://github.com/google-research/distilling-step-by-step/blob/ef944263c9ddfd40a9888557f3e7d17513fd1a7e/data_utils.py#L183-L246). We kept the first answer before any new question and parsed the expression after `The answer is`. The two scoring rules below are our own audit. The script evaluates only basic arithmetic, with no execution of model-generated code.

- **Expression match.** Ignore whitespace and redundant decimal zeros. Parentheses and operand order count. We found 121 matches out of 200.
- **Value match.** Compare arithmetic values as fractions. The previous 121 still match and 34 more now qualify. For example, reversing the two terms of an addition can preserve the result. Another 38 results differ and seven remain unscored under our grammar. Both denominators include all 200 responses.

The difference is **17 percentage points** on this fixed set. It counts changes in how archived answers are scored. Numerical agreement alone cannot distinguish a valid alternative from a lucky cancellation, and this exercise measures no change in a trained student.

## A next test with a stopping rule

An initial idea, *“try passing rationales instead of just labels,”* overlaps with Hsieh et al. More recent [quality-guided contrastive distillation](https://aclanthology.org/2025.emnlp-main.724/) also investigates rationale quality. A useful pilot is to audit the **34 discordant cases** before investing in training.

Have two reviewers independently classify all 34 as equivalent reasoning, a coincidental match, or indeterminate. Hide which rule accepted each example and mix in 34 randomly sampled exact matches as controls. Compare the share with a demonstrable reasoning error, inspect disagreements, and document the rubric. If the two groups have similar error rates, discount the hypothesis that numeric-only matches systematically hide bad reasoning. Confirm any difference on another split before using it to filter training data.

**Coverage, 12 December 2026.** This targeted comparison used the original works, one fixed public archive and selected related research. The 200-response audit was executed. The blinded review and training experiments are proposals. See the [Hinton profile](geoffrey-hinton.md) and [Liang profile](liang-wenfeng.zh-CN.md) for attribution, source coverage and their separate research paths.
