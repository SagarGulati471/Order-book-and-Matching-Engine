from order import Order, OrderType, OrderSide


class OrderMatchingEngine:
    def __init__(self, order_book):
        self.order_book = order_book

    def submit(self, order):

        print(f"New Order received: {order.order_id}")
        # Check if the order already exists in the order book
        if self.order_book.order_by_id.get(order.order_id):
            print(f"Order {order.order_id} already exists in the order book")
            return

        # If the order does not exist, proceed to match it
        self.match_order(order)

    """
    Rules for matching an order:
    1. An order will be matched against existing orders on the opposite side of the order book.
    2. Matching will occur based on price and time priority.
    3. If a match is found, the orders will be executed and removed from the order book.
    4. If no match is found, the order will be added to the order book.
    """
    def match_order(self, order):
        opposite_side = OrderSide.SELL if order.order_side == OrderSide.BUY else OrderSide.BUY
        if self.order_book.order_book.get(opposite_side):
            pass
        else:
            # No matching orders, add to order book if it is a limit order
            if order.order_type == OrderType.LIMIT:
                self.order_book.add_order(order)
            else:
                print(f"No matching orders for market order {order.order_id}")