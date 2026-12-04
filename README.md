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

## Testing on Unseen Data
Tested on a new 12-item chapter ([`data/raw/newton_laws_raw.txt`](data/raw/newton_laws_raw.txt), tagged output [`data/tagged/newton_laws.json`](data/tagged/newton_laws.json)) with **8 planted errors**:
1. Unbalanced braces in Q3 solution (`\text{ N$`)
2. Missing figure `fig_force.png` in Q4
3. Invalid answer `Ans: E` in Q5a
4. Duplicate question number `5` (`5)` and `Q5a`)
5. Missing solution in Q6
6. Blank option `(c)` in Q7
7. Unmatched `$` in Q8 stem
8. Missing answer in Q9

- **First run:** Missed 2 errors (LLM silently dropped blank option `(c)` in Q7 and closed the unmatched `$` in Q8) and mislabeled `Ans: E` as missing because `correct_answer` only allowed `A–D`.
- **Fixes:** Added `raw_answer` to `Item`, strengthened the prompt to preserve broken `$`/braces and empty options, and updated `qa.py` to validate `raw_answer` against `options` and flag blank/omitted option labels.
- **Final result:** **8 of 8** planted errors caught (`7 errors, 1 warning`).

## Limitations & Next Steps
- **Current limitations:** Single-chapter processing; inline math remains `$...$` in XML rather than native InDesign equation objects; figures are referenced by filename without auto-anchoring.
- **LLM non-determinism:** Because LLM output is non-deterministic and may still occasionally repair raw defects, adding a deterministic pre-check directly on the raw `.txt` before LLM tagging is the next step.
- **Next steps:**
  1. **SVG equation placement:** Pre-render unique `$...$` expressions to SVGs and anchor them inline during XML import.
  2. **MathType / plugin integration:** Convert LaTeX to MathML/MathType objects for native InDesign typesetting.
  3. **Batch multi-chapter processing:** Iterate over entire book directories with consolidated QA dashboards.

## Resume Bullets
- Built **PagePilot**, an end-to-end Python + Gemini (`google-genai`) pipeline that converts unstructured JEE Physics manuscripts into Pydantic-validated JSON, InDesign-ready XML, and a KaTeX HTML preview.
- Implemented an automated QA engine checking LaTeX delimiter/brace balance, missing solutions, option-answer mismatches, duplicate numbering, and missing figure assets, surfacing issues in Markdown reports and HTML QA badges.
- Added `--use-cache` offline replay and retry-on-validation-error recovery, cutting 10-item chapter structuring and QA from an estimated ~50 minutes manual effort to under 1 minute.
- Authored an Adobe InDesign ExtendScript (`pagepilot_import.jsx`) that creates A4 documents, Paragraph/GREP styles (`\$[^$]+\$`), `A-Parent` running headers/page numbers, autoflows imported XML, and exports print-ready PDFs.
