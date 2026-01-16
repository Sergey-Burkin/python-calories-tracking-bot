import config
import logging
from telegram import Update
from telegram.ext import (
    Application, 
    CommandHandler, 
    MessageHandler, 
    filters, 
    ConversationHandler
)
from handlers import (
    start, set_profile_start, set_profile_weight, set_profile_height,
    set_profile_age, set_profile_activity, set_profile_city, cancel,
    log_water, log_food, log_workout, check_progress, help_command,
    handle_food_grams, WEIGHT, HEIGHT, AGE, ACTIVITY, CITY, GOAL
)

logging.basicConfig(
    format='%(asctime)s  - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def main():
    application = Application.builder().token(config.TELEGRAM_TOKEN).build()
    
    profile_conv_handler = ConversationHandler(
        entry_points=[CommandHandler('set_profile', set_profile_start)],
        states={
            WEIGHT: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_profile_weight)],
            HEIGHT: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_profile_height)],
            AGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_profile_age)],
            ACTIVITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_profile_activity)],
            CITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_profile_city)],
        },
        fallbacks=[CommandHandler('cancel', cancel)]
    )
    
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('help', help_command))
    application.add_handler(profile_conv_handler)
    application.add_handler(CommandHandler('log_water', log_water))
    application.add_handler(CommandHandler('log_food', log_food))
    application.add_handler(CommandHandler('log_workout', log_workout))
    application.add_handler(CommandHandler('check_progress', check_progress))
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, 
        handle_food_grams
    ))
    
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()