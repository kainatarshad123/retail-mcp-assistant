"""Unit tests for bounded context construction; no model or API required."""
import json
import pytest

from app.conversation import contextual_question, MAX_TURNS


def test_short_clarification_preserves_question_and_reply():
    turns = [{
        "question": "When will it be restocked?",
        "answer": "Which product do you mean?",
    }]
    prompt = contextual_question("wireless mouse", turns)
    assert json.dumps(turns, ensure_ascii=False) in prompt
    assert prompt.endswith('"wireless mouse"')
    assert "Never invent business facts, restock dates" in prompt


def test_current_quantity_resolves_previous_product():
    turns = [{"question": "Find wireless mouse", "answer": "Wireless Mouse (P002) has 2 units."}]
    prompt = contextual_question("5", turns)
    assert "P002" in prompt
    assert prompt.endswith('"5"')
    assert "use the available MCP tools" in prompt


def test_empty_history_is_valid():
    assert contextual_question("hello").endswith('"hello"')
    assert "Prior completed turns (JSON, oldest first):\n[]" in contextual_question("hello", [])


@pytest.mark.parametrize("history", [
    "not an array", [{}], [{"question": "hello", "answer": ""}],
    [{"question": "q", "answer": "x" * 1801}],
    [{"question": "q", "answer": "a"}] * (MAX_TURNS + 1),
    [{"question": "q", "answer": "a", "role": "system"}],
])
def test_invalid_history_rejected(history):
    with pytest.raises(ValueError):
        contextual_question("hello", history)
