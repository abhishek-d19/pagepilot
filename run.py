"""One-command pipeline runner for PagePilot."""

import argparse
import time
from pathlib import Path

from src.preview import generate_preview
from src.qa import run_qa
from src.tag_llm import tag_chapter
from src.to_xml import export_xml


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the PagePilot content pipeline.")
    parser.add_argument(
        "--use-cache",
        action="store_true",
        help="Skip Gemini API call and reuse data/tagged/chapter.json",
    )
    args = parser.parse_args()

    start = time.perf_counter()

    raw_path = Path("data/raw/chapter_raw.txt")
    tagged_path = Path("data/tagged/chapter.json")
    xml_path = Path("data/xml/chapter.xml")
    report_path = Path("reports/qa_report.md")
    preview_path = Path("output/preview.html")

    # 1. Tagging (Gemini -> Pydantic)
    chapter = tag_chapter(raw_path=raw_path, out_path=tagged_path, use_cache=args.use_cache)

    # 2. Automated QA
    issues = run_qa(chapter, assets_dir=Path("data/assets"), report_path=report_path)

    # 3. InDesign XML export
    export_xml(chapter, out_path=xml_path)

    # 4. HTML preview
    generate_preview(chapter, issues=issues, out_path=preview_path)

    elapsed = time.perf_counter() - start
    errors = sum(1 for i in issues if i.severity == "ERROR")
    warnings = sum(1 for i in issues if i.severity == "WARNING")

    print("\n--- PagePilot Pipeline Complete ---")
    print(f"Chapter : {chapter.title} ({len(chapter.items)} items)")
    print(f"QA      : {errors} errors, {warnings} warnings")
    print(f"Outputs :")
    print(f"  - JSON   : {tagged_path}")
    print(f"  - QA     : {report_path}")
    print(f"  - XML    : {xml_path}")
    print(f"  - Preview: {preview_path}")
    print(f"Elapsed : {elapsed:.2f}s")


if __name__ == "__main__":
    main()
