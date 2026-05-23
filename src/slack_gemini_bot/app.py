"""
Entry point for the Slack Gemini Bot.

Uses Socket Mode so no public URL / reverse proxy is needed.
Socket Mode requires a separate App-Level Token (xapp-…) in addition to
the Bot Token (xoxb-…).
"""

import logging
import os
import sys

from dotenv import load_dotenv
from slack_bolt.adapter.socket_mode import SocketModeHandler

from .bot import create_app


def _check_env() -> list[str]:
    """Return a list of missing required environment variables."""
    required = [
        "SLACK_BOT_TOKEN",
        "SLACK_APP_TOKEN",
        "GITHUB_TOKEN",
        "GITHUB_REPO",
    ]
    return [v for v in required if not os.environ.get(v)]


def main() -> None:
    # Load .env first so all env checks and App() see the values
    load_dotenv()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
        datefmt="%H:%M:%S",
    )
    log = logging.getLogger(__name__)

    missing = _check_env()
    if missing:
        log.error(
            "Missing environment variables: %s\n"
            "Copy .env.example → .env and fill in the values.",
            ", ".join(missing),
        )
        sys.exit(1)

    log.info("Starting Slack Gemini Bot (Socket Mode)…")
    log.info("Posting issues to GitHub repo: %s", os.environ["GITHUB_REPO"])

    app = create_app()
    handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
    handler.start()


if __name__ == "__main__":
    main()
