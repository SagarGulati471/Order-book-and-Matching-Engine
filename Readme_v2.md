## Order book and Matching Engine

An overview of orderbook and concepts
An order book is a real-time electronic list of buy and sell orders for a specific financial asset (like a stock or cryptocurrency), organized by price level.

Core Components of an Order Book

Every order book tracks two sides of the market:
• Bids (Buy Orders): The highest prices buyers are willing to pay, sorted from highest to lowest.
• Asks (Sell Orders): The lowest prices sellers are willing to accept, sorted from lowest to highest.
• Spread: The difference between the highest bid (best bid) and the lowest ask (best ask).



## Design of the project (Final full fledged design)

#### Functional Requirements - 
1.) We should be able to produce the dummy trades randomly with high frequency
2.) We should be able to see the orders in the orderbook in the arranged order
3.) we should be able to see the trades getting matched and getting fulfilled whether it is MARKET order or LIMIT order
4.) We should be able to have a UI later where we can see the trades getting generated, live orderbook and fulfilled trades (trade book)

#### Non Functional Requirements - 
1.) The system should be a microservices based distributed system
2.) It should be having 0 data loss, any trade which is generated should be handled, there should not be any data loss
3.) Scalable - The system should be able to handle all the incoming trades, since the orders will be produced by the order simulator our order book should be scalable enough to manage the orders even if 3 such order simulators are running paralley and producing 3x of the trades at a time. This scalablity limit is for the current scope of the project



## Core Services 
1.) An order simulator - A service which will keep producing the orders in high frequency.
2.) Order manager - for storing and arranging the new incoming order in the order book
3.) Order book - where the orders will be stored temporarily, it will be an in memory store only for faster access and write
4.) Order Matching Engine - It will match the buy and sell orders and will mark them as completed
5.) Database - (which db to be used is yet to be decided but one of these will be chosen (QuestDB, TimescaleDB, ClickHouse, kdb+ / q))
6.) Redis - for cahing frequently accessed data.
7.) Kafka - Used as a buffer



## Flow 
1.) Order simulator will produce the orders and will send to the orderbook, and also parallely ingest the orders in the DB
2.) Orders will be received by orderbook and stored in the in memory orderbook after being arranged in proper arrangement 
3.) Orders will be matched by the matching engine
4.) Once the matching engine finds a match and fulfills an order, the order is removed from the orderbook and added to the tradebook (Saved in the DB)

## Deployment
1.) It will be deployed on docker initially and each service will have a replica count of 1


## Backlog
1.) To create a UI using AI, which keeps getting realtime updates and shows the latest data


