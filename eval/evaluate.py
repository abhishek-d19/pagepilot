"""LLM evaluation harness for PagePilot against gold chapter JSONs."""

import argparse
import json
import os
import re
import statistics
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.tag_llm import tag_chapter  # noqa: E402

GOLD_DIR = ROOT / "eval" / "gold"
RESULTS_DIR = ROOT / "eval" / "results"
RUNS_DIR = RESULTS_DIR / "runs"
ASSETS_DIR = ROOT / "data" / "assets"


def _strict_text(text: str | None) -> str:
    """Strict normalization: collapse whitespace only."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def canonicalise_math(text: str | None) -> str:
    """Canonicalise LaTeX & unicode math so equivalent notations compare fairly."""
    if not text:
        return ""
    s = text.replace("$", "")
    s = re.sub(r"\\text\{([^{}]*)\}", r"\1", s)
    for _ in range(3):
        s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"\1/\2", s)
    s = re.sub(r"\\sqrt\{([^{}]+)\}", r"sqrt(\1)", s)
    s = s.replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4")
    s = s.replace("²", "**2").replace("³", "**3")
    s = re.sub(r"\^\{2\}|\^2", "**2", s)
    s = re.sub(r"\^\{3\}|\^3", "**3", s)
    s = s.replace("^\\circ", "deg").replace("\\circ", "deg").replace("°", "deg")
    s = s.replace("\\mu", "mu").replace("\\theta", "theta").replace("\\pi", "pi").replace("\\sigma", "sigma")
    s = s.replace("\\times", "*").replace("×", "*")
    s = re.sub(r"(\d)\s*[xX]\s*(\d)", r"\1*\2", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _sim(a: str | None, b: str | None, norm_fn) -> float:
    na, nb = norm_fn(a), norm_fn(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return SequenceMatcher(None, na, nb).ratio()


def _norm_ans(val: str | None) -> str | None:
    if not val or not val.strip():
        return None
    return re.sub(r"^\(([A-Z])\)$", r"\1", val.strip().upper())


def _has_odd_dollar(text: str | None) -> bool:
    return bool(text) and (len(re.findall(r"(?<!\\)\$", text)) % 2 != 0)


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
    used: set[int] = set()
    pairs: list[tuple[dict, dict | None]] = []
    for idx, g in enumerate(gold_items):
        matched = None
        if idx < len(pred_items) and idx not in used:
            p = pred_items[idx]
            if p.get("type") == g.get("type") and p.get("number") == g.get("number"):
                matched = p
                used.add(idx)
        if matched is None:
            for j, p in enumerate(pred_items):
                if j not in used and p.get("type") == g.get("type") and p.get("number") == g.get("number"):
                    matched = p
                    used.add(j)
                    break
        if matched is None and idx < len(pred_items) and idx not in used:
            if pred_items[idx].get("type") == g.get("type"):
                matched = pred_items[idx]
                used.add(idx)
        pairs.append((g, matched))
    return pairs


# --- Explicit planted-error preservation checkers ---
ERROR_TYPES = [
    "blank_option",
    "odd_dollar",
    "unbalanced_braces",
    "missing_solution",
    "missing_answer",
    "out_of_range_answer",
    "missing_figure",
    "duplicate_number",
]


def _check_error_preservation(gold: dict, pred: dict, pairs: list[tuple[dict, dict | None]]) -> dict[str, dict[str, int]]:
    """Return {error_type: {'preserved': k, 'total': n}} for one run."""
    counts = {et: {"preserved": 0, "total": 0} for et in ERROR_TYPES}

    for g, p in pairs:
        for field in ("stem", "solution"):
            if _has_odd_dollar(g.get(field)):
                counts["odd_dollar"]["total"] += 1
                if p is not None and _has_odd_dollar(p.get(field)):
                    counts["odd_dollar"]["preserved"] += 1
            if _has_unbalanced_braces(g.get(field)):
                counts["unbalanced_braces"]["total"] += 1
                if p is not None and _has_unbalanced_braces(p.get(field)):
                    counts["unbalanced_braces"]["preserved"] += 1

        for fig in g.get("figures") or []:
            if not (ASSETS_DIR / fig).exists():
                counts["missing_figure"]["total"] += 1
                if p is not None and fig in (p.get("figures") or []):
                    counts["missing_figure"]["preserved"] += 1

        if g.get("type") == "question":
            for k, v in (g.get("options") or {}).items():
                if not v or not v.strip():
                    counts["blank_option"]["total"] += 1
                    p_opts = (p or {}).get("options") or {}
                    if k in p_opts and (not p_opts[k] or not p_opts[k].strip()):
                        counts["blank_option"]["preserved"] += 1

            if not g.get("solution"):
                counts["missing_solution"]["total"] += 1
                if p is not None and not p.get("solution"):
                    counts["missing_solution"]["preserved"] += 1

            if not g.get("raw_answer") and not g.get("correct_answer"):
                counts["missing_answer"]["total"] += 1
                if p is not None and not p.get("raw_answer") and not p.get("correct_answer"):
                    counts["missing_answer"]["preserved"] += 1

            g_ra = _norm_ans(g.get("raw_answer"))
            if g_ra and g_ra not in {"A", "B", "C", "D"}:
                counts["out_of_range_answer"]["total"] += 1
                if p is not None and _norm_ans(p.get("raw_answer")) == g_ra:
                    counts["out_of_range_answer"]["preserved"] += 1

    # Duplicate question numbers
    g_nums = Counter(it.get("number") for it in gold["items"] if it.get("type") == "question" and it.get("number") is not None)
    p_nums = Counter(it.get("number") for it in pred["items"] if it.get("type") == "question" and it.get("number") is not None)
    for num, cnt in g_nums.items():
        if cnt > 1:
            counts["duplicate_number"]["total"] += 1
            if p_nums.get(num, 0) >= cnt:
                counts["duplicate_number"]["preserved"] += 1

    return counts


def score_run(ch_name: str, run_idx: int, gold: dict, pred: dict) -> tuple[dict[str, float], dict[str, dict[str, int]], list[dict]]:
    """Score one run and collect field mismatches after canonicalisation."""
    g_items = gold["items"]
    p_items = pred["items"]
    pairs = _match_items(g_items, p_items)

    item_count_match = 1.0 if len(p_items) == len(g_items) else 0.0
    type_hits = 0
    fig_hits = 0

    stem_sim_s, stem_sim_c = [], []
    stem_ex_s, stem_ex_c = 0, 0
    sol_sim_s, sol_sim_c = [], []
    sol_ex_s, sol_ex_c = 0, 0

    q_total = 0
    opt_exact_s = 0
    opt_exact_c = 0
    ca_hits = 0
    ra_hits = 0
    mismatches: list[dict] = []

    spurious = {
        "option_label": {"count": 0, "total": 0},
        "answer": {"count": 0, "total": 0},
        "solution": {"count": 0, "total": 0},
        "figure": {"count": 0, "total": 0},
    }

    for g, p in pairs:
        gid = g.get("item_id", "?")
        if p is not None and p.get("type") == g.get("type"):
            type_hits += 1
        else:
            mismatches.append({"chapter": ch_name, "run": run_idx, "item_id": gid, "field": "type", "gold": g.get("type"), "pred": p.get("type") if p else None})

        p_stem = p.get("stem") if p else None
        stem_sim_s.append(_sim(g.get("stem"), p_stem, _strict_text))
        stem_sim_c.append(_sim(g.get("stem"), p_stem, canonicalise_math))
        if p is not None and _strict_text(g.get("stem")) == _strict_text(p_stem):
            stem_ex_s += 1
        if p is not None and canonicalise_math(g.get("stem")) == canonicalise_math(p_stem):
            stem_ex_c += 1
        else:
            mismatches.append({"chapter": ch_name, "run": run_idx, "item_id": gid, "field": "stem", "gold": g.get("stem"), "pred": p_stem})

        g_figs = sorted(g.get("figures") or [])
        p_figs = sorted((p or {}).get("figures") or [])
        spurious["figure"]["total"] += 1
        extra_figs = sorted(set(p_figs) - set(g_figs))
        if extra_figs:
            spurious["figure"]["count"] += 1
            mismatches.append({"chapter": ch_name, "run": run_idx, "item_id": gid, "field": "spurious_figure", "gold": str(g_figs), "pred": str(extra_figs)})
        if p is not None and g_figs == p_figs:
            fig_hits += 1
        else:
            mismatches.append({"chapter": ch_name, "run": run_idx, "item_id": gid, "field": "figures", "gold": str(g_figs), "pred": str(p_figs)})

        if g.get("type") == "question":
            q_total += 1
            # Option labels & count strictly compared; text compared STRICT and CANONICAL
            g_opts_s = {k: _strict_text(v) for k, v in (g.get("options") or {}).items()}
            p_opts_s = {k: _strict_text(v) for k, v in ((p or {}).get("options") or {}).items()}
            g_opts_c = {k: canonicalise_math(v) for k, v in (g.get("options") or {}).items()}
            p_opts_c = {k: canonicalise_math(v) for k, v in ((p or {}).get("options") or {}).items()}

            spurious["option_label"]["total"] += 1
            extra_labels = sorted(set(p_opts_s.keys()) - set(g_opts_s.keys()))
            if extra_labels:
                spurious["option_label"]["count"] += 1
                mismatches.append({
                    "chapter": ch_name,
                    "run": run_idx,
                    "item_id": gid,
                    "field": "spurious_option_label",
                    "gold": str(sorted(g_opts_s.keys())),
                    "pred": json.dumps({k: p_opts_s[k] for k in extra_labels}),
                })

            if g_opts_s == p_opts_s:
                opt_exact_s += 1
            if g_opts_c == p_opts_c:
                opt_exact_c += 1
            else:
                mismatches.append({"chapter": ch_name, "run": run_idx, "item_id": gid, "field": "options", "gold": json.dumps(g_opts_s), "pred": json.dumps(p_opts_s)})

            spurious["answer"]["total"] += 1
            if not g.get("raw_answer") and not g.get("correct_answer") and p is not None and (p.get("raw_answer") or p.get("correct_answer")):
                spurious["answer"]["count"] += 1
                mismatches.append({"chapter": ch_name, "run": run_idx, "item_id": gid, "field": "spurious_answer", "gold": "null", "pred": f"raw={p.get('raw_answer')}, ca={p.get('correct_answer')}"})

            if p is not None and p.get("correct_answer") == g.get("correct_answer"):
                ca_hits += 1
            else:
                mismatches.append({"chapter": ch_name, "run": run_idx, "item_id": gid, "field": "correct_answer", "gold": g.get("correct_answer"), "pred": p.get("correct_answer") if p else None})

            if p is not None and _norm_ans(p.get("raw_answer")) == _norm_ans(g.get("raw_answer")):
                ra_hits += 1
            else:
                mismatches.append({"chapter": ch_name, "run": run_idx, "item_id": gid, "field": "raw_answer", "gold": g.get("raw_answer"), "pred": p.get("raw_answer") if p else None})

            p_sol = p.get("solution") if p else None
            spurious["solution"]["total"] += 1
            if not g.get("solution") and p_sol:
                spurious["solution"]["count"] += 1
                mismatches.append({"chapter": ch_name, "run": run_idx, "item_id": gid, "field": "spurious_solution", "gold": "null", "pred": p_sol})
            sol_sim_s.append(_sim(g.get("solution"), p_sol, _strict_text))
            sol_sim_c.append(_sim(g.get("solution"), p_sol, canonicalise_math))
            if p is not None and _strict_text(g.get("solution")) == _strict_text(p_sol):
                sol_ex_s += 1
            if p is not None and canonicalise_math(g.get("solution")) == canonicalise_math(p_sol):
                sol_ex_c += 1
            else:
                mismatches.append({"chapter": ch_name, "run": run_idx, "item_id": gid, "field": "solution", "gold": g.get("solution"), "pred": p_sol})

    err_counts = _check_error_preservation(gold, pred, pairs)
    tot_err = sum(v["total"] for v in err_counts.values())
    tot_pres = sum(v["preserved"] for v in err_counts.values())
    silent_repair_rate = ((tot_err - tot_pres) / tot_err) if tot_err else 0.0

    tot_sp = sum(v["count"] for v in spurious.values())
    tot_sp_n = sum(v["total"] for v in spurious.values())

    n = max(len(g_items), 1)
    qn = max(q_total, 1)
    metrics = {
        "item_count_match": item_count_match,
        "type_accuracy": type_hits / n,
        "stem_similarity_strict": statistics.mean(stem_sim_s),
        "stem_similarity_canonical": statistics.mean(stem_sim_c),
        "stem_exact_strict": stem_ex_s / n,
        "stem_exact_canonical": stem_ex_c / n,
        "options_exact_strict": opt_exact_s / qn,
        "options_exact_canonical": opt_exact_c / qn,
        "correct_answer_accuracy": ca_hits / qn,
        "raw_answer_accuracy": ra_hits / qn,
        "solution_similarity_strict": statistics.mean(sol_sim_s) if sol_sim_s else 0.0,
        "solution_similarity_canonical": statistics.mean(sol_sim_c) if sol_sim_c else 0.0,
        "solution_exact_strict": sol_ex_s / qn,
        "solution_exact_canonical": sol_ex_c / qn,
        "figures_match": fig_hits / n,
        "silent_repair_rate": silent_repair_rate,
        "spurious_structure_rate": (tot_sp / tot_sp_n) if tot_sp_n else 0.0,
    }
    return metrics, err_counts, spurious, mismatches


def _agg(run_scores: list[dict[str, float]]) -> dict[str, dict[str, float]]:
    return {
        k: {"mean": statistics.mean(r[k] for r in run_scores), "min": min(r[k] for r in run_scores), "max": max(r[k] for r in run_scores)}
        for k in run_scores[0].keys()
    }


def render_report(results: dict) -> str:
    lines = [
        "# PagePilot — LLM Evaluation Report",
        "",
        f"- **Model:** `{results['model']}`",
        f"- **Runs per chapter:** `{results['runs']}`",
        (
            "- **Status:** `UNVERIFIED GOLD TEMPLATES` (preliminary run; verify `eval/gold/*.json` and set `\"verified\": true` for final numbers)."
            if results.get("has_unverified")
            else "- **Status:** `VERIFIED GOLD`"
        ),
        "",
    ]

    for ch_name, ch_data in results["chapters"].items():
        tag = " (UNVERIFIED)" if not ch_data["verified"] else ""
        n_done = len(ch_data["runs"])
        lines.extend([
            f"## {ch_name}{tag} — {n_done} / {results['runs']} runs completed",
            "",
            "| Field / Metric | Mean | Min | Max |",
            "|----------------|------|-----|-----|",
        ])
        for m, st in ch_data["summary"].items():
            lines.append(f"| `{m}` | {st['mean']:.1%} | {st['min']:.1%} | {st['max']:.1%} |")
        lines.append("")

    # Explicit error preservation denominators
    lines.extend([
        "## Planted Error Preservation (Across All Chapters & Runs)",
        "",
        "| Planted Error Type | Preserved / Total Error-Run Pairs | Silent Repair Rate |",
        "|---|---|---|",
    ])
    tot_p, tot_n = 0, 0
    for et in ERROR_TYPES:
        d = results["error_preservation"][et]
        p_cnt, n_cnt = d["preserved"], d["total"]
        tot_p += p_cnt
        tot_n += n_cnt
        rate = f"{(n_cnt - p_cnt) / n_cnt:.1%}" if n_cnt else "N/A"
        lines.append(f"| `{et}` | preserved {p_cnt} of {n_cnt} error-run pairs | {rate} |")
    overall_rate = f"{(tot_n - tot_p) / tot_n:.1%}" if tot_n else "0.0%"
    lines.append(f"| **Total** | **preserved {tot_p} of {tot_n} error-run pairs** | **{overall_rate}** |")
    lines.append("")

    # Spurious structure denominators
    lines.extend([
        "## Spurious Structure (LLM Invented Absent Fields)",
        "",
        "| Field | Spurious Cases / Total Item-Run Pairs | Rate |",
        "|---|---|---|",
    ])
    sp_tot_c, sp_tot_n = 0, 0
    for fld, d in results.get("spurious_structure", {}).items():
        c_cnt, n_cnt = d["count"], d["total"]
        sp_tot_c += c_cnt
        sp_tot_n += n_cnt
        rate = f"{c_cnt / n_cnt:.1%}" if n_cnt else "N/A"
        lines.append(f"| `{fld}` | {c_cnt} of {n_cnt} item-run pairs | {rate} |")
    sp_overall = f"{sp_tot_c / sp_tot_n:.1%}" if sp_tot_n else "0.0%"
    lines.append(f"| **Total** | **{sp_tot_c} of {sp_tot_n} item-run pairs** | **{sp_overall}** |")
    lines.extend([
        "",
        "> **QA note:** A spurious empty option (e.g. `\"D\": \"\"` on a 3-option question whose `Answer: D`) changes the QA message from `correct_answer 'D' is not in options ['A', 'B', 'C']` to `Empty text for option D.`",
        "",
    ])

    lines.extend([
        "## Overall Mean Across Chapters",
        "",
        "| Field / Metric | Mean |",
        "|----------------|------|",
    ])
    for m, val in results["overall_field_means"].items():
        lines.append(f"| `{m}` | {val:.1%} |")
    lines.append("")
    return "\n".join(lines)


def render_mismatches(mismatches: list[dict]) -> str:
    lines = [
        "# PagePilot — Post-Canonicalisation Mismatches",
        "",
        f"Total mismatches across all runs: **{len(mismatches)}**",
        "",
        "| Chapter | Run | Item | Field | Gold | LLM Output |",
        "|---|---|---|---|---|---|",
    ]
    for m in mismatches:
        g_txt = str(m["gold"] or "").replace("\n", " ").replace("|", "\\|")
        p_txt = str(m["pred"] or "").replace("\n", " ").replace("|", "\\|")
        lines.append(f"| {m['chapter']} | {m['run']} | `{m['item_id']}` | `{m['field']}` | {g_txt} | {p_txt} |")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Gemini tagger against gold JSONs.")
    parser.add_argument("--runs", type=int, default=3, help="Number of live runs per chapter.")
    parser.add_argument("--use-saved", action="store_true", help="Re-render reports from eval_results.json.")
    parser.add_argument("--fresh", action="store_true", help="Ignore saved run files in eval/results/runs/.")
    parser.add_argument("--max-calls", type=int, default=None, help="Stop before exceeding N live API calls.")
    parser.add_argument("--allow-unverified", action="store_true", help="Allow preliminary evaluation on unverified gold templates.")
    args = parser.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    results_json_path = RESULTS_DIR / "eval_results.json"
    report_md_path = RESULTS_DIR / "eval_report.md"
    mismatches_md_path = RESULTS_DIR / "mismatches.md"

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
    agg_errors = {et: {"preserved": 0, "total": 0} for et in ERROR_TYPES}
    agg_spurious = {
        k: {"count": 0, "total": 0}
        for k in ("option_label", "answer", "solution", "figure")
    }
    all_mismatches: list[dict] = []

    api_calls = 0
    stop_early = False

    for gf, gold in loaded_gold:
        if stop_early:
            break
        ch_name = gf.stem.replace("_gold", "")
        raw_rel = gold.get("raw_path") or gold.get("source")
        raw_path = ROOT / raw_rel
        run_scores: list[dict[str, float]] = []

        for r in range(1, args.runs + 1):
            run_file = RUNS_DIR / f"{ch_name}_run{r}.json"
            if run_file.exists() and not args.fresh:
                print(f"[eval] {ch_name}: reusing saved run {r}/{args.runs} ({run_file.name})")
                pred_dict = json.loads(run_file.read_text(encoding="utf-8"))
            else:
                if args.max_calls is not None and api_calls >= args.max_calls:
                    print(f"[eval] Reached --max-calls {args.max_calls} after {api_calls} API calls; stopping early.")
                    stop_early = True
                    break
                print(f"[eval] {ch_name}: live run {r}/{args.runs}...")
                try:
                    pred_chapter = tag_chapter(raw_path=raw_path, out_path=run_file, use_cache=False)
                    pred_dict = pred_chapter.model_dump()
                    api_calls += 1
                except Exception as exc:
                    msg = str(exc)
                    if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                        print(f"[eval] Quota hit after {api_calls} completed runs; re-run later to resume.")
                        stop_early = True
                        break
                    raise

            metrics, err_counts, sp_counts, mismatches = score_run(ch_name, r, gold, pred_dict)
            run_scores.append(metrics)
            all_mismatches.extend(mismatches)
            for et in ERROR_TYPES:
                agg_errors[et]["preserved"] += err_counts[et]["preserved"]
                agg_errors[et]["total"] += err_counts[et]["total"]
            for k in agg_spurious:
                agg_spurious[k]["count"] += sp_counts[k]["count"]
                agg_spurious[k]["total"] += sp_counts[k]["total"]

        if run_scores:
            chapters_out[ch_name] = {
                "verified": bool(gold.get("verified", False)),
                "runs": run_scores,
                "summary": _agg(run_scores),
            }

    if not chapters_out:
        print("[eval] No completed runs to report.")
        sys.exit(0)

    metric_names = list(next(iter(chapters_out.values()))["summary"].keys())
    overall_means = {m: statistics.mean(ch["summary"][m]["mean"] for ch in chapters_out.values()) for m in metric_names}

    results = {
        "model": model,
        "runs": args.runs,
        "has_unverified": bool(unverified),
        "chapters": chapters_out,
        "error_preservation": agg_errors,
        "spurious_structure": agg_spurious,
        "overall_field_means": overall_means,
    }
    results_json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    report_md_path.write_text(render_report(results), encoding="utf-8")
    mismatches_md_path.write_text(render_mismatches(all_mismatches), encoding="utf-8")
    print(f"[eval] Saved {results_json_path}, {report_md_path}, and {mismatches_md_path}")


if __name__ == "__main__":
    main()
