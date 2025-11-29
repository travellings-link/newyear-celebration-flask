"""
SQLite缓存队列 - 用于削峰填谷
将高并发时的留言先存入SQLite，然后异步同步到MySQL
"""

import sqlite3
import json
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

# 东八区时区
CHINA_TZ = timezone(timedelta(hours=8))

def now_china():
    """获取当前东八区时间"""
    return datetime.now(CHINA_TZ)

class CacheQueue:
    """SQLite缓存队列"""
    
    def __init__(self, db_path='cache_queue.db'):
        self.db_path = db_path
        self.lock = threading.Lock()
        self.init_db()
    
    def init_db(self):
        """初始化SQLite数据库"""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        cursor = conn.cursor()
        
        # 创建消息队列表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS message_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nickname TEXT NOT NULL,
                website TEXT,
                content TEXT NOT NULL,
                ip_address TEXT,
                status INTEGER DEFAULT 0,
                synced INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                synced_at TEXT
            )
        ''')
        
        # 创建开往成员缓存表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS travellings_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_message(self, nickname, website, content, ip_address, status=0):
        """添加消息到队列"""
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO message_queue 
                (nickname, website, content, ip_address, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (nickname, website, content, ip_address, status, now_china().isoformat()))
            
            conn.commit()
            message_id = cursor.lastrowid
            conn.close()
            
            return message_id
    
    def get_unsynced_messages(self, limit=100):
        """获取未同步的消息"""
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, nickname, website, content, ip_address, status, created_at
                FROM message_queue
                WHERE synced = 0
                ORDER BY created_at ASC
                LIMIT ?
            ''', (limit,))
            
            messages = []
            for row in cursor.fetchall():
                messages.append({
                    'id': row[0],
                    'nickname': row[1],
                    'website': row[2],
                    'content': row[3],
                    'ip_address': row[4],
                    'status': row[5],
                    'created_at': row[6]
                })
            
            conn.close()
            return messages
    
    def mark_synced(self, message_id):
        """标记消息已同步"""
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE message_queue
                SET synced = 1, synced_at = ?
                WHERE id = ?
            ''', (now_china().isoformat(), message_id))
            
            conn.commit()
            conn.close()
    
    def cleanup_synced(self, days=7):
        """清理已同步的旧数据（保留7天）"""
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = conn.cursor()
            
            cutoff_date = (now_china() - timedelta(days=days)).isoformat()
            cursor.execute('''
                DELETE FROM message_queue
                WHERE synced = 1 AND synced_at < ?
            ''', (cutoff_date,))
            
            conn.commit()
            deleted_count = cursor.rowcount
            conn.close()
            
            return deleted_count
    
    def get_stats(self):
        """获取队列统计信息"""
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM message_queue WHERE synced = 0')
            unsynced = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM message_queue WHERE synced = 1')
            synced = cursor.fetchone()[0]
            
            conn.close()
            return {'unsynced': unsynced, 'synced': synced, 'total': unsynced + synced}
    
    def set_travellings_cache(self, data, hours=24):
        """缓存开往成员数据"""
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = conn.cursor()
            
            # 删除旧数据
            cursor.execute('DELETE FROM travellings_cache')
            
            # 设置过期时间
            expires_at = (now_china() + timedelta(hours=hours)).isoformat()
            
            # 插入新数据
            cursor.execute('''
                INSERT INTO travellings_cache (data, created_at, expires_at)
                VALUES (?, ?, ?)
            ''', (json.dumps(data), now_china().isoformat(), expires_at))
            
            conn.commit()
            conn.close()
    
    def get_travellings_cache(self):
        """获取开往成员缓存数据"""
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = conn.cursor()
            
            # 检查是否有过期数据
            cursor.execute('''
                SELECT data FROM travellings_cache
                WHERE expires_at > ?
                ORDER BY created_at DESC
                LIMIT 1
            ''', (now_china().isoformat(),))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                try:
                    return json.loads(result[0])
                except json.JSONDecodeError:
                    return None
            return None
    
    def cleanup_expired_cache(self):
        """清理过期的缓存数据"""
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = conn.cursor()
            
            cursor.execute('''
                DELETE FROM travellings_cache
                WHERE expires_at <= ?
            ''', (now_china().isoformat(),))
            
            conn.commit()
            deleted_count = cursor.rowcount
            conn.close()
            
            return deleted_count

