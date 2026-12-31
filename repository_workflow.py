from repository_inspector import RepositoryReport
from tool_registry import run_tool


def run_repository_workflow(repository_id: str) -> RepositoryReport:
    """Run the approved inspector for a basic repository report."""
    return run_tool("inspect_repository", repository_id)
