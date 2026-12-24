(() => {
  "use strict";

  const POLL_MS = 250;
  const SYMBOLS = ["AAPL", "GOOG", "MSFT", "AMZN", "TSLA", "CSCO", "NFLX", "NVDA"];
  const params = new URLSearchParams(window.location.search);
  const mockMode = params.get("mock") === "1";
  const $ = (id) => document.getElementById(id);
  const ui = {
    selector: $("symbol-select"), symbol: $("heading-symbol"), dot: $("status-dot"),
    connection: $("connection-label"), mode: $("mode-label"), updated: $("updated-label"),
    bid: $("best-bid"), ask: $("best-ask"), spread: $("spread"),
    bids: $("bids-body"), asks: $("asks-body"), orders: $("orders-body"), trades: $("trades-body"),
    bidsState: $("bids-state"), asksState: $("asks-state"), ordersState: $("orders-state"), tradesState: $("trades-state"),
    orderCount: $("orders-count"), tradeCount: $("trades-count")
  };
  const cache = new Map();
  const mockSequences = Object.fromEntries(SYMBOLS.map((symbol) => [symbol, 1000 + SYMBOLS.indexOf(symbol) * 100]));
  const mockBases = { AAPL: 189, GOOG: 142, MSFT: 418, AMZN: 226, TSLA: 338, CSCO: 59, NFLX: 704, NVDA: 138 };
  let selectedSymbol = SYMBOLS.includes(ui.selector.value) ? ui.selector.value : "GOOG";
  let socket = null;
  let reconnectTimer = null;
  let reconnectAttempt = 0;

  ui.selector.value = selectedSymbol;
  ui.mode.textContent = mockMode ? "Mock data" : "";
  ui.symbol.textContent = selectedSymbol;

  function esc(value) {
    return String(value ?? "—").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
  }

  function integer(value) {
    const num = Number(value);
    return Number.isFinite(num) ? Math.trunc(num).toLocaleString("en-US") : "—";
  }

  function setStatus(kind, label, detail) {
    ui.dot.className = `status-dot ${kind}`;
    ui.connection.textContent = label;
    if (detail !== undefined) ui.updated.textContent = detail;
  }

  function showLoading() {
    ui.bid.textContent = "—"; ui.ask.textContent = "—"; ui.spread.textContent = "—";
    ui.bids.innerHTML = ""; ui.asks.innerHTML = ""; ui.orders.innerHTML = ""; ui.trades.innerHTML = "";
    ui.orderCount.textContent = "—"; ui.tradeCount.textContent = "—";
    ui.bidsState.hidden = false; ui.asksState.hidden = false;
    ui.bidsState.textContent = "Loading book…"; ui.asksState.textContent = "Loading book…";
    ui.ordersState.hidden = false; ui.tradesState.hidden = false;
    ui.ordersState.textContent = "Loading orders…"; ui.tradesState.textContent = "Loading trades…";
  }

  function setBookState(message) {
    for (const state of [ui.bidsState, ui.asksState]) { state.hidden = false; state.textContent = message; }
  }

  function renderBookSide(rows, side) {
    const body = side === "bid" ? ui.bids : ui.asks;
    const state = side === "bid" ? ui.bidsState : ui.asksState;
    const sorted = [...rows].sort((a, b) => side === "bid" ? Number(b.price) - Number(a.price) : Number(a.price) - Number(b.price)).slice(0, 10);
    if (!sorted.length) { body.innerHTML = ""; state.hidden = false; state.textContent = "No resting orders"; return; }
    state.hidden = true;
    const max = Math.max(...sorted.map((row) => Number(row.quantity) || 0), 1);
    body.innerHTML = sorted.map((row) => {
      const width = Math.max(0, Math.min(100, ((Number(row.quantity) || 0) / max) * 100));
      return `<tr><td class="price">${esc(integer(row.price))}</td><td class="depth-cell"><span class="depth-bar" style="width:${width.toFixed(1)}%"></span><span class="qty">${esc(integer(row.quantity))}</span></td></tr>`;
    }).join("");
  }

  function statusText(order) {
    const status = String(order.status || "").toUpperCase();
    const canceledQty = Number(order.canceled_quantity) || (status === "CANCELED" ? Math.max(0, (Number(order.quantity) || 0) - (Number(order.filled_quantity) || 0)) : 0);
    const restingQty = Number(order.resting_quantity) || 0;
    const extra = status === "CANCELED" && canceledQty > 0 ? ` · remainder ${integer(canceledQty)} canceled` :
      status === "RESTING" && restingQty > 0 ? ` · ${integer(restingQty)} resting` : "";
    return { name: status || "UNKNOWN", extra };
  }

  function renderOrders(rows) {
    const sorted = [...rows].sort((a, b) => Number(b.order_id) - Number(a.order_id)).slice(0, 20);
    ui.orderCount.textContent = String(sorted.length).padStart(2, "0");
    ui.ordersState.hidden = sorted.length > 0;
    ui.ordersState.textContent = "No incoming orders";
    ui.orders.innerHTML = sorted.map((order) => {
      const side = String(order.side || "").toUpperCase();
      const kind = String(order.type || "").toUpperCase();
      const status = statusText(order);
      const cls = ["FILLED", "RESTING", "CANCELED", "REJECTED"].includes(status.name) ? status.name.toLowerCase() : "";
      return `<tr><td class="order-id">#${esc(order.order_id)}</td><td><span class="side-tag ${side === "BUY" ? "buy" : "sell"}">${esc(side || "—")}</span><span class="order-kind"> / ${esc(kind || "—")}</span></td><td>${kind === "MARKET" || order.price == null ? "—" : esc(integer(order.price))}</td><td>${esc(integer(order.quantity))}</td><td>${esc(integer(order.filled_quantity))}</td><td><span class="status-pill ${cls}">${esc(status.name)}</span>${status.extra ? `<div class="order-kind">${esc(status.extra.replace(/^ · /, ""))}</div>` : ""}</td></tr>`;
    }).join("");
  }

  function renderTrades(rows) {
    const sorted = [...rows].sort((a, b) => Number(b.trade_id ?? b.sequence ?? 0) - Number(a.trade_id ?? a.sequence ?? 0)).slice(0, 20);
    ui.tradeCount.textContent = String(sorted.length).padStart(2, "0");
    ui.tradesState.hidden = sorted.length > 0;
    ui.tradesState.textContent = "No recent trades";
    ui.trades.innerHTML = sorted.map((trade) => `<tr><td class="price">${esc(integer(trade.price))}</td><td>${esc(integer(trade.quantity))}</td><td class="trade-id">#${esc(trade.buy_order_id)}</td><td class="trade-id">#${esc(trade.sell_order_id)}</td></tr>`).join("");
  }

  function render(snapshot) {
    const bids = Array.isArray(snapshot.bids) ? snapshot.bids : [];
    const asks = Array.isArray(snapshot.asks) ? snapshot.asks : [];
    const sortedBids = [...bids].sort((a, b) => Number(b.price) - Number(a.price));
    const sortedAsks = [...asks].sort((a, b) => Number(a.price) - Number(b.price));
    ui.bid.textContent = sortedBids.length ? integer(sortedBids[0].price) : "—";
    ui.ask.textContent = sortedAsks.length ? integer(sortedAsks[0].price) : "—";
    ui.spread.textContent = sortedBids.length && sortedAsks.length ? integer(Number(sortedAsks[0].price) - Number(sortedBids[0].price)) : "—";
    renderBookSide(bids, "bid"); renderBookSide(asks, "ask");
    renderOrders(Array.isArray(snapshot.recent_orders) ? snapshot.recent_orders : []);
    renderTrades(Array.isArray(snapshot.recent_trades) ? snapshot.recent_trades : []);
  }

  function makeMockSnapshot(symbol) {
    const seq = ++mockSequences[symbol];
    const base = mockBases[symbol];
    const drift = Math.round(Math.sin(seq / 31) * 2);
    const bestBid = base + drift;
    const bestAsk = bestBid + 2 + (seq % 9 === 0 ? 1 : 0);
    const bids = Array.from({ length: 8 }, (_, i) => ({ price: bestBid - i, quantity: 14 + ((seq * (i + 3) + i * 17) % 62) }));
    const asks = Array.from({ length: 8 }, (_, i) => ({ price: bestAsk + i, quantity: 12 + ((seq * (i + 5) + i * 13) % 58) }));
    const sideFor = (offset) => ((seq + offset) % 2 ? "BUY" : "SELL");
    const recent_orders = Array.from({ length: 7 }, (_, i) => {
      const id = seq - i;
      const quantity = 5 + ((id * 7) % 34);
      const filled = i === 0 ? (seq % 6) : Math.min(quantity, (id * 3) % 16);
      const status = i === 0 ? (seq % 4 === 0 ? "CANCELED" : "FILLED") : ["RESTING", "FILLED", "CANCELED"][i % 3];
      return { order_id: id, side: sideFor(i), type: i === 3 ? "MARKET" : "LIMIT", price: i === 3 ? null : (sideFor(i) === "BUY" ? bestBid - i : bestAsk + i), quantity, filled_quantity: filled, resting_quantity: status === "RESTING" ? quantity - filled : 0, canceled_quantity: status === "CANCELED" ? quantity - filled : 0, status };
    });
    const recent_trades = Array.from({ length: 6 }, (_, i) => ({ price: bestBid + (i % 2), quantity: 2 + ((seq + i * 5) % 11), buy_order_id: seq - i - 1, sell_order_id: seq - i - 8 }));
    return { symbol, sequence: seq, bids, asks, recent_orders, recent_trades };
  }

  function showDisconnected() {
    if (cache.has(selectedSymbol)) {
      render(cache.get(selectedSymbol));
      setStatus("stale", "Stale", "WebSocket disconnected · reconnecting");
    } else {
      setStatus("error", "Unavailable", "Connecting to market data…");
      setBookState("Waiting for live snapshot");
      ui.ordersState.hidden = false; ui.tradesState.hidden = false;
      ui.ordersState.textContent = "Waiting for live orders";
      ui.tradesState.textContent = "Waiting for live trades";
    }
  }

  function connectSocket() {
    if (socket && (socket.readyState === WebSocket.CONNECTING || socket.readyState === WebSocket.OPEN)) return;
    setStatus("loading", "Connecting", "Opening live market feed");
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const currentSocket = new WebSocket(`${protocol}//${window.location.host}/ws`);
    socket = currentSocket;
    currentSocket.addEventListener("open", () => {
      if (socket !== currentSocket) return;
      reconnectAttempt = 0;
      currentSocket.send(JSON.stringify({ type: "subscribe", symbol: selectedSymbol }));
    });
    currentSocket.addEventListener("message", (event) => {
      if (socket !== currentSocket) return;
      let snapshot;
      try { snapshot = JSON.parse(event.data); } catch { return; }
      if (!snapshot || snapshot.symbol !== selectedSymbol) return;
      cache.set(selectedSymbol, snapshot);
      render(snapshot);
      setStatus("live", "Live", `Updated ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}`);
    });
    currentSocket.addEventListener("close", () => {
      if (socket !== currentSocket) return;
      socket = null;
      showDisconnected();
      const delay = Math.min(500 * (2 ** reconnectAttempt), 5000);
      reconnectAttempt += 1;
      clearTimeout(reconnectTimer);
      reconnectTimer = setTimeout(connectSocket, delay);
    });
    currentSocket.addEventListener("error", () => currentSocket.close());
  }

  function updateMockSnapshot() {
    const snapshot = makeMockSnapshot(selectedSymbol);
    cache.set(selectedSymbol, snapshot);
    render(snapshot);
    setStatus("live", "Live", `Mock update ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}`);
  }

  ui.selector.addEventListener("change", () => {
    selectedSymbol = ui.selector.value;
    ui.symbol.textContent = selectedSymbol;
    showLoading();
    setStatus("loading", "Connecting", "Waiting for snapshot");
    if (mockMode) updateMockSnapshot();
    else if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ type: "subscribe", symbol: selectedSymbol }));
    } else connectSocket();
  });

  showLoading();
  if (mockMode) {
    updateMockSnapshot();
    setInterval(updateMockSnapshot, POLL_MS);
  } else connectSocket();
})();
