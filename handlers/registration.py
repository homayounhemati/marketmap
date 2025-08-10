from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from database import Database
from config import ALLOWED_HASHTAGS, MAX_REGISTRATIONS_PER_DAY
import re
import os

# حالت‌های ثبت
USERNAME, TITLE, DESCRIPTION, LOGO, HASHTAG1, HASHTAG2, INSTAGRAM, PHONE, CONFIRM = range(9)

class RegistrationHandler:
    def __init__(self):
        self.db = Database()
    
    async def start_registration(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """شروع فرآیند ثبت کانال"""
        user_id = update.effective_user.id
        
        # بررسی محدودیت روزانه
        if not self.db.check_daily_limit(user_id):
            await update.callback_query.answer("❌ شما امروز 2 بار ثبت کرده‌اید. فردا دوباره تلاش کنید.")
            return ConversationHandler.END
        
        # ذخیره اطلاعات کاربر در context
        context.user_data['registration'] = {
            'user_id': user_id,
            'step': 'username'
        }
        
        welcome_text = """
📢 **ثبت رایگان کانال** 📢

🌟 به بخش ثبت کانال خوش آمدید!

📋 **مراحل ثبت:**
1️⃣ نام کانال (@username)
2️⃣ عنوان کانال
3️⃣ توضیحات (حداکثر 100 کاراکتر)
4️⃣ لوگوی کانال
5️⃣ هشتگ اول (اجباری)
6️⃣ هشتگ دوم (اختیاری)
7️⃣ لینک اینستاگرام (اختیاری)
8️⃣ شماره تماس (اختیاری)

🚀 بیایید شروع کنیم!
        """
        
        keyboard = [[InlineKeyboardButton("🔙 بازگشت", callback_data="main_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(
            text=welcome_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        
        await update.callback_query.message.reply_text(
            "📝 لطفاً نام کانال خود را وارد کنید (مثال: @channel_name):"
        )
        
        return USERNAME
    
    async def get_username(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت نام کانال"""
        username = update.message.text.strip()
        
        # بررسی فرمت نام کانال
        if not username.startswith('@'):
            await update.message.reply_text(
                "❌ نام کانال باید با @ شروع شود. مثال: @channel_name\n"
                "دوباره تلاش کنید:"
            )
            return USERNAME
        
        # بررسی طول نام کانال
        if len(username) < 3 or len(username) > 32:
            await update.message.reply_text(
                "❌ نام کانال باید بین 3 تا 32 کاراکتر باشد.\n"
                "دوباره تلاش کنید:"
            )
            return USERNAME
        
        # ذخیره نام کانال
        context.user_data['registration']['username'] = username
        
        await update.message.reply_text(
            "✅ نام کانال ثبت شد!\n\n"
            "📝 حالا عنوان کانال خود را وارد کنید:"
        )
        
        return TITLE
    
    async def get_title(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت عنوان کانال"""
        title = update.message.text.strip()
        
        if len(title) < 3 or len(title) > 100:
            await update.message.reply_text(
                "❌ عنوان کانال باید بین 3 تا 100 کاراکتر باشد.\n"
                "دوباره تلاش کنید:"
            )
            return TITLE
        
        # ذخیره عنوان کانال
        context.user_data['registration']['title'] = title
        
        await update.message.reply_text(
            "✅ عنوان کانال ثبت شد!\n\n"
            "📝 حالا توضیحات کانال خود را وارد کنید (حداکثر 100 کاراکتر):"
        )
        
        return DESCRIPTION
    
    async def get_description(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت توضیحات کانال"""
        description = update.message.text.strip()
        
        if len(description) > 100:
            await update.message.reply_text(
                "❌ توضیحات نباید بیشتر از 100 کاراکتر باشد.\n"
                "دوباره تلاش کنید:"
            )
            return DESCRIPTION
        
        context.user_data['registration']['description'] = description
        
        await update.message.reply_text(
            "✅ توضیحات ثبت شد!\n\n"
            "🖼 حالا لوگوی کانال خود را ارسال کنید:"
        )
        
        return LOGO
    
    async def get_logo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت لوگوی کانال"""
        if not update.message.photo:
            await update.message.reply_text(
                "❌ لطفاً یک تصویر ارسال کنید.\n"
                "دوباره تلاش کنید:"
            )
            return LOGO
        
        # دریافت بزرگترین سایز تصویر
        photo = update.message.photo[-1]
        file_id = photo.file_id
        
        # ذخیره مسیر فایل
        context.user_data['registration']['logo_path'] = file_id
        
        await update.message.reply_text(
            "✅ لوگو ثبت شد!\n\n"
            "🏷 حالا هشتگ اول را انتخاب کنید:\n\n" + 
            "\n".join([f"{i+1}. {tag}" for i, tag in enumerate(ALLOWED_HASHTAGS)])
        )
        
        return HASHTAG1
    
    async def get_hashtag1(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت هشتگ اول"""
        try:
            choice = int(update.message.text.strip())
            if choice < 1 or choice > len(ALLOWED_HASHTAGS):
                raise ValueError()
        except ValueError:
            await update.message.reply_text(
                f"❌ لطفاً عددی بین 1 تا {len(ALLOWED_HASHTAGS)} وارد کنید.\n"
                "دوباره تلاش کنید:"
            )
            return HASHTAG1
        
        hashtag1 = ALLOWED_HASHTAGS[choice - 1]
        context.user_data['registration']['hashtag1'] = hashtag1
        
        await update.message.reply_text(
            f"✅ هشتگ اول ثبت شد: {hashtag1}\n\n"
            "🏷 آیا هشتگ دوم هم دارید؟ (اختیاری)\n"
            "اگر نه، 'نه' را بنویسید:"
        )
        
        return HASHTAG2
    
    async def get_hashtag2(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت هشتگ دوم"""
        hashtag2 = update.message.text.strip()
        
        if hashtag2.lower() in ['نه', 'no', 'خیر', '']:
            hashtag2 = None
        else:
            # بررسی فرمت هشتگ
            if not hashtag2.startswith('#'):
                hashtag2 = '#' + hashtag2
        
        context.user_data['registration']['hashtag2'] = hashtag2
        
        await update.message.reply_text(
            "✅ هشتگ دوم ثبت شد!\n\n"
            "📱 آیا لینک اینستاگرام دارید؟ (اختیاری)\n"
            "اگر نه، 'نه' را بنویسید:"
        )
        
        return INSTAGRAM
    
    async def get_instagram(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت لینک اینستاگرام"""
        instagram = update.message.text.strip()
        
        if instagram.lower() in ['نه', 'no', 'خیر', '']:
            instagram = None
        else:
            # بررسی فرمت لینک اینستاگرام
            if not instagram.startswith('https://'):
                if instagram.startswith('instagram.com'):
                    instagram = 'https://' + instagram
                else:
                    instagram = 'https://instagram.com/' + instagram
        
        context.user_data['registration']['instagram'] = instagram
        
        await update.message.reply_text(
            "✅ لینک اینستاگرام ثبت شد!\n\n"
            "📞 آیا می‌خواهید شماره تماس خود را به اشتراک بگذارید؟\n"
            "برای اشتراک‌گذاری، دکمه 'ارسال شماره تماس' را بزنید.\n"
            "اگر نه، 'نه' را بنویسید:"
        )
        
        return PHONE
    
    async def get_phone(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت شماره تماس"""
        phone = None
        
        if update.message.contact:
            phone = update.message.contact.phone_number
        else:
            text = update.message.text.strip()
            if text.lower() not in ['نه', 'no', 'خیر', '']:
                phone = text
        
        context.user_data['registration']['phone'] = phone
        
        # نمایش خلاصه اطلاعات
        await self.show_summary(update, context)
        
        return CONFIRM
    
    async def show_summary(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش خلاصه اطلاعات برای تأیید"""
        reg_data = context.user_data['registration']
        
        summary_text = f"""
📋 **خلاصه اطلاعات کانال:**

📢 **نام کانال:** {reg_data['username']}
📝 **عنوان:** {reg_data['title']}
📄 **توضیحات:** {reg_data['description']}
🏷 **هشتگ اول:** {reg_data['hashtag1']}
🏷 **هشتگ دوم:** {reg_data['hashtag2'] or 'ندارد'}
📱 **اینستاگرام:** {reg_data['instagram'] or 'ندارد'}
📞 **شماره تماس:** {reg_data['phone'] or 'ندارد'}

✅ آیا اطلاعات درست است؟
        """
        
        keyboard = [
            [
                InlineKeyboardButton("✅ تأیید", callback_data="confirm_registration"),
                InlineKeyboardButton("❌ عدم تأیید", callback_data="cancel_registration")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            text=summary_text,
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    
    async def confirm_registration(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """تأیید ثبت کانال"""
        reg_data = context.user_data['registration']
        
        # افزودن کانال به دیتابیس
        channel_id = self.db.add_channel(
            username=reg_data['username'],
            title=reg_data['title'],
            description=reg_data['description'],
            member_count=0,  # فعلاً 0، بعداً از API تلگرام دریافت می‌شود
            logo_path=reg_data['logo_path'],
            hashtag1=reg_data['hashtag1'],
            hashtag2=reg_data['hashtag2'],
            instagram_link=reg_data['instagram'],
            phone=reg_data['phone'],
            user_id=reg_data['user_id']
        )
        
        # افزایش شمارنده درخواست روزانه
        self.db.increment_daily_request(reg_data['user_id'])
        
        # پاک کردن اطلاعات از context
        context.user_data.pop('registration', None)
        
        await update.callback_query.edit_message_text(
            "🎉 **ثبت کانال با موفقیت انجام شد!** 🎉\n\n"
            "📋 کانال شما در انتظار تأیید ادمین است.\n"
            "🔔 پس از تأیید، در کانال ما منتشر خواهد شد.\n\n"
            "⏰ زمان تأیید: معمولاً کمتر از 24 ساعت"
        )
        
        return ConversationHandler.END
    
    async def cancel_registration(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """لغو ثبت کانال"""
        # پاک کردن اطلاعات از context
        context.user_data.pop('registration', None)
        
        await update.callback_query.edit_message_text(
            "❌ **ثبت کانال لغو شد** ❌\n\n"
            "🔄 برای ثبت مجدد، دوباره روی '📢 ثبت رایگان' کلیک کنید."
        )
        
        return ConversationHandler.END
    
    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """لغو فرآیند ثبت"""
        # پاک کردن اطلاعات از context
        context.user_data.pop('registration', None)
        
        await update.message.reply_text(
            "❌ **ثبت کانال لغو شد** ❌\n\n"
            "🔙 به منوی اصلی بازگشتید."
        )
        
        return ConversationHandler.END
