# PagePilot — Project Context

## Goal
Small working prototype for the PhysicsWallah "AI Content & InDesign Automation Intern" application.
Takes a messy raw JEE Physics manuscript (`data/raw/chapter_raw.txt`) and:
1. Uses Gemini (`google-genai`) to structure & tag it into JSON validated by Pydantic.
2. Runs automated QA checks and writes `reports/qa_report.md`.
3. Exports InDesign-ready XML (`data/xml/chapter.xml`).
4. Generates a self-contained HTML preview (`output/preview.html`) with KaTeX math rendering and QA badges.
5. (Optional) Renders equations to SVG via Node + `mathjax-full` (skipped to avoid extra dependencies).

To resume in a new chat: `"read CONTEXT.md and continue"`.

## Folder Structure
```
data/
  raw/chapter_raw.txt
  assets/                       (placeholder PNG figures)
  tagged/chapter.json           (cached LLM output)
  xml/chapter.xml
reports/qa_report.md
output/preview.html
src/
  schema.py
  tag_llm.py
  qa.py
  to_xml.py
  preview.py
run.py
requirements.txt
.env.example
.gitignore
README.md
CONTEXT.md
```

## Task Checklist
- [x] 1. Setup (`venv`, `requirements.txt`, `.env.example`, `.gitignore`)
- [x] 2. Synthetic sample manuscript (`data/raw/chapter_raw.txt`) + 2 placeholder PNGs in `data/assets/`
- [x] 3. `src/schema.py` (Pydantic models)
- [x] 4. `src/tag_llm.py` (Gemini structured output + retry + cache)
- [x] 5. `src/qa.py` (QA rules + `reports/qa_report.md`)
- [x] 6. `src/to_xml.py` (InDesign-ready XML)
- [x] 7. `src/preview.py` (HTML preview with KaTeX & QA badges)
- [ ] 8. (Optional) `src/render_math.js` (skipped)
- [x] 9. `run.py` (one-command pipeline + `--use-cache` + timing)
- [x] 10. `README.md` + end-to-end verification
- [x] 11. Stretch: `indesign/pagepilot_import.jsx` + `indesign/README_INDESIGN.md`
- [x] 12. Benchmark (`benchmark.py`, `reports/benchmark.md`), `docs/DEMO_SCRIPT.md`, `README.md` polish, and Git commit
- [x] 13. Terminal InDesign runner (`run_indesign.sh`) + `reports/indesign_log.txt` + `output/indesign_output.pdf` (3 pages), `output/page1_preview.png`, `output/page2_preview.png` verified on Adobe InDesign 2027
- [x] 14. Streamlit Web UI (`app.py`) + `README.md` web app instructions
- [x] 15. Unseen data hardening (`raw_answer`, blank options, odd `$`), `newton_laws` test assets, & README documentation
- [x] 16. (Branch `v2-ml`) LLM evaluation harness (`eval/build_gold_templates.py`, `eval/evaluate.py`, `eval/gold/*.json`, `eval/results/*`, `app.py` Model evaluation tab)
- [x] 17. (Branch `v2-ml`) Optional near-duplicate detection (`src/duplicates.py`, `eval/dup_eval.py`, `eval/data/dup_pairs.json`, `qa.py` + `app.py` Possible duplicates table)
- [x] 18. (Branch `v2-ml`) Evaluation honesty: strict vs canonical math, explicit error-preservation denominators, `mismatches.md`, `dup_threshold_sweep.md`, & misclassified test pairs
- [x] 19. (Branch `v2-ml`) Added `options_exact_strict` vs `options_exact_canonical`, `spurious_structure` metric, and README false-positive risk note (live 3-run re-run hit 20/day free-tier quota on `newton_laws` run 2/3)
- [x] 20. (Branch `v2-ml`) Quota-resilient `eval/evaluate.py`: incremental `eval/results/runs/`, `--fresh`, `--max-calls N`, graceful 429 handling, & README note
- [x] 21. (Branch `v2-ml`) Multi-format QA (`single`, `multi`, `integer`), `normalise_answer`, `preview.py` `raw_answer` fallback, 9 pytest unit tests, & offline regression on 3 chapters
- [x] 22. (Branch `v2-ml`) Currency `$` exemption, LaTeX command whitelist + `\left/\right` check, duplicate option text warning, 12 pytest tests, & offline regression on 3 chapters
