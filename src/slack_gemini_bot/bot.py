"""
Slack Bolt app + event handlers.

The bot listens for app_mention events.  When tagged, it:
  1. Strips the @mention from the message text.
  2. Calls Gemini CLI to enhance the raw description into a structured issue.
  3. Creates the GitHub issue.
  4. Replies in the same thread with the issue URL.

The App object is created by `create_app()` so that app.py can call
load_dotenv() first — otherwise SLACK_BOT_TOKEN isn't set yet when
this module is imported.
"""

import logging
import os
import re

from slack_bolt import App

from .llm import enhance_issue
from .github import create_github_issue

log = logging.getLogger(__name__)

# Regex that matches any <@UXXXXXXXX> mention token
_MENTION_RE = re.compile(r"<@[A-Z0-9]+>")


def _strip_mentions(text: str) -> str:
    """Remove all @mention tokens and normalise whitespace."""
    return _MENTION_RE.sub("", text).strip()


def create_app() -> App:
    """
    Instantiate and configure the Bolt App.
    Call this *after* load_dotenv() so SLACK_BOT_TOKEN is available.
    """
    token = os.environ.get("SLACK_BOT_TOKEN")
    if not token:
        raise EnvironmentError("SLACK_BOT_TOKEN is not set.")

    bolt_app = App(token=token)
    _register_handlers(bolt_app)
    return bolt_app


# ── event handlers ────────────────────────────────────────────────────────────

def _register_handlers(bolt_app: App) -> None:
    """Attach all event listeners to the Bolt app."""

    @bolt_app.event("app_mention")
    def handle_mention(event: dict, say, logger):
        """Entry point for every @mention of the bot."""
        raw_text = event.get("text", "")
        user = event.get("user")          # Slack user ID
        thread_ts = event.get("thread_ts") or event.get("ts")  # reply in thread

        issue_text = _strip_mentions(raw_text)

        # ── guard: nothing useful in the message ─────────────────────────────
        if not issue_text:
            say(
                text=(
                    "👋 Hi! Mention me with a brief description of the issue and I'll "
                    "enhance it with Gemini and open a GitHub issue for you.\n\n"
                    "*Example:*\n> @support-bot Button on checkout page does nothing when clicked"
                ),
                thread_ts=thread_ts,
            )
            return

        # ── step 1: acknowledge immediately so the user knows we got it ───────
        say(
            text="Sure! Give me a moment ⏳",
            thread_ts=thread_ts,
        )

        # ── step 2: enhance with Gemini ───────────────────────────────────────
        try:
            enhanced = enhance_issue(issue_text)
            logger.info(
                "Gemini enhanced issue: title=%r labels=%r",
                enhanced["title"],
                enhanced["labels"],
            )
        except FileNotFoundError as exc:
            logger.error("Gemini CLI not found: %s", exc)
            say(
                text=(
                    "❌ *Gemini CLI not found.*\n"
                    "Please install it with:\n```npm install -g @google/gemini-cli```"
                ),
                thread_ts=thread_ts,
            )
            return
        except Exception as exc:
            logger.exception("Gemini enhancement failed")
            say(
                text=f"❌ Gemini error: `{exc}`\nPosting issue with the original text instead.",
                thread_ts=thread_ts,
            )
            # Fallback: use the raw text as-is
            enhanced = {
                "title": issue_text[:80],
                "body": issue_text,
                "labels": [],
            }

        # ── step 3: create GitHub issue ───────────────────────────────────────
        try:
            issue_url = create_github_issue(
                title=enhanced["title"],
                body=enhanced["body"],
                labels=enhanced.get("labels", []),
                slack_user=user,
            )
            logger.info("GitHub issue created: %s", issue_url)
        except EnvironmentError as exc:
            logger.error("GitHub config error: %s", exc)
            say(text=f"❌ Configuration error: `{exc}`", thread_ts=thread_ts)
            return
        except Exception as exc:
            logger.exception("GitHub issue creation failed")
            say(text=f"❌ GitHub error: `{exc}`", thread_ts=thread_ts)
            return

        # ── step 4: report success ────────────────────────────────────────────
        label_str = (
            "  •  " + "  ".join(f"`{l}`" for l in enhanced["labels"])
            if enhanced.get("labels")
            else ""
        )
        say(
            text=(
                f"✅ *GitHub issue created!*{label_str}\n"
                f"*{enhanced['title']}*\n"
                f"{issue_url}"
            ),
            thread_ts=thread_ts,
        )
