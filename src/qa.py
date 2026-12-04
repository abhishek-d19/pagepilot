"""Automated QA checks for structured JEE Physics chapter JSON."""

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from src.schema import Chapter


@dataclass
class QAIssue:
    severity: str  # "ERROR" or "WARNING"
    item_id: str
    message: str


def _check_latex_text(text: str, field_name: str, item_id: str) -> list[QAIssue]:
    """Check for unbalanced $, unbalanced {}, and basic LaTeX syntax errors."""
    issues: list[QAIssue] = []

    # Check unescaped $ count (must be even)
    unescaped_dollars = len(re.findall(r"(?<!\\)\$", text))
    if unescaped_dollars % 2 != 0:
        issues.append(
            QAIssue("ERROR", item_id, f"Unbalanced '$' delimiter in {field_name}.")
        )

    # Check balanced curly braces inside $...$ blocks (and overall)
    for idx, expr in enumerate(re.findall(r"(?<!\\)\$(.+?)(?<!\\)\$", text, flags=re.DOTALL), 1):
        if not expr.strip():
            issues.append(
                QAIssue("WARNING", item_id, f"Empty LaTeX math block #{idx} in {field_name}.")
            )
            continue

        depth = 0
        for ch in expr:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    break
        if depth != 0:
            issues.append(
                QAIssue(
                    "ERROR",
                    item_id,
                    f"Unbalanced braces '{{}}' in LaTeX ({field_name}): ${expr}$",
                )
            )

        # Basic LaTeX parse sanity: \frac should be followed by '{'
        if re.search(r"\\frac(?![\s{])", expr):
            issues.append(
                QAIssue(
                    "ERROR",
                    item_id,
                    f"Malformed \\frac command in {field_name}: ${expr}$",
                )
            )
        if expr.rstrip().endswith("\\"):
            issues.append(
                QAIssue(
                    "ERROR",
                    item_id,
                    f"Trailing backslash in LaTeX ({field_name}): ${expr}$",
                )
            )

    return issues


def run_qa(
    chapter: Chapter,
    assets_dir: Path = Path("data/assets"),
    report_path: Path = Path("reports/qa_report.md"),
) -> list[QAIssue]:
    """Run all QA checks on a Chapter and write reports/qa_report.md."""
    issues: list[QAIssue] = []
    seen_numbers: dict[int, str] = {}
    expected_num = 1

    for item in chapter.items:
        # 1. Empty stem check
        if not item.stem or not item.stem.strip():
            issues.append(QAIssue("ERROR", item.item_id, "Empty stem text."))
        else:
            issues.extend(_check_latex_text(item.stem, "stem", item.item_id))

        # 2. Missing figure files
        for fig in item.figures:
            if not (assets_dir / fig).exists():
                issues.append(
                    QAIssue(
                        "ERROR",
                        item.item_id,
                        f"Referenced figure '{fig}' not found in {assets_dir}/.",
                    )
                )

        if item.type == "question":
            # 3. Duplicate or non-sequential question numbers
            if item.number is None:
                issues.append(QAIssue("ERROR", item.item_id, "Question is missing a number."))
            else:
                if item.number in seen_numbers:
                    issues.append(
                        QAIssue(
                            "ERROR",
                            item.item_id,
                            f"Duplicate question number {item.number} (already used by {seen_numbers[item.number]}).",
                        )
                    )
                else:
                    seen_numbers[item.number] = item.item_id
                    if item.number != expected_num:
                        issues.append(
                            QAIssue(
                                "WARNING",
                                item.item_id,
                                f"Non-sequential question number {item.number} (expected {expected_num}).",
                            )
                        )
                    expected_num = item.number + 1

            # 4. Options & empty option text
            if not item.options:
                issues.append(QAIssue("ERROR", item.item_id, "Question has no options."))
            else:
                for key, val in item.options.items():
                    if not val or not val.strip():
                        issues.append(
                            QAIssue("ERROR", item.item_id, f"Empty text for option {key}.")
                        )
                    else:
                        issues.extend(_check_latex_text(val, f"option {key}", item.item_id))

            # 5. Missing correct_answer or answer not in options
            if not item.correct_answer:
                issues.append(
                    QAIssue("ERROR", item.item_id, "Question is missing correct_answer.")
                )
            elif not item.options or item.correct_answer not in item.options:
                issues.append(
                    QAIssue(
                        "ERROR",
                        item.item_id,
                        f"correct_answer '{item.correct_answer}' is not in options {list((item.options or {}).keys())}.",
                    )
                )

            # 6. Missing solution & LaTeX check on solution
            if not item.solution or not item.solution.strip():
                issues.append(
                    QAIssue("WARNING", item.item_id, "Question is missing a solution.")
                )
            else:
                issues.extend(_check_latex_text(item.solution, "solution", item.item_id))

    # Write Markdown report
    counts = Counter(issue.severity for issue in issues)
    lines = [
        f"# QA Report — {chapter.title} ({chapter.subject})",
        "",
        "## Summary",
        "",
        "| Severity | Count |",
        "|----------|-------|",
        f"| ERROR    | {counts.get('ERROR', 0)} |",
        f"| WARNING  | {counts.get('WARNING', 0)} |",
        f"| **Total** | **{len(issues)}** |",
        "",
        "## Details",
        "",
    ]
    if not issues:
        lines.append("No issues found.")
    else:
        for issue in issues:
            lines.append(f"- **[{issue.severity}]** `{issue.item_id}`: {issue.message}")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(
        f"[qa] Found {len(issues)} issues "
        f"({counts.get('ERROR', 0)} errors, {counts.get('WARNING', 0)} warnings) -> {report_path}"
    )
    return issues
