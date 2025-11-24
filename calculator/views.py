# calculator/views.py
import time
import random
import threading
import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

# Секретный токен для отправки обратно в Go-сервис
# Он должен совпадать с тем, что ожидает Go
AUTH_TOKEN = "your_secret_8_byte_token" 
# URL основного сервиса для отправки результата
MAIN_SERVICE_URL = "http://192.168.105.1:8080/api/v1/dividend-calculations/update-result"

def perform_calculation(calculation_data):
    """
    Эта функция будет выполняться в отдельном потоке.
    """
    print(f"Начинаю отложенный расчет для заявки ID: {calculation_data.get('id')}")
    
    # 1. Задержка
    time.sleep(random.randint(1, 5))
    
    # 2. Перенос логики расчета из Go
    # Эта логика была в `calculateFinalDividends` в вашем Go-репозитории
    total_profit = calculation_data.get("total_profit", 0)
    items = calculation_data.get("items", [])
    results = []

    for item in items:
        shareholder = item.get("shareholder", {})
        share = shareholder.get("share", 0)
        coefficient = item.get("coefficient", 1.0)
        fine = item.get("fine", 0)
        
        # Ваша формула
        dividend = (total_profit * (share / 100)) * coefficient - fine
        
        results.append({
            "shareholder_id": shareholder.get("id"),
            "final_dividend": dividend,
        })

    # 3. Формирование тела запроса для отправки обратно в Go
    response_payload = {
        "calculation_id": calculation_data.get("id"),
        "results": results,
        "token": AUTH_TOKEN,
    }

    # 4. Отправка результата обратно в Go-сервис
    try:
        print(f"Отправляю результат для заявки ID: {calculation_data.get('id')}")
        res = requests.put(MAIN_SERVICE_URL, json=response_payload)
        res.raise_for_status() # Вызовет ошибку, если статус не 2xx
        print(f"Результат для заявки ID: {calculation_data.get('id')} успешно отправлен. Статус: {res.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"ОШИБКА: не удалось отправить результат для заявки {calculation_data.get('id')}: {e}")

@csrf_exempt
def process_calculation(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # Запускаем тяжелую задачу в фоновом потоке, чтобы не блокировать ответ
            thread = threading.Thread(target=perform_calculation, args=(data,))
            thread.start()
            
            # Сразу отвечаем, что задача принята
            return JsonResponse({"status": "processing_started"}, status=202)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

    return JsonResponse({"error": "Only POST method is allowed"}, status=405)