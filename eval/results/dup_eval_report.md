# Near-Duplicate Detection Evaluation

- **Model:** `all-MiniLM-L6-v2`
- **Dataset:** `60` pairs total (`30` dev, `30` test — small synthetic dataset)
- **Threshold tuned on dev only (max F1):** `0.50` (dev F1: `100.0%`)

## Test Set Results (30 unseen pairs)

| Variant | Precision | Recall | F1 | Confusion Matrix (TP / FP / FN / TN) |
|---------|-----------|--------|----|--------------------------------------|
| Cosine similarity only | 65.2% | 100.0% | 78.9% | 15 / 8 / 0 / 7 |
| Cosine + numeric-aware check | 100.0% | 93.3% | 96.6% | 14 / 0 / 1 / 15 |
