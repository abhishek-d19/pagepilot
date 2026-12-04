# PagePilot — 2–3 Minute Demo Script

**Total Time:** ~2.5 minutes

---

### 1. The Problem & Messy Input (0:00 – 0:30)
**Command:**
```bash
head -n 35 data/raw/chapter_raw.txt
```
**Say:**
> "Academic content teams spend hours manually cleaning raw JEE manuscripts—fixing inconsistent numbering (`Q1.`, `2)`, `Question 3:`), normalizing plain-text and unicode math (`½at²`, `v^2 = u^2 + 2as`) into LaTeX, and catching missing solutions or broken figures before typesetting in InDesign. PagePilot automates that entire pre-press pipeline."

---

### 2. One-Command Pipeline Run (0:30 – 1:05)
**Command:**
```bash
python run.py --use-cache   # (or `python run.py` for live Gemini call)
```
**Say:**
> "With one command, PagePilot sends the raw manuscript to Gemini with a strict Pydantic schema (`Chapter` / `Item`)—instructing it to normalize formatting *without* silently hiding errors—then runs automated QA, exports InDesign-ready XML, and builds an HTML preview."

---

### 3. Automated QA Report (1:05 – 1:35)
**Command:**
```bash
cat reports/qa_report.md
```
**Say:**
> "Here is the QA report. PagePilot caught all 5 planted errors: unbalanced LaTeX braces in Q3's solution, a missing figure `fig_q4.png` in Q4, duplicate question number 5, a missing solution on the second Q5, and an answer `D` in Q6 when only options A–C exist."

---

### 4. Book-Like HTML Preview (1:35 – 2:05)
**Command:**
```bash
open output/preview.html
```
**Say:**
> "Reviewers get a self-contained HTML preview with KaTeX-rendered equations, bordered theory blocks, shaded solution boxes, and red `QA Failed` badges on every problematic item so nothing slips through."

---

### 5. InDesign Automation & PDF Output (2:05 – 2:40)
**Command:**
```bash
cat data/xml/chapter.xml | head -n 20
# Then in Adobe InDesign: double-click indesign/pagepilot_import.jsx
open output/indesign_output.pdf
```
**Say:**
> "Finally, `chapter.xml` maps cleanly to InDesign Paragraph Styles (`ChapterTitle`, `Theory`, `QuestionStem`, `Option`, `Answer`, `Solution`) and a `MathInline` GREP style (`\$[^$]+\$`), autoflows across A4 pages with an `A-Parent` running header and page numbers, and exports `indesign_output.pdf`."
