import logging
from unittest.mock import patch

import pytest

from repository_inspector import RepositoryTimeoutError
from repository_workflow import run_repository_workflow


def test_repository_workflow_runs_inspector_logs_success_and_returns_report(caplog):
    caplog.set_level(logging.INFO, logger="repository_workflow")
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
    assert (
        "repository_workflow",
        logging.INFO,
        "Repository report built",
    ) in caplog.record_tuples


def test_repository_workflow_passes_timeout_back_without_logging_success(caplog):
    caplog.set_level(logging.INFO, logger="repository_workflow")

    with patch("repository_workflow.run_tool", side_effect=RepositoryTimeoutError):
        with pytest.raises(RepositoryTimeoutError):
            run_repository_workflow("octocat/Hello-World")

    assert (
        "repository_workflow",
        logging.INFO,
        "Repository report built",
    ) not in caplog.record_tuples
