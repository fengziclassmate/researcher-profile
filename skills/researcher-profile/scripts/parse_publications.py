"""Offline readers for saved Google Scholar author pages and UTF-8 CSV/JSON."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit


BIB_FIELDS = ("title", "authors", "venue", "year", "volume", "issue", "pages", "publisher", "doi", "url")
ALIASES = {
    "编号": "id", "题名": "title", "标题": "title", "作者": "authors",
    "刊名": "venue", "出版物": "venue", "期刊": "venue", "journal": "venue", "publication": "venue",
    "年": "year", "年份": "year", "卷": "volume", "卷号": "volume",
    "期": "issue", "期号": "issue", "number": "issue", "页": "pages", "页码": "pages",
    "出版社": "publisher", "链接": "url", "link": "url", "被引": "cites",
    "被引次数": "cites", "cited by": "cites",
}


def field_name(value: str) -> str:
    key = value.strip().lower()
    return ALIASES.get(key, key)


def clean(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError(f"Expected text or integer, got {value!r}")
    return " ".join(str(value).split())


def safe_url(value: object) -> str:
    url = clean(value)
    parsed = urlsplit(url)
    if url and (parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username is not None or any(c.isspace() for c in url)):
        raise ValueError(f"Expected a public HTTP(S) reference, got {url!r}")
    return url


def normalized_doi(value: object) -> str:
    doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", clean(value), flags=re.I)
    if doi and not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
        raise ValueError(f"Invalid DOI: {doi!r}")
    return doi.lower()


def scholar_url(record_id: str) -> str:
    user = record_id.split(":")[0]
    return ("https://scholar.google.com/citations?view_op=view_citation"
            f"&user={quote(user)}&citation_for_view={quote(record_id, safe=':')}")


def normalize(row: dict) -> dict:
    if not isinstance(row, dict) or None in row:
        raise ValueError("Expected one object per record. Check CSV column counts.")
    data = {field_name(key): value for key, value in row.items()}
    if len(data) != len(row):
        raise ValueError("Repeated field names after normalization")
    title = clean(data.get("title"))
    if not title:
        raise ValueError("Missing title (Title, 标题 or 题名)")
    authors = data.get("authors", "")
    if isinstance(authors, list):
        authors = "; ".join(clean(name) for name in authors)
    authors = clean(authors)
    venue = clean(data.get("venue"))
    year = clean(data.get("year"))
    if year and not re.fullmatch(r"[1-9][0-9]{3}", year):
        raise ValueError(f"Expected a four-digit year or blank, got {year!r}")
    citation_text = clean(data.get("cites"))
    estimated = citation_text.endswith(("*", "∗")) or data.get("cites_estimated") is True
    cites = citation_text.rstrip("*∗").strip()
    if cites and not re.fullmatch(r"\d+|\d{1,3}(?:,\d{3})+", cites):
        raise ValueError(f"Invalid citation count: {cites!r}")
    doi = normalized_doi(data.get("doi"))
    url = safe_url(data.get("url"))
    if not url and doi:
        url = "https://doi.org/" + quote(doi, safe="/")
    record = {"title": title, "authors": authors, "venue": venue,
              "year": int(year) if year else None, "doi": doi, "url": url}
    for field in ("volume", "issue", "pages", "publisher"):
        record[field] = clean(data.get(field))
    record_id = clean(data.get("id"))
    if not record_id:
        content = json.dumps([record[field] for field in BIB_FIELDS], ensure_ascii=False)
        record_id = "auto-" + hashlib.sha256(content.encode()).hexdigest()[:20]
        record["generated_id"] = True
    record["id"] = record_id
    record["cites"] = int(cites.replace(",", "")) if cites else None
    record["cites_estimated"] = estimated
    return record


class ScholarPage(HTMLParser):
    """Read semantic classes, allowing nested inline markup and reordered attributes."""

    def __init__(self) -> None:
        super().__init__()
        self.rows = []
        self.offsets = set()
        self.last = None
        self.span = None
        self.row = None
        self.field = None
        self.pieces = []

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        classes = (fields.get("class") or "").split()
        if fields.get("id") == "gsc_bpf_more":
            self.last = "disabled" in fields
        if fields.get("id") == "gsc_a_nn":
            self.field = ("range", tag)
        if tag == "tr" and "gsc_a_tr" in classes:
            if self.row is not None:
                raise ValueError("Unclosed Scholar publication row")
            self.row = {}
        if self.row is None:
            return
        if tag == "a" and "gsc_a_at" in classes:
            query = parse_qs(urlsplit(fields.get("href") or "").query)
            record_id = query.get("citation_for_view", [""])[0]
            if not re.fullmatch(r"[\w-]+:[\w-]+", record_id):
                raise ValueError("Missing or invalid Scholar record ID")
            self.row["id"] = record_id
            self.row["url"] = scholar_url(record_id)
            if "cstart" in query:
                self.offsets.add(int(query["cstart"][0]))
            self.field = ("title", tag)
        elif tag == "div" and "gs_gray" in classes:
            self.field = ("venue" if "authors" in self.row else "authors", tag)
        elif tag == "td" and "gsc_a_y" in classes:
            self.field = ("year", tag)
        elif tag == "a" and "gsc_a_ac" in classes:
            self.field = ("cites", tag)
        elif "gsc_a_am" in classes:
            # Scholar also renders the estimate marker in a separate link.
            self.row["cites_estimated"] = True

    def handle_data(self, data):
        if self.field:
            self.pieces.append(data)

    def handle_endtag(self, tag):
        if self.field and tag == self.field[1]:
            name = self.field[0]
            text = clean("".join(self.pieces))
            if name == "range":
                bounds = re.findall(r"\d+", text.replace(",", ""))
                if len(bounds) == 2:
                    self.span = tuple(map(int, bounds))
            elif self.row is not None:
                self.row[name] = text
            self.field = None
            self.pieces.clear()
        if tag == "tr" and self.row is not None:
            if "id" not in self.row:
                raise ValueError("Publication row without a Scholar link")
            self.rows.append(normalize_at(self.row, f"Scholar row {len(self.rows) + 1}"))
            self.row = None

    def finish(self):
        self.close()
        if self.row is not None or not self.rows:
            raise ValueError("No usable Scholar rows or incomplete HTML. Check the saved author page.")
        if self.span:
            start, end = self.span
            if start < 1 or end - start + 1 != len(self.rows):
                raise ValueError("Displayed article range disagrees with parsed row count")
        if len(self.offsets) > 1:
            raise ValueError("Mixed page offsets")
        if self.offsets:
            offset = next(iter(self.offsets))
            if offset < 0 or (self.span and self.span[0] != offset + 1):
                raise ValueError("Page offset disagrees with displayed range")
            # The offset alone cannot prove that all displayed rows were parsed.


def normalize_at(row: dict, location: str) -> dict:
    try:
        return normalize(row)
    except ValueError as error:
        raise ValueError(f"{location}: {error}") from error


def read_csv(stream) -> list[dict]:
    reader = csv.DictReader(stream, strict=True)
    headers = [field_name(name) for name in reader.fieldnames or []]
    if not headers or "" in headers or len(headers) != len(set(headers)):
        raise ValueError("Missing or duplicate CSV column name")
    records = []
    try:
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Incorrect CSV column count at line {reader.line_num}")
            records.append(normalize_at(row, f"CSV line {reader.line_num}"))
    except csv.Error as error:
        raise ValueError(f"CSV record starting at line {reader.line_num + 1}: {error}") from error
    return records


def read_input(paths: list[Path]) -> tuple[list[dict], dict]:
    pages = []
    rows = []
    for path in paths:
        suffix = path.suffix.lower()
        try:
            with path.open(encoding="utf-8-sig", newline="") as stream:
                if suffix in {".html", ".htm"}:
                    page = ScholarPage()
                    page.feed(stream.read())
                    page.finish()
                    pages.append(page)
                elif suffix == ".csv":
                    records = read_csv(stream)
                    if not records:
                        raise ValueError("Expected at least one CSV data row")
                    rows.extend(records)
                elif suffix == ".json":
                    raw = json.load(stream)
                    if not isinstance(raw, list) or not raw:
                        raise ValueError("Expected a nonempty list of records")
                    rows.extend(normalize_at(r, f"JSON record {i}") for i, r in enumerate(raw, 1))
                else:
                    raise ValueError("Use HTML, CSV or JSON input")
        except (ValueError, csv.Error) as error:
            raise ValueError(f"{path.name}: {error}") from error

    coverage = {"scope": "provided_records"}
    if pages:
        if rows:
            raise ValueError("Process Scholar pages separately from bibliographic exports")
        profiles = {r["id"].split(":")[0] for page in pages for r in page.rows}
        if len(profiles) != 1:
            raise ValueError("Pages belong to different Scholar profiles")
        pages.sort(key=lambda page: page.span or (0, 0))
        contiguous = True
        cursor = 1
        for page in pages:
            if not page.span or page.span[0] != cursor:
                contiguous = False
            cursor += len(page.rows)
            rows.extend(page.rows)
        complete = contiguous and pages[-1].last is True and all(
            page.last is False for page in pages[:-1])
        coverage = {
            "profile": profiles.pop(),
            "scope": "through_last_page" if complete else "partial_or_unverified",
            "pages": [{"range": page.span, "rows": len(page.rows), "last": page.last}
                      for page in pages],
        }
    seen = {}
    for index, row in enumerate(rows, 1):
        key = row["id"]
        if key in seen:
            raise ValueError(f"Repeated ID {key!r} at records {seen[key]} and {index}. "
                             "Check page overlap or assign distinct source IDs.")
        seen[key] = index
    return rows, coverage
