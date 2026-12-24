"""Serve the dashboard and stream live in-memory market snapshots."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import threading
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from .order import Order, OrderSide
from .order_book import OrderBook
from .order_matching_engine import OrderMatchingEngine
from .order_simulator import OrderSimulator, SYMBOLS

logger = logging.getLogger(__name__)
POLL_INTERVAL_SECONDS = 0.1
PUSH_INTERVAL_SECONDS = 0.25
RECENT_LIMIT = 20
MAX_CLIENT_MESSAGE_CHARS = 256


class MarketDataService:
    """Own the simulator and matching engine and expose atomic read snapshots."""

    def __init__(self, interval: float = POLL_INTERVAL_SECONDS) -> None:
        if interval <= 0:
            raise ValueError("interval must be positive")
        self.interval = interval
        self.order_book = OrderBook()
        self.engine = OrderMatchingEngine(self.order_book)
        self.simulator = OrderSimulator(buffer=None)
        self._lock = threading.RLock()
        self._recent_orders: deque[dict[str, Any]] = deque(maxlen=500)
        self._sequence = 0
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def process_order(self, order: Order) -> dict[str, Any]:
        """Submit an order and retain its immediate outcome for the UI."""
        with self._lock:
            result = self.engine.submit(order)
            self._sequence += 1
            record = {
                "sequence": self._sequence,
                "order_id": order.order_id,
                "symbol": order.symbol,
                "side": order.order_side.value,
                "type": order.order_type.value,
                "price": order.price,
                "quantity": order.quantity,
                "status": result.order_status.value,
                "filled_quantity": result.filled_quantity,
                "resting_quantity": result.resting_quantity,
                "canceled_quantity": result.canceled_quantity,
            }
            self._recent_orders.append(record)
            return record.copy()

    def run_one_simulated_order(self) -> dict[str, Any]:
        return self.process_order(self.simulator.create_order())

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="order-simulator", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 2.0) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=timeout)
            if self._thread.is_alive():
                logger.warning("Simulator thread did not stop within %.1f seconds", timeout)

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                record = self.run_one_simulated_order()
                logger.debug(
                    "Simulated order processed: order_id=%d symbol=%s status=%s",
                    record["order_id"], record["symbol"], record["status"],
                )
            except Exception:
                logger.exception("Failed to process simulated order")
            self._stop_event.wait(self.interval)

    def snapshot(self, symbol: str) -> dict[str, Any]:
        if symbol not in SYMBOLS:
            raise ValueError("unsupported symbol")
        with self._lock:
            bids = self._levels(OrderSide.BUY, symbol, descending=True)
            asks = self._levels(OrderSide.SELL, symbol, descending=False)
            recent_orders = [row.copy() for row in self._recent_orders if row["symbol"] == symbol]
            recent_orders = list(reversed(recent_orders[-RECENT_LIMIT:]))
            trades = [
                {"sequence": index, **trade}
                for index, trade in enumerate(self.engine.trade_book.get_trades(), start=1)
                if trade["symbol"] == symbol
            ][-RECENT_LIMIT:]
            trades.reverse()
            return {
                "symbol": symbol,
                "sequence": self._sequence,
                "bids": bids,
                "asks": asks,
                "recent_orders": recent_orders,
                "recent_trades": trades,
            }

    def _levels(self, side: OrderSide, symbol: str, descending: bool) -> list[dict[str, int]]:
        price_levels = self.order_book.orders[side].get(symbol, {})
        prices = sorted(price_levels, reverse=descending)[:10]
        return [
            {
                "price": price,
                "quantity": sum(order.remaining_quantity for order in price_levels[price].values()),
            }
            for price in prices
        ]


def _same_origin(websocket: WebSocket) -> bool:
    origin = websocket.headers.get("origin")
    host = websocket.headers.get("host")
    if not origin or not host:
        return False
    parsed = urlsplit(origin)
    expected_scheme = "https" if websocket.scope.get("scheme") == "wss" else "http"
    return (
        parsed.scheme == expected_scheme
        and parsed.netloc.lower() == host.lower()
        and parsed.path in ("", "/")
        and not parsed.query
        and not parsed.fragment
        and parsed.username is None
    )


def _read_symbol_message(raw: str) -> str | None:
    if len(raw) > MAX_CLIENT_MESSAGE_CHARS:
        return None
    try:
        message = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(message, dict) or message.get("type") != "subscribe":
        return None
    if set(message) != {"type", "symbol"}:
        return None
    symbol = message.get("symbol")
    if not isinstance(symbol, str) or symbol not in SYMBOLS:
        return None
    return symbol


def create_app(
    service: MarketDataService | None = None,
    *,
    ui_dir: str | Path | None = None,
    start_simulator: bool = True,
) -> FastAPI:
    market = service or MarketDataService()
    static_dir = Path(ui_dir or os.environ.get("ORDERBOOK_UI_DIR", Path(__file__).resolve().parents[2] / "UI")).resolve()
    if not static_dir.is_dir():
        raise RuntimeError(f"UI directory does not exist: {static_dir}")

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if start_simulator:
            market.start()
        try:
            yield
        finally:
            if start_simulator:
                market.stop()

    app = FastAPI(title="Order Book Market Data", docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.market_data = market

    @app.websocket("/ws")
    async def stream_market_data(websocket: WebSocket) -> None:
        if not _same_origin(websocket):
            await websocket.close(code=1008, reason="same-origin connection required")
            return
        await websocket.accept()
        try:
            try:
                raw = await asyncio.wait_for(websocket.receive_text(), timeout=5.0)
            except asyncio.TimeoutError:
                await websocket.close(code=1008, reason="subscription timed out")
                return
            symbol = _read_symbol_message(raw)
            if symbol is None:
                await websocket.close(code=1008, reason="send a supported symbol subscription")
                return
            while True:
                await websocket.send_json(market.snapshot(symbol))
                try:
                    raw = await asyncio.wait_for(websocket.receive_text(), timeout=PUSH_INTERVAL_SECONDS)
                except asyncio.TimeoutError:
                    continue
                next_symbol = _read_symbol_message(raw)
                if next_symbol is None:
                    await websocket.close(code=1008, reason="invalid symbol subscription")
                    return
                symbol = next_symbol
        except WebSocketDisconnect:
            return
        except (RuntimeError, ValueError):
            logger.info("WebSocket client disconnected")

    app.mount("/", StaticFiles(directory=static_dir, html=True), name="ui")
    return app


app = create_app()


def main() -> None:
    import uvicorn

    host = os.environ.get("ORDERBOOK_HOST", "127.0.0.1")
    port = int(os.environ.get("ORDERBOOK_PORT", "8001"))
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info",
        ws_max_size=1024,
        ws_ping_interval=20,
        ws_ping_timeout=20,
    )


if __name__ == "__main__":
    main()
