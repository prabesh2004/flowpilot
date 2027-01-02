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


def run_tool_with_inputs(tool_name: object, inputs: object) -> RepositoryReport:
    """Check raw tool inputs before handing them to the runner."""
    if not isinstance(tool_name, str):
        raise ValueError("Tool name must be a string.")
    if not isinstance(inputs, dict):
        raise ValueError("Tool inputs must be an object.")
    if len(inputs) != 1 or "repository_id" not in inputs:
        raise ValueError("Tool inputs must contain only repository_id.")

    repository_id = inputs["repository_id"]
    if not isinstance(repository_id, str):
        raise ValueError("repository_id must be a string.")

    return run_tool(tool_name, repository_id)
