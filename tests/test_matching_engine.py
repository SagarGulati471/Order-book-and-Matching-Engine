import unittest

from order import Order, OrderSide, OrderType
from order_book import OrderBook
from order_matching_engine import OrderMatchingEngine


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

        self.engine.submit(limit(3, OrderSide.BUY, 103, 2))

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
        for order in (lower_bid, best_bid, sell):
            self.engine.submit(order)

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

        self.engine.submit(market)

        self.assertEqual(
            self.engine.trade_book.get_trades(),
            [{"symbol": "GOOG", "buy_order_id": 2, "sell_order_id": 1,
              "quantity": 4, "price": 101}],
        )
        self.assertEqual(market.remaining_quantity, 2)
        self.assertIsNone(self.book.peek_best(market, OrderSide.BUY))
        self.assertIsNone(self.book.peek_best(market, OrderSide.SELL))
        self.assertFalse(self.book.order_by_id)


class OrderBookTests(unittest.TestCase):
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
