#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ربات نقشه بازار - فایل اصلی
Market Map Bot - Main File
"""

import logging
import os
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ConversationHandler, ContextTypes
from config import BOT_TOKEN, BOT_NAME
from handlers.menu import MenuHandler
from handlers.registration import RegistrationHandler, USERNAME, TITLE, DESCRIPTION, LOGO, HASHTAG1, HASHTAG2, INSTAGRAM, PHONE, CONFIRM
from handlers.rating import RatingHandler
from handlers.favorites import FavoritesHandler
from handlers.admin import AdminHandler, DELETE_CONFIRM, REJECT_CHANNEL
from database import Database

# تنظیم timezone برای حل مشکل APScheduler
import pytz
os.environ['TZ'] = 'UTC'

# Monkey patch to fix timezone issue with Python 3.13
import zoneinfo
def get_localzone():
    return pytz.UTC

# Patch the zoneinfo module
zoneinfo.get_localzone = get_localzone

# تنظیم لاگینگ
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# تنظیم لاگینگ برای کتابخانه‌های خارجی
logging.getLogger('telegram').setLevel(logging.WARNING)
logging.getLogger('httpx').setLevel(logging.WARNING)
logging.getLogger('apscheduler').setLevel(logging.WARNING)

class MarketMapBot:
    def __init__(self):
        logger.info("Initializing MarketMapBot...")
        try:
            # ایجاد Application بدون JobQueue برای جلوگیری از مشکل timezone
            self.application = Application.builder().token(BOT_TOKEN).build()
            logger.info("Application created successfully")
            
            self.db = Database()
            logger.info("Database initialized successfully")
            
            self.setup_handlers()
            logger.info("Handlers setup completed")
            
            logger.info("MarketMapBot initialization completed successfully")
        except Exception as e:
            logger.error(f"Error during bot initialization: {e}")
            raise
    
    def setup_handlers(self):
        """تنظیم تمام handler ها"""
        logger.info("Setting up handlers...")
        
        try:
            # Handler های اصلی
            menu_handler = MenuHandler()
            registration_handler = RegistrationHandler()
            rating_handler = RatingHandler()
            favorites_handler = FavoritesHandler()
            admin_handler = AdminHandler()
            logger.info("Handler instances created successfully")
            
            # دستور /start
            self.application.add_handler(CommandHandler("start", self.start_command))
            logger.info("Start command handler added")
            
            # منوی اصلی
            self.application.add_handler(CallbackQueryHandler(menu_handler.show_main_menu, pattern="^main_menu$"))
            self.application.add_handler(CallbackQueryHandler(menu_handler.show_donation_info, pattern="^donation$"))
            self.application.add_handler(CallbackQueryHandler(menu_handler.show_support_info, pattern="^support$"))
            self.application.add_handler(CallbackQueryHandler(menu_handler.show_ads_info, pattern="^ads$"))
            logger.info("Menu handlers added")
            
            # ثبت کانال
            self.application.add_handler(CallbackQueryHandler(registration_handler.start_registration, pattern="^register$"))
            
            # Conversation handler برای ثبت کانال
            conv_handler = ConversationHandler(
                entry_points=[CallbackQueryHandler(registration_handler.start_registration, pattern="^register$")],
                states={
                    USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, registration_handler.get_username)],
                    TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, registration_handler.get_title)],
                    DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, registration_handler.get_description)],
                    LOGO: [MessageHandler(filters.PHOTO, registration_handler.get_logo)],
                    HASHTAG1: [MessageHandler(filters.TEXT & ~filters.COMMAND, registration_handler.get_hashtag1)],
                    HASHTAG2: [MessageHandler(filters.TEXT & ~filters.COMMAND, registration_handler.get_hashtag2)],
                    INSTAGRAM: [MessageHandler(filters.TEXT & ~filters.COMMAND, registration_handler.get_instagram)],
                    PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, registration_handler.get_phone)],
                    CONFIRM: [CallbackQueryHandler(registration_handler.confirm_registration, pattern="^confirm_registration$"),
                              CallbackQueryHandler(registration_handler.cancel_registration, pattern="^cancel_registration$")]
                },
                fallbacks=[CallbackQueryHandler(registration_handler.cancel, pattern="^cancel$")]
            )
            self.application.add_handler(conv_handler)
            logger.info("Registration conversation handler added")
            
            # کانال‌های داغ
            self.application.add_handler(CallbackQueryHandler(self.show_hot_channels, pattern="^hot_weekly$"))
            logger.info("Hot channels handler added")
            
            # امتیازدهی
            self.application.add_handler(CallbackQueryHandler(rating_handler.show_rating_menu, pattern="^rate_menu$"))
            self.application.add_handler(CallbackQueryHandler(rating_handler.process_rating, pattern="^rate_\\d+_\\d+$"))
            self.application.add_handler(CallbackQueryHandler(rating_handler.start_rating_from_favorite, pattern="^rate_fav_\\d+$"))
            self.application.add_handler(CallbackQueryHandler(rating_handler.show_change_rating, pattern="^change_rate_\\d+$"))
            self.application.add_handler(CallbackQueryHandler(rating_handler.close_rating, pattern="^close_rating$"))
            logger.info("Rating handlers added")
            
            # فیوریت‌ها
            self.application.add_handler(CallbackQueryHandler(favorites_handler.show_favorites, pattern="^favorites$"))
            self.application.add_handler(CallbackQueryHandler(favorites_handler.add_favorite, pattern="^add_fav_\\d+$"))
            self.application.add_handler(CallbackQueryHandler(favorites_handler.remove_favorite, pattern="^remove_fav_\\d+$"))
            logger.info("Favorites handlers added")
            
            # ادمین
            self.application.add_handler(CallbackQueryHandler(admin_handler.show_admin_menu, pattern="^(admin|admin_menu)$"))
            self.application.add_handler(CallbackQueryHandler(admin_handler.show_pending_channels, pattern="^admin_pending$"))
            self.application.add_handler(CallbackQueryHandler(admin_handler.approve_channel, pattern="^approve_\\d+$"))
            self.application.add_handler(CallbackQueryHandler(admin_handler.reject_channel, pattern="^reject_\\d+$"))
            self.application.add_handler(CallbackQueryHandler(admin_handler.show_statistics, pattern="^admin_stats$"))
            self.application.add_handler(CallbackQueryHandler(admin_handler.backup_database, pattern="^admin_backup$"))
            self.application.add_handler(CallbackQueryHandler(admin_handler.restore_database, pattern="^admin_restore$"))
            self.application.add_handler(CallbackQueryHandler(admin_handler.show_delete_posts_menu, pattern="^admin_delete_posts$"))
            self.application.add_handler(CallbackQueryHandler(admin_handler.delete_channel, pattern="^delete_channel_\\d+$"))
            self.application.add_handler(CallbackQueryHandler(admin_handler.navigate_delete_channels, pattern="^(prev_delete_channel|next_delete_channel)$"))
            self.application.add_handler(CallbackQueryHandler(admin_handler.show_delete_by_id_input, pattern="^delete_by_id$"))
            # ثبت مکالمه برای دریافت دلیل رد و حذف با شناسه
            admin_reject_conv = ConversationHandler(
                entry_points=[CallbackQueryHandler(admin_handler.reject_channel, pattern="^reject_\\d+$")],
                states={
                    REJECT_CHANNEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_handler.get_rejection_reason)]
                },
                fallbacks=[CallbackQueryHandler(admin_handler.show_admin_menu, pattern="^(admin|admin_menu)$")]
            )
            self.application.add_handler(admin_reject_conv)

            admin_delete_conv_handler = ConversationHandler(
                entry_points=[CallbackQueryHandler(admin_handler.show_delete_by_id_input, pattern="^delete_by_id$")],
                states={
                    DELETE_CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_handler.delete_channel_by_id)]
                },
                fallbacks=[CallbackQueryHandler(admin_handler.show_admin_menu, pattern="^(admin|admin_menu)$")]
            )
            self.application.add_handler(admin_delete_conv_handler)
            
            logger.info("Admin handlers added")
            
            # ناوبری فیوریت‌ها
            self.application.add_handler(CallbackQueryHandler(favorites_handler.navigate_favorites, pattern="^(prev_favorite|next_favorite)$"))
            # دکمه امتیازدهی از داخل فیوریت‌ها
            self.application.add_handler(CallbackQueryHandler(rating_handler.process_rating, pattern="^rate_fav_\\d+_\\d+$"))
            
            # بازگشت به منو
            self.application.add_handler(CallbackQueryHandler(menu_handler.show_main_menu, pattern="^back_to_menu$"))
            
            # خطاها
            self.application.add_error_handler(self.error_handler)
            logger.info("Error handler added")
            
            logger.info("All handlers setup completed successfully")
        except Exception as e:
            logger.error(f"Error during handlers setup: {e}")
            raise
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دستور شروع ربات"""
        user = update.effective_user
        logger.info(f"Start command received from user {user.id} ({user.first_name})")
        
        try:
            await MenuHandler.show_main_menu(update, context)
            logger.info(f"Main menu shown successfully for user {user.id}")
        except Exception as e:
            logger.error(f"Error showing main menu for user {user.id}: {e}")
            await update.message.reply_text("❌ خطا در نمایش منو. لطفاً دوباره تلاش کنید.")
    
    async def show_hot_channels(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش کانال‌های داغ هفته"""
        user_id = update.effective_user.id
        logger.info(f"Hot channels request from user {user_id}")
        
        try:
            hot_channels = self.db.get_hot_channels('weekly', 3)
            logger.info(f"Retrieved {len(hot_channels)} hot channels for user {user_id}")
            
            if not hot_channels:
                text = "🔥 **کانال‌های داغ هفته** 🔥\n\n❌ هنوز کانالی برای نمایش وجود ندارد."
            else:
                text = "🔥 **کانال‌های داغ هفته** 🔥\n\n"
                for i, channel in enumerate(hot_channels, 1):
                    rating, count, _ = self.db.get_channel_rating(channel['id'])
                    text += f"{i}️⃣ **{channel['title']}**\n"
                    text += f"   👥 {channel['member_count']:,} عضو\n"
                    text += f"   ⭐ {rating:.1f} ({count} نظر)\n"
                    text += f"   📱 {channel['username']}\n\n"
            
            keyboard = [[InlineKeyboardButton("🔙 بازگشت به منو", callback_data="main_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            logger.info(f"Hot channels displayed successfully for user {user_id}")
        except Exception as e:
            logger.error(f"Error showing hot channels for user {user_id}: {e}")
            await update.callback_query.edit_message_text("❌ خطا در نمایش کانال‌های داغ.")
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """مدیریت خطاها"""
        user_id = update.effective_user.id if update and update.effective_user else "Unknown"
        logger.error(f"Exception while handling an update for user {user_id}: {context.error}")
        
        try:
            if update and update.effective_message:
                await update.effective_message.reply_text(
                    "❌ متأسفانه خطایی رخ داده است. لطفاً دوباره تلاش کنید."
                )
                logger.info(f"Error message sent to user {user_id}")
        except Exception as e:
            logger.error(f"Error sending error message to user {user_id}: {e}")
    
    async def run(self):
        """اجرای ربات"""
        logger.info(f"Starting {BOT_NAME} bot...")
        try:
            await self.application.initialize()
            logger.info("Application initialized successfully")
            
            await self.application.start()
            logger.info("Application started successfully")
            
            logger.info("Starting polling...")
            await self.application.updater.start_polling(allowed_updates=Update.ALL_TYPES)
            logger.info("Polling started")

            # Wait until the updater is closed (e.g., via signal/stop)
            await self.application.updater.wait_until_closed()
            logger.info("Polling stopped")
            
        except Exception as e:
            logger.error(f"Error during bot execution: {e}")
            raise
        finally:
            try:
                await self.application.stop()
                logger.info("Application stopped successfully")
            except Exception as e:
                logger.error(f"Error stopping application: {e}")

async def main():
    """تابع اصلی"""
    logger.info("=== Starting MarketMapBot Application ===")
    try:
        bot = MarketMapBot()
        logger.info("Bot instance created successfully")
        
        logger.info("Starting asyncio event loop...")
        await bot.run()
        logger.info("Bot execution completed successfully")
    except Exception as e:
        logger.error(f"Critical error starting bot: {e}")
        raise
    finally:
        logger.info("=== MarketMapBot Application Shutdown ===")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        raise
