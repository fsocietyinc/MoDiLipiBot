FROM python:3.13-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
COPY uv.lock pyproject.toml README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project
COPY src/ src/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

FROM python:3.13-slim AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends libfribidi0 libstdc++6 libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1001 --shell /usr/sbin/nologin appuser
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
COPY --from=build /app/.venv /app/.venv
USER appuser
RUN python -c "from PIL import features; from modilipi_bot.quote2image import render_png; assert features.check('raqm') and render_png('𑘦𑘻𑘚𑘲')"
RUN python -c "from modilipi_bot.indicxlit import model; assert model().predict('prasad') == 'प्रसाद'"
ENTRYPOINT ["bot"]
