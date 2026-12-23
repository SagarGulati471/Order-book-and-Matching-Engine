import logging
from collections import OrderedDict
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
    
            """Return the oldest resting order at the best price for the symbol and side.

            The best price is the highest bid or lowest ask. Return None if
            that side has no orders for order.symbol. This does not remove
            the order or check whether the incoming order's limit crosses.
            """
            if not self.orders.get(side):
                return None
            if side == OrderSide.SELL:
                # best_price = min(self.orders.get(side).keys())
                best_price = self.orders[side][order.symbol].peekitem(0)[0] if self.orders[side].get(order.symbol) else None
            else:
                best_price = self.orders[side][order.symbol].peekitem(-1)[0] if self.orders[side].get(order.symbol) else None
            if best_price is None:
                return None
            orders_at_best_price = self.orders[side][order.symbol][best_price]
            if not orders_at_best_price:
                return None
            return next(iter(orders_at_best_price.values()))


    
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
