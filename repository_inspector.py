from typing import TypedDict

import httpx


GITHUB_API_BASE_URL = "https://api.github.com"
GITHUB_API_HEADERS = {"Accept": "application/vnd.github+json"}
REQUEST_TIMEOUT_SECONDS = 10.0


class InvalidRepositoryIdError(ValueError):
    """Raised when a repository identifier is malformed."""


class RepositoryRequestError(Exception):
    """Raised when repository metadata cannot be retrieved from GitHub."""


class RepositoryNotFoundError(RepositoryRequestError):
    """Raised when a public repository cannot be found or accessed."""


class RepositoryTimeoutError(RepositoryRequestError):
    """Raised when a request to GitHub times out."""


class RepositoryDataError(Exception):
    """Raised when GitHub returns incomplete or malformed repository data."""


class RepositoryReport(TypedDict):
    """The small, stable repository report exposed by FlowPilot."""

    name: str
    description: str | None
    language: str | None
    stars: int
    url: str


def parse_repository_id(repository_id: str) -> tuple[str, str]:
    """Validate and split an owner/repo identifier."""
    stripped_id = repository_id.strip()
    parts = stripped_id.split("/")

    if len(parts) != 2:
        raise InvalidRepositoryIdError(
            "Invalid repository identifier. Expected format: 'owner/repo'."
        )

    owner, repo = parts
    if not owner or not repo:
        raise InvalidRepositoryIdError(
            "Invalid repository identifier. Owner and repo cannot be empty."
        )

    return owner, repo


def build_repository_api_url(repository_id: str) -> str:
    """Build the fixed GitHub API URL for a validated repository identifier."""
    owner, repo = parse_repository_id(repository_id)
    return f"{GITHUB_API_BASE_URL}/repos/{owner}/{repo}"


def fetch_repository_metadata(repository_id: str) -> dict[str, object]:
    """Fetch raw metadata for a public GitHub repository."""
    url = build_repository_api_url(repository_id)

    try:
        response = httpx.get(
            url,
            headers=GITHUB_API_HEADERS,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except httpx.TimeoutException as error:
        raise RepositoryTimeoutError(
            f"GitHub request timed out while inspecting '{repository_id}'."
        ) from error
    except httpx.HTTPStatusError as error:
        status_code = error.response.status_code
        if status_code == 404:
            raise RepositoryNotFoundError(
                f"Public repository '{repository_id}' was not found or is not accessible."
            ) from error
        raise RepositoryRequestError(
            f"GitHub request failed with status {status_code}."
        ) from error
    except httpx.RequestError as error:
        raise RepositoryRequestError(
            f"Could not connect to GitHub while inspecting '{repository_id}'."
        ) from error

    try:
        metadata = response.json()
    except ValueError as error:
        raise RepositoryDataError("GitHub returned invalid JSON.") from error

    if not isinstance(metadata, dict):
        raise RepositoryDataError("GitHub response must be a JSON object.")

    return metadata


def build_repository_report(metadata: dict[str, object]) -> RepositoryReport:
    """Transform raw GitHub metadata into FlowPilot's stable report shape."""
    name = metadata.get("name")
    description = metadata.get("description")
    language = metadata.get("language")
    stars = metadata.get("stargazers_count")
    url = metadata.get("html_url")

    if not isinstance(name, str) or not name:
        raise RepositoryDataError("GitHub response is missing a valid 'name'.")
    if description is not None and not isinstance(description, str):
        raise RepositoryDataError("GitHub response has an invalid 'description'.")
    if language is not None and not isinstance(language, str):
        raise RepositoryDataError("GitHub response has an invalid 'language'.")
    if type(stars) is not int or stars < 0:
        raise RepositoryDataError(
            "GitHub response is missing a valid 'stargazers_count'."
        )
    if not isinstance(url, str) or not url.startswith("https://github.com/"):
        raise RepositoryDataError("GitHub response is missing a valid 'html_url'.")

    return {
        "name": name,
        "description": description,
        "language": language,
        "stars": stars,
        "url": url,
    }


def inspect_repository(repository_id: str) -> RepositoryReport:
    """Fetch and return a structured report for a public GitHub repository."""
    metadata = fetch_repository_metadata(repository_id)
    return build_repository_report(metadata)
