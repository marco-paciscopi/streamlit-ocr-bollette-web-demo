# # Install uv
# FROM python:3.12-slim AS builder
# COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# # Change the working directory to the `src` directory
# WORKDIR /src

# # Install dependencies --frozen
# RUN --mount=type=cache,target=/root/.cache/uv \
#     --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
#     uv sync --no-install-project --no-editable

# # Copy the project into the intermediate image --frozen
# COPY /src /src
# COPY pyproject.toml /src/pyproject.toml

# # Sync the project
# RUN --mount=type=cache,target=/root/.cache/uv \
#     uv sync --no-editable

# FROM python:3.12-slim

# # Copy the environment, but not the source code
# COPY --from=builder --chown=src:src /src/.venv /src/.venv
# WORKDIR /src

# # Run the application
# ENTRYPOINT [".venv/bin/fastapi", "run", "main.py", "--proxy-headers", "--port", "8080", "--workers", "2"]

FROM python:3.12-slim

# Install uv.
# COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Copy the application into the container.
COPY /src /src
COPY pyproject.toml /src/pyproject.toml

# Install the application dependencies.
WORKDIR /src
RUN --mount=from=ghcr.io/astral-sh/uv:latest,source=/uv,target=/bin/uv \
uv pip install -r pyproject.toml --system --no-cache --compile-bytecode
# RUN uv pip install -r pyproject.toml --system --no-cache --compile-bytecode

# Run the application.
CMD ["fastapi", "run", "main.py", "--proxy-headers", "--port", "8080", "--workers", "2"]
