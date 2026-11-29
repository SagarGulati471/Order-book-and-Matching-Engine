## Order book and Matching Engine

An overview of orderbook and concepts
An order book is a real-time electronic list of buy and sell orders for a specific financial asset (like a stock or cryptocurrency), organized by price level.

Every order book tracks two sides of the market:
• Bids (Buy Orders): The highest prices buyers are willing to pay, sorted from highest to lowest.
• Asks (Sell Orders): The lowest prices sellers are willing to accept, sorted from lowest to highest.
• Spread: The difference between the highest bid (best bid) and the lowest ask (best ask).

### Matching follows price-time priority:

The best price is matched first.
If several orders exist at the same price, the oldest order is matched first.
This means:

buy orders match against the lowest ask first
sell orders match against the highest bid first
orders at the same price are processed in FIFO order

## The flow
1.) Submit limit and market orders.
2.) Match using price-time priority: best price first; FIFO among orders at the same price.
3.) Support full fills, partial fills, and an incoming order matching multiple resting orders.
4.) Produce explicit outcomes: acceptance or rejection, trades, and cancellation results.
5.) Expose a book snapshot: ordered price levels and quantities.
6.) Use integer price ticks and quantities rather than floating-point prices.
7.) Make the same ordered input produce the same results.