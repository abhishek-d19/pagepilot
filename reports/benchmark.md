# PagePilot — Time-Saved Benchmark

Measured on `10` items (`5` QA issues detected).

| Mode | Elapsed Time | Notes |
|------|-------------|-------|
| **Manual (ESTIMATE)** | ~50 min (3000s) | *Assumed baseline: manual cleanup, LaTeX formatting, QA, XML tagging & preview for 10 items.* |
| **PagePilot (Cached)** | 0.00s | Reuses `data/tagged/chapter.json` (QA + XML + HTML preview). |
| **PagePilot (Live Gemini)** | 44.73s | Full run incl. Gemini API structuring (~67.1x faster vs. 50-min estimate). |
