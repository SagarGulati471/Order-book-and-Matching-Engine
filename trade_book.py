from order import Order



class TradeBook:
    def __init__(self):
        self.trades = []

    def record_trade(self, buy_order: Order, sell_order: Order, quantity: int, price: float):
        self.trades.append({
            "buy_order_id": buy_order.order_id,
            "sell_order_id": sell_order.order_id,
            "quantity": quantity,
            "price": price
        })


    def get_trades(self):
        return self.trades


    def display_trades(self):
        for trade in self.trades:
            print(f"Buy Order ID: {trade['buy_order_id']}, Sell Order ID: {trade['sell_order_id']}, Quantity: {trade['quantity']}, Price: {trade['price']}")