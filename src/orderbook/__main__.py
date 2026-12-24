import argparse
import logging
import signal
import time

from .logging_config import configure_logging
from .order_book import OrderBook
from .order_matching_engine import OrderMatchingEngine
from .order_simulator import OrderSimulator, SYMBOLS


logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the simulated matching engine.")
    parser.add_argument("--live", action="store_true", help="Stream simulated orders until stopped.")
    args = parser.parse_args()
    configure_logging()
    order_book = OrderBook()
    matching_engine = OrderMatchingEngine(order_book)
    simulator = OrderSimulator(buffer=None)

    if args.live:
        stopping = False

        def request_stop(_signum, _frame) -> None:
            nonlocal stopping
            stopping = True

        # signal handlers for graceful shutdown
        # Explanation of signal handling
        """
        SIGINT: Interrupt signal (Ctrl+C)
        SIGTERM: Termination signal (used by system to request graceful shutdown)
        """
        signal.signal(signal.SIGINT, request_stop)
        signal.signal(signal.SIGTERM, request_stop)
        logger.info("Starting live simulation: symbols=%s", ",".join(SYMBOLS))

        submitted = 0
        while not stopping:
            matching_engine.submit(simulator.create_order())
            submitted += 1
            if submitted % 25 == 0:
                logger.info("Live book snapshot: submitted=%d", submitted)
                order_book.show_top_of_book(SYMBOLS)
            time.sleep(0.1)

        logger.info("Live simulation stopped: submitted=%d", submitted)
        return

    logger.info("Starting matching engine simulation")
    simulator.run()

    for order in simulator.orders:
        matching_engine.submit(order)
    logger.info(
        "Simulation complete: submitted=%d trades=%d resting_orders=%d",
        len(simulator.orders), len(matching_engine.trade_book.get_trades()),
        len(order_book.order_by_id),
    )
    order_book.show_current_orders()


if __name__ == "__main__":
    main()
