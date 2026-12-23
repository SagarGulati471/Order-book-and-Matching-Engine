from order import Order



class TradeBook:
    def __init__(self):
        self.trades = []

    def record_trade(self, symbol: str, buy_order_id: int, sell_order_id: int, quantity: int, price: float):
        self.trades.append({
            "symbol": symbol,
            "buy_order_id": buy_order_id,
            "sell_order_id": sell_order_id,
            "quantity": quantity,
            "price": price
        })


    def get_trades(self):
        return self.trades


    def display_trades(self):
        for trade in self.trades:
            print(f"Symbol: {trade['symbol']}, Buy Order ID: {trade['buy_order_id']}, Sell Order ID: {trade['sell_order_id']}, Quantity: {trade['quantity']}, Price: {trade['price']}")