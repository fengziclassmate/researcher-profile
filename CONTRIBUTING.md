# Contributing / 参与改进

Start with a case the current workflow gets wrong. Chinese and English reports are welcome.

1. Give the smallest reproducible input, relevant access constraints and observation date. State what the agent did and what a reader needed instead.
2. For an attribution or paper-status correction, cite the primary record, preferably a contribution statement, publication history or funding decision. Explain exactly which claim it changes.
3. Change the smallest relevant instruction or script. Add a focused check with synthetic data for an import or counting regression. For a reasoning change, include a prompt, the required evidence and a failure condition in [the evaluation cases](evals/cases.json).
4. Run `python -B -m unittest discover -s tests -v` from the root. Verify the relevant [behavioral case](evals/evaluation.md) with a fresh conversation. Report untested platforms or blocked sources in the pull request.

Keep personal paths, actual chat logs, downloaded profiles, article PDFs, credentials, and private affiliation or contact data out of contributions. Use public links, short original summaries and fictional fixtures. Keep the runtime independent from sibling skills and repo-only examples. Changes to defaults should stay usable with just a name and institution. Keep both READMEs aligned.

提交反馈时，请提供最小输入、检索日期、实际输出、预期判断和关键来源。人物归属和项目状态优先附原始证据。解析和统计错误用虚构数据复现，研究推理错误用评测问题及判断标准复现。请在提交前检查两份使用说明和技能目录能否独立使用。
