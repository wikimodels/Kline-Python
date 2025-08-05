import json
import re
import os

def normalize_symbol(symbol_usdt: str) -> str:
    """
    Приводит символ к нормализованному виду для сопоставления с именем файла иконки.
    - Убирает 'USDT'
    - Приводит к нижнему регистру
    - Убирает цифры в начале (кроме '1INCH')
    """
    # Убираем суффикс, если он есть
    base_symbol = symbol_usdt.replace('USDT', '')
    
    # Сначала проверяем особый случай для '1INCH'
    if base_symbol.upper() == '1INCH':
        return '1inch'
    
    # Используем регулярное выражение для удаления всех цифр в начале строки
    normalized = re.sub(r'^\d+', '', base_symbol)
    
    # Возвращаем результат в нижнем регистре
    return normalized.lower()

# --- ОСНОВНАЯ ЛОГИКА ---

# 1. Загружаем данные из JSON файла
try:
    with open('coins.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
except FileNotFoundError:
    print("Ошибка: файл coins.json не найден. Убедитесь, что он находится в той же папке, что и скрипт.")
    data = {}
except json.JSONDecodeError:
    print("Ошибка: не удалось прочитать данные из coins.json. Проверьте формат файла.")
    data = {}

# 2. Получаем список доступных иконок СТРОГО из папки 'logo'
logo_directory = 'logo'
available_icons = set()

if os.path.exists(logo_directory) and os.path.isdir(logo_directory):
    print(f"Сканирую папку '{logo_directory}'...")
    # Убираем расширение .svg для сопоставления
    available_icons = {f.replace('.svg', '') for f in os.listdir(logo_directory) if f.endswith('.svg')}
    print(f"Найдено {len(available_icons)} .svg иконок.")
else:
    # Если папки нет, выводим точное сообщение и продолжаем с пустым списком иконок
    print("Папки лого нет")

# 3. Проходим по всем монетам и обновляем logoUrl
missing_symbols = set()
processed_symbols = set() # Чтобы не обрабатывать дубликаты

# Проходим по значениям словаря (списки монет для 'binance', 'bybit' и т.д.)
if data:
    for exchange_coins in data.values():
        for coin in exchange_coins:
            original_symbol = coin.get('symbol')
            if not original_symbol or original_symbol in processed_symbols:
                continue
            
            processed_symbols.add(original_symbol)
            
            # Получаем нормализованное имя для поиска
            normalized = normalize_symbol(original_symbol)
            
            # Если иконка с таким именем существует
            if normalized in available_icons:
                # Обновляем поле logoUrl
                coin['logoUrl'] = f"{normalized}.svg"
            else:
                # Иначе добавляем в список отсутствующих
                missing_symbols.add(normalized)

# 4. Выводим список отсутствующих иконок
print("\n--- Список отсутствующих иконок ---")
if missing_symbols:
    # Сортируем для удобства просмотра
    sorted_missing = sorted(list(missing_symbols))
    print(f"Не найдены иконки для следующих {len(sorted_missing)} символов:")
    for symbol in sorted_missing:
        print(f"- {symbol}")
else:
    print("Все символы были успешно сопоставлены с иконками, или не было данных для обработки.")