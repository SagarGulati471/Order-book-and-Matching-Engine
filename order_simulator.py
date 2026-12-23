import logging
import random

from logging_config import configure_logging
from order import Order, OrderType, OrderSide


logger = logging.getLogger(__name__)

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
        if self.buffer:
            self.buffer.add_order(order)
        self.orders.append(order)


if __name__ == "__main__":
    configure_logging()
    simulator = OrderSimulator(buffer=None)
    simulator.run()
    logger.info("Generated %d orders", len(simulator.orders))
    if logger.isEnabledFor(logging.DEBUG):
        for order in simulator.orders:
            logger.debug("Generated order: %s", order)