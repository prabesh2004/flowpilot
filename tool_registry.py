from repository_inspector import RepositoryReport, inspect_repository


TOOLS = {
    "inspect_repository": inspect_repository,
}

TOOL_DESCRIPTIONS = {
    "inspect_repository": {
        "description": "Fetch basic facts about a public GitHub repository.",
        "input_schema": {
            "type": "object",
            "properties": {
                "repository_id": {
                    "type": "string",
                    "description": "A GitHub repository ID such as octocat/Hello-World.",
                },
            },
            "required": ["repository_id"],
            "additionalProperties": False,
        },
    },
}


def run_tool(tool_name: str, repository_id: str) -> RepositoryReport:
    """Run an approved repository tool by name."""
    tool = TOOLS.get(tool_name)
    if tool is None:
        raise ValueError(f"Unknown tool: {tool_name!r}")

    return tool(repository_id)
