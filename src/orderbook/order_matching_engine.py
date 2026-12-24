import logging
from dataclasses import dataclass
from enum import Enum

from .order import Order, OrderType, OrderSide
from .trade_book import TradeBook


logger = logging.getLogger(__name__)


class OrderStatus(Enum):
    FILLED = "FILLED"
    RESTING = "RESTING"
    CANCELED = "CANCELED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class SubmissionResult:
    order_id: int
    order_status: OrderStatus
    filled_quantity: int
    resting_quantity: int
    canceled_quantity: int
    rejection_reason: str | None = None


class OrderMatchingEngine:
    def __init__(self, order_book):
        self.order_book = order_book
        self.trade_book = TradeBook()

    def submit(self, order: Order) -> SubmissionResult:
        logger.debug("Order received: symbol=%s %s", order.symbol, order)
        return self.match_order(order)

    def match_order(self, order: Order) -> SubmissionResult:
        """Match a fresh order by price-time priority and report its outcome."""
        if order.order_id in self.order_book.order_by_id:
            logger.warning(
                "Order rejected: order_id=%d symbol=%s reason=DUPLICATE_ACTIVE_ORDER_ID",
                order.order_id, order.symbol,
            )
            return SubmissionResult(
                order_id=order.order_id,
                order_status=OrderStatus.REJECTED,
                filled_quantity=0,
                resting_quantity=0,
                canceled_quantity=0,
                rejection_reason="DUPLICATE_ACTIVE_ORDER_ID",
            )

        # Ensure the order has not been partially filled before submission
        # why to reject orders with prior fills? 
        # This ensures that only fresh orders are submitted to the order book and prevents inconsistencies in order matching.
        if order.remaining_quantity != order.quantity:
            logger.warning(
                "Order rejected: order_id=%d symbol=%s reason=prior_fills",
                order.order_id, order.symbol,
            )
            raise ValueError("Cannot submit an order with prior fills")
        limit_price = order.price
        opposite_side = OrderSide.SELL if order.order_side == OrderSide.BUY else OrderSide.BUY
        if self.order_book.orders.get(opposite_side):
            while order.remaining_quantity > 0:
                best_available_order = self.order_book.peek_best(order, side=opposite_side)
                if not best_available_order:
                    break

                # Check if the order can be matched with the best available order based on price
                # Skip matching if the order is a limit order and the price does not satisfy the best available order's price
                if limit_price is not None:
                    if order.order_side == OrderSide.BUY and limit_price < best_available_order.price:
                        # The buy order price is lower than the best available sell order price, cannot match
                        break
                    if order.order_side == OrderSide.SELL and limit_price > best_available_order.price:
                        # The sell order price is higher than the best available buy order price, cannot match
                        break

                match_quantity = min(order.remaining_quantity, best_available_order.remaining_quantity)
                order.fill_quantity(match_quantity)
                best_available_order.fill_quantity(match_quantity)

                # Record the trade in the trade book with the matched quantity and price
                best_available_order_price = best_available_order.price
                buy_order_id = order.order_id if order.order_side == OrderSide.BUY else best_available_order.order_id
                sell_order_id = order.order_id if order.order_side == OrderSide.SELL else best_available_order.order_id
                self.trade_book.record_trade(order.symbol, buy_order_id, sell_order_id, match_quantity, best_available_order_price)

                if best_available_order.remaining_quantity <= 0:
                    self.order_book.remove_order(best_available_order)

        remaining = order.remaining_quantity
        resting = canceled = 0
        if remaining == 0:
            status = OrderStatus.FILLED
        elif order.order_type == OrderType.LIMIT:
            self.order_book.add_order(order)
            resting = remaining
            status = OrderStatus.RESTING
        else:
            canceled = remaining
            status = OrderStatus.CANCELED

        result = SubmissionResult(
            order_id=order.order_id,
            order_status=status,
            filled_quantity=order.quantity - remaining,
            resting_quantity=resting,
            canceled_quantity=canceled,
        )
        logger.debug(
            "Order processed: order_id=%d symbol=%s status=%s filled=%d resting=%d canceled=%d",
            result.order_id, order.symbol, result.order_status.value, result.filled_quantity,
            result.resting_quantity, result.canceled_quantity,
        )
        return result
    '''
    def match_order(self, order):
        opposite_side = OrderSide.SELL if order.order_side == OrderSide.BUY else OrderSide.BUY
        if self.order_book.order_book.get(opposite_side):

            # Check if there are orders at the given price on the opposite side, if exists then match them
            if self.order_book.order_book[opposite_side][order.price]:
                logger.debug("Matching order %d with existing orders at price %s", order.order_id, order.price)
                # then we need to match the quantity and adjust it
                existing_orders = self.order_book.order_book[opposite_side][order.price]
                for existing_order in existing_orders:

                    # Stop matching if the incoming order has no remaining quantity, this could happen if it is fully filled by existing orders
                    if order.quantity <= 0:
                        break
                    match_quantity = min(order.quantity, existing_order.quantity)
                    order.quantity -= match_quantity
                    existing_order.quantity -= match_quantity
                    logger.debug("Executed %d units between orders %d and %d", match_quantity, order.order_id, existing_order.order_id)
                    self.trade_book.record_trade(order.symbol, order.order_id, existing_order.order_id, match_quantity, order.price)


                # Remove fully filled orders
                self.order_book.order_book[opposite_side][order.price] = [o for o in existing_orders if o.quantity > 0]

                # If there are no more orders at this price level, remove the price level from the order book
                if not self.order_book.order_book[opposite_side][order.price]:
                    del self.order_book.order_book[opposite_side][order.price]

                # If there is remaining quantity for a limit order, add it to the order book
                if order.quantity > 0 and order.order_type == OrderType.LIMIT:
                    self.order_book.add_order(order)

                if order.quantity > 0 and order.order_type == OrderType.MARKET:
                    logger.debug("Market order %d could not be fully filled: remaining=%d", order.order_id, order.quantity)

                if order.quantity <= 0:
                    logger.debug("Order %d fully executed", order.order_id)

        else:
            # No matching orders, add to order book if it is a limit order
            if order.order_type == OrderType.LIMIT:
                self.order_book.add_order(order)
            else:
                logger.debug("No matching orders for market order %d", order.order_id)
    '''