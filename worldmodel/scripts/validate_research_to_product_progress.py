#!/usr/bin/env python3
"""Validate the evidence-gated research-to-product progress ledger."""

from __future__ import annotations

import json
import math
import pathlib
import sys


ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "research-to-product-progress.json"
DOC = ROOT / "docs" / "40_research_to_product_progress.md"


def fail(message: str) -> None:
    raise SystemExit(f"progress validation failed: {message}")


def main() -> int:
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    categories = payload.get("categories")
    if not isinstance(categories, list) or not categories:
        fail("categories must be a non-empty list")

    identifiers: set[str] = set()
    weight_total = 0.0
    contribution_total = 0.0
    for index, category in enumerate(categories):
        identifier = category.get("id")
        if not isinstance(identifier, str) or not identifier:
            fail(f"category {index} has no stable id")
        if identifier in identifiers:
            fail(f"duplicate category id {identifier!r}")
        identifiers.add(identifier)
        weight = float(category.get("weight", math.nan))
        completion = float(category.get("completion", math.nan))
        contribution = float(category.get("contribution", math.nan))
        if not math.isfinite(weight) or weight <= 0:
            fail(f"{identifier}: weight must be finite and positive")
        if not math.isfinite(completion) or not 0 <= completion <= 100:
            fail(f"{identifier}: completion must be within [0, 100]")
        expected = weight * completion / 100.0
        if not math.isclose(contribution, expected, abs_tol=1e-9):
            fail(
                f"{identifier}: contribution {contribution} does not equal "
                f"weight * completion / 100 ({expected})"
            )
        weight_total += weight
        contribution_total += contribution

    if not math.isclose(weight_total, 100.0, abs_tol=1e-9):
        fail(f"category weights total {weight_total}, expected 100")
    declared = float(payload.get("weighted_completion_percent", math.nan))
    if not math.isclose(declared, contribution_total, abs_tol=1e-9):
        fail(
            f"declared completion {declared} does not equal contribution sum "
            f"{contribution_total}"
        )
    shorthand = int(payload.get("public_shorthand_percent", -1))
    if shorthand != round(declared):
        fail(f"public shorthand {shorthand} does not round from {declared}")

    document = DOC.read_text(encoding="utf-8")
    if f"Current weighted completion: **{declared:.2f}%**" not in document:
        fail("human-readable document does not contain the declared exact score")
    if f"approximately {shorthand}%" not in document:
        fail("human-readable document does not contain the public shorthand")

    print(
        json.dumps(
            {
                "status": "valid",
                "categories": len(categories),
                "weight_total": weight_total,
                "weighted_completion_percent": declared,
                "public_shorthand_percent": shorthand,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
