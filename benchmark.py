"""Benchmark PagePilot pipeline (cached & live) against an estimated manual baseline."""

import os
import time
from pathlib import Path
from dotenv import load_dotenv

from src.preview import generate_preview
from src.qa import run_qa
from src.tag_llm import tag_chapter
from src.to_xml import export_xml


def _run_once(use_cache: bool) -> tuple[float, int, int]:
    """Run the full pipeline once and return (elapsed_seconds, item_count, issue_count)."""
    start = time.perf_counter()
    chapter = tag_chapter(
        raw_path=Path("data/raw/chapter_raw.txt"),
        out_path=Path("data/tagged/chapter.json"),
        use_cache=use_cache,
    )
    issues = run_qa(
        chapter,
        assets_dir=Path("data/assets"),
        report_path=Path("reports/qa_report.md"),
    )
    export_xml(chapter, out_path=Path("data/xml/chapter.xml"))
    generate_preview(chapter, issues=issues, out_path=Path("output/preview.html"))
    elapsed = time.perf_counter() - start
    return elapsed, len(chapter.items), len(issues)


def main() -> None:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    has_key = bool(api_key and api_key != "your_gemini_api_key_here")

    # 1. Cache mode benchmark
    cache_sec, item_count, issue_count = _run_once(use_cache=True)

    # 2. Live mode benchmark (only if API key is configured)
    live_sec = None
    if has_key:
        live_sec, item_count, issue_count = _run_once(use_cache=False)

    # Estimated manual baseline (clearly labelled assumption: 50 min for 10 items)
    manual_est_minutes = 50.0
    manual_est_seconds = manual_est_minutes * 60.0

    lines = [
        "# PagePilot — Time-Saved Benchmark",
        "",
        f"Measured on `{item_count}` items (`{issue_count}` QA issues detected).",
        "",
        "| Mode | Elapsed Time | Notes |",
        "|------|-------------|-------|",
        f"| **Manual (ESTIMATE)** | ~{manual_est_minutes:.0f} min ({manual_est_seconds:.0f}s) | *Assumed baseline: manual cleanup, LaTeX formatting, QA, XML tagging & preview for 10 items.* |",
        f"| **PagePilot (Cached)** | {cache_sec:.2f}s | Reuses `data/tagged/chapter.json` (QA + XML + HTML preview). |",
    ]

    if live_sec is not None:
        speedup = manual_est_seconds / live_sec if live_sec > 0 else 0
        lines.append(
            f"| **PagePilot (Live Gemini)** | {live_sec:.2f}s | Full run incl. Gemini API structuring (~{speedup:.1f}x faster vs. 50-min estimate). |"
        )
    else:
        lines.append(
            "| **PagePilot (Live Gemini)** | *Skipped* | No `GEMINI_API_KEY` found in `.env`. |"
        )

    out_path = Path("reports/benchmark.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[benchmark] Wrote {out_path}")


if __name__ == "__main__":
    main()
