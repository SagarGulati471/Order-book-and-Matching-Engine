import logging

from logging_config import configure_logging
from order_book import OrderBook
from order_simulator import OrderSimulator
from order_matching_engine import OrderMatchingEngine



logger = logging.getLogger(__name__)


if __name__ == '__main__':
    configure_logging()
    logger.info("Starting matching engine simulation")

    # 1.) Initialize the order simulator 
    # 2.) Initialize the order book
    # 3.) Connect the order simulator to the order book
    # 4.) Run the order simulator to generate and send orders to the order book
    
    order_book = OrderBook()
    matching_engine = OrderMatchingEngine(order_book)
    simulator = OrderSimulator(buffer=None)
    simulator.run()

    for order in simulator.orders:
        matching_engine.submit(order)
    logger.info(
        "Simulation complete: submitted=%d trades=%d resting_orders=%d",
        len(simulator.orders), len(matching_engine.trade_book.get_trades()),
        len(order_book.order_by_id),
    )
    order_book.show_current_orders()
