import logging
from collections import OrderedDict
from collections.abc import Iterable
from sortedcontainers import SortedDict
from order import Order, OrderSide, OrderType
import order


logger = logging.getLogger(__name__)


# OrderBook structure explanation
'''
Structure of OrderBook:
{
    'BUY': {
        symbol1: {
            price1: {
                (order_id, price): Order,
                ...
            },
            ...
        },
        ...
    },
    'SELL': {
        symbol1: {
            price1: {
                (order_id, price): Order,
                ...
            },
            ...
        },
        ...
    }
    }
}


{
    'BUY': dict(
        symbol1: SortedDict(
            price1: OrderedDict(
                (order_id, price): Order,
            )
        )
    ),
    'SELL': dict(
        symbol1: SortedDict(
            price1: OrderedDict(
                (order_id, price): Order,
            )
        )
    )
}

'''


class OrderBook:
    def __init__(self):

        # The order book is a dictionary with 'BUY' and 'SELL' keys, 
        # Each containing another dictionary of orders.
        # The inner dictionary contains orders with their IDs as keys and Order objects as values.

        # Using OrderedDict ensures that the orders are maintained in the order they were added.
        # self.orders['BUY'][100] = [Order(order_id, 'BUY', quantity, 100), ]
        # self.orders = {'BUY': OrderedDict(), 'SELL': OrderedDict()}
        self.orders = {order.OrderSide.BUY: dict(), order.OrderSide.SELL: dict()}

        # A dictionary to quickly access orders by their ID, ensuring uniqueness and fast lookups.
        self.order_by_id = {}  

        
    def add_order(self, order):


        if not isinstance(order, Order):
            raise ValueError("Invalid order object")

        if order.remaining_quantity <= 0:
            logger.warning(
                "Cannot rest order: order_id=%d symbol=%s reason=no_remaining_quantity",
                order.order_id, order.symbol,
            )
            raise ValueError("Order has no remaining quantity")
        
        if order.order_type != OrderType.LIMIT:
            raise ValueError(f"Only LIMIT orders can rest in the order book, got {order.order_type}")
        
        if order.order_side not in self.orders:
            raise ValueError("Invalid order side")

        if order.order_id in self.order_by_id:
            raise ValueError(f"Order with ID {order.order_id} already exists")
        self.order_by_id[order.order_id] = order
       

        # Add the order to the orders under the appropriate price level.
        if order.symbol not in self.orders[order.order_side]:
            self.orders[order.order_side][order.symbol] = SortedDict()
        if order.price not in self.orders[order.order_side][order.symbol]:
            self.orders[order.order_side][order.symbol][order.price] = OrderedDict()

        # Add the order to the appropriate price level in the order book.
        self.orders[order.order_side][order.symbol][order.price][(order.order_id)] = order
        logger.debug("Order added to book: %s", order)
        


    def remove_order(self, order):
        if order.order_side not in self.orders:
            raise ValueError("Invalid order side")
        if order.symbol not in self.orders[order.order_side]:
            raise ValueError("Order not found")
        if order.price not in self.orders[order.order_side][order.symbol]:
            raise ValueError("Order not found")
        if (order.order_id) not in self.orders[order.order_side][order.symbol][order.price]:
            raise ValueError("Order not found")
        del self.orders[order.order_side][order.symbol][order.price][(order.order_id)]
        if not self.orders[order.order_side][order.symbol][order.price]:
            del self.orders[order.order_side][order.symbol][order.price]
        if not self.orders[order.order_side][order.symbol]:
            del self.orders[order.order_side][order.symbol]

        if order.order_id in self.order_by_id:
            del self.order_by_id[order.order_id]
        logger.debug("Order removed from book: order_id=%d symbol=%s", order.order_id, order.symbol)

    def peek_best(self, order, side):
        """Return the oldest order at the best price without removing it or checking the incoming limit."""
        return self._peek_best_for_symbol(order.symbol, side)

    def _peek_best_for_symbol(self, symbol: str, side: OrderSide) -> Order | None:
        levels = self.orders.get(side, {}).get(symbol)
        if not levels:
            return None
        _, orders_at_best_price = levels.peekitem(0 if side == OrderSide.SELL else -1)
        return next(iter(orders_at_best_price.values()), None)

    def show_top_of_book(self, symbols: Iterable[str]) -> None:
        if not logger.isEnabledFor(logging.INFO):
            return
        for symbol in symbols:
            bid = self._peek_best_for_symbol(symbol, OrderSide.BUY)
            ask = self._peek_best_for_symbol(symbol, OrderSide.SELL)
            logger.info(
                "Top of book: symbol=%s best_bid=%s best_ask=%s",
                symbol, bid.price if bid else "-", ask.price if ask else "-",
            )

    def show_current_orders(self):
        if not logger.isEnabledFor(logging.INFO):
            return
        logger.info("Current order book: resting_orders=%d", len(self.order_by_id))
        for side in self.orders:
            logger.info("%s orders:", side.value)
            for symbol in self.orders[side]:
                for price in self.orders[side][symbol]:
                    for order_key in self.orders[side][symbol][price]:
                        logger.info("Resting order: symbol=%s %s", symbol, self.orders[side][symbol][price][order_key])
