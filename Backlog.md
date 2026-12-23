

## Implementation Plan

Core entities - 
1. Implement the order class ✅
2. Implement the order simulator class - this will keep creating the orders ✅
3. Implement the orderBook class ✅
    * Define the necessary data structures of that will store the Orders, the current bids and asks ✅
    * This will be an in memory data structure ✅

4.) Link the order simulator with the orderbook
    * Such that all the limit orders will be resting in the orderbook ✅
    * Have a function that will keep displaying the complete orderbook imn real time in a proper formatted manner


5.) All the market orders will ideally be matched with the orders resting in the orderbook
    * We will have a separate function, but we will implement that a little later



Order class
- Order_id
- symbol
- order_side - BUY/SELL 
- order_type - MARKET/LIMIT
- price
- quantity
- timestamp



-- Logic of Matching Engine

1.) Go in the opposite side (if bid then ask, if ask then bid side) and find the best available prices
    Eg: if bid price is x , then find on the ask side, find the prices which are lower than or equal to x
    Now if the bid order is a market order then if search in the orderbook the opposite then we are actually searching the limit orders, bcz
    the limit orders only rests in the orderbook we should ideally search for the market incoming orders also

    Design Questions:
        1.) where will the live incoming market orders rests, we need to have an in-memory data store to have the market orders matched
        2.) Do we need to have any priority matching , like market orders should be matched with market orders first and then start searching in the orderbook for matching the limit orders?
        3.) As per the current design we are checking directly the opposite side and trying to go through all the orders resting at that level, if there are no orders at that price level on the opposite side, then we will be getting lookup keyerror, rather we need to check for that level and all the best available levels and start to match the orders in the increasing sequence of levels. 

2.) 