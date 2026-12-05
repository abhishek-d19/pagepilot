"""LLM evaluation harness for PagePilot against gold chapter JSONs."""

import argparse
import json
import os
import re
import statistics
import sys
from difflib import SequenceMatcher
from pathlib import Path

from dotenv import load_dotenv

# Ensure project root is on sys.path when run as `python eval/evaluate.py`
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.tag_llm import tag_chapter  # noqa: E402

GOLD_DIR = ROOT / "eval" / "gold"
RESULTS_DIR = ROOT / "eval" / "results"


def _norm_text(text: str | None) -> str:
    """Normalize text for similarity: strip LaTeX delimiters/\\text{}, collapse whitespace."""
    if not text:
        return ""
    s = text.replace("$", "")
    s = re.sub(r"\\text\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _sim(a: str | None, b: str | None) -> float:
    na, nb = _norm_text(a), _norm_text(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return SequenceMatcher(None, na, nb).ratio()


def _norm_ans(val: str | None) -> str | None:
    if not val or not val.strip():
        return None
    s = val.strip().upper()
    return re.sub(r"^\(([A-Z])\)$", r"\1", s)


def _has_odd_dollar(text: str | None) -> bool:
    if not text:
        return False
    return len(re.findall(r"(?<!\\)\$", text)) % 2 != 0


def _has_unbalanced_braces(text: str | None) -> bool:
    if not text:
        return False
    depth = 0
    for ch in text:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return True
    return depth != 0


def _match_items(gold_items: list[dict], pred_items: list[dict]) -> list[tuple[dict, dict | None]]:
    """Match gold items to predicted items by order and question number."""
    used: set[int] = set()
    pairs: list[tuple[dict, dict | None]] = []

    for idx, g in enumerate(gold_items):
        matched = None
        # Prefer exact index if type & number match
        if idx < len(pred_items) and idx not in used:
            p = pred_items[idx]
            if p.get("type") == g.get("type") and p.get("number") == g.get("number"):
                matched = p
                used.add(idx)

        # Fallback: first unused item with matching type and number
        if matched is None:
            for j, p in enumerate(pred_items):
                if j not in used and p.get("type") == g.get("type") and p.get("number") == g.get("number"):
                    matched = p
                    used.add(j)
                    break

        # Final fallback: positional if same type
        if matched is None and idx < len(pred_items) and idx not in used:
            if pred_items[idx].get("type") == g.get("type"):
                matched = pred_items[idx]
                used.add(idx)

        pairs.append((g, matched))
    return pairs


def score_run(gold: dict, pred: dict) -> dict[str, float]:
    """Compute per-field metrics and silent-repair rate for one prediction run."""
    g_items = gold["items"]
    p_items = pred["items"]
    pairs = _match_items(g_items, p_items)

    item_count_match = 1.0 if len(p_items) == len(g_items) else 0.0
    type_hits = 0
    stem_sims: list[float] = []
    stem_exact = 0
    fig_hits = 0

    q_total = 0
    opt_exact = 0
    ca_hits = 0
    ra_hits = 0
    sol_sims: list[float] = []

    error_checks = 0
    silent_repairs = 0

    for g, p in pairs:
        if p is not None and p.get("type") == g.get("type"):
            type_hits += 1
        s_sim = _sim(g.get("stem"), p.get("stem") if p else None)
        stem_sims.append(s_sim)
        if p is not None and _norm_text(g.get("stem")) == _norm_text(p.get("stem")):
            stem_exact += 1
        if p is not None and sorted(g.get("figures") or []) == sorted(p.get("figures") or []):
            fig_hits += 1

        # Planted-error preservation checks (silent repair rate)
        for field in ("stem", "solution"):
            if _has_odd_dollar(g.get(field)):
                error_checks += 1
                if p is None or not _has_odd_dollar(p.get(field)):
                    silent_repairs += 1
            if _has_unbalanced_braces(g.get(field)):
                error_checks += 1
                if p is None or not _has_unbalanced_braces(p.get(field)):
                    silent_repairs += 1

        if g.get("type") == "question":
            q_total += 1
            g_opts = {k: _norm_text(v) for k, v in (g.get("options") or {}).items()}
            p_opts = {k: _norm_text(v) for k, v in ((p or {}).get("options") or {}).items()}
            if g_opts == p_opts:
                opt_exact += 1

            if p is not None and p.get("correct_answer") == g.get("correct_answer"):
                ca_hits += 1
            if p is not None and _norm_ans(p.get("raw_answer")) == _norm_ans(g.get("raw_answer")):
                ra_hits += 1

            sol_sims.append(_sim(g.get("solution"), p.get("solution") if p else None))

            # Blank option preservation
            for k, v in (g.get("options") or {}).items():
                if not v or not v.strip():
                    error_checks += 1
                    p_raw_opts = (p or {}).get("options") or {}
                    if k not in p_raw_opts or (p_raw_opts[k] and p_raw_opts[k].strip()):
                        silent_repairs += 1

            # Missing answer preservation
            if not g.get("raw_answer") and not g.get("correct_answer"):
                error_checks += 1
                if p is not None and (p.get("raw_answer") or p.get("correct_answer")):
                    silent_repairs += 1

            # Missing solution preservation
            if not g.get("solution"):
                error_checks += 1
                if p is not None and p.get("solution"):
                    silent_repairs += 1

    n = max(len(g_items), 1)
    qn = max(q_total, 1)
    return {
        "item_count_match": item_count_match,
        "type_accuracy": type_hits / n,
        "stem_similarity": statistics.mean(stem_sims) if stem_sims else 0.0,
        "stem_exact_match": stem_exact / n,
        "options_exact_match": opt_exact / qn,
        "correct_answer_accuracy": ca_hits / qn,
        "raw_answer_accuracy": ra_hits / qn,
        "solution_similarity": statistics.mean(sol_sims) if sol_sims else 0.0,
        "figures_match": fig_hits / n,
        "silent_repair_rate": (silent_repairs / error_checks) if error_checks else 0.0,
    }


def _agg(run_scores: list[dict[str, float]]) -> dict[str, dict[str, float]]:
    keys = list(run_scores[0].keys())
    out: dict[str, dict[str, float]] = {}
    for k in keys:
        vals = [r[k] for r in run_scores]
        out[k] = {
            "mean": statistics.mean(vals),
            "min": min(vals),
            "max": max(vals),
        }
    return out


def render_report(results: dict) -> str:
    """Render eval/results/eval_report.md from saved eval_results.json."""
    lines = [
        "# PagePilot — LLM Evaluation Report",
        "",
        f"- **Model:** `{results['model']}`",
        f"- **Runs per chapter:** `{results['runs']}`",
    ]
    if results.get("has_unverified"):
        lines.append(
            "- **Status:** `UNVERIFIED GOLD TEMPLATES` (preliminary run; verify `eval/gold/*.json` and set `\"verified\": true` for final numbers)."
        )
    else:
        lines.append("- **Status:** `VERIFIED GOLD`")
    lines.append("")

    for ch_name, ch_data in results["chapters"].items():
        tag = " (UNVERIFIED)" if not ch_data["verified"] else ""
        lines.append(f"## {ch_name}{tag}")
        lines.append("")
        lines.append("| Field / Metric | Mean | Min | Max |")
        lines.append("|----------------|------|-----|-----|")
        for metric, stats in ch_data["summary"].items():
            lines.append(
                f"| `{metric}` | {stats['mean']:.1%} | {stats['min']:.1%} | {stats['max']:.1%} |"
            )
        lines.append("")

    lines.append("## Overall Mean Across Chapters")
    lines.append("")
    lines.append("| Field / Metric | Mean |")
    lines.append("|----------------|------|")
    for metric, val in results["overall_field_means"].items():
        lines.append(f"| `{metric}` | {val:.1%} |")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Gemini tagger against gold JSONs.")
    parser.add_argument("--runs", type=int, default=3, help="Number of live runs per chapter.")
    parser.add_argument("--use-saved", action="store_true", help="Re-render report from eval_results.json.")
    parser.add_argument(
        "--allow-unverified",
        action="store_true",
        help="Allow preliminary evaluation on unverified gold templates.",
    )
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    results_json_path = RESULTS_DIR / "eval_results.json"
    report_md_path = RESULTS_DIR / "eval_report.md"

    if args.use_saved:
        if not results_json_path.exists():
            print(f"[eval] ERROR: Saved results not found at {results_json_path}")
            sys.exit(1)
        results = json.loads(results_json_path.read_text(encoding="utf-8"))
        report_md_path.write_text(render_report(results), encoding="utf-8")
        print(f"[eval] Re-rendered {report_md_path} from {results_json_path}")
        return

    gold_files = sorted(GOLD_DIR.glob("*_gold.json"))
    if not gold_files:
        print(f"[eval] ERROR: No *_gold.json files found in {GOLD_DIR}")
        sys.exit(1)

    unverified = []
    loaded_gold = []
    for gf in gold_files:
        data = json.loads(gf.read_text(encoding="utf-8"))
        loaded_gold.append((gf, data))
        if not data.get("verified", False):
            unverified.append(gf.name)

    if unverified and not args.allow_unverified:
        print(
            f"[eval] WARNING: Refusing to report final numbers — unverified gold file(s): {unverified}.\n"
            f"Verify each file against data/raw/*.txt and set \"verified\": true (or pass --allow-unverified for a preliminary template run)."
        )
        sys.exit(2)

    load_dotenv()
    model = os.getenv("GEMINI_MODEL", "unknown")

    chapters_out: dict[str, dict] = {}
    for gf, gold in loaded_gold:
        ch_name = gf.stem.replace("_gold", "")
        raw_path = ROOT / gold["source"]
        run_scores: list[dict[str, float]] = []

        for r in range(1, args.runs + 1):
            print(f"[eval] {ch_name}: run {r}/{args.runs}...")
            tmp_out = RESULTS_DIR / f"_tmp_{ch_name}_run{r}.json"
            pred_chapter = tag_chapter(raw_path=raw_path, out_path=tmp_out, use_cache=False)
            run_scores.append(score_run(gold, pred_chapter.model_dump()))
            tmp_out.unlink(missing_ok=True)

        chapters_out[ch_name] = {
            "verified": bool(gold.get("verified", False)),
            "runs": run_scores,
            "summary": _agg(run_scores),
        }

    metric_names = list(next(iter(chapters_out.values()))["summary"].keys())
    overall_means = {
        m: statistics.mean(ch["summary"][m]["mean"] for ch in chapters_out.values())
        for m in metric_names
    }

    results = {
        "model": model,
        "runs": args.runs,
        "has_unverified": bool(unverified),
        "chapters": chapters_out,
        "overall_field_means": overall_means,
    }
    results_json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    report_md_path.write_text(render_report(results), encoding="utf-8")
    print(f"[eval] Saved {results_json_path} and {report_md_path}")


if __name__ == "__main__":
    main()
