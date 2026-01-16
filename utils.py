import requests
import time
from typing import Optional, Tuple
from pyowm import OWM

def calculate_water_norm(weight, activity_minutes, temperature):
    water = weight * 30 
    water += (activity_minutes // 30) * 500
    if temperature > 25:
        water += 500 + min((temperature - 25) * 100, 500)
    return water

def calculate_calorie_norm(weight, height, age, activity_minutes):
    bmr = 10 * weight + 6.25 * height - 5 * age # как сказано в задании
    activity = 0.07 * weight * activity_minutes
    return bmr + activity 

def get_weather(city, api_key):
    try:
        owm = OWM(api_key)
        mgr = owm.weather_manager()
        observation = mgr.weather_at_place(city)
        time.sleep(1)
        weather = observation.weather
        temperature_data = weather.temperature('celsius')
        return temperature_data['temp']
    except Exception:
        return None

def get_food_info(product_name):
    url = f"https://world.openfoodfacts.org/cgi/search.pl?action=process&search_terms={product_name}&json=true"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        products = data.get('products', [])
        if products:  # Проверяем, есть ли найденные продукты
            first_product = products[0]
            return {
                'name': first_product.get('product_name', 'Неизвестно'),
                'calories': first_product.get('nutriments', {}).get('energy-kcal_100g', 0)
            }
        return None
    print(f"Ошибка: {response.status_code}")
    return None


def calculate_workout_calories(workout_type, minutes, weight):
    met_values = { 
        'бег': 8,
        'ходьба': 4,
        'плавание': 7,
        'велосипед': 6,
        'силовая': 5,
        'йога': 3
    }
    met = met_values.get(workout_type.lower(), 5)
    calories = met * weight * (minutes / 60)
    return round(calories, 1)