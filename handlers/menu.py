from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import logging

# تنظیم لاگینگ برای منو
logger = logging.getLogger(__name__)
from config import SUPPORT_ID, CHANNEL_ID, DONATION_ADDRESS

class MenuHandler:
    @staticmethod
    async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش منوی اصلی"""
        user_id = update.effective_user.id
        logger.info(f"Showing main menu for user {user_id}")
        
        try:
            keyboard = [
                [
                    InlineKeyboardButton("📝 ثبت کانال", callback_data="register"),
                    InlineKeyboardButton("🔥 کانال‌های داغ", callback_data="hot_weekly")
                ],
                [
                    InlineKeyboardButton("⭐ امتیازدهی", callback_data="rate_menu"),
                    InlineKeyboardButton("❤️ فیوریت‌ها", callback_data="favorites")
                ],
                [
                    InlineKeyboardButton("💰 دونیت", callback_data="donation"),
                    InlineKeyboardButton("📞 پشتیبانی", callback_data="support")
                ],
                [
                    InlineKeyboardButton("📢 تبلیغات ویژه", callback_data="ads"),
                    InlineKeyboardButton("👨‍💼 ادمین", callback_data="admin")
                ]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            menu_text = """
🌟 **منوی اصلی نقشه بازار** 🌟

انتخاب کنید:
            """
            
            if update.callback_query:
                await update.callback_query.edit_message_text(
                    text=menu_text,
                    reply_markup=reply_markup,
                    parse_mode='Markdown'
                )
            else:
                await update.message.reply_text(
                    text=menu_text,
                    reply_markup=reply_markup,
                    parse_mode='Markdown'
                )
            
            logger.info(f"Main menu displayed successfully for user {user_id}")
        except Exception as e:
            logger.error(f"Error showing main menu for user {user_id}: {e}")
            raise
    
    @staticmethod
    async def show_donation_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش اطلاعات دونیت"""
        user_id = update.effective_user.id
        logger.info(f"Showing donation info for user {user_id}")
        
        try:
            keyboard = [[InlineKeyboardButton("🔙 بازگشت به منو", callback_data="main_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            donation_text = f"""
💰 **اطلاعات دونیت** 💰

🎯 **هدف:**
توسعه و بهبود ربات نقشه بازار

💳 **آدرس کیف پول:**
`{DONATION_ADDRESS}`

🌟 **مزایای دونیت:**
• پشتیبانی از توسعه‌دهندگان
• بهبود عملکرد ربات
• ویژگی‌های جدید
• سرعت بالاتر

🙏 **از حمایت شما سپاسگزاریم**
            """
            
            await update.callback_query.edit_message_text(
                text=donation_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            
            logger.info(f"Donation info displayed successfully for user {user_id}")
        except Exception as e:
            logger.error(f"Error showing donation info for user {user_id}: {e}")
            raise
    
    @staticmethod
    async def show_support_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش اطلاعات پشتیبانی"""
        user_id = update.effective_user.id
        logger.info(f"Showing support info for user {user_id}")
        
        try:
            keyboard = [[InlineKeyboardButton("🔙 بازگشت به منو", callback_data="main_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            support_text = f"""
📞 **اطلاعات پشتیبانی** 📞

🛠 **پشتیبانی فنی:**
{SUPPORT_ID}

📢 **کانال اصلی:**
{CHANNEL_ID}

⏰ **ساعات پاسخگویی:**
۲۴/۷

📝 **نحوه تماس:**
• پیام مستقیم به پشتیبانی
• ارسال پیام در کانال اصلی
• گزارش مشکل از طریق ربات

🔧 **خدمات پشتیبانی:**
• رفع مشکلات فنی
• راهنمایی استفاده
• پیشنهادات و انتقادات
            """
            
            await update.callback_query.edit_message_text(
                text=support_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            
            logger.info(f"Support info displayed successfully for user {user_id}")
        except Exception as e:
            logger.error(f"Error showing support info for user {user_id}: {e}")
            raise
    
    @staticmethod
    async def show_ads_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش اطلاعات تبلیغات ویژه"""
        user_id = update.effective_user.id
        logger.info(f"Showing ads info for user {user_id}")
        
        try:
            keyboard = [[InlineKeyboardButton("🔙 بازگشت به منو", callback_data="main_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            ads_text = """
📢 **تبلیغات ویژه** 📢

🌟 **ویژگی‌های تبلیغات ویژه:**
• نمایش در بالای لیست کانال‌ها
• هایلایت شدن با رنگ متفاوت
• نمایش لوگو در اندازه بزرگتر
• اولویت در جستجو
• آمار بازدید بیشتر

💰 **قیمت‌گذاری:**
• روزانه: ۵۰,۰۰۰ تومان
• هفتگی: ۳۰۰,۰۰۰ تومان
• ماهانه: ۱,۲۰۰,۰۰۰ تومان

📞 **برای سفارش:**
{SUPPORT_ID}

🎯 **مزایا:**
• افزایش بازدید
• جذب اعضای بیشتر
• اعتبار بیشتر
• رتبه بالاتر
            """
            
            await update.callback_query.edit_message_text(
                text=ads_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            
            logger.info(f"Ads info displayed successfully for user {user_id}")
        except Exception as e:
            logger.error(f"Error showing ads info for user {user_id}: {e}")
            raise
