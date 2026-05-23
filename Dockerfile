# Use a slim Python 3.12 image as the base
FROM python:3.12-slim

# Install uv for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Set the working directory in the container
WORKDIR /app

# Copy the dependency files first to leverage Docker's layer caching
COPY pyproject.toml uv.lock ./

# Install dependencies (frozen to ensure same versions as local)
# --no-install-project tells uv not to try and install the bot yet
RUN uv sync --frozen --no-install-project --no-dev

# Copy the source code into the container
COPY src ./src
COPY README.md ./

# Now install the project itself
RUN uv sync --frozen --no-dev

# The bot requires several environment variables to function:
# SLACK_BOT_TOKEN, SLACK_APP_TOKEN, GITHUB_TOKEN, GITHUB_REPO.
# These should be configured in the Koyeb dashboard, not hardcoded here.

# Start the bot using the script defined in pyproject.toml
CMD ["uv", "run", "slack-gemini-bot"]
