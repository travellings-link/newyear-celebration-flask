-- 数据库迁移脚本 - 为 quiz_questions 表添加缺失的字段
-- 请在MySQL数据库中执行以下命令

-- 检查并添加 author 字段
ALTER TABLE quiz_questions 
ADD COLUMN IF NOT EXISTS author VARCHAR(100) NULL COMMENT '出题人';

-- 检查并添加 score 字段  
ALTER TABLE quiz_questions 
ADD COLUMN IF NOT EXISTS score INTEGER DEFAULT 5 NOT NULL COMMENT '题目分值';

-- 检查并添加 is_hidden 字段
ALTER TABLE quiz_questions 
ADD COLUMN IF NOT EXISTS is_hidden BOOLEAN DEFAULT 0 NOT NULL COMMENT '是否隐藏';

-- 为 users 表添加缺失的字段（如果表存在）
ALTER TABLE users 
ADD COLUMN IF NOT EXISTS total_score INTEGER DEFAULT 0 NOT NULL COMMENT '总积分';

ALTER TABLE users 
ADD COLUMN IF NOT EXISTS is_verified BOOLEAN DEFAULT 0 NOT NULL COMMENT '邮箱是否已验证';

ALTER TABLE users 
ADD COLUMN IF NOT EXISTS last_login DATETIME NULL COMMENT '最后登录时间';

-- 为 messages 表添加缺失的字段（如果表存在）
ALTER TABLE messages 
ADD COLUMN IF NOT EXISTS updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间';

-- 查看表结构
DESCRIBE quiz_questions;
DESCRIBE users;
DESCRIBE messages;