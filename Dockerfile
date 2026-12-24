FROM python:3.14-alpine

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENV ORDERBOOK_HOST=0.0.0.0 ORDERBOOK_PORT=8000 ORDERBOOK_UI_DIR=/app/UI
WORKDIR /app

COPY pyproject.toml .
COPY src/ src/
COPY UI/ UI/
RUN python -m pip install --no-cache-dir . \
    && adduser -D -H app

USER app
EXPOSE 8000
ENTRYPOINT ["python", "-m"]
CMD ["orderbook.web_server"]
