# Order Book and Matching Engine

This Python project models a single-instrument exchange order book in memory. The simulator generates orders, the matching engine applies price-time priority, and a WebSocket server streams live ticks, book snapshots, and trades to the dashboard.

## How the order book works

The book holds **resting limit orders**: orders with a price and some quantity still waiting to trade. A buy order is a **bid**; a sell order is an **ask**. The best bid is the highest buy price, and the best ask is the lowest sell price. When both sides exist, the spread is the best ask minus the best bid.

Prices are stored as integer ticks, and quantities are stored as integers. The book uses two lookups:

| Structure | What it answers |
| --- | --- |
| Side → price → orders in arrival order | Which order should match next? Each side uses a `SortedDict` to keep prices sorted. Each price level uses an `OrderedDict` keyed by order ID, so the first order added at that price is first in line. |
| `order_by_id`: order ID → order | Where is a specific resting order? The index points to the same order object stored in the price queue, not a copy. The order contains its side and price. |

For example, if buy order #7 arrives before #8 at 101 ticks:

```text
Price queues                 ID index
BUY                          #7 -> order #7 (BUY, 101)
  101 -> [#7, #8]            #8 -> order #8 (BUY, 101)
   99 -> [#9]                #9 -> order #9 (BUY, 99)
SELL
  103 -> [#10]               #10 -> order #10 (SELL, 103)
```

The best bid is 101, and #7 is first at that price. The price determines which queue to look at; arrival order determines who is first in that queue.

- **Adding:** The book rejects market orders, orders with no quantity left, and duplicate active IDs. It creates a price level only if needed, then puts the accepted order in both the price queue and the ID index. Different IDs can share a price.
- **Removing:** The current removal method takes an order and uses its side, price, and ID to remove it from both lookups. It deletes an empty price level but keeps the side available for future orders. The index can support a future `cancel(order_id)` method without scanning the book.

## Matching flow

```text
Simulator -> Matching engine -> Trade records
                    |
                    +---------> Order book (resting limit orders)
```

1. The simulator submits an order to the matching engine, **not** directly to the book. The engine tries to match it immediately; no periodic scan is needed.
2. The engine checks the best opposite price first: lowest ask for a buy, highest bid for a sell. A buy limit can match at or below its limit; a sell limit can match at or above it. At the same price, the oldest resting order goes first. This is **price-time priority**.
3. Each match produces a trade record with both order IDs, the resting order's price, and the filled quantity. One incoming order can produce several trades.
4. A fully filled resting order is removed. A partially filled resting order stays in its original queue position with less quantity remaining.
5. The engine keeps matching until the incoming order is filled or there is no eligible opposite order. A limit order's unfilled remainder joins the back of its price queue; a market order's unfilled remainder is canceled. A fully filled incoming order never goes onto the book.

`submit(order)` returns an immutable `SubmissionResult`. Its `order_status` is an
`OrderStatus` enum: `FILLED`, `RESTING`, `CANCELED`, or `REJECTED`. For accepted
orders, `filled_quantity + resting_quantity + canceled_quantity` equals the
submitted quantity. `CANCELED` applies only to the unfilled market remainder;
any fills are still valid. A duplicate active ID returns `REJECTED` with zero
quantities and a `DUPLICATE_ACTIVE_ORDER_ID` rejection reason. Submit a fresh
`Order` for each request; resubmitting an order object with prior fills raises
`ValueError` if its ID is no longer active.

The engine performs deterministic price-time matching in memory. The web server runs the simulator and matching engine in one process and streams per-symbol snapshots to the dashboard over a same-origin WebSocket. Database persistence is outside the current in-memory design.

## Run the demo and dashboard

With Python 3.10 or newer, install the package in your virtual environment:

```sh
python -m pip install -e .
python -m orderbook                       # finite 100-order matching demo
python -m orderbook --live                # continuous matching and book snapshots
python -m orderbook.order_simulator       # generate orders without matching
python -m orderbook.web_server            # live UI and WebSocket market data on :8000
```

Open [http://localhost:8000](http://localhost:8000) to view the live dashboard. The
server generates an order every 100 ms by default and sends complete snapshots to
connected browsers every 250 ms. Set `ORDERBOOK_HOST` and `ORDERBOOK_PORT` to
change the bind address and port. The server binds to `127.0.0.1` by default.
`?mock=1` remains available for a browser-only preview; the normal page uses the
live WebSocket.

The package lives in [`src/orderbook/`](src/orderbook/), regression tests in
[`tests/`](tests/), and design notes in [`docs/`](docs/).

## Run with Docker

```sh
docker build -t orderbook .
docker run --rm --name orderbook-live -p 8000:8000 orderbook
```

The Alpine container runs as a non-root user. Its default command serves the live
dashboard and WebSocket on port 8000. Stop it with Ctrl+C or
`docker stop orderbook-live`.

## Logging

The demo logs to stderr and defaults to `INFO`. Set `LOG_LEVEL` before running
either entry point; level names are case-insensitive, and invalid values stop
startup with an error.

```sh
LOG_LEVEL=DEBUG python -m orderbook --live
LOG_LEVEL=WARNING python -m orderbook
LOG_LEVEL=DEBUG python -m orderbook.order_simulator
```

`INFO` shows simulation summaries and explicit book or trade displays. `DEBUG`
adds order submissions, matching outcomes, executions, and book updates.
`WARNING` shows rejections, such as duplicate active order IDs.

## Run the demo

With Python 3.10 or newer, install the package in your virtual environment:

```sh
python -m pip install -e .
python -m orderbook                       # finite 100-order matching demo
python -m orderbook --live                # continuous matching and book snapshots
python -m orderbook.order_simulator       # generate orders without matching
```
<img width="1958" height="875" alt="image" src="https://github.com/user-attachments/assets/28c26e37-5544-4cfa-b45c-f14ee699a39d" />


The package lives in [`src/orderbook/`](src/orderbook/), regression tests in
[`tests/`](tests/), and design notes in [`docs/`](docs/).

## Run with Docker

```sh
docker build -t orderbook .
docker run --rm --name orderbook-live orderbook
```

The Alpine container runs as a non-root user. Its default command streams
simulated orders and logs the best bid and ask for eight symbols. Stop it with
Ctrl+C or `docker stop orderbook-live`. To override the default mode:

```sh
docker run --rm orderbook orderbook
docker run --rm -e LOG_LEVEL=DEBUG orderbook orderbook.order_simulator
```

## Logging

The demo logs to stderr and defaults to `INFO`. Set `LOG_LEVEL` before running
either entry point; level names are case-insensitive, and invalid values stop
startup with an error.

```sh
LOG_LEVEL=DEBUG python -m orderbook --live
LOG_LEVEL=WARNING python -m orderbook
LOG_LEVEL=DEBUG python -m orderbook.order_simulator
```

`INFO` shows simulation summaries and explicit book or trade displays. `DEBUG`
adds order submissions, matching outcomes, executions, and book updates.
`WARNING` shows rejections, such as duplicate active order IDs.

## Running tests

From the repository root, install the project and test dependencies and run the test suite:

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

See the [test skill](tests/SKILL.md) for running a single test and using the suite in CI.
