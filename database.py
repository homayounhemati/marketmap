import sqlite3
import json
import os
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from config import DATABASE_PATH, LOGO_FOLDER, BACKUP_FOLDER

# تنظیم لاگینگ برای دیتابیس
logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.db_path = DATABASE_PATH
        self.init_database()
    
    def init_database(self):
        """ایجاد جداول دیتابیس"""
        logger.info("Initializing database...")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # جدول کانال‌ها
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS channels (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    member_count INTEGER DEFAULT 0,
                    logo_path TEXT,
                    hashtag1 TEXT NOT NULL,
                    hashtag2 TEXT,
                    instagram_link TEXT,
                    phone TEXT,
                    user_id INTEGER NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            logger.info("Channels table created/verified")
            
            # جدول ستاره‌ها
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ratings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(channel_id, user_id),
                    FOREIGN KEY (channel_id) REFERENCES channels (id)
                )
            ''')
            logger.info("Ratings table created/verified")
            
            # جدول فیوریت‌ها
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS favorites (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    channel_id INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, channel_id),
                    FOREIGN KEY (channel_id) REFERENCES channels (id)
                )
            ''')
            logger.info("Favorites table created/verified")
            
            # جدول درخواست‌های روزانه
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS daily_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    request_date DATE NOT NULL,
                    request_count INTEGER DEFAULT 0,
                    UNIQUE(user_id, request_date)
                )
            ''')
            logger.info("Daily requests table created/verified")
            
            # جدول آمار
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS statistics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    total_channels INTEGER DEFAULT 0,
                    total_users INTEGER DEFAULT 0,
                    total_ratings INTEGER DEFAULT 0,
                    total_favorites INTEGER DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            logger.info("Statistics table created/verified")
            
            conn.commit()
            conn.close()
            logger.info("Database initialization completed successfully")
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def add_channel(self, username: str, title: str, description: str, 
                    member_count: int, logo_path: str, hashtag1: str, 
                    hashtag2: str = None, instagram_link: str = None, 
                    phone: str = None, user_id: int = None) -> int:
        """افزودن کانال جدید"""
        logger.info(f"Adding new channel: {username} by user {user_id}")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO channels (username, title, description, member_count, 
                                    logo_path, hashtag1, hashtag2, instagram_link, 
                                    phone, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (username, title, description, member_count, logo_path, 
                  hashtag1, hashtag2, instagram_link, phone, user_id))
            
            channel_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            logger.info(f"Channel {username} added successfully with ID {channel_id}")
            return channel_id
        except Exception as e:
            logger.error(f"Error adding channel {username}: {e}")
            raise
    
    def get_pending_channels(self) -> List[Dict]:
        """دریافت کانال‌های در انتظار تأیید"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM channels WHERE status = 'pending' 
            ORDER BY created_at DESC
        ''')
        
        columns = [description[0] for description in cursor.description]
        channels = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return channels
    
    def update_channel_status(self, channel_id: int, status: str, 
                            rejection_reason: str = None) -> bool:
        """به‌روزرسانی وضعیت کانال"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE channels SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (status, channel_id))
        
        success = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return success
    
    def add_rating(self, channel_id: int, user_id: int, rating: int) -> bool:
        """افزودن امتیاز ستاره"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO ratings (channel_id, user_id, rating)
                VALUES (?, ?, ?)
            ''', (channel_id, user_id, rating))
            
            conn.commit()
            success = True
        except:
            success = False
        finally:
            conn.close()
        
        return success
    
    def get_channel_rating(self, channel_id: int) -> Tuple[float, int, int]:
        """دریافت امتیاز کانال"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT AVG(rating), COUNT(*), SUM(rating)
            FROM ratings WHERE channel_id = ?
        ''', (channel_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result[0] is None:
            return 0.0, 0, 0
        
        return round(result[0], 1), result[1], result[2] or 0
    
    def add_favorite(self, user_id: int, channel_id: int) -> bool:
        """افزودن به فیوریت"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR IGNORE INTO favorites (user_id, channel_id)
                VALUES (?, ?)
            ''', (user_id, channel_id))
            
            conn.commit()
            success = True
        except:
            success = False
        finally:
            conn.close()
        
        return success
    
    def remove_favorite(self, user_id: int, channel_id: int) -> bool:
        """حذف از فیوریت"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            DELETE FROM favorites WHERE user_id = ? AND channel_id = ?
        ''', (user_id, channel_id))
        
        success = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return success
    
    def get_user_favorites(self, user_id: int) -> List[Dict]:
        """دریافت فیوریت‌های کاربر"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT c.*, f.created_at as favorited_at
            FROM channels c
            JOIN favorites f ON c.id = f.channel_id
            WHERE f.user_id = ? AND c.status = 'approved'
            ORDER BY f.created_at DESC
        ''', (user_id,))
        
        columns = [description[0] for description in cursor.description]
        favorites = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return favorites
    
    def check_daily_limit(self, user_id: int) -> bool:
        """بررسی محدودیت درخواست روزانه"""
        today = datetime.now().date()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT request_count FROM daily_requests 
            WHERE user_id = ? AND request_date = ?
        ''', (user_id, today))
        
        result = cursor.fetchone()
        current_count = result[0] if result else 0
        
        conn.close()
        
        return current_count < 2  # حداکثر 2 درخواست در روز
    
    def increment_daily_request(self, user_id: int) -> bool:
        """افزایش شمارنده درخواست روزانه"""
        today = datetime.now().date()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO daily_requests (user_id, request_date, request_count)
                VALUES (?, ?, COALESCE(
                    (SELECT request_count FROM daily_requests 
                     WHERE user_id = ? AND request_date = ?), 0
                ) + 1)
            ''', (user_id, today, user_id, today))
            
            conn.commit()
            success = True
        except:
            success = False
        finally:
            conn.close()
        
        return success
    
    def get_hot_channels(self, period: str = 'weekly', limit: int = 3) -> List[Dict]:
        """دریافت کانال‌های داغ"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if period == 'weekly':
            days_ago = datetime.now() - timedelta(days=7)
        else:  # monthly
            days_ago = datetime.now() - timedelta(days=30)
        
        cursor.execute('''
            SELECT c.*, 
                   AVG(r.rating) as avg_rating,
                   COUNT(r.id) as rating_count,
                   SUM(r.rating) as total_rating
            FROM channels c
            LEFT JOIN ratings r ON c.id = r.channel_id
            WHERE c.status = 'approved' 
            AND c.created_at >= ?
            GROUP BY c.id
            ORDER BY avg_rating DESC, rating_count DESC
            LIMIT ?
        ''', (days_ago, limit))
        
        columns = [description[0] for description in cursor.description]
        hot_channels = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return hot_channels
    
    def get_statistics(self) -> Dict:
        """دریافت آمار کلی"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # تعداد کل کانال‌ها
        cursor.execute('SELECT COUNT(*) FROM channels WHERE status = "approved"')
        total_channels = cursor.fetchone()[0]
        
        # تعداد کل کاربران
        cursor.execute('SELECT COUNT(DISTINCT user_id) FROM channels')
        total_users = cursor.fetchone()[0]
        
        # تعداد کل امتیازات
        cursor.execute('SELECT COUNT(*) FROM ratings')
        total_ratings = cursor.fetchone()[0]
        
        # تعداد کل فیوریت‌ها
        cursor.execute('SELECT COUNT(*) FROM favorites')
        total_favorites = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total_channels': total_channels,
            'total_users': total_users,
            'total_ratings': total_ratings,
            'total_favorites': total_favorites,
            'updated_at': datetime.now()
        }
    
    def get_approved_channels(self) -> List[Dict]:
        """دریافت تمام کانال‌های تأیید شده"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT c.*, 
                   AVG(r.rating) as avg_rating,
                   COUNT(r.id) as rating_count,
                   COUNT(f.id) as favorite_count
            FROM channels c
            LEFT JOIN ratings r ON c.id = r.channel_id
            LEFT JOIN favorites f ON c.id = f.channel_id
            WHERE c.status = 'approved'
            GROUP BY c.id
            ORDER BY c.created_at DESC
        ''')
        
        columns = [description[0] for description in cursor.description]
        approved_channels = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return approved_channels
    
    def get_channel_by_id(self, channel_id: int) -> Optional[Dict]:
        """دریافت کانال بر اساس ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM channels WHERE id = ?', (channel_id,))
        result = cursor.fetchone()
        
        conn.close()
        
        if result:
            columns = [description[0] for description in cursor.description]
            return dict(zip(columns, result))
        return None
    
    def delete_channel_completely(self, channel_id: int) -> bool:
        """حذف کامل کانال از تمام جداول"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # حذف از جدول فیوریت‌ها
            cursor.execute('DELETE FROM favorites WHERE channel_id = ?', (channel_id,))
            
            # حذف از جدول امتیازات
            cursor.execute('DELETE FROM ratings WHERE channel_id = ?', (channel_id,))
            
            # حذف فایل لوگو اگر وجود دارد
            cursor.execute('SELECT logo_path FROM channels WHERE id = ?', (channel_id,))
            logo_result = cursor.fetchone()
            if logo_result and logo_result[0]:
                logo_path = logo_result[0]
                if os.path.exists(logo_path):
                    try:
                        os.remove(logo_path)
                    except:
                        pass  # اگر نتوانستیم فایل را حذف کنیم، ادامه می‌دهیم
            
            # حذف از جدول کانال‌ها
            cursor.execute('DELETE FROM channels WHERE id = ?', (channel_id,))
            
            conn.commit()
            success = True
        except Exception as e:
            logger.error(f"Error deleting channel {channel_id}: {e}")
            conn.rollback()
            success = False
        finally:
            conn.close()
        
        return success
    
    def backup_database(self) -> str:
        """پشتیبان‌گیری از دیتابیس"""
        if not os.path.exists(BACKUP_FOLDER):
            os.makedirs(BACKUP_FOLDER)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = os.path.join(BACKUP_FOLDER, f'backup_{timestamp}.db')
        
        import shutil
        shutil.copy2(self.db_path, backup_path)
        
        return backup_path
    
    def restore_database(self, backup_path: str) -> bool:
        """بازیابی دیتابیس"""
        try:
            import shutil
            shutil.copy2(backup_path, self.db_path)
            return True
        except:
            return False
    
    def get_channel_id_by_username(self, username: str) -> Optional[int]:
        """دریافت ID کانال بر اساس username"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT id FROM channels WHERE username = ?', (username,))
        result = cursor.fetchone()
        
        conn.close()
        
        if result:
            return result[0]
        return None
