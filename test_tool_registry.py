from repository_inspector import inspect_repository
from tool_registry import TOOLS


def test_registry_contains_repository_inspector():
    assert TOOLS["inspect_repository"] is inspect_repository
