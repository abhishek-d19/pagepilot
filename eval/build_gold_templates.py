"""Deterministic regex parser to generate unverified gold JSON templates from raw manuscripts."""

import json
import re
from pathlib import Path

THEORY_RE = re.compile(
    r"^(?:---\s*THEORY BLOCK\s*\d+:\s*(.+?)\s*---|Theory\s*-\s*(.+))$",
    re.IGNORECASE,
)
QUESTION_RE = re.compile(
    r"^(?:Q\.?\s*(\d+)\.?|Question\s+(\d+):|(\d+)[.)])\s+(.*)$"
)
OPTION_RE = re.compile(r"^(?:\(([A-Da-d])\)|([A-Da-d])[.)])\s*(.*)$")
ANS_RE = re.compile(r"^(?:Ans|Answer|Correct\s+[Aa]nswer)\s*[:\-]\s*(.+)$", re.IGNORECASE)
SOL_RE = re.compile(r"^(?:Sol|Solution)\s*[:\-]\s*(.*)$", re.IGNORECASE)
FIG_RE = re.compile(r"(fig_[A-Za-z0-9_]+\.png)")


def parse_manuscript(raw_path: Path, subject: str = "JEE Physics") -> dict:
    """Deterministically parse a raw .txt chapter into a gold template (verified=False)."""
    lines = raw_path.read_text(encoding="utf-8").splitlines()
    title = lines[0].strip() if lines else raw_path.stem

    items: list[dict] = []
    cur: dict | None = None
    mode: str | None = None  # "stem" | "solution"
    theory_idx = 0
    seen_q: dict[int, int] = {}

    def flush() -> None:
        nonlocal cur
        if cur is None:
            return
        cur["stem"] = "\n".join(cur["stem_lines"]).strip()
        del cur["stem_lines"]
        if cur["sol_lines"]:
            cur["solution"] = "\n".join(cur["sol_lines"]).strip()
        del cur["sol_lines"]
        if cur["type"] == "question" and not cur["options"]:
            cur["options"] = None
        joined = (cur["stem"] or "") + " " + (cur["solution"] or "")
        cur["figures"] = sorted(set(FIG_RE.findall(joined)))
        items.append(cur)
        cur = None

    for raw_line in lines[1:]:
        line = raw_line.strip()

        m_th = THEORY_RE.match(line)
        if m_th:
            flush()
            theory_idx += 1
            topic = (m_th.group(1) or m_th.group(2) or "General").strip()
            cur = {
                "item_id": f"theory_{theory_idx}",
                "type": "theory",
                "number": None,
                "topic": topic,
                "difficulty": None,
                "stem_lines": [],
                "options": None,
                "correct_answer": None,
                "raw_answer": None,
                "solution": None,
                "sol_lines": [],
                "figures": [],
            }
            mode = "stem"
            continue

        m_q = QUESTION_RE.match(line)
        if m_q:
            flush()
            num = int(m_q.group(1) or m_q.group(2) or m_q.group(3))
            rest = m_q.group(4).strip()

            difficulty = None
            topic = "General"
            m_meta = re.match(r"^\[(Easy|Medium|Hard)\]\s*\[([^\]]+)\]\s*(.*)$", rest, re.I)
            if m_meta:
                difficulty = m_meta.group(1).lower()
                topic = m_meta.group(2).strip()
                rest = m_meta.group(3).strip()

            count = seen_q.get(num, 0) + 1
            seen_q[num] = count
            item_id = f"q_{num}" if count == 1 else f"q_{num}_{chr(96 + count)}"

            cur = {
                "item_id": item_id,
                "type": "question",
                "number": num,
                "topic": topic,
                "difficulty": difficulty,
                "stem_lines": [rest] if rest else [],
                "options": {},
                "correct_answer": None,
                "raw_answer": None,
                "solution": None,
                "sol_lines": [],
                "figures": [],
            }
            mode = "stem"
            continue

        if cur is None:
            continue

        if cur["type"] == "question":
            m_opt = OPTION_RE.match(line)
            if m_opt:
                lbl = (m_opt.group(1) or m_opt.group(2)).upper()
                cur["options"][lbl] = m_opt.group(3).strip()
                mode = None
                continue

            m_ans = ANS_RE.match(line)
            if m_ans:
                raw_ans = m_ans.group(1).strip()
                norm_ans = re.sub(r"^\(([A-Za-z])\)$", r"\1", raw_ans).upper()
                cur["raw_answer"] = norm_ans
                cur["correct_answer"] = norm_ans if norm_ans in {"A", "B", "C", "D"} else None
                mode = None
                continue

            m_sol = SOL_RE.match(line)
            if m_sol:
                sol_first = m_sol.group(1).strip()
                if sol_first:
                    cur["sol_lines"].append(sol_first)
                mode = "solution"
                continue

        if line:
            if mode == "solution":
                cur["sol_lines"].append(line)
            elif mode == "stem":
                cur["stem_lines"].append(line)

    flush()
    return {
        "verified": False,
        "raw_path": str(raw_path),
        "title": title,
        "subject": subject,
        "items": items,
    }


def main() -> None:
    out_dir = Path("eval/gold")
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = [
        (Path("data/raw/chapter_raw.txt"), out_dir / "kinematics_gold.json"),
        (Path("data/raw/newton_laws_raw.txt"), out_dir / "newton_laws_gold.json"),
    ]
    for src, dst in targets:
        data = parse_manuscript(src)
        dst.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote template ({len(data['items'])} items, verified=False) -> {dst}")


if __name__ == "__main__":
    main()
