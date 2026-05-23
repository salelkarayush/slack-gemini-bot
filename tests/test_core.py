"""
Unit tests for gemini.py and bot.py helpers.
Run with:  uv run python -m pytest tests/ -v
"""

import json
import pytest

from slack_gemini_bot.gemini import _build_prompt, _parse_json
from slack_gemini_bot.bot import _strip_mentions


# ── _strip_mentions ────────────────────────────────────────────────────────────

def test_strip_single_mention():
    assert _strip_mentions("<@U12345> button is broken") == "button is broken"


def test_strip_multiple_mentions():
    result = _strip_mentions("<@U12345> <@U99999> checkout is broken")
    assert result == "checkout is broken"


def test_strip_trailing_space():
    assert _strip_mentions("<@UABC123>   ") == ""


# ── _parse_json ────────────────────────────────────────────────────────────────

VALID_JSON = json.dumps(
    {"title": "Test", "body": "Body here", "labels": ["bug"]}
)


def test_parse_plain_json():
    parsed = _parse_json(VALID_JSON)
    assert parsed["title"] == "Test"
    assert parsed["labels"] == ["bug"]


def test_parse_json_with_markdown_fences():
    fenced = f"```json\n{VALID_JSON}\n```"
    parsed = _parse_json(fenced)
    assert parsed["title"] == "Test"


def test_parse_json_with_plain_fences():
    fenced = f"```\n{VALID_JSON}\n```"
    parsed = _parse_json(fenced)
    assert parsed["body"] == "Body here"


def test_parse_json_embedded_in_text():
    surrounded = f"Here is the result:\n{VALID_JSON}\nDone."
    parsed = _parse_json(surrounded)
    assert parsed["title"] == "Test"


def test_parse_json_raises_on_garbage():
    with pytest.raises(ValueError, match="Could not parse"):
        _parse_json("This is not JSON at all.")


# ── _build_prompt ──────────────────────────────────────────────────────────────

def test_build_prompt_contains_raw_text():
    prompt = _build_prompt("login page crashes on submit")
    assert "login page crashes on submit" in prompt


def test_build_prompt_contains_json_instruction():
    prompt = _build_prompt("anything")
    assert "JSON" in prompt


# ── enhance_issue raises without API key ──────────────────────────────────────

def test_enhance_issue_raises_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    from slack_gemini_bot.gemini import enhance_issue
    with pytest.raises(EnvironmentError, match="GEMINI_API_KEY"):
        enhance_issue("some issue text")
