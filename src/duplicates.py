"""Optional near-duplicate question detection using sentence-transformers + numeric check."""

from dataclasses import dataclass
import re

from src.schema import Chapter

MODEL_NAME = "all-MiniLM-L6-v2"
_MODEL = None

_NUM_UNIT_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(m/s\^?2|m/s²|m/s|km/h|kg\s*m/s|kg|N\.?s|N|m|s|deg|°)?"
)


@dataclass
class DuplicatePair:
    item_a: str
    item_b: str
    similarity: float
    kind: str  # "duplicate" or "same-wording-different-numbers"


def is_available() -> bool:
    """Return True if sentence-transformers can be imported."""
    try:
        import sentence_transformers  # noqa: F401
        return True
    except ImportError:
        return False


def _get_model():
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer

        try:
            _MODEL = SentenceTransformer(MODEL_NAME, local_files_only=True)
        except Exception:
            _MODEL = SentenceTransformer(MODEL_NAME)
    return _MODEL


def question_to_text(stem: str, options: dict[str, str] | None) -> str:
    """Combine stem and options into a single string for embedding."""
    parts = [stem or ""]
    if options:
        for k in sorted(options.keys()):
            parts.append(f"{k}) {options[k]}")
    return " ".join(parts).strip()


def extract_numbers_and_units(text: str) -> list[str]:
    """Extract normalized (number, unit) tokens from question text."""
    s = (text or "").replace("$", "")
    s = re.sub(r"\\text\{([^{}]*)\}", r"\1", s)
    s = s.replace("^\\circ", "°").replace("²", "^2")
    tokens: list[str] = []
    for num_str, unit in _NUM_UNIT_RE.findall(s):
        norm_num = str(float(num_str)).rstrip("0").rstrip(".") if "." in num_str else str(int(num_str))
        norm_unit = (unit or "").replace(" ", "").lower()
        tokens.append(f"{norm_num}{norm_unit}")
    return sorted(tokens)


def classify_pair(text_a: str, text_b: str, similarity: float, threshold: float) -> str | None:
    """Classify a pair given similarity and numeric/unit sets."""
    if similarity < threshold:
        return None
    nums_a = extract_numbers_and_units(text_a)
    nums_b = extract_numbers_and_units(text_b)
    if nums_a != nums_b:
        return "same-wording-different-numbers"
    return "duplicate"


def find_duplicates(
    chapter: Chapter,
    threshold: float = 0.80,
) -> tuple[list[DuplicatePair], bool]:
    """Find near-duplicate questions in a Chapter. Returns (pairs, library_available)."""
    if not is_available():
        print(
            "[duplicates] sentence-transformers not installed; skipping near-duplicate check."
        )
        return [], False

    questions = [it for it in chapter.items if it.type == "question"]
    if len(questions) < 2:
        return [], True

    texts = [question_to_text(q.stem, q.options) for q in questions]
    model = _get_model()
    embs = model.encode(texts, normalize_embeddings=True)

    pairs: list[DuplicatePair] = []
    for i in range(len(questions)):
        for j in range(i + 1, len(questions)):
            sim = float(embs[i] @ embs[j])
            kind = classify_pair(texts[i], texts[j], sim, threshold)
            if kind is not None:
                pairs.append(
                    DuplicatePair(
                        item_a=questions[i].item_id,
                        item_b=questions[j].item_id,
                        similarity=sim,
                        kind=kind,
                    )
                )

    pairs.sort(key=lambda p: p.similarity, reverse=True)
    return pairs, True
