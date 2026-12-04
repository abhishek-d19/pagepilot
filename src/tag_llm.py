"""Tag raw JEE Physics manuscript into structured JSON using Gemini + Pydantic."""

import json
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import ValidationError

from src.schema import Chapter

SYSTEM_PROMPT = """You are a precise academic content parser for JEE Physics manuscripts.
Convert the raw manuscript into structured JSON matching the Chapter schema.

Rules:
1. Extract every theory block (type="theory", number=null, difficulty=null, options=null, correct_answer=null, raw_answer=null, solution=null) and every question (type="question").
2. Use clean sequential item_id values like "theory_1", "q_1", "q_2", etc. (if two questions share a number, still give them unique item_ids like "q_5a" and "q_5b" or "q_5" and "q_6").
3. Normalize option keys to uppercase "A", "B", "C", "D" — include every option label that appears in the text, even if its text is blank (keep the label with an empty string "").
4. For questions, set `raw_answer` to the answer letter/value verbatim as written in the manuscript (e.g. "E" for "Ans: E", "B" for "Ans: (b)", or null if missing). Keep `correct_answer` as A-D or null.
5. Normalize plain-text/unicode math into inline LaTeX wrapped in $...$ (e.g., convert "½at²" to "$\\frac{1}{2}at^2$", "v^2 = u^2 + 2as" to "$v^2 = u^2 + 2as$", "20√3" to "$20\\sqrt{3}$").
6. Extract any referenced image filenames (like "fig_q2.png") into the `figures` list.
7. CRITICAL — FAITHFUL STRUCTURING ONLY:
   - Copy text faithfully. Do NOT close unmatched $ or braces, do NOT drop empty options (keep the label with an empty string), do NOT invent missing answers or solutions.
   - Do NOT renumber duplicate question numbers; keep the exact number written in the manuscript.
   - Do NOT remove or alter references to missing figure files.
"""


def tag_chapter(
    raw_path: Path = Path("data/raw/chapter_raw.txt"),
    out_path: Path = Path("data/tagged/chapter.json"),
    use_cache: bool = False,
) -> Chapter:
    """Tag raw chapter text with Gemini (or load cached JSON) and validate via Pydantic."""
    if use_cache:
        if not out_path.exists():
            raise FileNotFoundError(
                f"--use-cache was set, but cached file not found: {out_path}"
            )
        print(f"[tag_llm] Using cached JSON: {out_path}")
        return Chapter.model_validate_json(out_path.read_text(encoding="utf-8"))

    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL")
    if not api_key or api_key == "your_gemini_api_key_here":
        raise RuntimeError("GEMINI_API_KEY is not set in .env")
    if not model:
        raise RuntimeError("GEMINI_MODEL is not set in .env")

    raw_text = raw_path.read_text(encoding="utf-8")
    client = genai.Client(api_key=api_key)

    prompt = (
        f"Parse this raw manuscript into JSON matching this exact JSON Schema:\n"
        f"{json.dumps(Chapter.model_json_schema(), indent=2)}\n\n"
        f"Manuscript:\n{raw_text}"
    )
    last_error = None

    # Initial attempt + up to 2 retries on validation failure
    for attempt in range(1, 4):
        print(f"[tag_llm] Calling Gemini ({model}), attempt {attempt}/3...")
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        try:
            chapter = Chapter.model_validate_json(response.text)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(
                json.dumps(chapter.model_dump(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            print(f"[tag_llm] Saved validated JSON to {out_path}")
            return chapter
        except (ValidationError, json.JSONDecodeError) as exc:
            last_error = exc
            print(f"[tag_llm] Validation failed on attempt {attempt}: {exc}")
            prompt = (
                f"Your previous JSON output failed Pydantic validation with this error:\n"
                f"{exc}\n\nPlease fix the JSON and return a valid Chapter object for:\n\n{raw_text}"
            )

    raise RuntimeError(f"Failed to get valid Chapter JSON after 3 attempts: {last_error}")


if __name__ == "__main__":
    tag_chapter()
