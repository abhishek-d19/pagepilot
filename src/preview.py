"""Generate a self-contained, book-like HTML preview with KaTeX math and QA badges."""

import html
from collections import defaultdict
from pathlib import Path

from src.qa import QAIssue
from src.schema import Chapter


def generate_preview(
    chapter: Chapter,
    issues: list[QAIssue],
    out_path: Path = Path("output/preview.html"),
    assets_rel_prefix: str = "../data/assets",
) -> Path:
    """Render Chapter + QA badges into output/preview.html."""
    issues_by_item: dict[str, list[QAIssue]] = defaultdict(list)
    for issue in issues:
        issues_by_item[issue.item_id].append(issue)

    body_parts: list[str] = []
    for item in chapter.items:
        item_issues = issues_by_item.get(item.item_id, [])
        badge_html = ""
        if item_issues:
            summary_text = "; ".join(f"[{i.severity}] {i.message}" for i in item_issues)
            badge_html = (
                f'<span class="qa-badge" title="{html.escape(summary_text)}">'
                f'QA Failed ({len(item_issues)})</span>'
            )

        qa_notes_html = ""
        if item_issues:
            notes = "".join(
                f"<li><strong>{html.escape(i.severity)}:</strong> {html.escape(i.message)}</li>"
                for i in item_issues
            )
            qa_notes_html = f'<ul class="qa-notes">{notes}</ul>'

        figs_html = ""
        for fig in item.figures:
            fig_path = Path("data/assets") / fig
            if fig_path.exists():
                figs_html += (
                    f'<figure class="fig"><img src="{assets_rel_prefix}/{html.escape(fig)}" '
                    f'alt="{html.escape(fig)}"><figcaption>{html.escape(fig)}</figcaption></figure>'
                )
            else:
                figs_html += f'<div class="fig-missing">Missing figure: {html.escape(fig)}</div>'

        if item.type == "theory":
            body_parts.append(
                f"""
                <section class="theory-box">
                  <div class="item-header">
                    <span class="tag">THEORY &middot; {html.escape(item.topic)}</span>
                    {badge_html}
                  </div>
                  <p class="stem">{html.escape(item.stem)}</p>
                  {figs_html}
                  {qa_notes_html}
                </section>
                """
            )
        else:
            num_str = f"Q{item.number}." if item.number is not None else "Q?."
            diff_str = f" &middot; {item.difficulty.upper()}" if item.difficulty else ""
            options_html = ""
            if item.options:
                opt_items = "".join(
                    f'<li><span class="opt-label">({html.escape(k)})</span> {html.escape(v)}</li>'
                    for k, v in sorted(item.options.items())
                )
                options_html = f'<ul class="options">{opt_items}</ul>'

            display_ans = (
                item.correct_answer
                if item.correct_answer
                else (item.raw_answer.strip() if item.raw_answer and item.raw_answer.strip() else None)
            )
            ans_html = (
                f"<strong>Answer:</strong> {html.escape(display_ans)}"
                if display_ans
                else "<strong>Answer:</strong> <em>Missing</em>"
            )
            sol_text = (
                html.escape(item.solution)
                if item.solution
                else "<em>No solution provided.</em>"
            )

            body_parts.append(
                f"""
                <article class="question-block">
                  <div class="item-header">
                    <span class="tag">{html.escape(item.topic)}{html.escape(diff_str)}</span>
                    {badge_html}
                  </div>
                  <p class="stem"><strong>{html.escape(num_str)}</strong> {html.escape(item.stem)}</p>
                  {figs_html}
                  {options_html}
                  <div class="solution-box">
                    <div class="answer-line">{ans_html}</div>
                    <div class="solution-text"><strong>Solution:</strong> {sol_text}</div>
                  </div>
                  {qa_notes_html}
                </article>
                """
            )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(chapter.title)} — PagePilot Preview</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
    onload="renderMathInElement(document.body, {{delimiters: [{{left: '$$', right: '$$', display: true}}, {{left: '$', right: '$', display: false}}]}});"></script>
  <style>
    body {{
      font-family: Georgia, "Times New Roman", serif;
      line-height: 1.65;
      color: #1f2937;
      max-width: 820px;
      margin: 2rem auto;
      padding: 0 1.25rem;
      background: #faf9f6;
    }}
    header {{
      border-bottom: 2px solid #111827;
      padding-bottom: 0.75rem;
      margin-bottom: 2rem;
    }}
    header h1 {{ margin: 0; font-size: 1.9rem; }}
    header .subtitle {{ color: #4b5563; font-size: 0.95rem; font-family: system-ui, sans-serif; }}
    .theory-box {{
      border: 1.5px solid #374151;
      background: #ffffff;
      padding: 1rem 1.25rem;
      margin: 1.5rem 0;
      border-radius: 4px;
    }}
    .question-block {{
      margin: 1.75rem 0;
      padding-bottom: 1.25rem;
      border-bottom: 1px solid #e5e7eb;
    }}
    .item-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 0.4rem;
      font-family: system-ui, sans-serif;
    }}
    .tag {{
      font-size: 0.75rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: #6b7280;
    }}
    .qa-badge {{
      background: #dc2626;
      color: #ffffff;
      font-size: 0.72rem;
      font-weight: 600;
      padding: 0.15rem 0.5rem;
      border-radius: 9999px;
      cursor: help;
    }}
    .qa-notes {{
      margin: 0.6rem 0 0;
      padding: 0.5rem 0.75rem 0.5rem 1.5rem;
      background: #fef2f2;
      border-left: 3px solid #dc2626;
      font-family: system-ui, sans-serif;
      font-size: 0.85rem;
      color: #991b1b;
    }}
    .options {{
      list-style: none;
      padding-left: 0.5rem;
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 0.35rem 1.5rem;
    }}
    .opt-label {{ font-weight: 600; }}
    .solution-box {{
      background: #f3f4f6;
      padding: 0.75rem 1rem;
      border-radius: 4px;
      margin-top: 0.75rem;
      font-size: 0.95rem;
    }}
    .fig img {{ max-width: 240px; border: 1px solid #d1d5db; }}
    .fig figcaption {{ font-size: 0.8rem; color: #6b7280; }}
    .fig-missing {{
      display: inline-block;
      padding: 0.35rem 0.6rem;
      border: 1px dashed #dc2626;
      color: #dc2626;
      font-family: system-ui, sans-serif;
      font-size: 0.85rem;
    }}
  </style>
</head>
<body>
  <header>
    <div class="subtitle">{html.escape(chapter.subject)} &middot; PagePilot Book Preview</div>
    <h1>{html.escape(chapter.title)}</h1>
  </header>
  <main>
    {''.join(body_parts)}
  </main>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_doc, encoding="utf-8")
    print(f"[preview] Generated HTML preview -> {out_path}")
    return out_path
