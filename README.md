# PagePilot

**Raw manuscript to print-ready InDesign page, automatically.**

## Problem Statement
EdTech and publishing teams receive raw JEE Physics manuscripts with inconsistent numbering (`Q1.`, `2)`, `Question 3:`), mixed plain-text/unicode math (`½at²`, `v^2 = u^2 + 2as`), missing solutions, and broken figure references. Manually cleaning, QA-checking, and tagging content for Adobe InDesign is slow and error-prone. PagePilot automates this end-to-end.

## Architecture
```
raw .txt ──▶ [Gemini + Pydantic] ──▶ chapter.json ──▶ [QA Checker] ──▶ qa_report.md
                                          │
                                          ├──▶ [XML Exporter] ──▶ chapter.xml (InDesign)
                                          └──▶ [HTML Preview] ──▶ preview.html (KaTeX + QA badges)
```

## How to Run
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add GEMINI_API_KEY and GEMINI_MODEL
python run.py --use-cache     # offline/demo mode — no API key needed
python run.py                 # live Gemini call + full pipeline
```

## Run the Web App
```bash
pip install -r requirements.txt
streamlit run app.py
```
Opens in your browser at http://localhost:8501.

## Planted Errors & QA Results
| # | Planted Error in `chapter_raw.txt` | What QA Caught (`reports/qa_report.md`) |
|---|---|---|
| 1 | Unbalanced braces in Q3 solution (`\frac{u^2{2g}`) | **[ERROR]** `q_3`: Unbalanced braces `'{}'` in LaTeX (solution) |
| 2 | Missing solution on second Q5 | **[WARNING]** `q_5b`: Question is missing a solution |
| 3 | Answer `D` in Q6 when only options A–C exist | **[ERROR]** `q_6`: `correct_answer` `'D'` is not in options `['A', 'B', 'C']` |
| 4 | Duplicate question number `5` (`5)` and `Q5.`) | **[ERROR]** `q_5b`: Duplicate question number 5 (already used by `q_5a`) |
| 5 | Missing figure `fig_q4.png` in Q4 | **[ERROR]** `q_4`: Referenced figure `'fig_q4.png'` not found in `data/assets/` |

## Results
- **Items processed:** 10 (2 theory blocks, 8 MCQs)
- **Issues caught:** 5 (4 errors, 1 warning)
- **Elapsed time:** `< 0.05s` in `--use-cache` mode; ~57s in live Gemini mode (`gemini-3.5-flash`). See `reports/benchmark.md`.

## Testing on unseen data

To test generalization, I ran PagePilot on a new chapter it had never seen
(Laws of Motion, `data/raw/newton_laws_raw.txt`) with 8 deliberately planted errors:
unbalanced braces, missing figure, answer not in options, duplicate question number,
missing solution, blank option, unmatched `$`, and missing answer.

**First run: 6 of 8 caught.** Two errors (the blank option and the unmatched `$`) were
silently repaired by the LLM before QA saw them, and an answer of "E" was reported as
"missing answer" instead of "not in options".

**Changes:** added a `raw_answer` field that stores the answer exactly as written,
tightened the tagging prompt ("copy faithfully, never repair"), and extended the QA
rules for empty options and `$` counts in stems, options and solutions.

**Final result: 8 of 8 caught.** The Kinematics sample still reports its original 5 issues.

## Limitations
- Supported question formats in QA: `single` (A–D or 1–4 within option count), `multi` (comma/`and`/`&`-separated labels), and `integer` (numeric answer, no options required). Remaining known gap: semantically wrong answer keys (e.g., marking `B` when `C` is physically correct) cannot be detected by rule-based QA.
- LLM output is non-deterministic, so "never repair" instructions reduce silent fixes
  but cannot guarantee them. A deterministic pre-check on the raw text (counting `$`
  and braces before the LLM runs) is the next step.
- Equations in the InDesign PDF are styled readable text, not typeset math.
- The 50-minute manual-formatting time is an estimate, not a measurement.

## Next Steps
1. **SVG equation placement:** Pre-render unique `$...$` expressions to SVGs and anchor them inline during XML import.
2. **MathType / plugin integration:** Convert LaTeX to MathML/MathType objects for native InDesign typesetting.
3. **Batch multi-chapter processing:** Iterate over entire book directories with consolidated QA dashboards.

## ML Layer (Branch `v2-ml`)
- **LLM Evaluation Harness (`eval/evaluate.py`):** Runs the Gemini tagger `N` times against gold JSONs (`eval/gold/`), saving each raw run to `eval/results/runs/` (the raw outputs behind the reported numbers) so interrupted/quota-limited runs can resume without re-calling the API. Reports per-field accuracy/similarity (mean, min/max across runs) and `silent_repair_rate` (`0.0%` across 3 runs on both chapters, preliminary unverified templates).
- **Near-Duplicate Detection (`src/duplicates.py`):** Optional `sentence-transformers` (`all-MiniLM-L6-v2`) check paired with numeric/unit extraction to separate true duplicates from `"same-wording-different-numbers"` templates (`96.6%` test F1 vs `78.9%` cosine-only on `eval/data/dup_pairs.json`). Core `run.py` and `app.py` work without it if uninstalled.
- **ML Limitations:** `dup_pairs.json` is a small synthetic dataset (60 pairs: 30 dev, 30 test) and the similarity threshold (`0.50`) was tuned on dev only; gold templates in `eval/gold/` require manual verification before final reporting.
- **Observed false-positive risk:** On 1 of 3 Kinematics runs, the LLM added a spurious `"D": ""` key to 3-option `q_6` (`Answer: D`). When that happens, QA still flags the item as an `ERROR`, but the message shifts from `"correct_answer 'D' is not in options ['A', 'B', 'C']"` to `"Empty text for option D."`.

## Resume Bullets
- Built **PagePilot**, an end-to-end Python + Gemini (`google-genai`) pipeline that converts unstructured JEE Physics manuscripts into Pydantic-validated JSON, InDesign-ready XML, and a KaTeX HTML preview.
- Implemented an automated QA engine checking LaTeX delimiter/brace balance, missing solutions, option-answer mismatches, duplicate numbering, and missing figure assets, surfacing issues in Markdown reports and HTML QA badges.
- Added `--use-cache` offline replay and retry-on-validation-error recovery, cutting 10-item chapter structuring and QA from an estimated ~50 minutes manual effort to under 1 minute.
- Authored an Adobe InDesign ExtendScript (`pagepilot_import.jsx`) that creates A4 documents, Paragraph/GREP styles (`\$[^$]+\$`), `A-Parent` running headers/page numbers, autoflows imported XML, and exports print-ready PDFs.
