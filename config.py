import os
from dotenv import load_dotenv

load_dotenv()

# تنظیمات ربات
BOT_TOKEN = os.getenv('BOT_TOKEN', '7616319533:AAHMkrcZEjS7ykuvlwIcwPs7b4qMBN0q1n4')
BOT_USERNAME = os.getenv('BOT_USERNAME', '@your_bot_username')
BOT_NAME = os.getenv('BOT_NAME', 'نقشه بازار')

# شناسه‌های کاربران
ADMIN_ID = int(os.getenv('ADMIN_ID', '8279666188'))
SUPPORT_ID = os.getenv('SUPPORT_ID', '@sahebkaran')
CHANNEL_ID = os.getenv('CHANNEL_ID', '@marketmap_io')

# آدرس دونیت
DONATION_ADDRESS = os.getenv('DONATION_ADDRESS', '0x6033bA1aEFBFF61B201DC6c78F7d182a08bcf4b4')

# محدودیت‌ها
MAX_REGISTRATIONS_PER_DAY = 2

# هشتگ‌های مجاز
ALLOWED_HASHTAGS = [
    '#سیگنال', '#فارکس', '#ارزدیجیتال', '#بورس',
    '#روانشناسی_ترید', '#تحلیل_تکنیکال', 
    '#تحلیل_فاندامنتال', '#الگوتریدینگ', '#آموزش_ترید'
]

# تنظیمات دیتابیس
DATABASE_PATH = os.getenv('DATABASE_PATH', 'marketmap.db')

# تنظیمات فایل‌ها
LOGO_FOLDER = 'logos'
POSTS_FOLDER = 'posts'
BACKUP_FOLDER = 'backups'
FONTS_FOLDER = 'fonts'
