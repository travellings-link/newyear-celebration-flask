"""
后台同步任务 - 将SQLite队列中的数据同步到MySQL
应该在后台定期运行
"""

import time
from app import app, db
from models import Message
from cache_queue import CacheQueue
from datetime import datetime

def sync_queue_to_mysql():
    """将队列中的数据同步到MySQL"""
    with app.app_context():
        cache = CacheQueue()
        batch_size = 50  # 每次同步50条
        
        while True:
            try:
                # 获取未同步的消息
                messages = cache.get_unsynced_messages(limit=batch_size)
                
                if not messages:
                    # 没有待同步的消息，等待一段时间
                    time.sleep(5)
                    continue
                
                synced_count = 0
                for msg in messages:
                    try:
                        # 转换时间字符串为datetime对象
                        created_at = datetime.fromisoformat(msg['created_at'])
                        
                        # 创建消息对象
                        message = Message(
                            nickname=msg['nickname'],
                            website=msg['website'],
                            content=msg['content'],
                            ip_address=msg['ip_address'],
                            status=msg['status'],
                            created_at=created_at
                        )
                        
                        db.session.add(message)
                        db.session.commit()
                        
                        # 标记为已同步
                        cache.mark_synced(msg['id'])
                        synced_count += 1
                        
                    except Exception as e:
                        print(f"同步消息 {msg['id']} 失败: {e}")
                        db.session.rollback()
                        # 如果连续失败，可以跳过这条消息
                        continue
                
                if synced_count > 0:
                    print(f"成功同步 {synced_count} 条消息")
                
                # 清理已同步的旧数据（保留7天）
                try:
                    deleted = cache.cleanup_synced(days=7)
                    if deleted > 0:
                        print(f"清理了 {deleted} 条已同步的旧数据")
                except Exception as e:
                    print(f"清理数据失败: {e}")
                
                # 短暂休息，避免过于频繁
                time.sleep(2)
                
            except Exception as e:
                print(f"同步过程出错: {e}")
                time.sleep(10)  # 出错时等待更长时间

if __name__ == '__main__':
    print("开始同步队列到MySQL...")
    sync_queue_to_mysql()

