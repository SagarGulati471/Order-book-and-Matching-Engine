from collections import OrderedDict
from sortedcontainers import SortedDict
from order import Order, OrderSide, OrderType
import order


# OrderBook structure explanation
'''
Structure of OrderBook:
{
    'BUY': {
        price1: {
            (order_id, price): Order,
            ...
        },
        ...
    },
    'SELL': {
        price1: {
            (order_id, price): Order,
            ...
        },
        ...
    }
}


{
    'BUY': SortedDict(
        price1: OrderedDict(
            (order_id, price): Order,
        )
    ),
    'SELL': SortedDict(
        price1: OrderedDict(
            (order_id, price): Order,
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
        self.orders = {order.OrderSide.BUY: SortedDict(), order.OrderSide.SELL: SortedDict()}

        # A dictionary to quickly access orders by their ID, ensuring uniqueness and fast lookups.
        self.order_by_id = {}  

        
    def add_order(self, order):


        if not isinstance(order, Order):
            raise ValueError("Invalid order object")

        if order.remaining_quantity <= 0:
            print("Order has no remaining quantity, not adding to order book.")
            raise ValueError("Order has no remaining quantity")
        
        if order.order_type != OrderType.LIMIT:
            raise ValueError(f"Only LIMIT orders can rest in the order book, got {order.order_type}")
        
        if order.order_side not in self.orders:
            raise ValueError("Invalid order side")

        if order.order_id in self.order_by_id:
            raise ValueError(f"Order with ID {order.order_id} already exists")
        self.order_by_id[order.order_id] = order
       

        # Add the order to the orders under the appropriate price level.
        if order.price not in self.orders[order.order_side]:
            self.orders[order.order_side][order.price] = OrderedDict()

        # Add the order to the appropriate price level in the order book.
        self.orders[order.order_side][order.price][(order.order_id)] = order
        


    def remove_order(self, order):
        if order.order_side not in self.orders:
            raise ValueError("Invalid order side")
        if order.price not in self.orders[order.order_side]:
            raise ValueError("Order not found")
        if (order.order_id) not in self.orders[order.order_side][order.price]:
            raise ValueError("Order not found")
        del self.orders[order.order_side][order.price][(order.order_id)]
        if not self.orders[order.order_side][order.price]:
            del self.orders[order.order_side][order.price]

        if order.order_id in self.order_by_id:
            del self.order_by_id[order.order_id]
        print(f"Removed order {order.order_id}")

    def peek_best(self, order, side):
    
            """
            Returns the best available order on the given side of the order book for the specified order.
            If there are no orders on that side or no suitable orders, returns None.
            params:
            order: The order for which we are finding the best match.
            side: The side of the order book to look for the best available order (OrderSide.BUY or OrderSide.SELL).
            if side is OrderSide.BUY:
                The best available order should have the highest price that is less than or equal to the order's price.
            if side is OrderSide.SELL:
                The best available order should have the lowest price that is greater than or equal to the order's price.
            """
            if not self.orders.get(side):
                return None
            if side == OrderSide.SELL:
                # best_price = min(self.orders.get(side).keys())
                best_price = self.orders[side].peekitem(0)[0] if self.orders[side] else None
            else:
                best_price = self.orders[side].peekitem(-1)[0] if self.orders[side] else None
            if best_price is None:
                return None
            orders_at_best_price = self.orders[side][best_price]
            if not orders_at_best_price:
                return None
            return next(iter(orders_at_best_price.values()))


    
    def show_current_orders(self):
        print(f"------------------------------ Current Order book: ------------------------------")
        for side in self.orders:
            print(f"{side} orders:")
            for price in self.orders[side]:
                for order_key in self.orders[side][price]:
                    print(self.orders[side][price][order_key])
