from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from database import Database
from config import ADMIN_ID, CHANNEL_ID
import asyncio

# حالت‌های ادمین - فقط برای conversation handler حذف کانال
DELETE_CONFIRM = 0
# تعریف وضعیت‌های مکالمه برای جلوگیری از NameError در return ها
ADMIN_MENU, PENDING_CHANNELS, REJECT_CHANNEL, DELETE_POSTS = range(1, 5)

class AdminHandler:
    def __init__(self):
        self.db = Database()
    
    async def check_admin(self, update: Update) -> bool:
        """بررسی اینکه آیا کاربر ادمین است یا نه"""
        user_id = update.effective_user.id
        return user_id == ADMIN_ID
    
    async def show_admin_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش منوی ادمین"""
        if not await self.check_admin(update):
            await update.callback_query.answer("❌ شما ادمین نیستید!")
            return ConversationHandler.END
        
        keyboard = [
            [
                InlineKeyboardButton("📋 کانال‌های در انتظار", callback_data="admin_pending"),
                InlineKeyboardButton("📊 آمار کلی", callback_data="admin_stats")
            ],
            [
                InlineKeyboardButton("🗑️ حذف پست", callback_data="admin_delete_posts"),
                InlineKeyboardButton("💾 پشتیبان‌گیری", callback_data="admin_backup")
            ],
            [
                InlineKeyboardButton("🔄 بازیابی", callback_data="admin_restore"),
                InlineKeyboardButton("🔙 بازگشت", callback_data="main_menu")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        admin_text = """
👨‍💼 **پنل مدیریت ادمین** 👨‍💼

انتخاب کنید:
        """
        
        await update.callback_query.edit_message_text(
            text=admin_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        
        return ADMIN_MENU
    
    async def show_pending_channels(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش کانال‌های در انتظار تأیید"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        pending_channels = self.db.get_pending_channels()
        
        if not pending_channels:
            keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="admin_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                "✅ **هیچ کانالی در انتظار تأیید نیست!** ✅",
                reply_markup=reply_markup
            )
            return ADMIN_MENU
        
        # نمایش اولین کانال
        context.user_data['admin_pending_index'] = 0
        await self.show_channel_details(update, context, pending_channels[0])
        
        return PENDING_CHANNELS
    
    async def show_channel_details(self, update: Update, context: ContextTypes.DEFAULT_TYPE, channel: dict):
        """نمایش جزئیات کانال"""
        channel_text = f"""
📋 **کانال در انتظار تأیید:**

📢 **نام کانال:** {channel['username']}
📝 **عنوان:** {channel['title']}
📄 **توضیحات:** {channel['description']}
👥 **تعداد اعضا:** {channel['member_count']}
🏷 **هشتگ اول:** {channel['hashtag1']}
🏷 **هشتگ دوم:** {channel['hashtag2'] or 'ندارد'}
📱 **اینستاگرام:** {channel['instagram_link'] or 'ندارد'}
📞 **شماره تماس:** {channel['phone'] or 'ندارد'}
👤 **کاربر ثبت‌کننده:** {channel['user_id']}
📅 **تاریخ ثبت:** {channel['created_at']}
        """
        
        pending_channels = self.db.get_pending_channels()
        current_index = context.user_data.get('admin_pending_index', 0)
        
        keyboard = [
            [
                InlineKeyboardButton("✅ تأیید", callback_data=f"approve_{channel['id']}"),
                InlineKeyboardButton("❌ رد", callback_data=f"reject_{channel['id']}")
            ]
        ]
        
        # دکمه‌های ناوبری
        if len(pending_channels) > 1:
            nav_buttons = []
            if current_index > 0:
                nav_buttons.append(InlineKeyboardButton("⬅️ قبلی", callback_data="prev_channel"))
            if current_index < len(pending_channels) - 1:
                nav_buttons.append(InlineKeyboardButton("بعدی ➡️", callback_data="next_channel"))
            
            if nav_buttons:
                keyboard.append(nav_buttons)
        
        keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="admin_menu")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text=channel_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def approve_channel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """تأیید کانال"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        # استخراج ID کانال از callback_data
        channel_id = int(update.callback_query.data.split('_')[1])
        
        # به‌روزرسانی وضعیت کانال
        if self.db.update_channel_status(channel_id, 'approved'):
            # ارسال پیام تأیید به کاربر
            channel = self.db.get_channel_by_id(channel_id)
            if channel:
                try:
                    await context.bot.send_message(
                        chat_id=channel['user_id'],
                        text="🎉 **کانال شما تأیید شد!** 🎉\n\n"
                             "✅ کانال شما در نقشه بازار منتشر شده است.\n"
                             "🔗 برای مشاهده: @marketmap_io"
                    )
                except:
                    pass  # اگر نتوانستیم پیام ارسال کنیم، ادامه می‌دهیم
            
            await update.callback_query.answer("✅ کانال تأیید شد!")
            
            # نمایش کانال بعدی یا بازگشت به منو
            pending_channels = self.db.get_pending_channels()
            if pending_channels:
                await self.show_channel_details(update, context, pending_channels[0])
                context.user_data['admin_pending_index'] = 0
                return PENDING_CHANNELS
            else:
                await self.show_admin_menu(update, context)
                return ADMIN_MENU
        else:
            await update.callback_query.answer("❌ خطا در تأیید کانال!")
            return ADMIN_MENU
    
    async def reject_channel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """رد کانال"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        # استخراج ID کانال از callback_data
        channel_id = int(update.callback_query.data.split('_')[1])
        
        # ذخیره ID کانال برای دریافت دلیل رد
        context.user_data['rejecting_channel_id'] = channel_id
        
        await update.callback_query.edit_message_text(
            "❌ **رد کانال** ❌\n\n"
            "📝 لطفاً دلیل رد کانال را وارد کنید:"
        )
        
        return REJECT_CHANNEL
    
    async def get_rejection_reason(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت دلیل رد کانال"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        rejection_reason = update.message.text.strip()
        channel_id = context.user_data.get('rejecting_channel_id')
        
        if not channel_id:
            await update.message.reply_text("❌ خطا: شناسه کانال یافت نشد!")
            return ADMIN_MENU
        
        # به‌روزرسانی وضعیت کانال
        if self.db.update_channel_status(channel_id, 'rejected'):
            # ارسال پیام رد به کاربر
            channel = self.db.get_channel_by_id(channel_id)
            if channel:
                try:
                    await context.bot.send_message(
                        chat_id=channel['user_id'],
                        text=f"❌ **کانال شما رد شد** ❌\n\n"
                             f"📝 **دلیل رد:** {rejection_reason}\n\n"
                             f"🔄 می‌توانید دوباره ثبت کنید."
                    )
                except:
                    pass
            
            await update.message.reply_text("✅ کانال رد شد!")
            
            # پاک کردن اطلاعات از context
            context.user_data.pop('rejecting_channel_id', None)
            
            # بازگشت به منوی ادمین
            keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="admin_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                "🔙 به منوی ادمین بازگشتید:",
                reply_markup=reply_markup
            )
            
            return ADMIN_MENU
        else:
            await update.message.reply_text("❌ خطا در رد کانال!")
            return ADMIN_MENU
    
    async def show_statistics(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش آمار کلی"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        stats = self.db.get_statistics()
        
        stats_text = f"""
📊 **آمار کلی سیستم** 📊

📢 **تعداد کل کانال‌ها:** {stats['total_channels']}
👥 **تعداد کل کاربران:** {stats['total_users']}
⭐ **تعداد کل امتیازات:** {stats['total_ratings']}
❤️ **تعداد کل فیوریت‌ها:** {stats['total_favorites']}
🕐 **آخرین به‌روزرسانی:** {stats['updated_at']}
        """
        
        keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="admin_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text=stats_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        
        return ADMIN_MENU
    
    async def backup_database(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """پشتیبان‌گیری از دیتابیس"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        try:
            backup_path = self.db.backup_database()
            await update.callback_query.answer("✅ پشتیبان‌گیری با موفقیت انجام شد!")
            
            keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="admin_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                f"💾 **پشتیبان‌گیری موفق** 💾\n\n"
                f"📁 **مسیر فایل:** {backup_path}\n"
                f"✅ دیتابیس با موفقیت پشتیبان‌گیری شد.",
                reply_markup=reply_markup
            )
            
            return ADMIN_MENU
        except Exception as e:
            await update.callback_query.answer("❌ خطا در پشتیبان‌گیری!")
            
            keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="admin_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                f"❌ **خطا در پشتیبان‌گیری** ❌\n\n"
                f"🔍 **خطا:** {str(e)}",
                reply_markup=reply_markup
            )
            
            return ADMIN_MENU
    
    async def restore_database(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """بازیابی دیتابیس"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        # این بخش نیاز به پیاده‌سازی بیشتری دارد
        # فعلاً فقط پیام نمایش داده می‌شود
        
        keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="admin_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            "🔄 **بازیابی دیتابیس** 🔄\n\n"
            "⚠️ **هشدار:** این عملیات تمام داده‌های فعلی را پاک می‌کند!\n\n"
            "🚧 این بخش در حال توسعه است.",
            reply_markup=reply_markup
        )
        
        return ADMIN_MENU
    
    async def navigate_channels(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """ناوبری بین کانال‌های در انتظار"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        pending_channels = self.db.get_pending_channels()
        current_index = context.user_data.get('admin_pending_index', 0)
        
        if update.callback_query.data == "prev_channel":
            if current_index > 0:
                current_index -= 1
        elif update.callback_query.data == "next_channel":
            if current_index < len(pending_channels) - 1:
                current_index += 1
        
        context.user_data['admin_pending_index'] = current_index
        
        if 0 <= current_index < len(pending_channels):
            await self.show_channel_details(update, context, pending_channels[current_index])
            return PENDING_CHANNELS
        
        return ADMIN_MENU
    
    async def show_delete_posts_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش منوی حذف پست‌ها"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        approved_channels = self.db.get_approved_channels()
        
        if not approved_channels:
            keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="admin_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.callback_query.edit_message_text(
                "✅ **هیچ کانال تأیید شده‌ای برای حذف وجود ندارد!** ✅",
                reply_markup=reply_markup
            )
            return ADMIN_MENU
        
        # نمایش اولین کانال
        context.user_data['delete_posts_index'] = 0
        await self.show_channel_for_deletion(update, context, approved_channels[0])
        
        return DELETE_POSTS
    
    async def show_channel_for_deletion(self, update: Update, context: ContextTypes.DEFAULT_TYPE, channel: dict):
        """نمایش کانال برای حذف"""
        channel_text = f"""
🗑️ **کانال برای حذف:**

📢 **نام کانال:** {channel['username']}
📝 **عنوان:** {channel['title']}
📄 **توضیحات:** {channel['description']}
👥 **تعداد اعضا:** {channel['member_count']}
⭐ **امتیاز متوسط:** {channel.get('avg_rating', 0):.1f} ({channel.get('rating_count', 0)} نظر)
❤️ **تعداد فیوریت:** {channel.get('favorite_count', 0)}
🏷 **هشتگ اول:** {channel['hashtag1']}
🏷 **هشتگ دوم:** {channel['hashtag2'] or 'ندارد'}
📱 **اینستاگرام:** {channel['instagram_link'] or 'ندارد'}
📞 **شماره تماس:** {channel['phone'] or 'ندارد'}
👤 **کاربر ثبت‌کننده:** {channel['user_id']}
📅 **تاریخ ثبت:** {channel['created_at']}

⚠️ **هشدار:** با حذف این کانال، تمام امتیازات و فیوریت‌های مربوط به آن نیز حذف خواهد شد!
        """
        
        approved_channels = self.db.get_approved_channels()
        current_index = context.user_data.get('delete_posts_index', 0)
        
        keyboard = [
            [
                InlineKeyboardButton("🗑️ حذف کانال", callback_data=f"delete_channel_{channel['id']}"),
                InlineKeyboardButton("❌ لغو", callback_data="admin_menu")
            ]
        ]
        
        # دکمه‌های ناوبری
        if len(approved_channels) > 1:
            nav_buttons = []
            if current_index > 0:
                nav_buttons.append(InlineKeyboardButton("⬅️ قبلی", callback_data="prev_delete_channel"))
            if current_index < len(approved_channels) - 1:
                nav_buttons.append(InlineKeyboardButton("بعدی ➡️", callback_data="next_delete_channel"))
            
            if nav_buttons:
                keyboard.append(nav_buttons)
        
        keyboard.append([InlineKeyboardButton("🔢 حذف با ID", callback_data="delete_by_id")])
        keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="admin_menu")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text=channel_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def delete_channel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """حذف کانال"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        # استخراج ID کانال از callback_data
        channel_id = int(update.callback_query.data.split('_')[2])
        
        # دریافت اطلاعات کانال قبل از حذف
        channel = self.db.get_channel_by_id(channel_id)
        if not channel:
            await update.callback_query.answer("❌ کانال یافت نشد!")
            return ADMIN_MENU
        
        # حذف کامل کانال
        if self.db.delete_channel_completely(channel_id):
            await update.callback_query.answer("✅ کانال با موفقیت حذف شد!")
            
            # نمایش کانال بعدی یا بازگشت به منو
            approved_channels = self.db.get_approved_channels()
            if approved_channels:
                await self.show_channel_for_deletion(update, context, approved_channels[0])
                context.user_data['delete_posts_index'] = 0
                return DELETE_POSTS
            else:
                await self.show_admin_menu(update, context)
                return ADMIN_MENU
        else:
            await update.callback_query.answer("❌ خطا در حذف کانال!")
            return ADMIN_MENU
    
    async def navigate_delete_channels(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """ناوبری بین کانال‌های تأیید شده برای حذف"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        approved_channels = self.db.get_approved_channels()
        current_index = context.user_data.get('delete_posts_index', 0)
        
        if update.callback_query.data == "prev_delete_channel":
            if current_index > 0:
                current_index -= 1
        elif update.callback_query.data == "next_delete_channel":
            if current_index < len(approved_channels) - 1:
                current_index += 1
        
        context.user_data['delete_posts_index'] = current_index
        
        if 0 <= current_index < len(approved_channels):
            await self.show_channel_for_deletion(update, context, approved_channels[current_index])
            return DELETE_POSTS
        
        return ADMIN_MENU

    async def delete_channel_by_id(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """حذف کانال با وارد کردن ID"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        try:
            channel_id = int(update.message.text.strip())
        except ValueError:
            await update.message.reply_text("❌ **خطا:** لطفاً یک عدد معتبر وارد کنید!")
            return DELETE_CONFIRM
        
        # بررسی وجود کانال
        channel = self.db.get_channel_by_id(channel_id)
        if not channel:
            await update.message.reply_text(f"❌ **خطا:** کانال با ID {channel_id} یافت نشد!")
            return DELETE_CONFIRM
        
        # نمایش اطلاعات کانال و درخواست تأیید
        channel_text = f"""
��️ **تأیید حذف کانال:**

📢 **نام کانال:** {channel['username']}
📝 **عنوان:** {channel['title']}
📄 **توضیحات:** {channel['description']}
👥 **تعداد اعضا:** {channel['member_count']}
🏷 **هشتگ اول:** {channel['hashtag1']}
👤 **کاربر ثبت‌کننده:** {channel['user_id']}
📅 **تاریخ ثبت:** {channel['created_at']}

⚠️ **هشدار:** با حذف این کانال، تمام امتیازات و فیوریت‌های مربوط به آن نیز حذف خواهد شد!

آیا مطمئن هستید که می‌خواهید این کانال را حذف کنید؟
        """
        
        keyboard = [
            [
                InlineKeyboardButton("✅ بله، حذف کن", callback_data=f"delete_channel_{channel_id}"),
                InlineKeyboardButton("❌ خیر، لغو کن", callback_data="admin_menu")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            text=channel_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        
        return ADMIN_MENU

    async def show_delete_by_id_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش فرم ورود ID برای حذف"""
        if not await self.check_admin(update):
            return ConversationHandler.END
        
        await update.callback_query.edit_message_text(
            "🔢 **حذف کانال با ID** 🔢\n\n"
            "📝 لطفاً ID کانال مورد نظر برای حذف را وارد کنید:\n\n"
            "💡 **نکته:** ID کانال را می‌توانید از لیست کانال‌ها مشاهده کنید.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 بازگشت", callback_data="admin_menu")
            ]])
        )
        
        return DELETE_CONFIRM
