from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import Database
from typing import List, Dict

class FavoritesHandler:
    def __init__(self):
        self.db = Database()
    
    async def show_favorites_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش منوی فیوریت‌ها"""
        user_id = update.effective_user.id
        
        # دریافت فیوریت‌های کاربر
        favorites = self.db.get_user_favorites(user_id)
        
        if not favorites:
            no_favorites_text = """
❤️ **فیوریت‌های شما** ❤️

📝 شما هنوز هیچ کانالی را به فیوریت اضافه نکرده‌اید.

🔍 برای دیدن کانال‌ها، به کانال اصلی ما مراجعه کنید:
@marketmap_io
            """
            
            keyboard = [[InlineKeyboardButton("🔙 بازگشت به منو", callback_data="main_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            if update.callback_query:
                await update.callback_query.edit_message_text(
                    text=no_favorites_text,
                    reply_markup=reply_markup,
                    parse_mode='Markdown'
                )
            else:
                await update.message.reply_text(
                    text=no_favorites_text,
                    reply_markup=reply_markup,
                    parse_mode='Markdown'
                )
            return
        
        # نمایش اولین فیوریت
        context.user_data['favorites_index'] = 0
        await self.show_favorite_details(update, context, favorites[0], len(favorites))
        
        return
    
    async def show_favorite_details(self, update: Update, context: ContextTypes.DEFAULT_TYPE, 
                                  favorite: dict, total_count: int):
        """نمایش جزئیات فیوریت"""
        current_index = context.user_data.get('favorites_index', 0)
        
        # دریافت امتیاز کانال
        avg_rating, rating_count, total_rating = self.db.get_channel_rating(favorite['id'])
        
        favorite_text = f"""
❤️ **فیوریت {current_index + 1} از {total_count}** ❤️

📢 **نام کانال:** {favorite['username']}
📝 **عنوان:** {favorite['title']}
📄 **توضیحات:** {favorite['description']}
👥 **تعداد اعضا:** {favorite['member_count']}
🏷 **هشتگ اول:** {favorite['hashtag1']}
🏷 **هشتگ دوم:** {favorite['hashtag2'] or 'ندارد'}
⭐ **امتیاز:** {avg_rating:.1f} ({rating_count} رأی)
📅 **تاریخ اضافه شدن:** {favorite['favorited_at']}
        """
        
        keyboard = [
            [
                InlineKeyboardButton("⭐ امتیازدهی", callback_data=f"rate_fav_{favorite['id']}"),
                InlineKeyboardButton("🗑️ حذف از فیوریت", callback_data=f"remove_fav_{favorite['id']}")
            ]
        ]
        
        # دکمه‌های ناوبری
        if total_count > 1:
            nav_buttons = []
            if current_index > 0:
                nav_buttons.append(InlineKeyboardButton("⬅️ قبلی", callback_data="prev_favorite"))
            if current_index < total_count - 1:
                nav_buttons.append(InlineKeyboardButton("بعدی ➡️", callback_data="next_favorite"))
            
            if nav_buttons:
                keyboard.append(nav_buttons)
        
        keyboard.append([InlineKeyboardButton("🔙 بازگشت به منو", callback_data="main_menu")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.callback_query:
            await update.callback_query.edit_message_text(
                text=favorite_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text(
                text=favorite_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
    
    async def add_to_favorites(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """افزودن کانال به فیوریت"""
        user_id = update.effective_user.id
        
        # استخراج ID کانال از callback_data
        callback_data = update.callback_query.data
        channel_id = int(callback_data.split('_')[2])
        
        # افزودن به فیوریت
        if self.db.add_favorite(user_id, channel_id):
            await update.callback_query.answer("❤️ کانال به فیوریت اضافه شد!")
            
            # تغییر دکمه به "حذف از فیوریت"
            keyboard = [
                [
                    InlineKeyboardButton("⭐ امتیازدهی", callback_data=f"rate_{channel_id}_5"),
                    InlineKeyboardButton("❤️ حذف از فیوریت", callback_data=f"remove_fav_{channel_id}")
                ]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            # به‌روزرسانی پیام
            current_text = update.callback_query.message.text
            updated_text = current_text.replace("🤍 اضافه به فیوریت", "❤️ حذف از فیوریت")
            
            await update.callback_query.edit_message_text(
                text=updated_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
        else:
            await update.callback_query.answer("❌ خطا در افزودن به فیوریت!")
    
    async def remove_from_favorites(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """حذف کانال از فیوریت"""
        user_id = update.effective_user.id
        
        # استخراج ID کانال از callback_data
        callback_data = update.callback_query.data
        channel_id = int(callback_data.split('_')[2])
        
        # حذف از فیوریت
        if self.db.remove_favorite(user_id, channel_id):
            await update.callback_query.answer("🗑️ کانال از فیوریت حذف شد!")
            
            # تغییر دکمه به "اضافه به فیوریت"
            keyboard = [
                [
                    InlineKeyboardButton("⭐ امتیازدهی", callback_data=f"rate_fav_{channel_id}"),
                    InlineKeyboardButton("🤍 اضافه به فیوریت", callback_data=f"add_fav_{channel_id}")
                ]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            # به‌روزرسانی پیام
            current_text = update.callback_query.message.text
            updated_text = current_text.replace("❤️ حذف از فیوریت", "🤍 اضافه به فیوریت")
            
            await update.callback_query.edit_message_text(
                text=updated_text,
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
        else:
            await update.callback_query.answer("❌ خطا در حذف از فیوریت!")
    
    async def navigate_favorites(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """ناوبری بین فیوریت‌ها"""
        user_id = update.effective_user.id
        favorites = self.db.get_user_favorites(user_id)
        current_index = context.user_data.get('favorites_index', 0)
        
        if update.callback_query.data == "prev_favorite":
            if current_index > 0:
                current_index -= 1
        elif update.callback_query.data == "next_favorite":
            if current_index < len(favorites) - 1:
                current_index += 1
        
        context.user_data['favorites_index'] = current_index
        
        if 0 <= current_index < len(favorites):
            await self.show_favorite_details(update, context, favorites[current_index], len(favorites))
    
    async def show_favorites_statistics(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش آمار فیوریت‌ها"""
        user_id = update.effective_user.id
        favorites = self.db.get_user_favorites(user_id)
        
        stats_text = f"""
❤️ **آمار فیوریت‌های شما** ❤️

📊 **تعداد کل فیوریت‌ها:** {len(favorites)}
📅 **آخرین فیوریت:** {favorites[0]['favorited_at'] if favorites else 'هیچ'}

🔍 **دسته‌بندی بر اساس هشتگ:**
        """
        
        # گروه‌بندی بر اساس هشتگ
        hashtag_stats = {}
        for fav in favorites:
            hashtag = fav['hashtag1']
            hashtag_stats[hashtag] = hashtag_stats.get(hashtag, 0) + 1
        
        for hashtag, count in hashtag_stats.items():
            stats_text += f"\n{hashtag}: {count} کانال"
        
        keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="favorites_menu")]]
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
    
    def is_favorited(self, user_id: int, channel_id: int) -> bool:
        """بررسی اینکه آیا کانال در فیوریت کاربر است یا نه"""
        favorites = self.db.get_user_favorites(user_id)
        return any(fav['id'] == channel_id for fav in favorites)
    
    def get_favorite_button(self, user_id: int, channel_id: int) -> InlineKeyboardButton:
        """دریافت دکمه فیوریت مناسب"""
        if self.is_favorited(user_id, channel_id):
            return InlineKeyboardButton("❤️ حذف از فیوریت", callback_data=f"remove_fav_{channel_id}")
        else:
            return InlineKeyboardButton("🤍 اضافه به فیوریت", callback_data=f"add_fav_{channel_id}")
    
    async def show_favorites(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش فیوریت‌ها"""
        await self.show_favorites_menu(update, context)
    
    async def add_favorite(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """اضافه کردن به فیوریت"""
        await self.add_to_favorites(update, context)
    
    async def remove_favorite(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """حذف از فیوریت"""
        await self.remove_from_favorites(update, context)
