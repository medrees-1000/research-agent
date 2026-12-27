FROM python:3.12-slim

RUN pip install --no-cache-dir uv
WORKDIR /srv

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
COPY agents ./agents
COPY tools ./tools

RUN useradd --create-home appuser
USER appuser

ENV PATH="/srv/.venv/bin:$PATH"
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
