"""
GitHub integration.

Creates issues on a target repository using PyGithub.

Environment variables read here:
    GITHUB_TOKEN  – personal access token with `repo` scope
    GITHUB_REPO   – target repository in "owner/repo" format
                    e.g.  salelkarayush/my-project
"""

import os

from github import Github, GithubException


def _get_repo():
    token = os.environ.get("GITHUB_TOKEN")
    repo_name = os.environ.get("GITHUB_REPO")

    if not token:
        raise EnvironmentError("GITHUB_TOKEN environment variable is not set.")
    if not repo_name:
        raise EnvironmentError("GITHUB_REPO environment variable is not set.")

    g = Github(token)
    return g.get_repo(repo_name)


def create_github_issue(
    title: str,
    body: str,
    labels: list[str] | None = None,
    slack_user: str | None = None,
) -> str:
    """
    Create a GitHub issue and return its HTML URL.

    Args:
        title:      Issue title
        body:       Issue body (markdown)
        labels:     Optional list of label names.  Labels that don't exist on
                    the repo are silently skipped rather than crashing.
        slack_user: Optional Slack user ID appended as a footer note.

    Returns:
        The HTML URL of the created issue, e.g.
        "https://github.com/owner/repo/issues/42"
    """
    repo = _get_repo()

    # Append Slack origin footer
    if slack_user:
        body = f"{body}\n\n---\n_Reported via Slack by <@{slack_user}>_"

    issue_kwargs: dict = {"title": title, "body": body}

    # Resolve label objects; skip unknown labels gracefully
    if labels:
        existing_label_names = {lbl.name.lower() for lbl in repo.get_labels()}
        resolved = [l for l in labels if l.lower() in existing_label_names]
        if resolved:
            issue_kwargs["labels"] = resolved

    try:
        issue = repo.create_issue(**issue_kwargs)
    except GithubException as exc:
        raise RuntimeError(
            f"GitHub API error ({exc.status}): {exc.data.get('message', exc)}"
        ) from exc

    return issue.html_url
