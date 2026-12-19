## Order Book and Matching Engine

### Overview
An **order book** is a real-time electronic list of buy and sell orders for a specific financial asset (such as a stock or cryptocurrency), organized by price level.

Every order book tracks two sides of the market:
- **Bids (Buy Orders):** The highest prices buyers are willing to pay, sorted from highest to lowest.
- **Asks (Sell Orders):** The lowest prices sellers are willing to accept, sorted from lowest to highest.
- **Spread:** The difference between the highest bid (best bid) and the lowest ask (best ask).

### Matching Engine Logic
Matching follows **price-time priority**:
- The best price is matched first.
- If several orders exist at the same price, the oldest order is matched first.

In practice, this means:
- Buy orders match against the **lowest ask** first.
- Sell orders match against the **highest bid** first.
- Orders at the same price level are processed in **FIFO** (First-In, First-Out) order.

## Execution Flow
1. Submit limit and market orders.
2. Match using price-time priority: best price first; FIFO among orders at the same price.
3. Support full fills, partial fills, and an incoming order matching multiple resting orders.
4. Produce explicit outcomes: acceptance or rejection, trades, and cancellation results.
5. Expose a book snapshot: ordered price levels and quantities.
6. Use integer price ticks and quantities rather than floating-point prices.
7. Ensure deterministic execution so the same ordered input always produces the same results.



# Flow of Order 

1. The order simulator will produce the order and it will send the order to the matching engine
2. The matching engine will match this new order with the resting orders

3. If order is fulfilled it will save the order and mark it as executed, also it will pick the resting order from order book that was matched and it will mark that also executed, if it is not fully filled, then it will again push the order to the order book marking it as partially filled, with remaining quantity, but I think one order will be saved to db with the current filled quantity.

## The data structure for the orderbook