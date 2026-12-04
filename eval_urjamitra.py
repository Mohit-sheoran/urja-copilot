"""CLI runner for UrjaMitra's 18-case deterministic & AI guardrail evaluation suite."""

from __future__ import annotations

import sys

from core.eval_suite import run_all_accuracy_checks


def run_evaluation() -> list[dict[str, object]]:
    rows = run_all_accuracy_checks()
    passed_count = sum(1 for row in rows if row["Status"] == "PASS")
    print(f"UrjaMitra Evaluation: {passed_count}/{len(rows)} passed\n")
    for row in rows:
        print(f"[{row['Status']}] #{int(row['#']):02d} {row['Scenario']} -> {row['Result']}")
    return rows


if __name__ == "__main__":
    eval_rows = run_evaluation()
    sys.exit(0 if all(row["Status"] == "PASS" for row in eval_rows) else 1)
