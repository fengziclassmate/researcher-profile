# Catalog guide / 题录工具

Use Python 3.10+ with the standard library. The tool works offline. Run commands from the repository root. With only the installed skill, replace `skills/researcher-profile/scripts/analyze_publications.py` with the path to `scripts/analyze_publications.py` inside the installed folder. Use a new output directory for each run. Add `--lang zh` for Chinese output.

只需要研究路线报告时，直接给姓名和单位。以下操作适合已有本地题录、需要核对归属或追踪变化的读者。示例路径以完整仓库为起点。单独安装时，脚本就在技能目录的 `scripts/` 下。

## 1. Import / 导入

Save as `papers.csv` or use an export of your own. These record IDs and names are fictional.

```csv
ID,Title,Authors,Publication,Year
ex1,Learning from soft targets,Alex Chen,Example Journal,2025
ex2,Learning from soft targets!,Alex Chen,Example Index,2025
```

```sh
python skills/researcher-profile/scripts/analyze_publications.py papers.csv --label "Alex Chen, Example University" --source-id lab-cv --as-of 2026-01-15 --out work/codex/start
```

Use a stable `--label` and `--source-id` from the first CSV/JSON import if you plan to compare snapshots. Add a unique, stable `id` per source record where possible. An automatically generated ID depends on the bibliographic metadata. It can change when a year or a title is corrected.

从第一次导入起为同一来源保留相同的 `--source-id`，同一个人的 `--label` 保持一致。优先用稳定的行标识，不要每次排序后重新编号。查看三个输出文件。

| File | What it contains / 用途 |
|---|---|
| `catalog.md` | Readable records, status and year distribution / 题录、状态、年度分布 |
| `catalog.json` | Stable IDs, coverage, candidate groups, reviews and changes / 机器可读结果，供下次比较 |
| `review-template.json` | Decisions tied to this label, source and record contents / 本次数据专用的复核模板 |

## 2. Review / 复核

Copy `work/codex/start/review-template.json` to `review.json` in your working directory. Inspect the candidate groups. A normalized title or DOI match suggests a manual check. Translations or renamed preprints may have no match. Check the byline, original publication, page or section and version history.

保留模板顶层的 `label`、`source_id` 和每项的 `id`、`title`、`fingerprint`。只编辑决定、依据和可选字段。内容指纹绑定题录，排除引用次数。旧版无身份绑定的数组文件须按新模板重新核查。不要把演示数据的复核结果套到自己的文件中。

| `status` | Action / 含义 |
|---|---|
| `unreviewed` | No decision. Leave evidence and optional fields empty / 仅题录，依据及附加字段留空 |
| `include` | Count once in the verified subset / 人工纳入。可加 `roles`、`topics` 字符串数组 |
| `exclude` | Evidenced exclusion such as a namesake / 有依据的排除 |
| `duplicate` | Same work, another index entry / 同篇重复，指定 `canonical_id` |
| `version` | Related edition or preprint / 其他版本，指定 `canonical_id` |
| `unresolved` | A specific unresolved issue / 归属待核，填写待查原因 |

For all decisions other than `unreviewed`, give a specific `note` and HTTP(S) `source`. Only `unresolved` may omit its source. A canonical target must be an included row. For roles, choose at most one of `first`, `co_first`, `coauthor` or `sole`. Add `corresponding` when documented. Counts of roles and topics may overlap. The tool validates structure and bindings. The reviewer checks what a source actually says.

```sh
python skills/researcher-profile/scripts/analyze_publications.py papers.csv --label "Alex Chen, Example University" --source-id lab-cv --as-of 2026-01-15 --review review.json --out work/codex/checked
```

## 3. Update / 对比快照

For the next capture, save the new records as `updated.csv`. For a dry run, copy `papers.csv` and edit only the year of `ex1`.

```sh
python skills/researcher-profile/scripts/analyze_publications.py updated.csv --label "Alex Chen, Example University" --source-id lab-cv --as-of 2026-03-10 --previous work/codex/checked/catalog.json --out work/codex/updated
```

`--previous` carries prior decisions for unchanged records under the same label and source. Changed or missing records and dependent versions can require a new review. Edit the **new** template for further decisions. When both flags are supplied, a decision explicitly listed in `--review` overrides the prior one. An explicit blank `unreviewed` clears that record's previous decision. Removing an entry from the review file leaves it eligible for automatic carryover.

未匹配的自动 ID、断页导致的差异单独提示。稳定 ID 按新增、未见、元数据修订分别比较。上例只改年份会显示一条元数据修订。若旧结论需要重核，查看 `changes.review_required_ids`。索引增减、引用量和发表状态各自核对。

## Other inputs / 其他输入

- Supply one or more UTF-8 CSV or JSON files (array of objects). `title` is required. Blank years are allowed. Avoid duplicate headers or two aliases of the same field. Preserve the original input for other columns.
- Supported fields include `id`, `title`, `authors` (text or JSON list), `venue` (`publication` or `journal`), `year`, `volume`, `issue` (`number`), `pages`, `publisher`, `doi`, `url` (`link`) and `cites` (`cited by`). Citation estimates keep the asterisk. Blank counts remain unknown. A generic local ID alone generates no link.
- 常用中文表头包括编号、标题或题名、作者、刊名或期刊、年份、卷、期、页码、出版社、链接和被引次数。年份用四位数字。导出文件仅覆盖所给记录。
- For saved Scholar author pages, pass the complete local HTML files together without `--source-id`. Avoid overlapping captures. The profile ID is taken from the links. Repeated IDs or mixed profiles fail. Only a continuous sequence with explicit ranges and a final-page marker reaches `through_last_page`. Incomplete captures withhold addition and absence counts.

```sh
python skills/researcher-profile/scripts/analyze_publications.py page1.html page2.html --label "Alex Chen, Example University" --as-of 2026-01-15 --out work/codex/pages
```

**How to read counts.** Annual totals use source years. Blank dates remain unknown. Only `include` decisions enter reviewed totals. Unreviewed rows, version groups and suspected duplicates remain visible. Distinguish the size of the captured index from the number of verified works.
