# PagePilot — LLM Evaluation Report

- **Model:** `gemini-3.5-flash`
- **Runs per chapter:** `3`
- **Status:** `UNVERIFIED GOLD TEMPLATES` (preliminary run; verify `eval/gold/*.json` and set `"verified": true` for final numbers).

## kinematics (UNVERIFIED)

| Field / Metric | Mean | Min | Max |
|----------------|------|-----|-----|
| `item_count_match` | 100.0% | 100.0% | 100.0% |
| `type_accuracy` | 100.0% | 100.0% | 100.0% |
| `stem_similarity` | 97.4% | 97.3% | 97.5% |
| `stem_exact_match` | 60.0% | 60.0% | 60.0% |
| `options_exact_match` | 79.2% | 75.0% | 87.5% |
| `correct_answer_accuracy` | 100.0% | 100.0% | 100.0% |
| `raw_answer_accuracy` | 100.0% | 100.0% | 100.0% |
| `solution_similarity` | 96.2% | 95.3% | 97.8% |
| `figures_match` | 100.0% | 100.0% | 100.0% |
| `silent_repair_rate` | 0.0% | 0.0% | 0.0% |

## newton_laws (UNVERIFIED)

| Field / Metric | Mean | Min | Max |
|----------------|------|-----|-----|
| `item_count_match` | 100.0% | 100.0% | 100.0% |
| `type_accuracy` | 100.0% | 100.0% | 100.0% |
| `stem_similarity` | 97.8% | 97.8% | 97.8% |
| `stem_exact_match` | 75.0% | 75.0% | 75.0% |
| `options_exact_match` | 90.0% | 90.0% | 90.0% |
| `correct_answer_accuracy` | 100.0% | 100.0% | 100.0% |
| `raw_answer_accuracy` | 100.0% | 100.0% | 100.0% |
| `solution_similarity` | 81.3% | 79.5% | 82.2% |
| `figures_match` | 100.0% | 100.0% | 100.0% |
| `silent_repair_rate` | 0.0% | 0.0% | 0.0% |

## Overall Mean Across Chapters

| Field / Metric | Mean |
|----------------|------|
| `item_count_match` | 100.0% |
| `type_accuracy` | 100.0% |
| `stem_similarity` | 97.6% |
| `stem_exact_match` | 67.5% |
| `options_exact_match` | 84.6% |
| `correct_answer_accuracy` | 100.0% |
| `raw_answer_accuracy` | 100.0% |
| `solution_similarity` | 88.8% |
| `figures_match` | 100.0% |
| `silent_repair_rate` | 0.0% |
