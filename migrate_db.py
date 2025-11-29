#!/usr/bin/env python3
"""
数据库迁移脚本 - 手动添加缺失的字段
"""

import os
import sys
from dotenv import load_dotenv
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

# 加载环境变量
load_dotenv()

# 创建Flask应用
app = Flask(__name__)

# 配置数据库
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///messages.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 初始化数据库
db = SQLAlchemy(app)

def migrate_database():
    """执行数据库迁移"""
    with app.app_context():
        try:
            inspector = db.inspect(db.engine)
            print(f"数据库类型: {db.engine.name}")
            print(f"数据库表: {inspector.get_table_names()}")
            
            # 检查 quiz_questions 表
            if inspector.has_table('quiz_questions'):
                columns = [col['name'] for col in inspector.get_columns('quiz_questions')]
                print(f"\nquiz_questions 表当前字段: {columns}")
                
                # 添加 author 字段
                if 'author' not in columns:
                    print("添加 author 字段...")
                    if db.engine.name == 'sqlite':
                        db.session.execute(text("ALTER TABLE quiz_questions ADD COLUMN author VARCHAR(100) NULL"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(text("ALTER TABLE quiz_questions ADD COLUMN author VARCHAR(100) NULL COMMENT '出题人'"))
                    else:
                        db.session.execute(text("ALTER TABLE quiz_questions ADD COLUMN author VARCHAR(100) NULL"))
                    print("✓ author 字段添加成功")
                else:
                    print("✓ author 字段已存在")
                
                # 添加 score 字段
                if 'score' not in columns:
                    print("添加 score 字段...")
                    if db.engine.name == 'sqlite':
                        db.session.execute(text("ALTER TABLE quiz_questions ADD COLUMN score INTEGER DEFAULT 5 NOT NULL"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(text("ALTER TABLE quiz_questions ADD COLUMN score INTEGER DEFAULT 5 NOT NULL COMMENT '题目分值'"))
                    else:
                        db.session.execute(text("ALTER TABLE quiz_questions ADD COLUMN score INTEGER DEFAULT 5 NOT NULL"))
                    print("✓ score 字段添加成功")
                else:
                    print("✓ score 字段已存在")
                
                # 添加 is_hidden 字段
                if 'is_hidden' not in columns:
                    print("添加 is_hidden 字段...")
                    if db.engine.name == 'sqlite':
                        db.session.execute(text("ALTER TABLE quiz_questions ADD COLUMN is_hidden BOOLEAN DEFAULT 0 NOT NULL"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(text("ALTER TABLE quiz_questions ADD COLUMN is_hidden BOOLEAN DEFAULT 0 NOT NULL COMMENT '是否隐藏'"))
                    else:
                        db.session.execute(text("ALTER TABLE quiz_questions ADD COLUMN is_hidden BOOLEAN DEFAULT 0 NOT NULL"))
                    print("✓ is_hidden 字段添加成功")
                else:
                    print("✓ is_hidden 字段已存在")
            
            # 检查 users 表
            if inspector.has_table('users'):
                user_columns = [col['name'] for col in inspector.get_columns('users')]
                print(f"\nusers 表当前字段: {user_columns}")
                
                # 添加 total_score 字段
                if 'total_score' not in user_columns:
                    print("添加 total_score 字段...")
                    if db.engine.name == 'sqlite':
                        db.session.execute(text("ALTER TABLE users ADD COLUMN total_score INTEGER DEFAULT 0 NOT NULL"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(text("ALTER TABLE users ADD COLUMN total_score INTEGER DEFAULT 0 NOT NULL COMMENT '总积分'"))
                    else:
                        db.session.execute(text("ALTER TABLE users ADD COLUMN total_score INTEGER DEFAULT 0 NOT NULL"))
                    print("✓ total_score 字段添加成功")
                else:
                    print("✓ total_score 字段已存在")
                
                # 添加 is_verified 字段
                if 'is_verified' not in user_columns:
                    print("添加 is_verified 字段...")
                    if db.engine.name == 'sqlite':
                        db.session.execute(text("ALTER TABLE users ADD COLUMN is_verified BOOLEAN DEFAULT 0 NOT NULL"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(text("ALTER TABLE users ADD COLUMN is_verified BOOLEAN DEFAULT 0 NOT NULL COMMENT '邮箱是否已验证'"))
                    else:
                        db.session.execute(text("ALTER TABLE users ADD COLUMN is_verified BOOLEAN DEFAULT 0 NOT NULL"))
                    print("✓ is_verified 字段添加成功")
                else:
                    print("✓ is_verified 字段已存在")
                
                # 添加 last_login 字段
                if 'last_login' not in user_columns:
                    print("添加 last_login 字段...")
                    if db.engine.name == 'sqlite':
                        db.session.execute(text("ALTER TABLE users ADD COLUMN last_login DATETIME NULL"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(text("ALTER TABLE users ADD COLUMN last_login DATETIME NULL COMMENT '最后登录时间'"))
                    else:
                        db.session.execute(text("ALTER TABLE users ADD COLUMN last_login DATETIME NULL"))
                    print("✓ last_login 字段添加成功")
                else:
                    print("✓ last_login 字段已存在")
            
            # 检查 messages 表
            if inspector.has_table('messages'):
                message_columns = [col['name'] for col in inspector.get_columns('messages')]
                print(f"\nmessages 表当前字段: {message_columns}")
                
                # 添加 updated_at 字段
                if 'updated_at' not in message_columns:
                    print("添加 updated_at 字段...")
                    if db.engine.name == 'sqlite':
                        db.session.execute(text("ALTER TABLE messages ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(text("ALTER TABLE messages ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'"))
                    else:
                        db.session.execute(text("ALTER TABLE messages ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP"))
                    print("✓ updated_at 字段添加成功")
                else:
                    print("✓ updated_at 字段已存在")
            
            # 提交所有更改
            db.session.commit()
            print("\n✅ 数据库迁移完成！")
            
            # 验证迁移结果
            print("\n验证迁移结果...")
            if inspector.has_table('quiz_questions'):
                columns = [col['name'] for col in inspector.get_columns('quiz_questions')]
                print(f"quiz_questions 表字段: {columns}")
            
            if inspector.has_table('users'):
                columns = [col['name'] for col in inspector.get_columns('users')]
                print(f"users 表字段: {columns}")
                
        except Exception as e:
            db.session.rollback()
            print(f"❌ 迁移失败: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

if __name__ == '__main__':
    migrate_database()