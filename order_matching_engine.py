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

        if not order or order.quantity <= 0:
            return
        opposite_side = OrderSide.SELL if order.order_side == OrderSide.BUY else OrderSide.BUY
        if self.order_book.orders.get(opposite_side):
            while order.remaining_quantity > 0:
                best_available_order = self.order_book.peek_best(order, side=opposite_side)
                if not best_available_order:
                    break

                # Check if the order can be matched with the best available order based on price
                # Skip matching if the order is a limit order and the price does not satisfy the best available order's price
                if order.order_type == OrderType.LIMIT:
                    if order.order_side == OrderSide.BUY and order.price < best_available_order.price:
                        # The buy order price is lower than the best available sell order price, cannot match
                        break
                    if order.order_side == OrderSide.SELL and order.price > best_available_order.price:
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
        if order.remaining_quantity > 0:
            if order.order_type == OrderType.LIMIT:
                self.order_book.add_order(order)

    

                # # If it is a BUY order then look for the orders on opposite side that are less than or equal to the current buy price
                # if order.order_side == OrderSide.BUY:
                #     print(f"Looking for matching SELL orders for BUY order {order.order_id} at price {order.price}")
                #     for price_level in self.order_book.get(opposite_side):
                #         if price_level <= order.price:
                #             print(f"Found matching SELL orders at price level {price_level}")
                #             for existing_order in self.order_book.get(opposite_side)[price_level]:
                #                 print(f"Matching with existing order {existing_order.order_id} at price level {price_level}")
                #                 if existing_order.remaining_quantity <= 0:
                #                     continue
                #                 match_quantity = min(order.remaining_quantity, existing_order.remaining_quantity)
                #                 order.fill_quantity(match_quantity)
                #                 existing_order.fill_quantity(match_quantity)

                #                 if existing_order.remaining_quantity <= 0:
                #                     print(f"Order {existing_order.order_id} fully filled and removed from order book")
                #                     self.order_book.remove_order(existing_order)
                #                     continue
                #                 if order.remaining_quantity <= 0:
                #                     print(f"Order {order.order_id} fully filled")
                #                     break
                            
                            
                #     # match the buying orders
                #     pass

                # if order.order_side == OrderSide.SELL:
                #     # match the sell orders
                #     pass

                # else:
                #     print("Invalid order side")
                #     raise ValueError("Encountered an invalid order side: {}".format(order))

    '''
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
                    print(f"Market order {order.order_id} could not be fully filled, remaining quantity: {order.quantity}")

                if order.quantity <= 0:
                    print(f"Order {order.order_id} fully executed")

        else:
            # No matching orders, add to order book if it is a limit order
            if order.order_type == OrderType.LIMIT:
                self.order_book.add_order(order)
            else:
                print(f"No matching orders for market order {order.order_id}")
    '''