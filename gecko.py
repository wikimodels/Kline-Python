import os
import requests
import time
import math

# Список символов для скачивания (оставлен без изменений)
TARGET_SYMBOLS = [
    "a", "a2z", "act", "aergo", "aero", "agt", "ai16z", "ain", "aixbt",
    "alch", "anime", "arc", "asp", "asr", "ath", "avaai", "awe", "b",
    "b3", "baby", "ban", "banana", "bananas31", "bat", "bb", "bdxn",
    "bera", "bid", "bio", "blast", "bmt", "bob", "br", "brett",
    "broccoli714", "bsw", "btcdom", "c", "cat", "cati", "celr", "cetus",
    "cheems", "chillguy", "clanker", "cookie", "cow", "cro", "cross",
    "ctc", "deep", "dexe", "dia", "dmc", "dogs", "dolo", "dood",
    "drift", "duck", "eigen", "elx", "epic", "era", "esports", "f",
    "fartcoin", "fhe", "fida", "fis", "form", "frag", "fun", "goat",
    "grass", "griffain", "gun", "h", "haedal", "hei", "hippo", "hmstr",
    "home", "huma", "hype", "hyper", "icnt", "init", "io", "ip",
    "jellyjelly", "kaia", "kaito", "kda", "kernel", "kmno", "la",
    "launchcoin", "layer", "lista", "m", "mbabydoge", "me", "melania",
    "mew", "moca", "mog", "moodeng", "morpho", "move", "mubarak",
    "myx", "naoris", "neiro", "neirocto", "neiroeth", "newt", "not",
    "nxpc", "obol", "og", "omni", "orca", "parti", "paxg", "pengu",
    "pippin", "play", "plume", "pnut", "pol", "ponke", "prompt", "pump",
    "pumpfun", "raysol", "red", "render", "resolv", "rez", "rpl", "s",
    "saga", "sahara", "saros", "shell", "shib", "sign", "skate",
    "solv", "sonic", "soon", "soph", "spk", "spx", "sqd", "sto",
    "swarms", "swell", "sxt", "syn", "syrup", "ta", "tac", "tag", "tai",
    "taiko", "tanssi", "the", "toshi", "tree", "trump", "tst", "tstbsc",
    "turbo", "tut", "usdc", "useless", "ustc", "usual", "uxlink", "vic",
    "vine", "virtual", "voxel", "wal", "wct", "xaut", "xcn", "zbcn",
    "zerebro", "zora", "zrc", "zro"
]

# Директория для сохранения логотипов
LOGO_DIR = "gecko_logo"
os.makedirs(LOGO_DIR, exist_ok=True)

# Базовый URL API CoinGecko
API_BASE_URL = "https://api.coingecko.com/api/v3"

def get_coingecko_id_map():
    """
    Получает все монеты с CoinGecko и создает карту 'символ' -> 'id'.
    """
    print("Получение списка всех монет с CoinGecko для сопоставления...")
    url = f"{API_BASE_URL}/coins/list"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        coins_list = response.json()
        return {coin['symbol'].lower(): coin['id'] for coin in coins_list}
    except requests.exceptions.RequestException as e:
        print(f"Критическая ошибка: не удалось получить список монет. {e}")
        return None

def download_coin_logos_optimized(id_map, symbols_to_download):
    """
    Скачивает логотипы, используя оптимизированный пакетный запрос.
    """
    if not id_map:
        print("Карта ID не создана, скачивание прервано.")
        return

    print("\n--- Сопоставление символов с ID CoinGecko ---")
    target_ids = []
    found_symbols = set()
    for symbol in symbols_to_download:
        coin_id = id_map.get(symbol.lower())
        if coin_id:
            target_ids.append(coin_id)
            found_symbols.add(symbol.lower())
        else:
            print(f"[{symbol.upper()}] - НЕ НАЙДЕН в общем списке CoinGecko.")

    print(f"\nНайдено {len(target_ids)} ID для скачивания. Начинаю пакетную загрузку...")

    # Разделяем ID на части (чанки) по 150 штук, чтобы не превышать лимиты URL
    chunk_size = 150
    total_chunks = math.ceil(len(target_ids) / chunk_size)

    for i in range(0, len(target_ids), chunk_size):
        chunk_num = (i // chunk_size) + 1
        print(f"\n--- Обработка пакета {chunk_num}/{total_chunks} ---")
        chunk_ids = target_ids[i:i + chunk_size]
        
        try:
            # Делаем один запрос для всего чанка
            ids_string = ",".join(chunk_ids)
            markets_url = f"{API_BASE_URL}/coins/markets?vs_currency=usd&ids={ids_string}"
            
            markets_response = requests.get(markets_url, timeout=15)
            markets_response.raise_for_status()
            coins_data = markets_response.json()

            for coin in coins_data:
                symbol = coin.get('symbol')
                image_url = coin.get('image')

                if not image_url:
                    print(f"[{symbol.upper()}] - URL логотипа не найден в данных.")
                    continue

                try:
                    # Скачиваем изображение
                    print(f"[{symbol.upper()}] - Скачивание...")
                    image_response = requests.get(image_url, timeout=10)
                    image_response.raise_for_status()

                    # Сохраняем файл
                    file_extension = os.path.splitext(image_url.split('?')[0])[1] or '.png'
                    file_path = os.path.join(LOGO_DIR, f"{symbol.lower()}{file_extension}")
                    with open(file_path, 'wb') as f:
                        f.write(image_response.content)
                    print(f"[{symbol.upper()}] - Успешно сохранено в {file_path}")

                except requests.exceptions.RequestException as e_img:
                    print(f"[{symbol.upper()}] - Ошибка при скачивании изображения: {e_img}")
            
            # Задержка между обработкой пакетов, а не отдельных монет
            if chunk_num < total_chunks:
                print(f"Задержка на 3 секунды перед следующим пакетом...")
                time.sleep(3)

        except requests.exceptions.RequestException as e_markets:
            print(f"Ошибка при получении данных для пакета {chunk_num}: {e_markets}")


# --- Точка входа в скрипт ---
if __name__ == "__main__":
    coin_id_map = get_coingecko_id_map()
    download_coin_logos_optimized(coin_id_map, TARGET_SYMBOLS)
    print("\n--- Скачивание завершено ---")