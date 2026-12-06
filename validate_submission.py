#!/usr/bin/env python3
"""Validate the shape and ordering of a PRISM candidate-ranking CSV."""

import csv
import re
import sys
from pathlib import Path


REQUIRED_FIELDS = ("candidate_id", "rank", "score", "reasoning")
CANDIDATE_ID = re.compile(r"^CAND_[A-Z0-9]{7}$")


def validate_submission(path: str) -> list[str]:
    errors = []
    with Path(path).open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None:
            return ["CSV file is empty."]
        missing = [field for field in REQUIRED_FIELDS if field not in reader.fieldnames]
        if missing:
            return [f"Missing required columns: {', '.join(missing)}."]

        seen_ids = set()
        previous_score = float("inf")
        row_count = 0
        for expected_rank, row in enumerate(reader, start=1):
            row_count += 1
            candidate_id = row["candidate_id"].strip()
            if not CANDIDATE_ID.fullmatch(candidate_id):
                errors.append(f"Row {expected_rank}: invalid candidate_id.")
            if candidate_id in seen_ids:
                errors.append(f"Row {expected_rank}: duplicate candidate_id.")
            seen_ids.add(candidate_id)

            try:
                rank = int(row["rank"])
                score = float(row["score"])
            except (TypeError, ValueError):
                errors.append(f"Row {expected_rank}: rank and score must be numeric.")
                continue
            if rank != expected_rank:
                errors.append(f"Row {expected_rank}: expected rank {expected_rank}, got {rank}.")
            if not 0.5 <= score <= 0.999:
                errors.append(f"Row {expected_rank}: score must be between 0.5 and 0.999.")
            if score > previous_score:
                errors.append(f"Row {expected_rank}: scores must be non-increasing.")
            previous_score = score

        if row_count == 0:
            errors.append("Submission has no candidate rows.")

    return errors


def main():
    if len(sys.argv) != 2:
        print("Usage: python validate_submission.py <submission.csv>", file=sys.stderr)
        return 2
    try:
        errors = validate_submission(sys.argv[1])
    except OSError as error:
        print(f"Could not read submission: {error}", file=sys.stderr)
        return 2
    if errors:
        print("Submission is invalid:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Submission is valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
