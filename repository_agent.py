from collections.abc import Callable, Mapping

from repository_inspector import RepositoryReport
from tool_registry import TOOL_DESCRIPTIONS, run_tool_with_inputs


def answer_repository_question(
    question: str,
    choose_tool: Callable[[str, Mapping[str, object]], tuple[object, object]],
    write_answer: Callable[[str, RepositoryReport], str],
) -> str:
    """Answer a repository question with one approved tool call."""
    tool_name, inputs = choose_tool(question, TOOL_DESCRIPTIONS)
    report = run_tool_with_inputs(tool_name, inputs)
    return write_answer(question, report)
