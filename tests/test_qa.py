"""Unit tests for answer normalisation, format inference, and LaTeX/option QA rules in src/qa.py."""

from pathlib import Path

from src.qa import _check_latex_text, infer_answer_format, normalise_answer, run_qa
from src.schema import Chapter, Item

OPTS_4 = {"A": "1", "B": "2", "C": "3", "D": "4"}
OPTS_3 = {"A": "1", "B": "2", "C": "3"}


def test_numeric_parentheses_maps_within_options():
    assert normalise_answer("(3)", OPTS_4, "single") == ["C"]


def test_letter_answer():
    assert normalise_answer("C", OPTS_4, "single") == ["C"]


def test_multi_answer():
    assert normalise_answer("A, C", OPTS_4, "multi") == ["A", "C"]


def test_integer_answer():
    assert normalise_answer("600", None, "integer") == ["600"]


def test_out_of_range_letter_stays_E():
    assert normalise_answer("E", OPTS_4, "single") == ["E"]


def test_out_of_range_number_stays_5():
    assert normalise_answer("5", OPTS_4, "single") == ["5"]


def test_empty_answer():
    assert normalise_answer("", OPTS_4, "single") == []


def test_numeric_answer_exceeding_3_options_not_mapped():
    assert normalise_answer("4", OPTS_3, "single") == ["4"]


def test_infer_answer_format():
    int_item = Item(item_id="q_3", type="question", number=3, topic="T", stem="Find x", options=None, raw_answer="600")
    multi_item = Item(item_id="q_4", type="question", number=4, topic="T", stem="Pick", options=OPTS_4, raw_answer="A, C")
    single_item = Item(item_id="q_1", type="question", number=1, topic="T", stem="Pick", options=OPTS_4, raw_answer="(3)")
    assert infer_answer_format(int_item) == "integer"
    assert infer_answer_format(multi_item) == "multi"
    assert infer_answer_format(single_item) == "single"


def test_currency_dollar_not_flagged_but_math_dollar_is():
    assert _check_latex_text("$0.10", "option A", "q_1") == []
    assert _check_latex_text("Runs for $3\\text{ hours}$ and costs $0.10", "stem", "q_1") == []
    err_letter = _check_latex_text("$p = 4t^2", "stem", "q_8")
    assert len(err_letter) == 1 and err_letter[0].severity == "ERROR"
    err_cmd = _check_latex_text("$\\frac{1}{2}", "stem", "q_8")
    assert len(err_cmd) == 1 and err_cmd[0].severity == "ERROR"


def test_latex_whitelist_and_left_right():
    assert _check_latex_text("$\\frac{1}{2}\\sqrt{3}\\theta$", "stem", "q_1") == []
    warn = _check_latex_text("$\\boguscmd{x}$", "stem", "q_1")
    assert len(warn) == 1 and warn[0].severity == "WARNING"
    lr_err = _check_latex_text("$\\left( x + 1 )$", "stem", "q_1")
    assert len(lr_err) == 1 and lr_err[0].severity == "ERROR"


def test_duplicate_option_text_warning(tmp_path: Path):
    ch = Chapter(
        title="Test",
        subject="Physics",
        items=[
            Item(
                item_id="q_1",
                type="question",
                number=1,
                topic="T",
                stem="Find x",
                options={"A": "$2\\text{ m}$", "B": "2 m", "C": "4 m", "D": "6 m"},
                correct_answer="A",
                solution="x = 2 m",
            )
        ],
    )
    issues = run_qa(ch, assets_dir=Path("data/assets"), report_path=tmp_path / "qa.md")
    dup_warns = [i for i in issues if i.severity == "WARNING" and "Duplicate option text" in i.message]
    assert len(dup_warns) == 1
