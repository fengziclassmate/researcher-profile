"""Propose matches. Only an explicit, evidenced review can change attribution."""
from __future__ import annotations

from collections import defaultdict
import hashlib
import json
import re
import unicodedata

from parse_publications import BIB_FIELDS, clean, safe_url


def candidates(rows: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        if row["doi"]:
            groups["doi", row["doi"]].append(row["id"])
        title = unicodedata.normalize("NFKC", row["title"]).casefold()
        title = re.sub(r"[\W_]+", "", title)
        if title:
            groups["title", title].append(row["id"])
    return [{"match": kind, "ids": sorted(ids)}
            for (kind, _), ids in sorted(groups.items()) if len(ids) > 1]


def review_template(catalog: dict) -> dict:
    coverage = catalog["coverage"]
    source = coverage.get("profile") or coverage.get("source_id")
    label = catalog["label"]
    entries = []
    for row in catalog["rows"]:
        # Binding excludes mutable citation counts and observation dates.
        identity = [label, source, row["id"], *(row[field] for field in BIB_FIELDS)]
        content = json.dumps(identity, ensure_ascii=False).encode()
        entries.append({"id": row["id"], "title": row["title"],
                        "fingerprint": hashlib.sha256(content).hexdigest(),
                        "status": "unreviewed", "source": "", "note": ""})
    return {"label": label, "source_id": source, "decisions": entries}


def validated_decision(item: dict) -> dict:
    allowed = {"id", "title", "fingerprint", "status", "source", "note", "canonical_id", "roles", "topics"}
    if set(item) - allowed:
        raise ValueError(f"Invalid review fields: {sorted(set(item) - allowed)}")
    key = item["id"]
    status = clean(item.get("status"))
    source = safe_url(item.get("source"))
    note = clean(item.get("note"))
    if status == "unreviewed":
        if any(item.get(k) for k in ("source", "note", "roles", "topics", "canonical_id")):
            raise ValueError(f"Choose a review status for {key}")
        return {}
    if status not in {"include", "exclude", "duplicate", "version", "unresolved"}:
        raise ValueError(f"Invalid status: {key}")
    if not note or (status != "unresolved" and not source):
        raise ValueError(f"Missing review evidence: {key}")
    decision = {"status": status, "source": source, "note": note, "fingerprint": item["fingerprint"]}
    for field in ("roles", "topics"):
        values = item.get(field, [])
        if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values):
            raise ValueError(f"Expected a list of nonempty strings for {field}: {key}")
        if values and status != "include":
            raise ValueError(f"Only included records can have {field}: {key}")
        decision[field] = sorted({clean(v) for v in values})
    positions = set(decision["roles"]) - {"corresponding"}
    if positions - {"first", "co_first", "coauthor", "sole"} or len(positions) > 1:
        raise ValueError(f"Unsupported or conflicting author roles: {key}")
    canonical = clean(item.get("canonical_id"))
    if status in {"duplicate", "version"}:
        if not canonical or canonical == key:
            raise ValueError(f"Missing or invalid canonical ID: {key}")
        decision["canonical_id"] = canonical
    elif canonical:
        raise ValueError(f"Unexpected canonical ID: {key}")
    return decision


def apply_review(catalog: dict, template: dict, review: dict, previous: dict) -> None:
    if not isinstance(review, dict) or not isinstance(review.get("decisions"), list):
        raise ValueError("Use a copy of review-template.json. Unbound decision lists are unsafe.")
    if (review.get("label") != template["label"] or "source_id" not in review
            or review["source_id"] != template["source_id"]):
        raise ValueError("Review label or source differs from this catalog")
    expected = {item["id"]: item for item in template["decisions"]}
    manual = {}
    for item in review["decisions"]:
        if not isinstance(item, dict):
            raise ValueError("Expected a review object")
        key = clean(item.get("id"))
        if key not in expected or key in manual:
            raise ValueError(f"Unknown or repeated review ID: {key}")
        if any(item.get(k) != expected[key][k] for k in ("id", "title", "fingerprint")):
            raise ValueError(f"Stale review for {key}. Recheck using the current review-template.json.")
        manual[key] = validated_decision(item)

    decisions = {k: v for k, v in manual.items() if v}
    pending = set()
    for key, row in previous.items():
        if "review" not in row or key in manual:
            continue
        prior = row["review"]
        if not isinstance(prior, dict) or prior.get("status") == "unreviewed":
            raise ValueError(f"Malformed previous review: {key}")
        if (key not in expected or key in catalog["changes"]["metadata_changes"]
                or prior.get("fingerprint") != expected[key]["fingerprint"]):
            pending.add(key)
            continue
        decision = validated_decision({**prior, "id": key})
        canonical = decision.get("canonical_id")
        if canonical:
            old_target = previous.get(canonical, {}).get("review")
            if (not isinstance(old_target, dict) or canonical not in expected
                    or old_target.get("fingerprint") != expected[canonical]["fingerprint"]):
                pending.add(key)
                continue
        decisions[key] = decision

    for key, decision in list(decisions.items()):
        canonical = decision.get("canonical_id")
        if canonical and decisions.get(canonical, {}).get("status") != "include":
            if manual.get(key):
                raise ValueError(f"Canonical target must be explicitly included: {canonical}")
            # A carried version loses its attribution if its canonical row disappears.
            pending.add(key)
            del decisions[key]
    if previous:
        catalog["changes"]["review_required_ids"] = sorted(pending)
    for row in catalog["rows"]:
        key = row["id"]
        if key in decisions:
            row["review"] = decisions[key]
            expected[key].update(decisions[key])
    included = [row for row in catalog["rows"] if row.get("review", {}).get("status") == "include"]
    if any(group["match"] == "doi" for group in candidates(included)):
        raise ValueError("Two included rows share a DOI. Review attribution and versions first.")
