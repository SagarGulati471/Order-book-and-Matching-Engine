'''
The file contains the implementation of the Order class for the order book system.
'''


from dataclasses import dataclass
from enum import Enum

@dataclass
class Order:
    order_id: int         # Unique identifier for the order
    symbol: str           # Trading symbol of the asset
    quantity: int         # Quantity of the asset to be traded
    remaining_quantity: int  # Quantity of the asset that is yet to be filled
    price: float          # Price per unit of the asset # if price is None, its value will be ignored for market orders
    side: OrderSide     # e.g., 'BUY', 'SELL'
    order_type: OrderType       # e.g., 'MARKET', 'LIMIT'
    timestamp: float      # Unix timestamp of the time the matching engine received the order

    # Validate the order attributes after initialization
    def __post_init__(self):
        if not self.order_id or not isinstance(self.order_id, int) or self.order_id <= 0:
            raise ValueError("order_id must be positive")
        if not self.symbol or not isinstance(self.symbol, str):
            raise ValueError("symbol must be a non-empty string")
        if not self.quantity or not isinstance(self.quantity, int) or self.quantity <= 0:
            raise ValueError("quantity must be positive")
        if not self.remaining_quantity or not isinstance(self.remaining_quantity, int) or self.remaining_quantity < 0:
            raise ValueError("remaining_quantity must be non-negative")
        if self.order_type == OrderType.LIMIT and (self.price is None or not isinstance(self.price, (int, float)) or self.price <= 0):
                    raise ValueError("price must be positive for limit orders")
        if self.order_type == OrderType.MARKET and self.price is not None:
            raise ValueError("price must be None for market orders")
        if not self.side or self.side not in (OrderSide.BUY, OrderSide.SELL):
            raise ValueError("side must be OrderSide.BUY or OrderSide.SELL")
        if not self.order_type or self.order_type not in (OrderType.MARKET, OrderType.LIMIT):
            raise ValueError("order_type must be OrderType.MARKET or OrderType.LIMIT")
        if not self.timestamp or not isinstance(self.timestamp, (int, float))m or self.timestamp <= 0:
            raise ValueError("timestamp must be positive")

class OrderType(Enum):
    MARKET = 'MARKET'
    LIMIT = 'LIMIT'

class OrderSide(Enum):
    BUY = 'BUY'
    SELL = 'SELL'

# Note:
# __post_init__ is a special hook method in @dataclass classes that runs automatically right after the generated __init__ method finishes assigning
#  fields. It lets you run custom setup logic—such as validating inputs, normalizing values, or computing derived attributes.