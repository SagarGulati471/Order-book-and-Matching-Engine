import logging
from collections import deque


logger = logging.getLogger(__name__)

class TradeBook:
    def __init__(self, history_limit: int = 10_000):
        if history_limit <= 0:
            raise ValueError("history_limit must be positive")
        self.trades = deque(maxlen=history_limit)

    def record_trade(self, symbol: str, buy_order_id: int, sell_order_id: int, quantity: int, price: float):
        self.trades.append({
            "symbol": symbol,
            "buy_order_id": buy_order_id,
            "sell_order_id": sell_order_id,
            "quantity": quantity,
            "price": price
        })
        logger.debug(
            "Trade recorded: symbol=%s buy_order_id=%d sell_order_id=%d quantity=%d price=%s",
            symbol, buy_order_id, sell_order_id, quantity, price,
        )


    def get_trades(self):
        return list(self.trades)


    def display_trades(self):
        for trade in self.trades:
            logger.info(
                "Trade: symbol=%(symbol)s buy_order_id=%(buy_order_id)d "
                "sell_order_id=%(sell_order_id)d quantity=%(quantity)d price=%(price)s",
                trade,
            )
