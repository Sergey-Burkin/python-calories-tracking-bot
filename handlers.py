from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler
import config
from database import db
from utils import (
    calculate_water_norm, 
    calculate_calorie_norm, 
    get_weather,
    get_food_info,
    calculate_workout_calories
)

WEIGHT, HEIGHT, AGE, ACTIVITY, CITY, GOAL = range(6)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f"Привет, {user.first_name}! 👋\n"
        "Я помогу тебе отслеживать потребление воды и калорий.\n\n"
        "Доступные команды:\n"
        "/set_profile - Настроить профиль\n"
        "/log_water - Записать выпитую воду\n"
        "/log_food - Записать прием пищи\n"
        "/log_workout - Записать тренировку\n"
        "/check_progress - Показать прогресс\n"
        "/help - Помощь"
    )

async def set_profile_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Давайте настроим ваш профиль!\n"
        "Введите ваш вес (в кг):"
    )
    return WEIGHT

async def set_profile_weight(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        weight = float(update.message.text)
        if weight <= 0 or weight > 300:
            await update.message.reply_text("Пожалуйста, введите корректный вес (1-300 кг):")
            return WEIGHT
        
        context.user_data['weight'] = weight
        await update.message.reply_text("Введите ваш рост (в см):")
        return HEIGHT
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число:")
        return WEIGHT

async def set_profile_height(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        height = float(update.message.text)
        if height <= 0 or height > 250:
            await update.message.reply_text("Пожалуйста, введите корректный рост (50-250 см):")
            return HEIGHT
        
        context.user_data['height'] = height
        await update.message.reply_text("Введите ваш возраст:")
        return AGE
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число:")
        return HEIGHT

async def set_profile_age(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        age = int(update.message.text)
        if age <= 0 or age > 120:
            await update.message.reply_text("Пожалуйста, введите корректный возраст:")
            return AGE
        
        context.user_data['age'] = age
        
        keyboard = [['Сидячий', 'Легкая'], ['Умеренная', 'Высокая']]
        reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
        
        await update.message.reply_text(
            "Выберите уровень активности:\n"
            "• Сидячий - мало или нет тренировок\n"
            "• Легкая - 1-3 тренировки в неделю\n"
            "• Умеренная - 3-5 тренировок\n"
            "• Высокая - 6-7 тренировок",
            reply_markup=reply_markup
        )
        return ACTIVITY
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число:")
        return AGE

async def set_profile_activity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    activity_map = {
        'сидячий': 'sedentary',
        'легкая': 'light',
        'умеренная': 'moderate',
        'высокая': 'active'
    }
    
    activity = activity_map.get(update.message.text.lower(), 'sedentary')
    context.user_data['activity_level'] = activity
    context.user_data['activity'] = update.message.text
    
    await update.message.reply_text(
        "В каком городе вы находитесь? (для учета погоды)",
        reply_markup=ReplyKeyboardRemove()
    )
    return CITY

async def set_profile_city(update: Update, context: ContextTypes.DEFAULT_TYPE):
    city = update.message.text
    context.user_data['city'] = city
    
    temp = get_weather(city, config.OPENWEATHER_API_KEY)
    if temp:
        context.user_data['temperature'] = temp
    
    weight = context.user_data['weight']
    height = context.user_data['height']
    age = context.user_data['age']
    activity = context.user_data['activity_level']
    
    activity_minutes_map = {
        'sedentary': 0,
        'light': 30,
        'moderate': 60,
        'active': 90
    }
    activity_minutes = activity_minutes_map.get(activity, 0)
    
    water_goal = calculate_water_norm(weight, activity_minutes, temp or 20)
    calorie_goal = calculate_calorie_norm(weight, height, age, activity_minutes)
    
    user_id = update.effective_user.id
    db.update_user(user_id, {
        'weight': weight,
        'height': height,
        'age': age,
        'activity': context.user_data['activity'],
        'activity_level': activity,
        'city': city,
        'temperature': temp,
        'water_goal': water_goal,
        'calorie_goal': calorie_goal,
        'logged_water': 0,
        'logged_calories': 0,
        'burned_calories': 0,
        'foods': []
    })
    
    await update.message.reply_text(
        f"✅ Профиль настроен!\n\n"
        f"📊 Ваши нормы:\n"
        f"• Вода: {water_goal:.0f} мл/день\n"
        f"• Калории: {calorie_goal:.0f} ккал/день\n"
        f"• Город: {city}\n"
        f"• Температура: {temp or 'неизвестно'}°C\n\n"
        f"Теперь вы можете использовать команды для трекинга!"
    )
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Настройка профиля отменена.",
        reply_markup=ReplyKeyboardRemove()
    )
    return ConversationHandler.END

async def log_water(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user:
        await update.message.reply_text("Сначала настройте профиль командой /set_profile")
        return
    
    if not context.args:
        await update.message.reply_text("Использование: /log_water <количество в мл>")
        return
    
    try:
        amount = float(context.args[0])
        user['logged_water'] += amount
        
        db.update_user(user_id, {'logged_water': user['logged_water']})
        
        remaining = max(0, user['water_goal'] - user['logged_water'])
        
        await update.message.reply_text(
            f"💧 Записано: {amount} мл воды\n"
            f"Всего выпито: {user['logged_water']:.0f} мл\n"
            f"Осталось: {remaining:.0f} мл\n"
            f"Цель: {user['water_goal']:.0f} мл"
        )
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число")

async def log_food(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # print("logging")
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user:
        await update.message.reply_text("Сначала настройте профиль командой /set_profile")
        return
    
    if not context.args:
        await update.message.reply_text("Использование: /log_food <название продукта>")
        return
    
    food_name = ' '.join(context.args)
    
    food_info = get_food_info(food_name)
    if not food_info:
        await update.message.reply_text(
            f"Не удалось найти информацию о '{food_name}'. "
            f"Пожалуйста, введите калорийность на 100г:"
        )
        context.user_data['awaiting_calories'] = True
        context.user_data['current_food'] = food_name
        return
    
    name, calories_per_100g = food_info['name'], food_info['calories']
    
    await update.message.reply_text(
        f"🍽 {name} — {calories_per_100g} ккал на 100 г\n"
        f"Сколько грамм вы съели?"
    )
    context.user_data['awaiting_grams'] = True
    context.user_data['current_food'] = name
    context.user_data['current_calories'] = calories_per_100g

async def handle_food_grams(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        grams = float(update.message.text)
        name = context.user_data['current_food']
        calories_per_100g = context.user_data['current_calories']
        
        total_calories = (calories_per_100g / 100) * grams
        
        user_id = update.effective_user.id
        user = db.get_user(user_id)
        user['logged_calories'] += total_calories
        
        if 'foods' not in user:
            user['foods'] = []
        user['foods'].append({
            'name': name,
            'grams': grams,
            'calories': total_calories
        })
        
        db.update_user(user_id, {
            'logged_calories': user['logged_calories'],
            'foods': user['foods']
        })
        
        context.user_data.clear()
        
        await update.message.reply_text(
            f"✅ Записано: {name} — {total_calories:.1f} ккал\n"
            f"Всего калорий сегодня: {user['logged_calories']:.0f}"
        )
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число")
    except Exception:
        print("unexpected error")

async def log_workout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user:
        await update.message.reply_text("Сначала настройте профиль командой /set_profile")
        return
    
    if len(context.args) < 2:
        await update.message.reply_text("Использование: /log_workout <тип> <минуты>")
        return
    
    workout_type = context.args[0]
    
    try:
        minutes = int(context.args[1])
        weight = user['weight']
        
        burned_calories = calculate_workout_calories(workout_type, minutes, weight)
        
        user['burned_calories'] += burned_calories
        db.update_user(user_id, {'burned_calories': user['burned_calories']})
        
        extra_water = (minutes // 30) * 200
        user['water_goal'] += extra_water

        await update.message.reply_text(
            f"🏃‍♂️ {workout_type.capitalize()} {minutes} минут:\n"
            f"• Сожжено: {burned_calories:.0f} ккал\n"
            f"• Всего сожжено сегодня: {user['burned_calories']:.0f} ккал\n"
            f"💧 Рекомендуется выпить дополнительно {extra_water} мл воды"
        )
    except ValueError:
        await update.message.reply_text("Пожалуйста, укажите корректное количество минут")

async def check_progress(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    
    if not user:
        await update.message.reply_text("Сначала настройте профиль командой /set_profile")
        return
    
    water_remaining = max(0, user['water_goal'] - user['logged_water'])
    calories_remaining = max(0, user['calorie_goal'] - user['logged_calories'] + user['burned_calories'])
    
    water_percentage = (user['logged_water'] / user['water_goal']) * 100 if user['water_goal'] > 0 else 0
    calories_percentage = ((user['logged_calories'] - user['burned_calories']) / user['calorie_goal']) * 100 if user['calorie_goal'] > 0 else 0
    
    def create_progress_bar(percentage, length=20):
        filled = int(length * percentage / 100)
        return '█' * filled + '░' * (length - filled)
    
    water_bar = create_progress_bar(min(water_percentage, 100))
    calories_bar = create_progress_bar(min(max(calories_percentage, 0), 100))
    
    message = (
        f"📊 **Прогресс за день**\n\n"
        f"💧 **Вода:**\n"
        f"{water_bar} {water_percentage:.1f}%\n"
        f"Выпито: {user['logged_water']:.0f} мл из {user['water_goal']:.0f} мл\n"
        f"Осталось: {water_remaining:.0f} мл\n\n"
        
        f"🍽 **Калории:**\n"
        f"{calories_bar} {calories_percentage:.1f}%\n"
        f"Потреблено: {user['logged_calories']:.0f} ккал\n"
        f"Сожжено: {user['burned_calories']:.0f} ккал\n"
        f"Баланс: {user['logged_calories'] - user['burned_calories']:.0f} ккал\n"
        f"Цель: {user['calorie_goal']:.0f} ккал\n"
        f"Осталось: {calories_remaining:.0f} ккал\n\n"
        
        f"📈 **Статистика:**\n"
        f"• Вес: {user['weight']} кг\n"
        f"• Активность: {user['activity']}\n"
        f"• Город: {user['city']}"
    )
    
    if 'temperature' in user and user['temperature']:
        message += f"\n• Температура: {user['temperature']}°C"
    
    if 'foods' in user and user['foods']:
        message += f"\n\n🍴 **Сегодня съедено:**"
        for food in user['foods']:
            message += f"\n• {food['name']}: {food['grams']}г ({food['calories']:.0f} ккал)"
    
    await update.message.reply_text(message, parse_mode='Markdown')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "📚 **Доступные команды:**\n\n"
        "/start - Начать работу с ботом\n"
        "/set_profile - Настроить профиль\n"
        "/log_water <мл> - Записать выпитую воду\n"
        "/log_food <продукт> - Записать прием пищи\n"
        "/log_workout <тип> <минуты> - Записать тренировку\n"
        "/check_progress - Показать прогресс\n"
        "/help - Эта справка\n\n"
        "📝 **Примеры:**\n"
        "/log_water 500\n"
        "/log_food банан\n"
        "/log_workout бег 30\n\n"
        "🏃 **Типы тренировок:**\n"
        "бег, ходьба, плавание, велосипед, силовая, йога"
    )
    await update.message.reply_text(help_text)