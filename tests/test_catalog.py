"""Offline contract tests. All names, records and HTML fragments are synthetic."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/researcher-profile/scripts/analyze_publications.py"
FIXTURES = ROOT / "evals/fixtures"


def page(start, ids, last, user="abcDEF123456"):
    rows = []
    for key in ids:
        rows.append(f"""
        <tr class="gsc_a_tr">
          <td class="gsc_a_t">
            <a class="gsc_a_at" href="/citations?cstart={start-1}&amp;citation_for_view={user}%3A{key}">
              An <b>example</b> &amp; 研究 {key}
            </a>
            <div class="gs_gray">A Chen, R Lee</div>
            <div class="gs_gray">Journal<span class="gs_oph">, 2024</span></div>
          </td>
          <td><a class="gsc_a_ac gs_ibl">1,034*</a></td>
          <td class="gsc_a_y"><span>2024</span></td>
        </tr>""")
    marker = "" if last is None else '<button id="gsc_bpf_more" ' + ("disabled" if last else "") + "></button>"
    return (f'<span id="gsc_a_nn">Articles {start}&ndash;{start+len(ids)-1}</span>'
            + "<table>" + "".join(rows) + "</table>" + marker)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def save(self, name, value):
        path = self.folder / name
        if not isinstance(value, str):
            value = json.dumps(value, ensure_ascii=False)
        path.write_text(value, encoding="utf-8")
        return path

    def template(self, directory="result"):
        return json.loads((self.folder / directory / "review-template.json").read_text(encoding="utf-8"))

    def run_cli(self, *extra, out="result", valid=True):
        destination = self.folder / out
        args = [sys.executable, "-B", "-X", "utf8", str(SCRIPT),
                "--label", "Alex Chen, Example University", "--as-of", "2026-01-15",
                "--out", str(destination)] + [str(x) for x in extra]
        result = subprocess.run(args, cwd=self.folder, text=True, capture_output=True, encoding="utf-8")
        if not valid:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads((destination / "catalog.json").read_text(encoding="utf-8"))

    def test_review_preserves_raw_and_counts_only_evidenced_subset(self):
        data = self.run_cli(FIXTURES / "sample.csv", "--review", FIXTURES / "review.json", "--lang", "zh")
        self.assertEqual(len(data["rows"]), 6)
        self.assertEqual(data["counts"]["raw_by_year"]["unknown"], 1)
        self.assertEqual(data["counts"]["by_status"],
                         dict(include=1, exclude=1, duplicate=1, version=1, unresolved=1, unreviewed=1))
        self.assertEqual(data["counts"]["included_by_year"], {"2025": {
            "included": 1, "role/first": 1, "role/corresponding": 1,
            "topic/Distillation": 1, "topic/Measurement": 1}})
        self.assertEqual(data["candidates"], [
            {"match": "doi", "ids": ["r1", "r2"]},
            {"match": "title", "ids": ["r1", "r2", "r3"]}])
        by_id = {r["id"]: r for r in data["rows"]}
        self.assertIsNone(by_id["r5"]["cites"])
        self.assertEqual(by_id["r6"]["cites"], 0)
        md = (self.folder / "result/catalog.md").read_text(encoding="utf-8")
        self.assertIn("逐条目录", md)
        self.assertIn("未标年份", md)
        self.assertIn("通讯作者 (1)", md)
        self.assertNotIn("<br> |", md)

    def test_scholar_reorders_offsets_preserves_unicode(self):
        first = self.save("a.html", page(1, ["a", "b"], False))
        last = self.save("b.html", page(3, ["c"], True))
        data = self.run_cli(last, first)
        self.assertEqual(data["coverage"]["scope"], "through_last_page")
        self.assertEqual(data["coverage"]["pages"][1]["range"], [3, 3])
        self.assertEqual(data["rows"][0]["title"], "An example & 研究 a")
        self.assertEqual(data["rows"][0]["cites"], 1034)
        self.assertTrue(data["rows"][0]["cites_estimated"])
        self.assertEqual(data["counts"]["included_by_year"], {})

    def test_incomplete_ranges_remain_partial(self):
        for index, (start, last) in enumerate([(3, True), (1, False), (1, None)]):
            data = self.run_cli(self.save("partial.html", page(start, ["a"], last)), out=str(index))
            self.assertEqual(data["coverage"]["scope"], "partial_or_unverified")
        first = self.save("first.html", page(1, ["a"], False))
        gap = self.save("gap.html", page(3, ["c"], True))
        self.assertEqual(self.run_cli(first, gap)["coverage"]["scope"], "partial_or_unverified")

    def test_partial_snapshot_withholds_changes_in_both_directions(self):
        full = self.save("full.html", page(1, ["a", "b"], True))
        first = self.save("first.html", page(1, ["a"], False))
        self.run_cli(full, out="full")
        partial = self.run_cli(first, "--previous", self.folder / "full/catalog.json", out="partial")
        self.assertIsNone(partial["changes"]["absent_ids"])
        self.assertEqual(partial["changes"]["absent_unverified_ids"], ["abcDEF123456:b"])
        self.assertIn("withheld", (self.folder / "partial/catalog.md").read_text(encoding="utf-8"))
        restored = self.run_cli(full, "--previous", self.folder / "partial/catalog.json")
        self.assertIsNone(restored["changes"]["added_ids"])
        self.assertEqual(restored["changes"]["added_unverified_ids"], ["abcDEF123456:b"])

    def test_offset_alone_cannot_prove_coverage(self):
        for i, caption in enumerate(("", "Articles 1&ndash;2 of 500")):
            raw = page(1, ["a"], True).replace("Articles 1&ndash;1", caption)
            data = self.run_cli(self.save("capture.html", raw), out=f"capture-{i}")
            self.assertEqual(data["coverage"]["scope"], "partial_or_unverified")

    def test_html_estimate_outside_count_link_and_generic_csv_id(self):
        value = page(1, ["a"], True).replace("1,034*</a>", '57</a><span><a class="gsc_a_am">*</a></span>')
        html = self.run_cli(self.save("cited.html", value), out="html")
        self.assertTrue(html["rows"][0]["cites_estimated"])
        self.assertIn(r"57\*", (self.folder / "html/catalog.md").read_text(encoding="utf-8"))
        csv = self.save("local.csv", "id,title,cites\nlab-database:1234,Lab note,20∗\n")
        local = self.run_cli(csv, "--source-id", "lab")
        self.assertEqual(local["rows"][0]["url"], "")
        self.assertTrue(local["rows"][0]["cites_estimated"])
        self.assertNotIn("scholar.google", (self.folder / "result/catalog.md").read_text(encoding="utf-8"))

    def test_bad_html_and_mixed_profiles_fail_without_partial_outputs(self):
        first = self.save("first.html", page(1, ["a"], False))
        other = self.save("other.html", page(2, ["b"], True, "different"))
        self.assertIn("different Scholar profiles", self.run_cli(first, other, valid=False))
        self.assertIn("Repeated ID", self.run_cli(first, first, valid=False))
        for fragment in ["<h1>Access restricted</h1>", page(1, ["a"], True).replace("&ndash;1", "&ndash;2")]:
            self.run_cli(self.save("bad.html", fragment), valid=False)
        self.assertFalse((self.folder / "result").exists())

    def test_csv_export_and_markdown_escaping(self):
        path = self.save("export.csv", '\ufeffAuthors,Title,Publication,Year\n"Chen, Alex","[title](x) | <b>",Demo,2020\n')
        data = self.run_cli(path)
        self.assertEqual(data["rows"][0]["venue"], "Demo")
        md = (self.folder / "result/catalog.md").read_text(encoding="utf-8")
        self.assertNotIn("[title](x)", md)
        self.assertIn(r"\| &lt;b&gt;", md)

    def test_export_preserves_publication_details_and_repeated_titles(self):
        header = "作者,标题,出版物,卷,期,页,年份,出版社\n"
        text = "A,Editorial,Example,12,2,10-14,2024,Press\nA,Editorial,Example,12,3,15-18,2024,Press\n"
        result = self.run_cli(self.save("中文.csv", header + text))
        self.assertEqual(len(result["rows"]), 2)
        self.assertEqual(len(result["candidates"]), 1)
        self.assertEqual({r["issue"] for r in result["rows"]}, {"2", "3"})
        self.assertIn("15-18, Press", (self.folder / "result/catalog.md").read_text(encoding="utf-8"))
        bad = self.save("bad.csv", header + text.replace("15-18,2024", "15-18,recent"))
        self.assertIn("CSV line 3", self.run_cli(bad, valid=False, out="bad"))

    def test_generated_ids_are_distinguished_from_stable_ones(self):
        old = self.save("before.csv", "ID,Title,Volume,Number,Year\n,Book,2,3,2024\ns,Info,1,3,2025\n")
        self.run_cli(old, "--source-id", "cv", out="old")
        new = self.save("after.csv", "ID,Title,Volume,Number,Year\n,Book,2,3,2025\ns,Info,1,4,2025\n")
        result = self.run_cli(new, "--source-id", "cv", "--previous", self.folder / "old/catalog.json")
        diff = result["changes"]
        self.assertEqual(diff["metadata_changes"], {"s": ["issue"]})
        self.assertEqual(diff["added_ids"], [])
        self.assertEqual(diff["absent_ids"], [])
        self.assertEqual(len(diff["added_unverified_ids"]), 1)
        self.assertEqual(len(diff["absent_unverified_ids"]), 1)
        md = (self.folder / "result/catalog.md").read_text(encoding="utf-8")
        self.assertIn("issue", md)
        self.assertIn("2 unmatched IDs", md)

    def test_id_diff_separates_metadata_from_citation_changes(self):
        old = self.save("old.json", [{"id": i, "title": i, "cites": 4} for i in "abc"])
        self.run_cli(old, "--source-id", "department", out="previous")
        new = self.save("new.json", [{"id": i, "title": i, "cites": 5,
                                      "year": 2020 if i == "a" else None} for i in "abd"])
        diff = self.run_cli(new, "--source-id", "department", "--previous", self.folder / "previous/catalog.json")["changes"]
        self.assertEqual(diff["added_ids"], ["d"])
        self.assertEqual(diff["absent_ids"], ["c"])
        self.assertEqual(diff["metadata_changes"], {"a": ["year"]})

    def test_comparison_rejects_other_researcher(self):
        first = self.save("first.html", page(1, ["a"], True))
        self.run_cli(first, out="previous")
        second = self.save("second.html", page(1, ["a"], True, "another"))
        self.assertIn("same label", self.run_cli(second, "--previous", self.folder / "previous/catalog.json", valid=False))

    def test_export_id_namespaces_must_agree(self):
        sample = FIXTURES / "sample.csv"
        self.run_cli(sample, "--source-id", "source-A", out="previous")
        for arguments in ([], ["--source-id", "source-B"]):
            error = self.run_cli(sample, "--previous", self.folder / "previous/catalog.json", *arguments, valid=False)
            self.assertIn("--source-id", error)

    def test_invalid_review_and_broken_references(self):
        sample = FIXTURES / "sample.csv"
        self.run_cli(sample, out="template")
        review = self.template("template")
        records = {r["id"]: r for r in review["decisions"]}
        include = dict(records["r1"], note="example", source="https://example.org", status="include")
        other = dict(records["r2"], note="other", source="https://example.org", status="include")
        for decisions in [[dict(include, id="other")], [include, include], [dict(include, source="")],
                          [dict(include, roles=["leader"])], [dict(include, status="version", canonical_id="r2")],
                          [dict(include, roles=["sole", "co_first", "coauthor"])], [include, other]]:
            review["decisions"] = decisions
            self.run_cli(sample, "--review", self.save("decisions.json", review), valid=False)
        self.assertIn("Unbound", self.run_cli(sample, "--review", self.save("legacy.json", [include]), valid=False))

    def test_review_rejects_reused_ids_and_different_researcher(self):
        csv = self.save("data.csv", "ID,Title,Authors\nr1,First paper,A Lee\n")
        self.run_cli(csv, "--source-id", "lab", out="initial")
        review = self.template("initial")
        review["decisions"][0].update(status="include", source="https://example.org", note="byline")
        path = self.save("review.json", review)
        for args in [("--label", "A Lee"), ("--source-id", "other")]:
            error = self.run_cli(csv, "--source-id", "lab", "--review", path, *args, valid=False)
            self.assertIn("label or source", error)
        for text in ("r1,Different paper,A Lee", "r1,First paper,B Lee"):
            other = self.save("different.csv", "ID,Title,Authors\n" + text)
            self.assertIn("Stale review", self.run_cli(other, "--source-id", "lab", "--review", path, valid=False))

    def test_previous_carries_only_unchanged_reviews_and_valid_links(self):
        records = [{"id": i, "title": f"Title {i}"} for i in "abcd"]
        csv = self.save("before.json", records)
        self.run_cli(csv, "--source-id", "cv", out="template")
        review = self.template("template")
        for entry in review["decisions"]:
            entry.update(status="include", source="https://example.org", note="verified")
        review["decisions"][1].update(status="version", canonical_id="a")
        self.run_cli(csv, "--source-id", "cv", "--review", self.save("review.json", review), out="old")
        records[0]["title"] = "Revised title"
        records[2]["cites"] = 4
        new = self.save("new.json", records[:3])
        result = self.run_cli(new, "--source-id", "cv", "--previous", self.folder / "old/catalog.json")
        self.assertEqual(result["changes"]["review_required_ids"], ["a", "b", "d"])
        self.assertEqual(result["counts"]["by_status"], {"include": 1, "unreviewed": 2})
        self.assertEqual(self.template()["decisions"][2]["status"], "include")
        self.assertEqual(result["rows"][2]["review"]["note"], "verified")

    def test_explicit_unreviewed_clears_a_previous_decision(self):
        sample = self.save("data.csv", "ID,Title\n1,One\n")
        self.run_cli(sample, "--source-id", "lab", out="template")
        blank = self.template("template")
        decision = {**blank["decisions"][0], "status": "include",
                    "source": "https://example.org/1", "note": "checked"}
        old_review = self.save("old-review.json", {**blank, "decisions": [decision]})
        old = self.run_cli(sample, "--source-id", "lab", "--review", old_review, out="old")
        result = self.run_cli(sample, "--source-id", "lab", "--previous", self.folder / "old/catalog.json",
                              "--review", self.save("clear.json", blank))
        self.assertEqual(result["counts"]["by_status"], {"unreviewed": 1})
        old["rows"][0]["title"] = "Edited after review"
        result = self.run_cli(sample, "--source-id", "lab", "--previous",
                              self.save("edited.json", old), out="reimport")
        self.assertEqual(result["changes"]["review_required_ids"], ["1"])

    def test_source_less_scholar_snapshot_cannot_be_compared_to_export(self):
        sample = FIXTURES / "sample.csv"
        old = self.run_cli(sample, out="before")
        old["coverage"] = {"scope": "through_last_page"}
        error = self.run_cli(sample, "--previous", self.save("invalid.json", old), valid=False)
        self.assertIn("profile ID", error)

    def test_bad_records_are_reported(self):
        for row in [{"title": ""}, {"title": "T", "year": "recent"},
                    {"title": "T", "url": "javascript:alert(0)"}, {"title": "T", "doi": "123"}]:
            self.run_cli(self.save("bad.json", [row]), valid=False)

    def test_corrupt_snapshots_do_not_hide_missing_or_duplicate_ids(self):
        sample = FIXTURES / "sample.csv"
        old = self.run_cli(sample, "--source-id", "test", out="old")
        for mistake in [{"coverage": None}, {"coverage": {}}, {"as_of": None},
                        {"rows": [{}]}, {"rows": [old["rows"][0]] * 2}]:
            path = self.save("old.json", {**old, **mistake})
            self.run_cli(sample, "--source-id", "test", "--previous", path, valid=False)

    def test_corrupt_csv_is_not_silently_accepted(self):
        for text in ['Title,Year\n"Title A,2018\nTitle B,2019', 'Title,Title\nA,B',
                     'Title, title\nA,B', 'Title,Year\nA', 'Title,Year\nA,2017,extra']:
            self.run_cli(self.save("bad.csv", text), valid=False)

    def test_existing_directory_survives_retry(self):
        sample = FIXTURES / "sample.csv"
        previous = self.run_cli(sample)
        self.assertIn("already exists", self.run_cli(sample, valid=False))
        saved = json.loads((self.folder / "result/catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(previous, saved)


if __name__ == "__main__":
    unittest.main()
