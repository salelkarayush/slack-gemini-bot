"""
LLM integration — supports Groq and Gemini as providers.

Controlled entirely by environment variables:

    LLM_PROVIDER    "groq" (default) | "gemini"
    LLM_MODEL       Model name.  Defaults per provider if not set:
                      groq    → llama-3.3-70b-versatile
                      gemini  → gemini-2.0-flash

    GROQ_API_KEY    Required when LLM_PROVIDER=groq
                    Free key at https://console.groq.com

    GEMINI_API_KEY  Required when LLM_PROVIDER=gemini
                    Free key at https://aistudio.google.com/apikey
"""

import json
import os
import re
import textwrap
from typing import TypedDict


class EnhancedIssue(TypedDict):
    title: str
    body: str
    labels: list[str]


# ── defaults ──────────────────────────────────────────────────────────────────

_DEFAULT_MODELS: dict[str, str] = {
    "groq":   "llama-3.3-70b-versatile",
    "gemini": "gemini-2.0-flash",
}

# ── shared prompt ─────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = textwrap.dedent("""\
    You are a GitHub issue writer. Given a raw support message from Slack,
    produce a well-structured GitHub issue in JSON.

    Rules:
    - "title"  → concise, imperative sentence, max 80 characters.
    - "body"   → markdown with these sections as relevant:
                   ## Description
                   ## Steps to Reproduce   (only for bugs)
                   ## Expected Behaviour
                   ## Actual Behaviour     (only for bugs)
                   ## Additional Context
    - "labels" → array; pick from: bug, enhancement, question, documentation,
                   help wanted, invalid.  Use [] if unsure.

    Return ONLY a valid JSON object — no markdown fences, no extra text.

    Example:
    {
      "title": "Checkout button unresponsive on payment page",
      "body": "## Description\\nClicking the checkout button on the payment page does nothing...\\n\\n## Steps to Reproduce\\n1. Add item to cart\\n2. Proceed to payment\\n3. Click 'Checkout'\\n\\n## Expected Behaviour\\nUser is redirected to confirmation page.\\n\\n## Actual Behaviour\\nNothing happens; no network request is made.",
      "labels": ["bug"]
    }
""")


# ── JSON extraction ───────────────────────────────────────────────────────────

def _parse_json(raw_output: str) -> dict:
    """
    Extract the first JSON object from an LLM response.
    Strips optional markdown code fences before parsing.
    """
    clean = re.sub(r"```(?:json)?\s*", "", raw_output, flags=re.IGNORECASE)
    clean = clean.replace("```", "").strip()

    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", clean, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    raise ValueError(
        f"Could not parse LLM output as JSON.\nRaw output:\n{raw_output[:500]}"
    )


# ── provider implementations ──────────────────────────────────────────────────

def _call_groq(raw_text: str, model: str) -> str:
    """Call Groq chat completions API."""
    from groq import Groq  # imported lazily so Gemini-only installs still work

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY is not set. Get a free key at https://console.groq.com"
        )

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user",   "content": raw_text},
        ],
        temperature=0.2,
        max_tokens=1024,
    )
    return response.choices[0].message.content.strip()


def _call_gemini(raw_text: str, model: str) -> str:
    """Call Gemini generate content API."""
    from google import genai          # imported lazily so Groq-only installs still work
    from google.genai import types

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY is not set. Get a key at https://aistudio.google.com/apikey"
        )

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=f"{_SYSTEM_PROMPT}\nRaw Slack message:\n{raw_text}",
        config=types.GenerateContentConfig(
            temperature=0.2,
            max_output_tokens=1024,
        ),
    )
    return response.text.strip()


# ── public API ────────────────────────────────────────────────────────────────

def enhance_issue(raw_text: str) -> EnhancedIssue:
    """
    Enhance a raw Slack message into a structured GitHub issue using the
    configured LLM provider.

    Reads:
        LLM_PROVIDER  – "groq" (default) | "gemini"
        LLM_MODEL     – model name override (provider default used if unset)

    Returns:
        EnhancedIssue with keys: title (str), body (str), labels (list[str])

    Raises:
        EnvironmentError  – missing API key or unknown provider
        RuntimeError      – API call failed
        ValueError        – response could not be parsed as JSON
    """
    provider = os.environ.get("LLM_PROVIDER", "groq").lower().strip()
    model    = os.environ.get("LLM_MODEL") or _DEFAULT_MODELS.get(provider, _DEFAULT_MODELS["groq"])

    if provider == "groq":
        raw_output = _call_groq(raw_text, model)
    elif provider == "gemini":
        raw_output = _call_gemini(raw_text, model)
    else:
        raise EnvironmentError(
            f"Unknown LLM_PROVIDER={provider!r}. Valid options: groq, gemini"
        )

    data   = _parse_json(raw_output)
    title  = str(data.get("title", "Untitled Issue")).strip()[:80]
    body   = str(data.get("body",  raw_text)).strip()
    labels = [str(l).strip() for l in data.get("labels", []) if l]

    return EnhancedIssue(title=title, body=body, labels=labels)
