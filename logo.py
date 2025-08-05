import requests

SYMBOLS = ["BTCUSDT", "1000CATUSDT", "ETHUSDT", "SOLUSDT"]

# ------------------------------------------------------------------
# 1) Build a lookup table: symbol ➜ CoinGecko id
# ------------------------------------------------------------------
symbol_to_id = {}
for chunk in [SYMBOLS[i : i + 50] for i in range(0, len(SYMBOLS), 50)]:
    syms = ",".join(s.replace("USDT", "").lower() for s in chunk)
    url = "https://api.coingecko.com/api/v3/coins/list"
    params = {"include_platform": "false"}
    for coin in requests.get(url, params=params).json():
        symbol_to_id[coin["symbol"].upper()] = coin["id"]

# ------------------------------------------------------------------
# 2) Grab the logo for every ticker
# ------------------------------------------------------------------
logos = {}
for ticker in SYMBOLS:
    sym = ticker.replace("USDT", "").upper()
    coin_id = symbol_to_id.get(sym)
    if not coin_id:
        logos[ticker] = None
        continue

    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}"
    data = requests.get(url, params={"localization": "false"}).json()
    logos[ticker] = data.get("image", {}).get("large")

# ------------------------------------------------------------------
# 3) Quick sanity print
# ------------------------------------------------------------------
for k, v in logos.items():
    print(f"{k:<12} -> {v}")