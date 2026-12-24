import unittest

from orderbook.order import Order, OrderSide, OrderType
from orderbook.order_book import OrderBook
from orderbook.order_matching_engine import OrderMatchingEngine, OrderStatus, SubmissionResult


def limit(
    order_id: int, side: OrderSide, price: int, quantity: int, symbol: str = "GOOG"
) -> Order:
    return Order(order_id, symbol, quantity, price, side, OrderType.LIMIT)


class MatchingEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.book = OrderBook()
        self.engine = OrderMatchingEngine(self.book)

    def test_matches_only_within_the_same_symbol(self) -> None:
        goog_ask = limit(1, OrderSide.SELL, 101, 2)
        aapl_bid = limit(2, OrderSide.BUY, 103, 2, "AAPL")
        self.engine.submit(goog_ask)
        self.engine.submit(aapl_bid)

        self.assertEqual(self.engine.trade_book.get_trades(), [])
        self.assertEqual(goog_ask.remaining_quantity, 2)

        result = self.engine.submit(limit(3, OrderSide.BUY, 103, 2))

        self.assertEqual(result, SubmissionResult(3, OrderStatus.FILLED, 2, 0, 0))
        self.assertEqual(
            self.engine.trade_book.get_trades(),
            [{"symbol": "GOOG", "buy_order_id": 3, "sell_order_id": 1,
              "quantity": 2, "price": 101}],
        )
        self.assertEqual(set(self.book.order_by_id), {2})
        self.assertIs(self.book.peek_best(aapl_bid, OrderSide.BUY), aapl_bid)
        self.assertEqual(aapl_bid.remaining_quantity, 2)
        self.assertIsNone(self.book.peek_best(goog_ask, OrderSide.SELL))

    def test_sell_matches_highest_bid_and_rests_remainder(self) -> None:
        lower_bid = limit(1, OrderSide.BUY, 100, 4)
        best_bid = limit(2, OrderSide.BUY, 103, 4)
        sell = limit(3, OrderSide.SELL, 101, 6)
        self.engine.submit(lower_bid)
        self.engine.submit(best_bid)
        result = self.engine.submit(sell)

        self.assertEqual(result, SubmissionResult(3, OrderStatus.RESTING, 4, 2, 0))
        self.assertEqual(
            self.engine.trade_book.get_trades(),
            [{"symbol": "GOOG", "buy_order_id": 2, "sell_order_id": 3,
              "quantity": 4, "price": 103}],
        )
        self.assertEqual(sell.remaining_quantity, 2)
        self.assertIs(self.book.peek_best(sell, OrderSide.SELL), sell)
        self.assertIs(self.book.peek_best(sell, OrderSide.BUY), lower_bid)
        self.assertEqual(lower_bid.remaining_quantity, 4)
        self.assertNotIn(best_bid.order_id, self.book.order_by_id)

    def test_partial_fill_keeps_fifo_priority_across_a_price_sweep(self) -> None:
        worse = limit(1, OrderSide.SELL, 102, 3)
        first = limit(2, OrderSide.SELL, 101, 4)
        second = limit(3, OrderSide.SELL, 101, 2)
        for order in (worse, first, second):
            self.engine.submit(order)

        self.engine.submit(limit(4, OrderSide.BUY, 103, 1))
        self.assertIs(self.book.peek_best(first, OrderSide.SELL), first)
        self.assertEqual(first.remaining_quantity, 3)

        self.engine.submit(limit(5, OrderSide.BUY, 103, 6))

        self.assertEqual(
            [(t["buy_order_id"], t["sell_order_id"], t["price"], t["quantity"])
             for t in self.engine.trade_book.get_trades()],
            [(4, 2, 101, 1), (5, 2, 101, 3), (5, 3, 101, 2), (5, 1, 102, 1)],
        )
        self.assertEqual(set(self.book.order_by_id), {1})
        self.assertEqual(worse.remaining_quantity, 2)

    def test_market_order_trades_available_quantity_without_resting(self) -> None:
        self.engine.submit(limit(1, OrderSide.SELL, 101, 4))
        market = Order(2, "GOOG", 6, None, OrderSide.BUY, OrderType.MARKET)

        result = self.engine.submit(market)

        self.assertEqual(result, SubmissionResult(2, OrderStatus.CANCELED, 4, 0, 2))
        self.assertEqual(
            self.engine.trade_book.get_trades(),
            [{"symbol": "GOOG", "buy_order_id": 2, "sell_order_id": 1,
              "quantity": 4, "price": 101}],
        )
        self.assertEqual(market.remaining_quantity, 2)
        self.assertIsNone(self.book.peek_best(market, OrderSide.BUY))
        self.assertIsNone(self.book.peek_best(market, OrderSide.SELL))
        self.assertFalse(self.book.order_by_id)

    def test_unmatched_orders_report_zero_fills_and_remainder_disposition(self) -> None:
        market = Order(1, "GOOG", 10, None, OrderSide.BUY, OrderType.MARKET)
        result = self.engine.submit(market)
        self.assertEqual(result, SubmissionResult(1, OrderStatus.CANCELED, 0, 0, 10))
        self.assertFalse(self.book.order_by_id)

        bid = limit(2, OrderSide.BUY, 101, 10)
        result = self.engine.submit(bid)
        self.assertEqual(result, SubmissionResult(2, OrderStatus.RESTING, 0, 10, 0))
        self.assertIs(self.book.order_by_id[2], bid)
        self.assertEqual(self.engine.trade_book.get_trades(), [])

    def test_duplicate_active_id_is_rejected_before_matching(self) -> None:
        bid = limit(1, OrderSide.BUY, 101, 5)
        self.engine.submit(bid)

        with self.assertLogs("orderbook.order_matching_engine", level="WARNING") as logs:
            result = self.engine.submit(limit(1, OrderSide.SELL, 101, 5))

        self.assertIn("order_id=1 symbol=GOOG reason=DUPLICATE_ACTIVE_ORDER_ID", logs.output[0])
        self.assertEqual(
            result,
            SubmissionResult(1, OrderStatus.REJECTED, 0, 0, 0, "DUPLICATE_ACTIVE_ORDER_ID"),
        )
        self.assertEqual(self.engine.trade_book.get_trades(), [])
        self.assertIs(self.book.order_by_id[1], bid)
        self.assertEqual(bid.remaining_quantity, 5)

    def test_resubmitting_a_filled_order_does_not_report_a_new_fill(self) -> None:
        self.engine.submit(limit(1, OrderSide.SELL, 101, 4))
        market = Order(2, "GOOG", 4, None, OrderSide.BUY, OrderType.MARKET)
        self.engine.submit(market)

        with self.assertRaisesRegex(ValueError, "prior fills"):
            self.engine.submit(market)

        self.assertEqual(len(self.engine.trade_book.get_trades()), 1)


class OrderBookTests(unittest.TestCase):
    def test_top_of_book_reports_best_prices_and_empty_sides_by_symbol(self) -> None:
        book = OrderBook()
        book.add_order(limit(1, OrderSide.BUY, 99, 1))
        book.add_order(limit(2, OrderSide.BUY, 100, 1))
        book.add_order(limit(3, OrderSide.SELL, 103, 1))
        book.add_order(limit(4, OrderSide.SELL, 102, 1))
        book.add_order(limit(5, OrderSide.SELL, 200, 1, "AAPL"))

        with self.assertLogs("orderbook.order_book", level="INFO") as logs:
            book.show_top_of_book(("GOOG", "AAPL", "MSFT"))

        self.assertEqual(
            [record.getMessage() for record in logs.records],
            [
                "Top of book: symbol=GOOG best_bid=100 best_ask=102",
                "Top of book: symbol=AAPL best_bid=- best_ask=200",
                "Top of book: symbol=MSFT best_bid=- best_ask=-",
            ],
        )

    def test_duplicate_active_id_does_not_change_price_queues_or_index(self) -> None:
        book = OrderBook()
        original = limit(7, OrderSide.BUY, 101, 5)
        book.add_order(original)

        for price in (101, 102):
            with self.subTest(price=price):
                with self.assertRaisesRegex(ValueError, "already exists"):
                    book.add_order(limit(7, OrderSide.BUY, price, 9))
                self.assertIs(book.peek_best(original, OrderSide.BUY), original)
                self.assertIs(book.order_by_id[7], original)

        book.remove_order(original)
        self.assertIsNone(book.peek_best(original, OrderSide.BUY))
        self.assertFalse(book.order_by_id)

    def test_removing_last_order_for_symbol_preserves_other_symbols(self) -> None:
        book = OrderBook()
        goog = limit(1, OrderSide.SELL, 101, 2)
        aapl = limit(2, OrderSide.SELL, 101, 2, "AAPL")
        book.add_order(goog)
        book.add_order(aapl)

        book.remove_order(goog)

        with self.assertRaisesRegex(ValueError, "Order not found"):
            book.remove_order(goog)
        self.assertIsNone(book.peek_best(goog, OrderSide.SELL))
        self.assertIs(book.peek_best(aapl, OrderSide.SELL), aapl)
        self.assertEqual(set(book.order_by_id), {2})
