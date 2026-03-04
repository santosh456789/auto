# # import requests
# # import urllib3
# # import pandas as pd
# # import time
# # from datetime import datetime
# # import os
# #
# # urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
# #
# # SYMBOL = "GC=F"   # Gold Futures
# # RISK_REWARD = 4
# #
# # capital = 100000
# # position = None
# # entry_price = None
# # stop_loss = None
# # target = None
# #
# # # -----------------------------
# # # Fetch 5-Min Data
# # # -----------------------------
# # def fetch_gold_data():
# #
# #     url = f"https://query1.finance.yahoo.com/v8/finance/chart/{SYMBOL}"
# #
# #     params = {
# #         "interval": "5m",
# #         "range": "1d"
# #     }
# #
# #     headers = {"User-Agent": "Mozilla/5.0"}
# #
# #     response = requests.get(url, params=params, headers=headers, verify=False)
# #
# #     if response.status_code != 200:
# #         print("Fetch failed:", response.status_code)
# #         return None
# #
# #     data = response.json()
# #     result = data["chart"]["result"]
# #
# #     if result is None:
# #         return None
# #
# #     result = result[0]
# #
# #     timestamps = result["timestamp"]
# #     quotes = result["indicators"]["quote"][0]
# #
# #     df = pd.DataFrame({
# #         "datetime": [datetime.fromtimestamp(ts) for ts in timestamps],
# #         "open": quotes["open"],
# #         "high": quotes["high"],
# #         "low": quotes["low"],
# #         "close": quotes["close"],
# #         "volume": quotes["volume"]
# #     })
# #
# #     df.dropna(inplace=True)
# #     return df
# #
# #
# # # -----------------------------
# # # RSI
# # # -----------------------------
# # def calculate_rsi(df, period=14):
# #     delta = df['close'].diff()
# #     gain = delta.where(delta > 0, 0)
# #     loss = -delta.where(delta < 0, 0)
# #
# #     avg_gain = gain.rolling(period).mean()
# #     avg_loss = loss.rolling(period).mean()
# #
# #     rs = avg_gain / avg_loss
# #     return 100 - (100 / (1 + rs))
# #
# #
# # # -----------------------------
# # # Trade Logger
# # # -----------------------------
# # def log_trade(action, price, sl, tp, pnl):
# #
# #     if not os.path.exists("trades"):
# #         os.makedirs("trades")
# #
# #     file = "trades/gold_trades.csv"
# #
# #     data = {
# #         "time": datetime.now(),
# #         "action": action,
# #         "price": price,
# #         "stop_loss": sl,
# #         "target": tp,
# #         "pnl": pnl
# #     }
# #
# #     df = pd.DataFrame([data])
# #
# #     if not os.path.isfile(file):
# #         df.to_csv(file, index=False)
# #     else:
# #         df.to_csv(file, mode='a', header=False, index=False)
# #
# #
# # # -----------------------------
# # # Strategy Logic
# # # -----------------------------
# # def run_strategy(df):
# #
# #     global position, entry_price, stop_loss, target, capital
# #
# #     df['MA20'] = df['close'].rolling(20).mean()
# #     df['MA50'] = df['close'].rolling(50).mean()
# #     df['RSI'] = calculate_rsi(df)
# #
# #     high = df['high'].max()
# #     low = df['low'].min()
# #     fib_50 = low + 0.5 * (high - low)
# #
# #     latest = df.iloc[-1]
# #
# #     price = latest['close']
# #     ma20 = latest['MA20']
# #     ma50 = latest['MA50']
# #     rsi = latest['RSI']
# #
# #     print("\nTime:", datetime.now())
# #     print("Price:", price)
# #
# #     # Entry
# #     if position is None:
# #
# #         if price > ma20 and ma20 > ma50 and rsi > 55 and price > fib_50:
# #             position = "BUY"
# #             entry_price = price
# #             stop_loss = fib_50
# #             target = price + RISK_REWARD * (price - stop_loss)
# #             print("BUY entered")
# #             log_trade("BUY", price, stop_loss, target, 0)
# #
# #         elif price < ma20 and ma20 < ma50 and rsi < 45 and price < fib_50:
# #             position = "SELL"
# #             entry_price = price
# #             stop_loss = fib_50
# #             target = price - RISK_REWARD * (stop_loss - price)
# #             print("SELL entered")
# #             log_trade("SELL", price, stop_loss, target, 0)
# #
# #     # Exit
# #     else:
# #         if position == "BUY":
# #             if price <= stop_loss or price >= target:
# #                 pnl = price - entry_price
# #                 capital += pnl
# #                 log_trade("EXIT_BUY", price, stop_loss, target, pnl)
# #                 print("BUY Exit | PnL:", pnl)
# #                 position = None
# #
# #         if position == "SELL":
# #             if price >= stop_loss or price <= target:
# #                 pnl = entry_price - price
# #                 capital += pnl
# #                 log_trade("EXIT_SELL", price, stop_loss, target, pnl)
# #                 print("SELL Exit | PnL:", pnl)
# #                 position = None
# #
# #
# # # -----------------------------
# # # Run Overnight
# # # -----------------------------
# # while True:
# #
# #     df = fetch_gold_data()
# #
# #     if df is not None and not df.empty:
# #         run_strategy(df)
# #
# #     time.sleep(100)   # 5 minutes
#
# import requests
# import urllib3
# import pandas as pd
# import time
# from datetime import datetime
# import os
# import traceback
# import gc
#
# urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
#
# SYMBOL = "GC=F"   # Gold Futures
# RISK_REWARD = 4
#
# capital = 100000
# position = None
# entry_price = None
# stop_loss = None
# target = None
# last_processed_candle = None
#
# # -------------------------------------------------
# # Fetch 5-Min Data (Hardened with Retries)
# # -------------------------------------------------
# def fetch_gold_data(retries=3):
#
#     for attempt in range(retries):
#         try:
#             url = f"https://query1.finance.yahoo.com/v8/finance/chart/{SYMBOL}"
#
#             params = {
#                 "interval": "5m",
#                 "range": "1d"
#             }
#
#             headers = {"User-Agent": "Mozilla/5.0"}
#
#             response = requests.get(
#                 url,
#                 params=params,
#                 headers=headers,
#                 timeout=10,
#                 verify=False
#             )
#
#             if response.status_code != 200:
#                 print("Fetch failed:", response.status_code)
#                 time.sleep(5)
#                 continue
#
#             data = response.json()
#
#             if not data.get("chart") or not data["chart"].get("result"):
#                 return None
#
#             result = data["chart"]["result"][0]
#
#             timestamps = result.get("timestamp")
#             quotes = result.get("indicators", {}).get("quote", [{}])[0]
#
#             if not timestamps:
#                 return None
#
#             min_len = min(
#                 len(timestamps),
#                 len(quotes.get("open", [])),
#                 len(quotes.get("high", [])),
#                 len(quotes.get("low", [])),
#                 len(quotes.get("close", [])),
#                 len(quotes.get("volume", []))
#             )
#
#             df = pd.DataFrame({
#                 "datetime": [datetime.fromtimestamp(ts) for ts in timestamps[:min_len]],
#                 "open": quotes["open"][:min_len],
#                 "high": quotes["high"][:min_len],
#                 "low": quotes["low"][:min_len],
#                 "close": quotes["close"][:min_len],
#                 "volume": quotes["volume"][:min_len]
#             })
#
#             df.dropna(inplace=True)
#             return df
#
#         except Exception as e:
#             print(f"Fetch retry {attempt+1} failed:", e)
#             time.sleep(5)
#
#     return None
#
#
# # -------------------------------------------------
# # RSI Calculation
# # -------------------------------------------------
# def calculate_rsi(df, period=14):
#     delta = df['close'].diff()
#     gain = delta.where(delta > 0, 0)
#     loss = -delta.where(delta < 0, 0)
#
#     avg_gain = gain.rolling(period).mean()
#     avg_loss = loss.rolling(period).mean()
#
#     rs = avg_gain / avg_loss
#     return 100 - (100 / (1 + rs))
#
#
# # -------------------------------------------------
# # Safe Trade Logger
# # -------------------------------------------------
# def log_trade(action, price, sl, tp, pnl):
#
#     try:
#         if not os.path.exists("trades"):
#             os.makedirs("trades")
#
#         file = "trades/gold_trades.csv"
#
#         data = {
#             "time": datetime.now(),
#             "action": action,
#             "price": price,
#             "stop_loss": sl,
#             "target": tp,
#             "pnl": pnl,
#             "capital": capital
#         }
#
#         df = pd.DataFrame([data])
#
#         if not os.path.isfile(file):
#             df.to_csv(file, index=False)
#         else:
#             df.to_csv(file, mode='a', header=False, index=False)
#
#     except Exception as e:
#         print("Logging error:", e)
#
#
# # -------------------------------------------------
# # Strategy Logic
# # -------------------------------------------------
# def run_strategy(df):
#
#     global position, entry_price, stop_loss, target
#     global capital, last_processed_candle
#
#     df['MA20'] = df['close'].rolling(20).mean()
#     df['MA50'] = df['close'].rolling(50).mean()
#     df['RSI'] = calculate_rsi(df)
#
#     high = df['high'].max()
#     low = df['low'].min()
#     fib_50 = low + 0.5 * (high - low)
#
#     latest = df.iloc[-1]
#     latest_time = latest['datetime']
#
#     # Prevent duplicate processing
#     if latest_time == last_processed_candle:
#         return
#
#     last_processed_candle = latest_time
#
#     price = latest['close']
#     ma20 = latest['MA20']
#     ma50 = latest['MA50']
#     rsi = latest['RSI']
#
#     print("\nTime:", datetime.now())
#     print("Price:", price)
#     print("Capital:", capital)
#
#     # Entry Logic
#     if position is None:
#
#         if price > ma20 and ma20 > ma50 and rsi > 55 and price > fib_50:
#             position = "BUY"
#             entry_price = price
#             stop_loss = fib_50
#             target = price + RISK_REWARD * (price - stop_loss)
#             print("BUY entered")
#             log_trade("BUY", price, stop_loss, target, 0)
#
#         elif price < ma20 and ma20 < ma50 and rsi < 45 and price < fib_50:
#             position = "SELL"
#             entry_price = price
#             stop_loss = fib_50
#             target = price - RISK_REWARD * (stop_loss - price)
#             print("SELL entered")
#             log_trade("SELL", price, stop_loss, target, 0)
#
#     # Exit Logic
#     else:
#
#         if position == "BUY":
#             if price <= stop_loss or price >= target:
#                 pnl = price - entry_price
#                 capital += pnl
#                 log_trade("EXIT_BUY", price, stop_loss, target, pnl)
#                 print("BUY Exit | PnL:", pnl)
#                 position = None
#
#         elif position == "SELL":
#             if price >= stop_loss or price <= target:
#                 pnl = entry_price - price
#                 capital += pnl
#                 log_trade("EXIT_SELL", price, stop_loss, target, pnl)
#                 print("SELL Exit | PnL:", pnl)
#                 position = None
#
#
# # -------------------------------------------------
# # MAIN LOOP (Never Crashes)
# # -------------------------------------------------
# print("🚀 Gold Bot Started... Running 24/7")
#
# while True:
#     try:
#         df = fetch_gold_data()
#
#         if df is not None and not df.empty:
#             run_strategy(df)
#         else:
#             print("No data received")
#
#         # Align exactly to 5-minute candles
#         sleep_time = 100 - (time.time() % 100)
#         time.sleep(sleep_time)
#
#         # Clean memory periodically
#         gc.collect()
#
#     except Exception as e:
#         print("\n🔥 CRITICAL ERROR:", e)
#         traceback.print_exc()
#
#         # Prevent crash loop
#         time.sleep(60)
#


import requests
import urllib3
import pandas as pd
import time
from datetime import datetime
import os
import traceback
import gc

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

SYMBOLS = {
    "BEL": "BEL.NS",
    "Coal_india": "COALINDIA.NS",
    "gold": "GC=F"
}

RISK_REWARD = 4

# Separate state per symbol
state = {}

for name in SYMBOLS:
    state[name] = {
        "capital": 100000,
        "position": None,
        "entry_price": None,
        "stop_loss": None,
        "target": None,
        "last_processed_candle": None
    }

# -------------------------------------------------
# Fetch Data
# -------------------------------------------------
def fetch_data(symbol, retries=3):

    for attempt in range(retries):
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"

            params = {
                "interval": "5m",
                "range": "2d"
            }

            headers = {"User-Agent": "Mozilla/5.0"}

            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=10,
                verify=False
            )

            if response.status_code != 200:
                time.sleep(5)
                continue

            data = response.json()

            result = data["chart"]["result"][0]
            timestamps = result["timestamp"]
            quotes = result["indicators"]["quote"][0]

            df = pd.DataFrame({
                "datetime": [datetime.fromtimestamp(ts) for ts in timestamps],
                "open": quotes["open"],
                "high": quotes["high"],
                "low": quotes["low"],
                "close": quotes["close"],
                "volume": quotes["volume"]
            })

            df.dropna(inplace=True)
            return df

        except:
            time.sleep(5)

    return None

# -------------------------------------------------
# RSI
# -------------------------------------------------
def calculate_rsi(df, period=14):
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

# -------------------------------------------------
# Log Trade
# -------------------------------------------------
def log_trade(symbol_name, action, price, sl, tp, pnl, capital):

    folder = "trades"
    if not os.path.exists(folder):
        os.makedirs(folder)

    file = f"{folder}/{symbol_name}_trades.csv"

    data = {
        "time": datetime.now(),
        "action": action,
        "price": price,
        "stop_loss": sl,
        "target": tp,
        "pnl": pnl,
        "capital": capital
    }

    df = pd.DataFrame([data])

    if not os.path.isfile(file):
        df.to_csv(file, index=False)
    else:
        df.to_csv(file, mode='a', header=False, index=False)

# -------------------------------------------------
# Strategy
# -------------------------------------------------
# def run_strategy(symbol_name, df):
#
#     s = state[symbol_name]
#
#     df['MA20'] = df['close'].rolling(20).mean()
#     df['MA50'] = df['close'].rolling(50).mean()
#     df['RSI'] = calculate_rsi(df)
#
#     high = df['high'].max()
#     low = df['low'].min()
#     fib_50 = low + 0.5 * (high - low)
#     print(high)
#     print(low)
#     latest = df.iloc[-1]
#     latest_time = latest['datetime']
#
#     if latest_time == s["last_processed_candle"]:
#         return
#
#     s["last_processed_candle"] = latest_time
#
#     price = latest['close']
#     ma20 = latest['MA20']
#     ma50 = latest['MA50']
#     rsi = latest['RSI']
#
#     print(f"\n[{symbol_name}] Time:", datetime.now())
#     print("Price:", price, "| Capital:", s["capital"])
#
#     # ENTRY
#     if s["position"] is None:
#
#         if price > ma20 and ma20 > ma50 and rsi > 55 and price > fib_50:
#             s["position"] = "BUY"
#             s["entry_price"] = price
#             s["stop_loss"] = fib_50
#             s["target"] = price + RISK_REWARD * (price - fib_50)
#
#             print(f"{symbol_name} BUY entered")
#             log_trade(symbol_name, "BUY", price, s["stop_loss"], s["target"], 0, s["capital"])
#
#         elif price < ma20 and ma20 < ma50 and rsi < 45 and price < fib_50:
#             s["position"] = "SELL"
#             s["entry_price"] = price
#             s["stop_loss"] = fib_50
#             s["target"] = price - RISK_REWARD * (fib_50 - price)
#
#             print(f"{symbol_name} SELL entered")
#             log_trade(symbol_name, "SELL", price, s["stop_loss"], s["target"], 0, s["capital"])
#
#     # EXIT
#     else:
#
#         if s["position"] == "BUY":
#             if price <= s["stop_loss"] or price >= s["target"]:
#                 pnl = price - s["entry_price"]
#                 s["capital"] += pnl
#
#                 log_trade(symbol_name, "EXIT_BUY", price, s["stop_loss"], s["target"], pnl, s["capital"])
#                 print(f"{symbol_name} BUY Exit | PnL:", pnl)
#                 s["position"] = None
#
#         elif s["position"] == "SELL":
#             if price >= s["stop_loss"] or price <= s["target"]:
#                 pnl = s["entry_price"] - price
#                 s["capital"] += pnl
#
#                 log_trade(symbol_name, "EXIT_SELL", price, s["stop_loss"], s["target"], pnl, s["capital"])
#                 print(f"{symbol_name} SELL Exit | PnL:", pnl)
#                 s["position"] = None
#
# def run_strategy(symbol_name, df):
#
#     s = state[symbol_name]
#
#     # Indicators
#     df['MA20'] = df['close'].rolling(20).mean()
#     df['MA50'] = df['close'].rolling(50).mean()
#     df['RSI'] = calculate_rsi(df)
#
#     # Make sure enough candles exist
#     if len(df) < 60:
#         return
#
#     # -----------------------------
#     # FIB STRUCTURE (Last 30 candles)
#     # -----------------------------
#     recent = df.tail(30)
#
#     high = recent['high'].max()
#     low = recent['low'].min()
#
#     range_size = high - low
#
#     if range_size == 0:
#         return  # avoid division issues
#
#     fib_25 = low + 0.25 * range_size
#     fib_50 = low + 0.50 * range_size
#     fib_75 = low + 0.75 * range_size
#
#     # Latest candle
#     latest = df.iloc[-1]
#     latest_time = latest['datetime']
#
#     # Prevent duplicate processing
#     if latest_time == s["last_processed_candle"]:
#         return
#
#     s["last_processed_candle"] = latest_time
#
#     price = latest['close']
#     ma20 = latest['MA20']
#     ma50 = latest['MA50']
#     rsi = latest['RSI']
#
#     print(f"\n[{symbol_name}] {latest_time}")
#     print("Price:", price)
#     print("High:", high, "Low:", low)
#     print("Fib25:", fib_25, "Fib50:", fib_50, "Fib75:", fib_75)
#     print("Capital:", s["capital"])
#
#     # -----------------------------
#     # ENTRY LOGIC
#     # -----------------------------
#     if s["position"] is None:
#
#         # STRONG BUY STRUCTURE
#         if (
#             price > fib_75 and
#             price > ma20 and
#             ma20 > ma50 and
#             rsi > 55
#         ):
#             s["position"] = "BUY"
#             s["entry_price"] = price
#             s["stop_loss"] = fib_50
#             risk = price - fib_50
#             s["target"] = price + RISK_REWARD * risk
#
#             print(f"{symbol_name} BUY entered (Above Fib75)")
#             log_trade(symbol_name, "BUY", price, s["stop_loss"], s["target"], 0, s["capital"])
#
#         # STRONG SELL STRUCTURE
#         elif (
#             price < fib_25 and
#             price < ma20 and
#             ma20 < ma50 and
#             rsi < 45
#         ):
#             s["position"] = "SELL"
#             s["entry_price"] = price
#             s["stop_loss"] = fib_50
#             risk = fib_50 - price
#             s["target"] = price - RISK_REWARD * risk
#
#             print(f"{symbol_name} SELL entered (Below Fib25)")
#             log_trade(symbol_name, "SELL", price, s["stop_loss"], s["target"], 0, s["capital"])
#
#     # -----------------------------
#     # EXIT LOGIC
#     # -----------------------------
#     else:
#
#         if s["position"] == "BUY":
#
#             if price <= s["stop_loss"] or price >= s["target"]:
#
#                 pnl = price - s["entry_price"]
#                 s["capital"] += pnl
#
#                 log_trade(
#                     symbol_name,
#                     "EXIT_BUY",
#                     price,
#                     s["stop_loss"],
#                     s["target"],
#                     pnl,
#                     s["capital"]
#                 )
#
#                 print(f"{symbol_name} BUY Exit | PnL:", pnl)
#                 s["position"] = None
#
#         elif s["position"] == "SELL":
#
#             if price >= s["stop_loss"] or price <= s["target"]:
#
#                 pnl = s["entry_price"] - price
#                 s["capital"] += pnl
#
#                 log_trade(
#                     symbol_name,
#                     "EXIT_SELL",
#                     price,
#                     s["stop_loss"],
#                     s["target"],
#                     pnl,
#                     s["capital"]
#                 )
#
#                 print(f"{symbol_name} SELL Exit | PnL:", pnl)
#                 s["position"] = None

def run_strategy(symbol_name, df):

    s = state[symbol_name]

    # =============================
    # INDICATORS
    # =============================
    df['MA20'] = df['close'].rolling(20).mean()
    df['MA50'] = df['close'].rolling(50).mean()
    df['RSI'] = calculate_rsi(df)

    if len(df) < 60:
        return

    # =============================
    # SESSION STRUCTURE
    # =============================
    high = df['high'].max()
    low = df['low'].min()
    range_size = high - low

    if range_size == 0:
        return

    fib_25 = low + 0.25 * range_size
    fib_50 = low + 0.50 * range_size
    fib_75 = low + 0.75 * range_size

    latest = df.iloc[-1]
    prev = df.iloc[-2]

    if latest['datetime'] == s["last_processed_candle"]:
        return

    s["last_processed_candle"] = latest['datetime']

    price = latest['close']
    ma20 = latest['MA20']
    ma50 = latest['MA50']
    rsi = latest['RSI']

    bullish_bias = ma20 > ma50
    bearish_bias = ma20 < ma50

    tolerance = range_size * 0.003  # tight zone

    print(f"\n[{symbol_name}] Price: {price}")
    print("Bias:", "Bullish" if bullish_bias else "Bearish")
    print("Fib25:", fib_25, "Fib50:", fib_50, "Fib75:", fib_75)

    # =============================
    # ENTRY LOGIC
    # =============================
    if s["position"] is None:

        # =====================================================
        # BULLISH STRUCTURE
        # =====================================================
        if bullish_bias:

            # BUY FIB 25 (Deep Discount)
            if abs(price - fib_25) <= tolerance and rsi > 45:
                s["position"] = "BUY"
                s["entry_price"] = price
                s["stop_loss"] = low
                risk = price - low
                s["target"] = price + 3 * risk

                log_trade(symbol_name, "BUY_FIB25", price, s["stop_loss"], s["target"], 0, s["capital"])
                print("BUY at Fib25 (Discount Zone)")

            # BUY FIB 50 (Mid Pullback)
            elif abs(price - fib_50) <= tolerance and rsi > 50:
                s["position"] = "BUY"
                s["entry_price"] = price
                s["stop_loss"] = fib_25
                risk = price - fib_25
                s["target"] = price + 3 * risk

                log_trade(symbol_name, "BUY_FIB50", price, s["stop_loss"], s["target"], 0, s["capital"])
                print("BUY at Fib50 (Trend Continuation)")

            # SELL FIB 75 (Counter Trend Rejection)
            elif abs(price - fib_75) <= tolerance and rsi > 70:
                s["position"] = "SELL"
                s["entry_price"] = price
                s["stop_loss"] = high
                risk = high - price
                s["target"] = price - 2 * risk

                log_trade(symbol_name, "SELL_FIB75_CT", price, s["stop_loss"], s["target"], 0, s["capital"])
                print("SELL at Fib75 (Counter Trend Extreme)")

        # =====================================================
        # BEARISH STRUCTURE
        # =====================================================
        elif bearish_bias:

            # SELL FIB 75 (Premium Zone)
            if abs(price - fib_75) <= tolerance and rsi < 55:
                s["position"] = "SELL"
                s["entry_price"] = price
                s["stop_loss"] = high
                risk = high - price
                s["target"] = price - 3 * risk

                log_trade(symbol_name, "SELL_FIB75", price, s["stop_loss"], s["target"], 0, s["capital"])
                print("SELL at Fib75 (Premium Zone)")

            # SELL FIB 50 (Continuation)
            elif abs(price - fib_50) <= tolerance and rsi < 50:
                s["position"] = "SELL"
                s["entry_price"] = price
                s["stop_loss"] = fib_75
                risk = fib_75 - price
                s["target"] = price - 3 * risk

                log_trade(symbol_name, "SELL_FIB50", price, s["stop_loss"], s["target"], 0, s["capital"])
                print("SELL at Fib50 (Continuation)")

            # BUY FIB 25 (Counter Trend Extreme)
            elif abs(price - fib_25) <= tolerance and rsi < 30:
                s["position"] = "BUY"
                s["entry_price"] = price
                s["stop_loss"] = low
                risk = price - low
                s["target"] = price + 2 * risk

                log_trade(symbol_name, "BUY_FIB25_CT", price, s["stop_loss"], s["target"], 0, s["capital"])
                print("BUY at Fib25 (Counter Trend Extreme)")

    # =============================
    # EXIT LOGIC
    # =============================
    else:

        if s["position"] == "BUY":
            if price <= s["stop_loss"] or price >= s["target"]:
                pnl = price - s["entry_price"]
                s["capital"] += pnl
                log_trade(symbol_name, "EXIT_BUY", price, s["stop_loss"], s["target"], pnl, s["capital"])
                s["position"] = None
                print("BUY Exit | PnL:", pnl)

        elif s["position"] == "SELL":
            if price >= s["stop_loss"] or price <= s["target"]:
                pnl = s["entry_price"] - price
                s["capital"] += pnl
                log_trade(symbol_name, "EXIT_SELL", price, s["stop_loss"], s["target"], pnl, s["capital"])
                s["position"] = None
                print("SELL Exit | PnL:", pnl)

# -------------------------------------------------
# MAIN LOOP
# -------------------------------------------------
print("🚀 Multi-Stock Bot Running (BEL + Siemens Energy)")

while True:
    try:
        for name, symbol in SYMBOLS.items():

            df = fetch_data(symbol)

            if df is not None and not df.empty:
                run_strategy(name, df)
            else:
                print(name, "No data")

        sleep_time = 30 - (time.time() % 30)
        time.sleep(sleep_time)

        gc.collect()

    except Exception as e:
        print("CRITICAL ERROR:", e)
        traceback.print_exc()
        time.sleep(60)
