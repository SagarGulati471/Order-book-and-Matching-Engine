from collections import OrderedDict
from sortedcontainers import SortedDict
from order import Order, OrderType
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
        # self.order_book['BUY'][100] = [Order(order_id, 'BUY', quantity, 100), ]
        # self.order_book = {'BUY': OrderedDict(), 'SELL': OrderedDict()}
        self.order_book = {order.OrderSide.BUY: SortedDict(), order.OrderSide.SELL: SortedDict()}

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
        
        if order.order_side not in self.order_book:
            raise ValueError("Invalid order side")

        if order.order_id in self.order_by_id:
            raise ValueError(f"Order with ID {order.order_id} already exists")
        self.order_by_id[order.order_id] = order
       

        # Add the order to the order_book under the appropriate price level.
        if order.price not in self.order_book[order.order_side]:
            self.order_book[order.order_side][order.price] = OrderedDict()

        # Add the order to the appropriate price level in the order book.
        self.order_book[order.order_side][order.price][(order.order_id)] = order
        


    def remove_order(self, order):
        if order.order_side not in self.order_book:
            raise ValueError("Invalid order side")
        if order.price not in self.order_book[order.order_side]:
            raise ValueError("Order not found")
        if (order.order_id) not in self.order_book[order.order_side][order.price]:
            raise ValueError("Order not found")
        del self.order_book[order.order_side][order.price][(order.order_id)]
        if not self.order_book[order.order_side][order.price]:
            del self.order_book[order.order_side][order.price]

        if order.order_id in self.order_by_id:
            del self.order_by_id[order.order_id]
        print(f"Removed order {order.order_id}")

        
    def show_current_orders(self):
        print(f"------------------------------ Current Order book: ------------------------------")
        for side in self.order_book:
            print(f"{side} orders:")
            for price in self.order_book[side]:
                for order_key in self.order_book[side][price]:
                    print(self.order_book[side][price][order_key])
