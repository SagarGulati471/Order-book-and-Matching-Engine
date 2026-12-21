from order import Order, OrderType, OrderSide
from trade_book import TradeBook

class OrderMatchingEngine:
    def __init__(self, order_book):
        self.order_book = order_book
        self.trade_book = TradeBook()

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

            # Check if there are orders at the given price on the opposite side, if exists then match them
            if self.order_book.order_book[opposite_side][order.price]:
                print(f"Matching order {order.order_id} with existing orders at price {order.price}")
                # then we need to match the quantity and adjust it
                existing_orders = self.order_book.order_book[opposite_side][order.price]
                for existing_order in existing_orders:

                    # Stop matching if the incoming order has no remaining quantity, this could happen if it is fully filled by existing orders
                    if order.quantity <= 0:
                        break
                    match_quantity = min(order.quantity, existing_order.quantity)
                    order.quantity -= match_quantity
                    existing_order.quantity -= match_quantity
                    print(f"Executed {match_quantity} units between order {order.order_id} and order {existing_order.order_id}")
                    self.trade_book.add_trade(order, existing_order, match_quantity, order.price)


                # Remove fully filled orders
                self.order_book.order_book[opposite_side][order.price] = [o for o in existing_orders if o.quantity > 0]

                # If there are no more orders at this price level, remove the price level from the order book
                if not self.order_book.order_book[opposite_side][order.price]:
                    del self.order_book.order_book[opposite_side][order.price]

                # If there is remaining quantity for a limit order, add it to the order book
                if order.quantity > 0 and order.order_type == OrderType.LIMIT:
                    self.order_book.add_order(order)

                if order.quantity > 0 and order.order_type == OrderType.MARKET:
                    print(f"Market order {order.order_id} could not be fully filled, remaining quantity: {order.quantity}")

                if order.quantity <= 0:
                    print(f"Order {order.order_id} fully executed")

        else:
            # No matching orders, add to order book if it is a limit order
            if order.order_type == OrderType.LIMIT:
                self.order_book.add_order(order)
            else:
                print(f"No matching orders for market order {order.order_id}")