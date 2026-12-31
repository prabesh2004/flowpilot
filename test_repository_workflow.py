from unittest.mock import patch

from repository_workflow import run_repository_workflow


def test_repository_workflow_runs_inspector_and_returns_report():
    repository_id = "octocat/Hello-World"
    expected_report = {
        "name": "Hello-World",
        "description": None,
        "language": None,
        "stars": 42,
        "url": "https://github.com/octocat/Hello-World",
    }

    with patch("repository_workflow.run_tool", return_value=expected_report) as mock_run:
        report = run_repository_workflow(repository_id)

    mock_run.assert_called_once_with("inspect_repository", repository_id)
    assert report == expected_report
