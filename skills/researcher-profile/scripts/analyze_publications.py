"""Create an auditable catalog, review summary and optional same-source comparison."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date
from html import escape
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.parse import quote

from deduplicate import apply_review, candidates, review_template
from parse_publications import BIB_FIELDS, clean, read_input


def counts(rows: list[dict]) -> dict:
    statuses = Counter()
    indexed = Counter()
    reviewed = defaultdict(Counter)
    for row in rows:
        year = str(row["year"] or "unknown")
        indexed[year] += 1
        decision = row.get("review", {})
        status = decision.get("status", "unreviewed")
        statuses[status] += 1
        if status == "include":
            reviewed[year]["included"] += 1
            for role in decision["roles"]:
                reviewed[year]["role/" + role] += 1
            for topic in decision["topics"]:
                reviewed[year]["topic/" + topic] += 1
    return {"raw": len(rows), "by_status": dict(statuses),
            "raw_by_year": dict(sorted(indexed.items())),
            "included_by_year": {year: dict(reviewed[year]) for year in sorted(reviewed)}}


def compare(previous: Path, current: dict) -> dict:
    """Attach the diff and return prior records for review continuity."""
    old = json.loads(previous.read_text(encoding="utf-8-sig"))
    if not isinstance(old, dict) or old.get("format") != 1 or not isinstance(old.get("rows"), list):
        raise ValueError("--previous expects a catalog.json produced by this tool")
    coverage = old.get("coverage")
    scopes = ("provided_records", "partial_or_unverified", "through_last_page")
    if not isinstance(coverage, dict) or coverage.get("scope") not in scopes:
        raise ValueError("Missing or invalid coverage in previous snapshot")
    if coverage["scope"] != "provided_records" and not coverage.get("profile"):
        raise ValueError("Previous Scholar snapshot is missing its profile ID")
    if old.get("label") != current["label"] or coverage.get("profile") != current["coverage"].get("profile"):
        raise ValueError("Comparison requires the same label and Scholar profile")
    if coverage.get("scope") == "provided_records":
        if not coverage.get("source_id") or coverage["source_id"] != current["coverage"].get("source_id"):
            raise ValueError("Use the same --source-id on both exported snapshots")
    if not isinstance(old.get("as_of"), str) or not old["rows"]:
        raise ValueError("Missing date or records in previous snapshot")
    if date.fromisoformat(old["as_of"]) > date.fromisoformat(current["as_of"]):
        raise ValueError("Previous snapshot is newer than --as-of")
    before = {}
    for row in old["rows"]:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"].strip():
            raise ValueError("Missing record ID in previous snapshot")
        if row["id"] in before:
            raise ValueError(f"Repeated record ID in previous snapshot: {row['id']}")
        before[row["id"]] = row
    after = {row["id"]: row for row in current["rows"]}
    changes = {}
    for key in sorted(after.keys() & before.keys()):
        changed = [field for field in BIB_FIELDS if before[key].get(field, "") != after[key][field]]
        if changed:
            changes[key] = changed
    partial = "partial_or_unverified" in {coverage["scope"], current["coverage"]["scope"]}
    diff = {"since": old["as_of"], "previous_scope": coverage["scope"],
            "metadata_changes": changes, "partial": partial}
    for side, first, second in (("added", after, before), ("absent", before, after)):
        unmatched = first.keys() - second.keys()
        # Older exports did not flag generated IDs explicitly.
        unstable = {k for k in unmatched if first[k].get("generated_id") or k.startswith("auto-")}
        diff[side + "_ids"] = None if partial else sorted(unmatched - unstable)
        diff[side + "_unverified_ids"] = sorted(unmatched if partial else unstable)
    current["changes"] = diff
    return before


def cell(value: str) -> str:
    # Treat untrusted titles as text, including embedded Markdown and HTML.
    return re.sub(r"([\\|[\]()*_!\x60~])", r"\\\1", escape(clean(value), quote=False))


def link(label: str, url: str) -> str:
    if not url:
        return cell(label)
    return "[" + cell(label) + "](" + quote(url, safe=":/?&=.%#,+@-") + ")"


def describe_changes(diff: dict, zh: bool) -> list[str]:
    lines = [f"## 自 {diff['since']} 的变化" if zh else f"## Changes since {diff['since']}", ""]
    if diff["partial"]:
        lines.append("分页不完整，暂停增减统计。" if zh else
                     "Incomplete capture. Additions and absences are withheld.")
    else:
        counts = f"+{len(diff['added_ids'])} / −{len(diff['absent_ids'])}"
        lines.append(f"稳定 ID 的快照差异 {counts}" if zh else f"Stable ID differences {counts}")
    uncertain = len(diff["added_unverified_ids"]) + len(diff["absent_unverified_ids"])
    if uncertain:
        lines.append(f"有 {uncertain} 个未匹配 ID，需人工比对分页或自动生成的 ID。" if zh else
                     f"{uncertain} unmatched IDs require checking page coverage or generated identifiers.")
    changed = diff["metadata_changes"]
    lines += ["", f"书目信息修订 {len(changed)} 条。" if zh else
              f"Records with metadata changes: {len(changed)}."]
    for key, fields in changed.items():
        lines.append(f"- {cell(key)} — {', '.join(fields)}")
    pending = diff["review_required_ids"]
    if pending:
        lines += ["", f"有 {len(pending)} 条旧复核暂未沿用，详情见 catalog.json。" if zh else
                  f"{len(pending)} prior reviews require rechecking. See catalog.json for IDs."]
    lines += ["", "索引差异无法确认发表或撤稿。请核对原始来源。" if zh else
              "Check primary sources before interpreting publication or retraction status.", ""]
    return lines


def render(catalog: dict, language: str) -> str:
    zh = language == "zh"
    stats = catalog["counts"]
    coverage = catalog["coverage"]
    scopes = {"through_last_page": "已提供连续分页及末页标记",
              "partial_or_unverified": "分页不完整或末页未核实",
              "provided_records": "仅所提供的记录"}
    names = {"include": "纳入", "exclude": "排除", "duplicate": "同篇重复",
             "version": "其他版本", "unresolved": "待核", "unreviewed": "仅题录"}
    role_names = {"role/first": "第一作者", "role/co_first": "共同第一作者",
                  "role/corresponding": "通讯作者", "role/coauthor": "合著者",
                  "role/sole": "独著"}
    scope = scopes[coverage["scope"]] if zh else coverage["scope"].replace("_", " ")
    total = stats["raw"]
    lines = ["# " + cell(catalog["label"]), "", f"{catalog['as_of']} / {scope}", "",
             f"原始题录 {total} 条。以下统计按索引年份汇总。" if zh else
             f"{total} raw records. Counts use source years.", ""]
    summary = [f"{names[key] if zh else key} {n}" for key, n in sorted(stats["by_status"].items())]
    lines.extend([" / ".join(summary), ""])
    if "changes" in catalog:
        lines.extend(describe_changes(catalog["changes"], zh))
    if catalog["candidates"]:
        lines.extend(["## 候选匹配（含已复核记录）" if zh else "## Candidate matches, including reviewed records", ""])
        for group in catalog["candidates"]:
            method = "DOI" if group["match"] == "doi" else ("题名" if zh else "Title")
            lines.append(f"- {method} — " + ", ".join(cell(k) for k in group["ids"]))
        lines.append("")
    lines.extend(["## 年度分布" if zh else "## Year distribution", "",
                  "| 年份 | 原始条目 | 人工纳入 | 已标作者角色和主题 |" if zh else
                  "| Year | Raw | Reviewed inclusions | Labeled roles and topics |",
                  "|---|---:|---:|---|"])
    for year, size in stats["raw_by_year"].items():
        review = stats["included_by_year"].get(year, {})
        tags = []
        for key, n in sorted(review.items()):
            if key == "included":
                continue
            tag = role_names.get(key, key.replace("topic/", "主题/", 1)) if zh else key
            tags.append(f"{cell(tag)} ({n})")
        display_year = "未标年份" if zh and year == "unknown" else year
        lines.append(f"| {display_year} | {size} | {review.get('included', 0)} | {', '.join(tags)} |")
    lines.extend(["", "## 逐条目录" if zh else "## Records", ""])
    if any(row["cites_estimated"] for row in catalog["rows"]):
        lines.extend([r"\* 表示估算引文数。" if zh else r"\* denotes an estimated citation count.", ""])
    headings = ("| ID | 年份 | 题名 | 作者和出处 | 被引 | 状态与依据 |" if zh else
                "| ID | Year | Title | Authors and venue | Cites | Review |")
    lines.extend([headings, "|---|---|---|---|---:|---|"])
    for row in catalog["rows"]:
        decision = row.get("review", {})
        status = decision.get("status", "unreviewed")
        action = link(names[status] if zh else status, decision.get("source", ""))
        if decision.get("canonical_id"):
            action += " → " + cell(decision["canonical_id"])
        note = cell(decision.get("note", ""))
        cites = row["cites"] if row["cites"] is not None else "—"
        if row["cites_estimated"]:
            cites = str(cites) + r"\*"
        issue = f"({row['issue']})" if row["issue"] else ""
        details = (row["venue"], row["volume"] + issue, row["pages"], row["publisher"])
        publication = ", ".join(field for field in details if field)
        byline = "<br>".join(cell(value) for value in (row["authors"], publication) if value)
        lines.append(f"| {cell(row['id'])} | {row['year'] or '—'} | {link(row['title'], row['url'])} "
                     f"| {byline or '—'} | {cites} | {action} {note} |")
    return "\n".join(lines) + "\n"


def write_bundle(destination: Path, catalog: dict, template: dict, language: str) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise ValueError(f"Output already exists: {destination}. Choose a new directory.")
    with TemporaryDirectory(dir=destination.parent) as temp:
        bundle = Path(temp) / "result"
        bundle.mkdir()
        for filename, payload in (("catalog.json", catalog), ("review-template.json", template)):
            content = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
            (bundle / filename).write_text(content, encoding="utf-8", newline="\n")
        (bundle / "catalog.md").write_text(render(catalog, language), encoding="utf-8", newline="\n")
        bundle.rename(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="+", help="Saved Scholar HTML pages OR exported CSV/JSON files")
    parser.add_argument("--label", required=True, help="Stable researcher name and institution")
    parser.add_argument("--as-of", required=True, type=date.fromisoformat, help="Snapshot date, YYYY-MM-DD")
    parser.add_argument("--out", required=True, type=Path, help="New output directory")
    parser.add_argument("--review", type=Path, help="Edited copy of this input's review-template.json")
    parser.add_argument("--previous", type=Path, help="Earlier catalog.json for the same source")
    parser.add_argument("--source-id", help="Stable source name for comparing CSV/JSON exports")
    parser.add_argument("--lang", choices=["en", "zh"], default="en")
    args = parser.parse_args()
    try:
        if not clean(args.label):
            raise ValueError("Provide a nonempty --label")
        rows, coverage = read_input(args.inputs)
        if args.source_id is not None:
            if "profile" in coverage or not clean(args.source_id):
                raise ValueError("Use --source-id only with a named CSV/JSON source")
            coverage["source_id"] = clean(args.source_id)
        rows.sort(key=lambda row: (row["year"] is None, row["year"], row["id"]))
        result = {"format": 1, "label": clean(args.label), "as_of": args.as_of.isoformat(),
                  "coverage": coverage, "candidates": candidates(rows), "rows": rows}
        previous = compare(args.previous, result) if args.previous else {}
        template = review_template(result)
        review = {**template, "decisions": []}
        if args.review:
            review = json.loads(args.review.read_text(encoding="utf-8-sig"))
        apply_review(result, template, review, previous)
        result["counts"] = counts(rows)
        write_bundle(args.out, result, template, args.lang)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"{len(rows)} records, {len(result['candidates'])} candidate groups, {coverage['scope']}")


if __name__ == "__main__":
    main()
