"""Automated QA checks for structured JEE Physics chapter JSON."""

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from src.duplicates import find_duplicates
from src.schema import Chapter, Item

_NUM_MAP = {"1": "A", "2": "B", "3": "C", "4": "D"}
_NUMERIC_RE = re.compile(r"^[+-]?\d+(?:\.\d+)?$")

_LATEX_WHITELIST = {
    "text", "mathrm", "mathbf", "mathit", "textbf", "frac", "dfrac", "tfrac",
    "sqrt", "sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan",
    "log", "ln", "exp", "lim", "sum", "int", "infty",
    "alpha", "beta", "gamma", "delta", "epsilon", "theta", "lambda", "mu", "nu",
    "pi", "rho", "sigma", "tau", "phi", "omega", "Delta", "Sigma", "Omega", "Theta", "Phi",
    "times", "cdot", "div", "pm", "mp", "approx", "neq", "leq", "le", "geq", "ge",
    "equiv", "propto", "to", "rightarrow", "leftarrow", "Rightarrow",
    "circ", "degree", "perp", "parallel", "vec", "hat", "bar", "overline", "underline",
    "left", "right", "begin", "end", "quad", "qquad", "max", "min", "net", "rel", "avg", "eff",
}


def _canon_option_text(text: str) -> str:
    """Canonicalise option text for duplicate-option comparison."""
    s = text.replace("$", "")
    s = re.sub(r"\\text\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _clean_single_token(token: str, num_options: int) -> str:
    """Strip wrappers like (), '.', 'Option', 'Ans' and map 1..len(options) -> A..D."""
    s = token.strip()
    s = re.sub(r"^(?:correct\s+)?(?:option|ans(?:wer)?)\s*[:.\-]?\s*", "", s, flags=re.IGNORECASE)
    s = s.strip().strip("()").rstrip(".").strip().upper()
    if s in _NUM_MAP and 1 <= int(s) <= num_options:
        return _NUM_MAP[s]
    return s


def infer_answer_format(item: Item) -> str:
    """Infer 'single', 'multi', or 'integer' if item.answer_format is unset."""
    if item.answer_format in ("single", "multi", "integer"):
        return item.answer_format
    raw = (item.raw_answer or "").strip()
    if not item.options and raw and _NUMERIC_RE.match(raw):
        return "integer"
    if raw and ("," in raw or "&" in raw or re.search(r"\band\b", raw, flags=re.IGNORECASE)):
        parts = [p.strip() for p in re.split(r"[,&]|\band\b", raw, flags=re.IGNORECASE) if p.strip()]
        if len(parts) >= 2:
            n_opts = len(item.options or {})
            cleaned = [_clean_single_token(p, n_opts) for p in parts]
            if all(c in {"A", "B", "C", "D"} for c in cleaned):
                return "multi"
    return "single"


def normalise_answer(
    raw: str | None,
    options: dict[str, str] | None = None,
    answer_format: str = "single",
) -> list[str]:
    """Normalise raw answer text into a list of canonical labels (or numeric value for integer)."""
    if not raw or not raw.strip():
        return []
    if answer_format == "integer":
        s = re.sub(r"^(?:correct\s+)?(?:ans(?:wer)?)\s*[:.\-]?\s*", "", raw.strip(), flags=re.IGNORECASE)
        s = s.strip().strip("()").strip()
        return [s] if _NUMERIC_RE.match(s) else []

    n_opts = len(options or {})
    if answer_format == "multi":
        parts = [p for p in re.split(r"[,&]|\band\b", raw, flags=re.IGNORECASE) if p.strip()]
        out = [_clean_single_token(p, n_opts) for p in parts]
        return [x for x in out if x]

    tok = _clean_single_token(raw, n_opts)
    return [tok] if tok else []


@dataclass
class QAIssue:
    severity: str  # "ERROR" or "WARNING"
    item_id: str
    message: str


def _check_latex_text(text: str, field_name: str, item_id: str) -> list[QAIssue]:
    """Check for unbalanced $, unbalanced {}, \\left/\\right, and unknown LaTeX commands."""
    issues: list[QAIssue] = []

    # Check unescaped $ count; treat a trailing/lone $ immediately followed by a digit as currency
    dollar_positions = [m.start() for m in re.finditer(r"(?<!\\)\$", text)]
    if len(dollar_positions) % 2 != 0:
        last_pos = dollar_positions[-1]
        is_currency = (last_pos + 1 < len(text)) and text[last_pos + 1].isdigit()
        if is_currency:
            # Strip that trailing currency $ before extracting paired $...$ math blocks
            text = text[:last_pos] + text[last_pos + 1 :]
        else:
            issues.append(
                QAIssue("ERROR", item_id, f"Unbalanced '$' delimiter in {field_name}.")
            )

    # Check balanced curly braces, \left/\right, and LaTeX command whitelist inside $...$ blocks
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

        # Unbalanced \left / \right
        n_left = len(re.findall(r"\\left\b", expr))
        n_right = len(re.findall(r"\\right\b", expr))
        if n_left != n_right:
            issues.append(
                QAIssue(
                    "ERROR",
                    item_id,
                    f"Unbalanced \\left/\\right in LaTeX ({field_name}): ${expr}$",
                )
            )

        # Unknown LaTeX commands (WARNING)
        for cmd in re.findall(r"\\([A-Za-z]+)", expr):
            if cmd not in _LATEX_WHITELIST:
                issues.append(
                    QAIssue(
                        "WARNING",
                        item_id,
                        f"Unknown LaTeX command '\\{cmd}' in {field_name}: ${expr}$",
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

            # 4. Options & empty/missing option text (integer questions need no options)
            fmt = infer_answer_format(item)
            if fmt != "integer" and not item.options:
                issues.append(QAIssue("ERROR", item.item_id, "Question has no options."))
            elif item.options:
                for key, val in item.options.items():
                    if not val or not val.strip():
                        issues.append(
                            QAIssue("ERROR", item.item_id, f"Empty text for option {key}.")
                        )
                    else:
                        issues.extend(_check_latex_text(val, f"option {key}", item.item_id))

                # Flag duplicate option texts within one question (after canonicalisation)
                canon_groups: dict[str, list[str]] = {}
                for key in sorted(item.options.keys()):
                    val = item.options[key]
                    if val and val.strip():
                        cval = _canon_option_text(val)
                        canon_groups.setdefault(cval, []).append(key)
                for cval, keys in canon_groups.items():
                    if len(keys) > 1:
                        issues.append(
                            QAIssue(
                                "WARNING",
                                item.item_id,
                                f"Duplicate option text for options {keys}: '{cval}'.",
                            )
                        )

                # Also flag if an intermediate option label (e.g. C when D is present) has no text
                present = sorted(item.options.keys())
                if present:
                    max_idx = ["A", "B", "C", "D"].index(present[-1]) if present[-1] in ["A", "B", "C", "D"] else -1
                    for expected_lbl in ["A", "B", "C", "D"][: max_idx + 1]:
                        if expected_lbl not in item.options:
                            issues.append(
                                QAIssue("ERROR", item.item_id, f"Option {expected_lbl} has no text.")
                            )

            # 5. Answer check by format
            ans_src = (
                item.raw_answer
                if (item.raw_answer and item.raw_answer.strip())
                else item.correct_answer
            )
            if fmt == "integer":
                if not normalise_answer(ans_src, item.options, "integer"):
                    issues.append(
                        QAIssue("ERROR", item.item_id, "Integer question is missing a numeric answer.")
                    )
            else:
                labels = normalise_answer(ans_src, item.options, fmt)
                if not labels:
                    issues.append(
                        QAIssue("ERROR", item.item_id, "Question is missing correct_answer.")
                    )
                else:
                    for lbl in labels:
                        if not item.options or lbl not in item.options:
                            issues.append(
                                QAIssue(
                                    "ERROR",
                                    item.item_id,
                                    f"correct_answer '{lbl}' is not in options {list((item.options or {}).keys())}.",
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

    # Optional near-duplicate detection (skipped cleanly if sentence-transformers missing)
    dup_pairs, dup_available = find_duplicates(chapter)
    if dup_available:
        lines.extend(["", "## Possible Duplicates", ""])
        if not dup_pairs:
            lines.append("No near-duplicate question pairs detected.")
        else:
            true_dups = [p for p in dup_pairs if p.kind == "duplicate"]
            diff_nums = [p for p in dup_pairs if p.kind == "same-wording-different-numbers"]
            if true_dups:
                lines.append("### True Duplicates")
                for p in true_dups:
                    lines.append(
                        f"- `{p.item_a}` & `{p.item_b}` — similarity `{p.similarity:.2f}` (`{p.kind}`)"
                    )
                lines.append("")
            if diff_nums:
                lines.append("### Same Wording, Different Numbers")
                for p in diff_nums:
                    lines.append(
                        f"- `{p.item_a}` & `{p.item_b}` — similarity `{p.similarity:.2f}` (`{p.kind}`)"
                    )
                lines.append("")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(
        f"[qa] Found {len(issues)} issues "
        f"({counts.get('ERROR', 0)} errors, {counts.get('WARNING', 0)} warnings) -> {report_path}"
    )
    return issues
