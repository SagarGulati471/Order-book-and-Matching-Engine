from order import Order, OrderType
from order_book import OrderBook
import order_book
from order_simulator import OrderSimulator
from order_matching_engine import OrderMatchingEngine



if __name__ == '__main__':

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
        # if order.order_type == OrderType.MARKET:
        #     print(f"Skipping market order {order.order_id}: matching not implemented yet")
        #     continue
        # order_book.add_order(order)
    order_book.show_current_orders()
