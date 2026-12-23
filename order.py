'''
The file contains the implementation of the Order class for the order book system.
'''

from dataclasses import dataclass, field
from enum import Enum
import math
from datetime import datetime

class OrderType(Enum):
    MARKET = 'MARKET'
    LIMIT = 'LIMIT'


class OrderSide(Enum):
    BUY = 'BUY'
    SELL = 'SELL'


@dataclass(frozen=True)
class Order:
    order_id: int             # Unique identifier for the order
    symbol: str               # Trading symbol of the asset
    quantity: int             # Quantity of the asset to be traded
    _remaining_quantity: int = field(init=False, repr=False)   # Quantity of the asset that is yet to be filled
    price: int | None         # Price per unit of the asset # if price is None, its value will be ignored for market orders 
    order_side: OrderSide     # e.g., 'BUY', 'SELL'
    order_type: OrderType     # e.g., 'MARKET', 'LIMIT'
    timestamp: datetime | None = None   # Unix timestamp of the time the matching engine received the order

    # Validate the order attributes after initialization
    def __post_init__(self):
        
        # Validations for the order attributes
        # Validate order_id
        if isinstance(self.order_id, bool) or not self.order_id or not isinstance(self.order_id, int) or self.order_id <= 0:
            raise ValueError("order_id must be positive")
        if not self.symbol or not isinstance(self.symbol, str):
            raise ValueError("symbol must be a non-empty string")
        
        # Validate quantity
        if isinstance(self.quantity, bool) or not self.quantity or not isinstance(self.quantity, int) or self.quantity <= 0:
            raise ValueError("quantity must be positive")
        
        # Validate price for limit orders
        if self.order_type == OrderType.LIMIT and (isinstance(self.price, bool) or self.price is None or not isinstance(self.price, (int)) or self.price <= 0 or not math.isfinite(self.price) ):
                    raise ValueError("price must be positive for limit orders")
        
        # Validate price for market orders
        if self.order_type == OrderType.MARKET and self.price is not None:
            raise ValueError("price must be None for market orders")
        
        # Validate order_side
        if not self.order_side or self.order_side not in (OrderSide.BUY, OrderSide.SELL):
            raise ValueError("order_side must be OrderSide.BUY or OrderSide.SELL")
        
        # Validate order_type
        if not self.order_type or self.order_type not in (OrderType.MARKET, OrderType.LIMIT):
            raise ValueError("order_type must be OrderType.MARKET or OrderType.LIMIT")
        
        # # Validate timestamp
        # if self.timestamp is None or not isinstance(self.timestamp, datetime):
        #     raise ValueError("timestamp must be a datetime object")

        # In a frozen dataclass, direct assignment like self._remaining_quantity = self.quantity will raise an error.
        # Using object.__setattr__ allows us to bypass the immutability and set the attribute.
        object.__setattr__(self, "_remaining_quantity", self.quantity)


    # @property decorator allows us to access the remaining quantity as a read-only attribute.
    # The way to access the variable is order.remaining_quantity
    @property
    def remaining_quantity(self) -> int:
        return self._remaining_quantity
    

    def fill_quantity(self, fill_qty: int) -> None:
        if isinstance(fill_qty, bool) or not isinstance(fill_qty, int) or fill_qty <= 0:
            raise ValueError ("Fill Quantity must be a positive integer")
        if fill_qty > self._remaining_quantity:
            raise ValueError("fill_qty exceeds remaining_quantity")
        object.__setattr__(self, '_remaining_quantity', self._remaining_quantity - fill_qty)

    def __repr__(self):
        return (f"Order(order_id={self.order_id}, order_side={self.order_side}, order_type={self.order_type}, "
                f"quantity={self.quantity}, remaining_quantity={self.remaining_quantity}, price={self.price}, "
                f"timestamp={self.timestamp})")

# Note:
# __post_init__ is a special hook method in @dataclass classes that runs automatically right after the generated __init__ method finishes assigning
#  fields. It lets you run custom setup logic—such as validating inputs, normalizing values, or computing derived attributes.