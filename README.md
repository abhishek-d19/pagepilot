<div align="center">

# PagePilot

**Raw STEM manuscript → QA-checked, print-ready InDesign page. Automatically.**

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/LLM-Gemini_API-4285F4?logo=google&logoColor=white)
![Pydantic](https://img.shields.io/badge/Validation-Pydantic-E92063)
![InDesign](https://img.shields.io/badge/Adobe_InDesign-ExtendScript-FF3366?logo=adobeindesign&logoColor=white)
![Streamlit](https://img.shields.io/badge/App-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Status](https://img.shields.io/badge/Status-Working_prototype-orange)

</div>

> **In one line:** PagePilot takes a messy JEE-style manuscript, uses an LLM to structure it, runs automated QA to catch real errors, and drives Adobe InDesign to produce a formatted PDF, while measuring how far the LLM in the middle can be trusted.

---

## Why this exists

Publishing teams receive raw manuscripts with inconsistent numbering (`Q1.`, `2)`, `Question 3:`), mixed plain-text and unicode math (`½at²`, `v^2 = u^2 + 2as`), missing solutions, repeated questions and broken figure references. Cleaning, checking and formatting each chapter by hand in InDesign is slow, and errors can reach print.

PagePilot automates the chain from raw text to a formatted, QA-checked InDesign document.

## What it does

| Stage | What happens |
|---|---|
| **1. Structure** | One Gemini call tags a chapter into theory blocks and questions (stem, options, answer, solution, figures) and normalises equations to LaTeX. Output is validated by a **Pydantic** schema, with automatic retry on invalid output. |
| **2. QA** | A rule-based engine flags problems and writes a Markdown/JSON report. |
| **3. Duplicates** | Sentence embeddings plus a numeric-aware filter find near-duplicate questions. |
| **4. Export** | InDesign-ready XML and an HTML preview (KaTeX equations, red QA badges on problem items). |
| **5. Layout** | An **ExtendScript** builds the InDesign document and exports a PDF. |
| **6. App** | A Streamlit web app (upload, run, QA table, duplicates table, evaluation tab, downloads) and a CLI. |

## Architecture

```mermaid
flowchart LR
    A["Raw manuscript (.txt)"] --> B["Gemini + Pydantic<br/>structure and validate"]
    B --> C["chapter.json"]
    C --> D["QA engine"]
    D --> E["qa_report.md / .json"]
    C --> F["Duplicate detection<br/>(embeddings)"]
    C --> G["XML exporter"]
    C --> H["HTML preview<br/>(KaTeX + QA badges)"]
    G --> I["InDesign ExtendScript"]
    I --> J["Formatted PDF"]
```

**Who does what:** Gemini reads and tags the text. Rules catch errors. Embeddings find duplicates. The ExtendScript, which is deterministic code, builds the InDesign pages. The LLM never touches InDesign.

<!--
## Demo
Add a before/after screenshot here (raw text next to the InDesign PDF):
![Before and after](docs/before_after.png)
-->

---

## Features

### LLM structuring, built to be faithful
- The model is told **not to repair or invent content**, so QA can catch real manuscript errors.
- A `raw_answer` field stores each answer exactly as written.

### QA engine
- Unbalanced braces or `$` delimiters in LaTeX (stems, options, solutions)
- Missing solution, or missing or invalid correct answer
- Duplicate or non-sequential question numbers
- Missing figure files, empty stems and empty option text
- Identical options, unknown LaTeX commands, unbalanced `\left` / `\right`, currency `$` signs
- Supports single-answer, multiple-correct and integer-type questions, and numbered options (1-4)
- 12 unit tests (`pytest`)

### InDesign automation (ExtendScript)
- A4 document with six paragraph styles and a character style
- A GREP style that highlights inline math (`\$[^$]+\$`)
- XML tag-to-style mapping and autoflow of imported XML
- Parent page (`A-Parent`) with running header and automatic page numbers
- Inline figure placement (missing figures flagged in red) and keep-with-next rules
- PDF/PNG export, triggerable from the terminal via AppleScript (`osascript`)

### ML layer
- **LLM evaluation harness** (`eval/evaluate.py`): compares tagged output against gold files field by field over repeated runs, reports mean and min/max, and separates LaTeX-formatting differences from real tagging errors. Includes a **silent-repair check** and a **spurious-structure check**.
- **Near-duplicate detection** (`src/duplicates.py`): `all-MiniLM-L6-v2` embeddings and cosine similarity, plus a numeric-aware check so "same wording, different numbers" is not flagged as a duplicate. Optional install, so the core pipeline stays lightweight.

---

## Results

### Planted-error detection

| # | Planted error in `chapter_raw.txt` | What QA caught |
|---|---|---|
| 1 | Unbalanced braces in Q3 solution (`\frac{u^2{2g}`) | **ERROR** `q_3`: unbalanced braces in LaTeX (solution) |
| 2 | Missing solution on second Q5 | **WARNING** `q_5b`: question is missing a solution |
| 3 | Answer `D` in Q6 when only options A-C exist | **ERROR** `q_6`: `correct_answer 'D'` is not in options `['A','B','C']` |
| 4 | Duplicate question number `5` (`5)` and `Q5.`) | **ERROR** `q_5b`: duplicate question number 5 |
| 5 | Missing figure `fig_q4.png` in Q4 | **ERROR** `q_4`: referenced figure not found in `data/assets/` |

### Testing on unseen data

I ran PagePilot on a chapter it had never seen (Laws of Motion, 12 items) with **8 deliberately planted errors**.

- **First run: 6 of 8 caught.** The LLM had silently repaired two errors (a blank option and an unmatched `$`) before QA saw them, and one error was mislabeled.
- **Diagnosis:** traced from the tagged JSON.
- **Fixes:** added the `raw_answer` field, tightened the prompt ("copy faithfully, never repair") and extended the QA rules.
- **Final: 8 of 8 caught**, and the Kinematics sample still reports its original 5 issues.

A separate 20-item stress-test chapter with many question formats initially produced 14 issues, including false positives on non-standard formats. After fixes, 7 real or plausible issues remain.

### Evaluation harness (preliminary)

> These figures are **preliminary**: gold files are not yet hand-verified, and the chapters were used to develop the prompt, so this is **not** a generalisation claim.

3 runs per chapter, `gemini-3.5-flash`:

| Metric | Result |
|---|---|
| Item count and question-type accuracy | 100% |
| Stem similarity | ~98.6% canonicalised (91.5% strict) |
| Solution similarity | ~98.2% canonicalised (80.7% strict) |
| Planted errors preserved (not silently repaired) | 36 of 36 error-run pairs |

One observed failure mode: on 1 of 3 Kinematics runs the LLM added a spurious empty option `"D": ""` to a 3-option question. QA still flags the item, but the message changes from "answer not in options" to "empty text for option D".

### Duplicate detection (small synthetic set)

60 labelled pairs (duplicates, paraphrases, hard negatives, unrelated), split 30 dev / 30 test. The similarity threshold (`0.50`) was chosen on dev only.

| Method | Precision | Recall | F1 (test) |
|---|---|---|---|
| Cosine similarity only | 65% | 100% | 79% |
| + numeric-aware filter | 100% | 93% | 97% |

### Speed

| Mode | Time per chapter |
|---|---|
| Live Gemini | ~36 to 57 s (the LLM call dominates) |
| `--use-cache` | ~1 s |

The manual-effort comparison (~50 minutes for a 10-item chapter) is an **estimate, not a measurement**.

---

## Quick start

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # add GEMINI_API_KEY and GEMINI_MODEL

python run.py --use-cache       # offline demo, no API key needed
python run.py                   # live Gemini call + full pipeline
```

**Web app**

```bash
streamlit run app.py            # opens at http://localhost:8501
```

**Optional: duplicate detection** (adds `sentence-transformers`)

```bash
pip install -r requirements-ml.txt
```

**Optional: InDesign layout** (macOS with Adobe InDesign installed)

```bash
./run_indesign.sh
```

**Tests**

```bash
pytest
```

## Key files

| Path | Purpose |
|---|---|
| `run.py` | CLI pipeline |
| `app.py` | Streamlit web app |
| `pagepilot_import.jsx` | InDesign ExtendScript |
| `src/duplicates.py` | Near-duplicate detection |
| `eval/evaluate.py` | LLM evaluation harness |
| `eval/gold/` | Gold-standard tagged files |
| `eval/data/dup_pairs.json` | Labelled pairs for duplicate detection |
| `reports/` | QA reports and benchmark |

---

## Limitations

Stated up front, because they matter:

- **LLM output is non-deterministic.** "Never repair" instructions reduce silent fixes but cannot guarantee them.
- **Rule-based QA cannot detect a wrong answer key** (for example, marking `B` when `C` is physically correct).
- **Equations in the InDesign PDF are styled, readable text, not typeset math.**
- **Datasets are small and synthetic.** The duplicate-detection and evaluation sets are small, gold files are pending manual verification, and the stress-test chapter was used during development.
- **Tuned for one chapter format.** Generalising to other manuscript layouts is future work.
- **Tested on chapters of 10 to 20 items,** not on full books.
- **All manuscript data is synthetic.** No real publisher content is used.

## Roadmap

- [ ] Deterministic pre-checks on the raw text (count `$` and braces before the LLM runs)
- [ ] Typeset equations: pre-render `$...$` to SVG (MathJax) and anchor inline during import
- [ ] MathType / MathML integration for native InDesign equations
- [ ] Batch multi-chapter processing with a consolidated QA dashboard
- [ ] Word (`.docx`) input
- [ ] Human review screen for flagged items
- [ ] InDesign Data Merge
- [ ] Hand-verified gold files, to remove the "preliminary" label

## How it was built

I designed the requirements, architecture, test plans and evaluation methodology, and tested every stage myself. I used an AI coding assistant to speed up implementation.

## Tech stack

Python · Pydantic · Google Gemini API (`google-genai`) · Sentence-Transformers · Streamlit · pytest · Adobe InDesign · ExtendScript (JavaScript) · GREP styles · XML · AppleScript · KaTeX · Git/GitHub

---

<div align="center">

Built by **Abhishek Deshmukh** · [GitHub](https://github.com/abhishek-d19) · [LinkedIn](https://www.linkedin.com/in/abhishek-deshmukh-1907ad)

</div>
