from datetime import time

from order import Order, OrderType, OrderSide
import random

# Set the random seed for reproducibility of order generation
random.seed(42)

# SYMBOLS = ["AAPL", "GOOG", "MSFT", "AMZN", "TSLA", "CSCO", "NFLX"]
SYMBOLS = ["GOOG"]

class OrderSimulator:
    order_counter = 1
    def __init__(self, buffer):
        self.description = "Order Simulator"
        self.orders = []
        self.buffer = buffer

    # It starts the simulator and sends all created orders to the buffer where they can be processed by the matching engine
    def run(self):

        for _ in range(100):  # Generate 100 orders for demonstration purposes
            order = self.create_order()
            self.add_order(order)

    def create_order(self):
        # Create a new order with random attributes for demonstration purposes

        order_id = OrderSimulator.order_counter
        OrderSimulator.order_counter += 1
        order_type = random.choice(list(OrderType))
        order_side = random.choice(list(OrderSide))
        symbol = random.choice(SYMBOLS)
        price = random.randint(1, 100) if order_type == OrderType.LIMIT else None
        quantity = random.randint(1, 100)
        
        return Order(
            order_id=order_id,
            symbol=symbol,
            price=price,
            quantity=quantity,
            order_type=order_type,
            order_side=order_side
        )

    # Add an order to the buffer
    def add_order(self, order: Order):
        self.orders.append(order)

        # Temporary: Currently not sending orders to the buffer
        # self.buffer.add_order(order)


if __name__ == "__main__":
    simulator = OrderSimulator(buffer=None)
    simulator.run()
    for order in simulator.orders:
        print(order, end = '\n')