import os
import json
import asyncio
import ccxt.async_support as ccxt
import pandas as pd
from datetime import datetime
import aiofiles
from tqdm import tqdm # Добавляем tqdm

# --- НАСТРОЙКИ ---
START_DATE = "2023-01-01T00:00:00Z"
END_DATE = "2025-08-01T00:00:00Z"

TIMEFRAMES = ["4h", "8h", "12h", "1d"]
DATA_FOLDER = "kline_data"
MAX_CONCURRENT_REQUESTS = 10 # Уменьшено для большей стабильности с rate limits

def iso_to_ms(iso_str):
    dt = datetime.strptime(iso_str, "%Y-%m-%dT%H:%M:%SZ")
    return int(dt.timestamp() * 1000)

async def load_existing_data(filename):
    if os.path.isfile(filename) and os.path.getsize(filename) > 0:
        try:
            # Используем aiofiles для асинхронного чтения
            async with aiofiles.open(filename, mode='r') as f:
                content = await f.read()
                # pandas может читать из строкового буфера
                from io import StringIO
                df = pd.read_csv(StringIO(content))

            if not df.empty and 'datetime' in df.columns:
                last_ts = int(pd.to_datetime(df['datetime'].iloc[-1]).timestamp() * 1000)
                return df, last_ts
        except Exception as e:
            print(f"Warning: failed to read existing file {filename}: {e}")
    return pd.DataFrame(), None # Возвращаем пустой DataFrame вместо None

async def fetch_ohlcv_paginated(exchange, symbol, timeframe, since, end_ts, limit=1000):
    all_ohlcv = []
    current_since = since

    while current_since < end_ts:
        try:
            ohlcv = await exchange.fetch_ohlcv(symbol, timeframe=timeframe, since=current_since, limit=limit)
        except Exception as e:
            print(f"Error fetching {symbol} {timeframe} from {exchange.id}: {e}. Retrying in 10s...")
            await asyncio.sleep(10)
            continue

        if not ohlcv:
            break

        all_ohlcv.extend(ohlcv)
        last_timestamp = ohlcv[-1][0]
        current_since = last_timestamp + 1 # +1 мс, чтобы не загружать ту же свечу
        await asyncio.sleep(exchange.rateLimit / 1000) # Уважаем rate limit

    return [candle for candle in all_ohlcv if candle[0] <= end_ts]

async def fetch_and_save_task(semaphore, exchange, symbol, timeframe, folder, start_ms, end_ms):
    """ Обертка для задачи, чтобы ловить исключения внутри gather """
    try:
        await fetch_and_save(semaphore, exchange, symbol, timeframe, folder, start_ms, end_ms)
    except Exception as e:
        print(f"CRITICAL ERROR in task for {symbol} {timeframe}: {e}")

async def fetch_and_save(semaphore, exchange, symbol_to_save, symbol_to_fetch, timeframe, folder, start_ms, end_ms):
    filename = os.path.join(folder, symbol_to_save.replace("/", "_") + ".csv")
    existing_df, last_ts = await load_existing_data(filename)
    fetch_start = start_ms if last_ts is None else last_ts + 1

    if fetch_start >= end_ms:
        # print(f"{filename} is already up to date.")
        return

    async with semaphore:
        # print(f"Fetching {symbol_to_fetch} {timeframe} from {exchange.id}...")
        ohlcv = await fetch_ohlcv_paginated(exchange, symbol_to_fetch, timeframe, fetch_start, end_ms)

        if not ohlcv:
            # print(f"No new data for {symbol_to_fetch} {timeframe}")
            return

        df_new = pd.DataFrame(ohlcv, columns=["timestamp", "open", "high", "low", "close", "volume"])
        df_new["datetime"] = pd.to_datetime(df_new["timestamp"], unit='ms')

        # Объединяем, удаляем дубликаты и сортируем
        df = pd.concat([existing_df, df_new]).drop_duplicates(subset=["datetime"]).sort_values(by="datetime").reset_index(drop=True)

        # Асинхронная запись в файл
        async with aiofiles.open(filename, mode='w', encoding='utf-8') as f:
            await f.write(df.to_csv(index=False, columns=["datetime", "open", "high", "low", "close", "volume"]))

async def main():
    with open("coins.json", "r") as f:
        data = json.load(f)

    binance = ccxt.binance({"options": {"defaultType": "future"}})
    bybit = ccxt.bybit({"options": {"defaultType": "future"}})

    start_ms = iso_to_ms(START_DATE)
    end_ms = iso_to_ms(END_DATE)

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

    # Собираем уникальный список монет для обработки
    all_coins = data.get("binance", []) + data.get("bybit", [])
    unique_coins = {coin["symbol"]: coin for coin in all_coins}

    for timeframe in TIMEFRAMES:
        folder = os.path.join(DATA_FOLDER, timeframe)
        os.makedirs(folder, exist_ok=True)
        print(f"\n--- Starting timeframe {timeframe} ---")

        tasks = []
        # ИЗМЕНЕНО: Добавляем tqdm для прогресс-бара
        for symbol, coin_data in tqdm(unique_coins.items(), desc=f"Processing {timeframe}"):
            exchanges = coin_data.get("exchanges", [])
            
            # Определяем биржу (приоритет у Binance)
            exchange = binance if "Binance" in exchanges else bybit
            
            # ИЗМЕНЕНО: Преобразуем символ для CCXT
            symbol_to_fetch = f"{symbol[:-4]}/{symbol[-4:]}" if symbol.endswith("USDT") else symbol

            tasks.append(fetch_and_save_task(semaphore, exchange, symbol, symbol_to_fetch, timeframe, folder, start_ms, end_ms))

        await asyncio.gather(*tasks)
        print(f"--- Finished timeframe {timeframe} ---")

    await binance.close()
    await bybit.close()
    print("\nAll tasks completed.")

if __name__ == "__main__":
    asyncio.run(main())

