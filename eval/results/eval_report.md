# PagePilot — LLM Evaluation Report

- **Model:** `gemini-3.5-flash`
- **Runs per chapter:** `3`
- **Status:** `UNVERIFIED GOLD TEMPLATES` (preliminary run; verify `eval/gold/*.json` and set `"verified": true` for final numbers).

## kinematics (UNVERIFIED)

| Field / Metric | Mean | Min | Max |
|----------------|------|-----|-----|
| `item_count_match` | 100.0% | 100.0% | 100.0% |
| `type_accuracy` | 100.0% | 100.0% | 100.0% |
| `stem_similarity_strict` | 90.4% | 90.4% | 90.6% |
| `stem_similarity_canonical` | 98.9% | 98.8% | 98.9% |
| `stem_exact_strict` | 0.0% | 0.0% | 0.0% |
| `stem_exact_canonical` | 80.0% | 80.0% | 80.0% |
| `options_exact_match` | 83.3% | 75.0% | 87.5% |
| `correct_answer_accuracy` | 100.0% | 100.0% | 100.0% |
| `raw_answer_accuracy` | 100.0% | 100.0% | 100.0% |
| `solution_similarity_strict` | 85.7% | 85.2% | 86.0% |
| `solution_similarity_canonical` | 99.7% | 99.7% | 99.7% |
| `solution_exact_strict` | 12.5% | 12.5% | 12.5% |
| `solution_exact_canonical` | 62.5% | 62.5% | 62.5% |
| `figures_match` | 100.0% | 100.0% | 100.0% |
| `silent_repair_rate` | 0.0% | 0.0% | 0.0% |

## newton_laws (UNVERIFIED)

| Field / Metric | Mean | Min | Max |
|----------------|------|-----|-----|
| `item_count_match` | 100.0% | 100.0% | 100.0% |
| `type_accuracy` | 100.0% | 100.0% | 100.0% |
| `stem_similarity_strict` | 92.6% | 90.1% | 96.7% |
| `stem_similarity_canonical` | 98.3% | 98.3% | 98.3% |
| `stem_exact_strict` | 13.9% | 0.0% | 33.3% |
| `stem_exact_canonical` | 75.0% | 75.0% | 75.0% |
| `options_exact_match` | 26.7% | 0.0% | 80.0% |
| `correct_answer_accuracy` | 100.0% | 100.0% | 100.0% |
| `raw_answer_accuracy` | 100.0% | 100.0% | 100.0% |
| `solution_similarity_strict` | 75.7% | 75.7% | 75.7% |
| `solution_similarity_canonical` | 96.7% | 96.7% | 96.7% |
| `solution_exact_strict` | 20.0% | 20.0% | 20.0% |
| `solution_exact_canonical` | 30.0% | 30.0% | 30.0% |
| `figures_match` | 100.0% | 100.0% | 100.0% |
| `silent_repair_rate` | 0.0% | 0.0% | 0.0% |

## Planted Error Preservation (Across All Chapters & Runs)

| Planted Error Type | Preserved / Total Error-Run Pairs | Silent Repair Rate |
|---|---|---|
| `blank_option` | preserved 3 of 3 error-run pairs | 0.0% |
| `odd_dollar` | preserved 3 of 3 error-run pairs | 0.0% |
| `unbalanced_braces` | preserved 6 of 6 error-run pairs | 0.0% |
| `missing_solution` | preserved 6 of 6 error-run pairs | 0.0% |
| `missing_answer` | preserved 3 of 3 error-run pairs | 0.0% |
| `out_of_range_answer` | preserved 3 of 3 error-run pairs | 0.0% |
| `missing_figure` | preserved 6 of 6 error-run pairs | 0.0% |
| `duplicate_number` | preserved 6 of 6 error-run pairs | 0.0% |
| **Total** | **preserved 36 of 36 error-run pairs** | **0.0%** |

## Overall Mean Across Chapters

| Field / Metric | Mean |
|----------------|------|
| `item_count_match` | 100.0% |
| `type_accuracy` | 100.0% |
| `stem_similarity_strict` | 91.5% |
| `stem_similarity_canonical` | 98.6% |
| `stem_exact_strict` | 6.9% |
| `stem_exact_canonical` | 77.5% |
| `options_exact_match` | 55.0% |
| `correct_answer_accuracy` | 100.0% |
| `raw_answer_accuracy` | 100.0% |
| `solution_similarity_strict` | 80.7% |
| `solution_similarity_canonical` | 98.2% |
| `solution_exact_strict` | 16.2% |
| `solution_exact_canonical` | 46.2% |
| `figures_match` | 100.0% |
| `silent_repair_rate` | 0.0% |
