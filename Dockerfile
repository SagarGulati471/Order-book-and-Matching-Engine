FROM python:3.14-alpine

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml .
COPY src/ src/
RUN python -m pip install --no-cache-dir . \
    && adduser -D -H app

USER app
ENTRYPOINT ["python", "-m"]
CMD ["orderbook", "--live"]
