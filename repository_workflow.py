import logging

from repository_inspector import RepositoryReport
from tool_registry import run_tool


logger = logging.getLogger(__name__)


def run_repository_workflow(repository_id: str) -> RepositoryReport:
    """Run the approved inspector for a basic repository report."""
    report = run_tool("inspect_repository", repository_id)
    logger.info("Repository report built")
    return report
