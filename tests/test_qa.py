"""Unit tests for answer normalisation and format inference in src/qa.py."""

from src.qa import infer_answer_format, normalise_answer
from src.schema import Item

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
