# slack-gemini-bot

A Slack support bot that:

1. Listens for `@mentions` in any channel it has been added to.
2. Sends the raw message to the **Gemini CLI** which enhances it into a structured GitHub issue (title, markdown body, suggested labels).
3. Creates the issue on your GitHub repository via the GitHub REST API.
4. Replies in the Slack thread with the issue URL.

---

## Prerequisites

| Tool | Min version | Install |
|------|-------------|---------|
| Python | 3.12 | [python.org](https://python.org) |
| uv | latest | `pip install uv` |
| Node.js | 18 | [nodejs.org](https://nodejs.org) |
| Gemini CLI | latest | `npm install -g @google/gemini-cli` |

---

## Quick start

### 1 — Clone & install

```bash
git clone https://github.com/salelkarayush/slack-gemini-bot
cd slack-gemini-bot
uv sync
```

### 2 — Configure environment variables

```bash
cp .env.example .env
# then edit .env with your real tokens
```

See `.env.example` for details on each variable.

### 3 — Create and configure the Slack App

1. Go to <https://api.slack.com/apps> → **Create New App** → **From scratch**.
2. Under **OAuth & Permissions** → **Bot Token Scopes**, add:
   - `app_mentions:read`
   - `chat:write`
   - `channels:history`  *(needed if the bot reads threaded replies)*
3. Under **Event Subscriptions** → **Enable Events** → **Subscribe to bot events**:
   - `app_mention`
4. Under **Socket Mode** → **Enable Socket Mode** (toggle on).
5. Under **Basic Information** → **App-Level Tokens** → Create a token with scope `connections:write`.  This is your `SLACK_APP_TOKEN` (`xapp-…`).
6. Install the app to your workspace.  Copy the **Bot User OAuth Token** (`xoxb-…`) as `SLACK_BOT_TOKEN`.
7. Invite the bot to a channel: `/invite @your-bot-name`.

### 4 — Set up GitHub token

1. Go to <https://github.com/settings/tokens> → **Generate new token (classic)**.
2. Grant the `repo` scope.
3. Copy the token into `GITHUB_TOKEN` in `.env`.
4. Set `GITHUB_REPO` to `owner/repo-name`.

### 5 — Authenticate Gemini CLI

```bash
gemini          # first run — follow the browser OAuth flow
# or set GEMINI_API_KEY in .env for headless use
```

### 6 — Run

```bash
uv run slack-gemini-bot
```

---

## Usage

In any channel the bot has been invited to:

```
@support-bot  The "Submit" button on the checkout page is broken.
              Clicking it does nothing — no spinner, no error message.
              Started happening after last Thursday's deploy.
```

The bot will reply in the thread:

```
⏳ Got it! Enhancing with Gemini and creating the GitHub issue…

✅ GitHub issue created!  `bug`
Checkout submit button unresponsive after 2024-XX-XX deploy
https://github.com/owner/repo/issues/42
```

---

## Project structure

```
src/slack_gemini_bot/
├── app.py        Entry point — loads .env, starts Socket Mode handler
├── bot.py        Slack Bolt app + app_mention event handler
├── gemini.py     Gemini CLI subprocess wrapper → EnhancedIssue dict
└── github.py     PyGithub wrapper → creates issue, returns URL
```

---

## Customising the Gemini prompt

Edit `_SYSTEM_PROMPT` in `src/slack_gemini_bot/gemini.py` to change how issues
are structured, which sections are included, or which labels are suggested.

---

## License

MIT
