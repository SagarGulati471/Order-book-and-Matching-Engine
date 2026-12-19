from collections import OrderedDict
from sortedcontainers import SortedDict
from order import Order, OrderType
import order



class OrderBook:
    def __init__(self):

        # The order book is a dictionary with 'BUY' and 'SELL' keys, 
        # Each containing another dictionary of orders.
        # The inner dictionary contains orders with their IDs as keys and Order objects as values.

        # Using OrderedDict ensures that the orders are maintained in the order they were added.
        # self.order_book['BUY'][100] = [Order(order_id, 'BUY', quantity, 100), ]
        # self.order_book = {'BUY': OrderedDict(), 'SELL': OrderedDict()}
        self.order_book = {order.OrderSide.BUY: SortedDict(), order.OrderSide.SELL: SortedDict()}

        
    def add_order(self, order):
        if not isinstance(order, Order):
            raise ValueError("Invalid order object")

        if order.remaining_quantity <= 0:
            print("Order has no remaining quantity, not adding to order book.")
            return
        
        if order.order_type != OrderType.LIMIT:
            raise ValueError(f"Only LIMIT orders can rest in the order book, got {order.order_type}")

        if order.order_side not in self.order_book:
            raise ValueError("Invalid order side")
        if order.price not in self.order_book[order.order_side]:
            self.order_book[order.order_side][order.price] = OrderedDict()
        # Using a tuple of (order_id, price) as the key ensures uniqueness and allows multiple orders with the same ID but different prices.
        self.order_book[order.order_side][order.price][(order.order_id, order.price)] = order


    def remove_order(self, order):
        if order.order_side not in self.order_book:
            raise ValueError("Invalid order side")
        if order.price not in self.order_book[order.order_side]:
            raise ValueError("Order not found")
        if (order.order_id, order.price) not in self.order_book[order.order_side][order.price]:
            raise ValueError("Order not found")
        del self.order_book[order.order_side][order.price][(order.order_id, order.price)]
        if not self.order_book[order.order_side][order.price]:
            del self.order_book[order.order_side][order.price]

        
    def show_current_orders(self):
        for side in self.order_book:
            print(f"{side} orders:")
            for price in self.order_book[side]:
                for order_key in self.order_book[side][price]:
                    print(self.order_book[side][price][order_key])
