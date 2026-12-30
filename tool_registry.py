from repository_inspector import RepositoryReport, inspect_repository


TOOLS = {
    "inspect_repository": inspect_repository,
}


def run_tool(tool_name: str, repository_id: str) -> RepositoryReport:
    """Run an approved repository tool by name."""
    tool = TOOLS.get(tool_name)
    if tool is None:
        raise ValueError(f"Unknown tool: {tool_name!r}")

    return tool(repository_id)
