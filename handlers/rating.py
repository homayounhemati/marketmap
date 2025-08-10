from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import Database
from typing import List, Dict

class RatingHandler:
    def __init__(self):
        self.db = Database()
    
    @staticmethod
    async def show_rating_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE, channel_id: int):
        """نمایش دکمه‌های ستاره‌دهی"""
        keyboard = [
            [
                InlineKeyboardButton("1⭐", callback_data=f"rate_{channel_id}_1"),
                InlineKeyboardButton("2⭐⭐", callback_data=f"rate_{channel_id}_2"),
                InlineKeyboardButton("3⭐⭐⭐", callback_data=f"rate_{channel_id}_3"),
                InlineKeyboardButton("4⭐⭐⭐⭐", callback_data=f"rate_{channel_id}_4"),
                InlineKeyboardButton("5⭐⭐⭐⭐⭐", callback_data=f"rate_{channel_id}_5")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        rating_text = "⭐ **به این کانال امتیاز دهید:** ⭐"
        
        if update.callback_query:
            await update.callback_query.edit_message_text(
                text=rating_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text(
                text=rating_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
    
    async def process_rating(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """پردازش امتیاز ستاره"""
        user_id = update.effective_user.id
        
        # استخراج اطلاعات از callback_data
        callback_data = update.callback_query.data
        parts = callback_data.split('_')
        
        if len(parts) != 3:
            await update.callback_query.answer("❌ خطا در پردازش امتیاز!")
            return
        
        channel_id = int(parts[1])
        rating = int(parts[2])
        
        # بررسی محدوده امتیاز
        if rating < 1 or rating > 5:
            await update.callback_query.answer("❌ امتیاز نامعتبر!")
            return
        
        # افزودن امتیاز به دیتابیس
        if self.db.add_rating(channel_id, user_id, rating):
            await update.callback_query.answer(f"✅ امتیاز {rating} ستاره ثبت شد!")
            
            # نمایش امتیاز جدید
            await self.show_updated_rating(update, context, channel_id)
        else:
            await update.callback_query.answer("❌ خطا در ثبت امتیاز!")
    
    async def show_updated_rating(self, update: Update, context: ContextTypes.DEFAULT_TYPE, channel_id: int):
        """نمایش امتیاز به‌روزرسانی شده"""
        # دریافت امتیاز کانال
        avg_rating, rating_count, total_rating = self.db.get_channel_rating(channel_id)
        
        # ایجاد متن امتیاز
        stars = "⭐" * int(avg_rating) + "☆" * (5 - int(avg_rating))
        
        rating_text = f"""
⭐ **امتیاز کانال:** ⭐

{stars} **{avg_rating}** ({rating_count} رأی)

🎯 **مجموع امتیازات:** {total_rating}
        """
        
        keyboard = [
            [
                InlineKeyboardButton("🔄 تغییر امتیاز", callback_data=f"change_rate_{channel_id}"),
                InlineKeyboardButton("🔙 بستن", callback_data="close_rating")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text=rating_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def show_change_rating(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش گزینه‌های تغییر امتیاز"""
        callback_data = update.callback_query.data
        channel_id = int(callback_data.split('_')[2])
        
        await self.show_rating_buttons(update, context, channel_id)
    
    async def close_rating(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """بستن پنجره امتیازدهی"""
        await update.callback_query.delete_message()
    
    def format_rating_display(self, avg_rating: float, rating_count: int) -> str:
        """فرمت‌بندی نمایش امتیاز"""
        if rating_count == 0:
            return "بدون امتیاز"
        
        # تبدیل امتیاز به ستاره‌ها
        full_stars = int(avg_rating)
        has_half = avg_rating % 1 >= 0.5
        
        stars = "⭐" * full_stars
        if has_half:
            stars += "⭐"  # یا می‌توان از emoji نیم ستاره استفاده کرد
        
        return f"{stars} **{avg_rating}** ({rating_count})"
    
    async def get_top_rated_channels(self, limit: int = 10) -> List[Dict]:
        """دریافت کانال‌های با بالاترین امتیاز"""
        # این متد باید در دیتابیس پیاده‌سازی شود
        # فعلاً یک لیست خالی برمی‌گرداند
        return []
    
    async def show_rating_statistics(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش آمار امتیازدهی"""
        stats = self.db.get_statistics()
        
        stats_text = f"""
📊 **آمار امتیازدهی** 📊

⭐ **تعداد کل امتیازات:** {stats['total_ratings']}
📢 **تعداد کل کانال‌ها:** {stats['total_channels']}
👥 **تعداد کل کاربران:** {stats['total_users']}

📈 **میانگین امتیاز کلی:** در حال محاسبه...
        """
        
        keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await update.callback_query.edit_message_text(
                text=stats_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text(
                text=stats_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )

    @staticmethod
    async def show_rating_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش منوی امتیازدهی"""
        keyboard = [[InlineKeyboardButton("🔙 بازگشت به منو", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        rating_text = """
⭐ **منوی امتیازدهی** ⭐

برای امتیازدهی به کانال‌ها، ابتدا کانال مورد نظر را انتخاب کنید.
        """
        
        if update.callback_query:
            await update.callback_query.edit_message_text(
                text=rating_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text(
                text=rating_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
    
    async def submit_rating(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """ثبت امتیاز"""
        await self.process_rating(update, context)

    async def start_rating_from_favorite(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """شروع فرآیند امتیازدهی از دکمه فیوریت"""
        callback_data = update.callback_query.data  # شکل: rate_fav_{channel_id}
        parts = callback_data.split('_')
        if len(parts) != 3:
            await update.callback_query.answer("❌ خطا در پردازش!")
            return
        channel_id = int(parts[2])
        await self.show_rating_buttons(update, context, channel_id)
