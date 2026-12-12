"""Check two scoring rules against a pinned, externally supplied SVAMP archive."""
import argparse
import ast
from collections import Counter
from fractions import Fraction
import hashlib
import json
import operator
from pathlib import Path
import re
from zipfile import ZipFile


SHA256 = "c2bb4a4c6edc87b0a2f8f584680bdd9fb4c9f8f2e897733a8706e195f970fd85"
OPERATIONS = {ast.Add: operator.add, ast.Sub: operator.sub,
              ast.Mult: operator.mul, ast.Div: operator.truediv}


def arithmetic(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return Fraction(str(node.value))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -arithmetic(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATIONS:
        return OPERATIONS[type(node.op)](arithmetic(node.left), arithmetic(node.right))
    raise ValueError("Outside the arithmetic grammar")


def normalize(text):
    return re.sub(r"(?<=\d)\.0+\b", "", re.sub(r"\s+", "", text))


def score(response, gold):
    answer = response.split("Q:", 1)[0].strip()
    if answer.count("The answer is") != 1:
        return "unscored"
    expression = answer.split("The answer is")[1].strip().removesuffix(".").strip()
    reference = arithmetic(ast.parse(gold, mode="eval").body)
    try:
        value = arithmetic(ast.parse(expression, mode="eval").body)
    except (SyntaxError, ValueError, ZeroDivisionError):
        return "unscored"
    if value != reference:
        return "different_value"
    if normalize(expression) == normalize(gold):
        return "same_expression"
    return "same_value_only"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="datasets.zip from the example's pinned commit")
    args = parser.parse_args()
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != SHA256:
        parser.error("Archive differs from the pinned release. Check the link in comparison.md.")
    with ZipFile(args.archive) as dataset:
        gold = [json.loads(line)["label"] for line in dataset.read("datasets/svamp/svamp_test.json").splitlines()]
        answers = json.loads(dataset.read("datasets/svamp/llm/test_CoT_0.json"))
    counts = Counter(score(response, label) for response, label in zip(answers, gold, strict=True))
    print(json.dumps({"total": len(gold), **counts}, indent=2))


if __name__ == "__main__":
    main()
