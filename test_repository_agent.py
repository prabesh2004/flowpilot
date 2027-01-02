from unittest.mock import Mock, patch

import pytest

from repository_agent import answer_repository_question
from tool_registry import TOOL_DESCRIPTIONS, TOOLS


def test_repository_agent_gives_tool_result_back_before_answering():
    question = "How many stars does octocat/Hello-World have?"
    report = {
        "name": "Hello-World",
        "description": None,
        "language": None,
        "stars": 42,
        "url": "https://github.com/octocat/Hello-World",
    }
    choose_tool = Mock(
        return_value=("inspect_repository", {"repository_id": "octocat/Hello-World"}),
    )
    inspector = Mock(return_value=report)
    write_answer = Mock(return_value="Hello-World has 42 stars.")

    with patch.dict(TOOLS, {"inspect_repository": inspector}):
        answer = answer_repository_question(question, choose_tool, write_answer)

    choose_tool.assert_called_once_with(question, TOOL_DESCRIPTIONS)
    inspector.assert_called_once_with("octocat/Hello-World")
    write_answer.assert_called_once_with(question, report)
    assert answer == "Hello-World has 42 stars."


def test_repository_agent_stops_when_the_model_requests_an_unapproved_tool():
    choose_tool = Mock(
        return_value=("unknown_tool", {"repository_id": "octocat/Hello-World"}),
    )
    inspector = Mock()
    write_answer = Mock()

    with patch.dict(TOOLS, {"inspect_repository": inspector}):
        with pytest.raises(ValueError, match="Unknown tool: 'unknown_tool'"):
            answer_repository_question("How many stars?", choose_tool, write_answer)

    inspector.assert_not_called()
    write_answer.assert_not_called()
