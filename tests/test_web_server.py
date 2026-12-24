import unittest
import time
from pathlib import Path

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from orderbook.order import Order, OrderSide, OrderType
from orderbook.web_server import MarketDataService, create_app


def make_order(order_id, side, price, quantity, symbol="GOOG"):
    return Order(
        order_id=order_id,
        symbol=symbol,
        price=price,
        quantity=quantity,
        order_type=OrderType.LIMIT,
        order_side=side,
    )


class MarketDataServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = MarketDataService()

    def test_snapshot_contains_live_book_submission_and_trade(self):
        ask_result = self.service.process_order(make_order(1, OrderSide.SELL, 100, 5))
        buy_result = self.service.process_order(make_order(2, OrderSide.BUY, 100, 3))

        self.assertEqual(ask_result["status"], "RESTING")
        self.assertEqual(buy_result["status"], "FILLED")
        snapshot = self.service.snapshot("GOOG")

        self.assertEqual(snapshot["symbol"], "GOOG")
        self.assertEqual(snapshot["asks"], [{"price": 100, "quantity": 2}])
        self.assertEqual(snapshot["bids"], [])
        self.assertEqual([row["order_id"] for row in snapshot["recent_orders"]], [2, 1])
        self.assertEqual(snapshot["recent_orders"][0]["filled_quantity"], 3)
        self.assertEqual(snapshot["recent_trades"], [{
            "sequence": 1,
            "symbol": "GOOG",
            "buy_order_id": 2,
            "sell_order_id": 1,
            "quantity": 3,
            "price": 100,
        }])

    def test_snapshot_is_symbol_scoped_and_book_levels_are_price_sorted(self):
        for index, price in enumerate((90, 96, 93, 99, 95, 92, 98, 91, 97, 94, 100, 89), start=10):
            self.service.process_order(make_order(index, OrderSide.BUY, price, 1))
        self.service.process_order(make_order(50, OrderSide.SELL, 77, 4, symbol="AAPL"))

        goog = self.service.snapshot("GOOG")
        aapl = self.service.snapshot("AAPL")
        self.assertEqual([row["price"] for row in goog["bids"]], list(range(100, 90, -1)))
        self.assertEqual(goog["asks"], [])
        self.assertEqual(aapl["bids"], [])
        self.assertEqual(aapl["asks"], [{"price": 77, "quantity": 4}])
        with self.assertRaises(ValueError):
            self.service.snapshot("UNKNOWN")

    def test_background_simulator_generates_orders_and_stops(self):
        service = MarketDataService(interval=0.01)
        service.start()
        try:
            deadline = time.monotonic() + 1.0
            while service.snapshot("GOOG")["sequence"] == 0 and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertGreater(service.snapshot("GOOG")["sequence"], 0)
        finally:
            service.stop()
        self.assertFalse(service._thread.is_alive())


class WebSocketDashboardTests(unittest.TestCase):
    def test_static_ui_and_websocket_stream_live_snapshot(self):
        service = MarketDataService()
        service.process_order(make_order(1, OrderSide.BUY, 100, 7))
        app = create_app(service, ui_dir=Path(__file__).parents[1] / "UI", start_simulator=False)

        with TestClient(app) as client:
            response = client.get("/")
            self.assertEqual(response.status_code, 200)
            self.assertIn("Order Book", response.text)

            with client.websocket_connect("/ws", headers={"origin": "http://testserver"}) as websocket:
                websocket.send_json({"type": "subscribe", "symbol": "GOOG"})
                snapshot = websocket.receive_json()
                self.assertEqual(snapshot["symbol"], "GOOG")
                self.assertEqual(snapshot["bids"], [{"price": 100, "quantity": 7}])
                self.assertEqual(snapshot["recent_orders"][0]["order_id"], 1)

                websocket.send_json({"type": "subscribe", "symbol": "AAPL"})
                changed_symbol = websocket.receive_json()
                self.assertEqual(changed_symbol["symbol"], "AAPL")
                self.assertEqual(changed_symbol["bids"], [])

    def test_websocket_rejects_unsupported_subscription(self):
        app = create_app(MarketDataService(), ui_dir=Path(__file__).parents[1] / "UI", start_simulator=False)
        with TestClient(app) as client:
            with client.websocket_connect("/ws", headers={"origin": "http://testserver"}) as websocket:
                websocket.send_json({"type": "subscribe", "symbol": "UNKNOWN"})
                with self.assertRaises(WebSocketDisconnect):
                    websocket.receive_json()


if __name__ == "__main__":
    unittest.main()
