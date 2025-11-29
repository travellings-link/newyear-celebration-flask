-- MySQL数据库手动迁移脚本（兼容不支持 IF NOT EXISTS 的版本）

-- 为 quiz_questions 表添加字段
-- 先检查字段是否存在，如果不存在则添加

-- 添加 author 字段
SET @sql = (SELECT IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
     WHERE TABLE_SCHEMA = DATABASE() 
     AND TABLE_NAME = 'quiz_questions' 
     AND COLUMN_NAME = 'author') > 0,
    'SELECT 1', 
    'ALTER TABLE quiz_questions ADD COLUMN author VARCHAR(100) NULL COMMENT \'出题人\''
));
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 添加 score 字段
SET @sql = (SELECT IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
     WHERE TABLE_SCHEMA = DATABASE() 
     AND TABLE_NAME = 'quiz_questions' 
     AND COLUMN_NAME = 'score') > 0,
    'SELECT 1', 
    'ALTER TABLE quiz_questions ADD COLUMN score INTEGER DEFAULT 5 NOT NULL COMMENT \'题目分值\''
));
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 添加 is_hidden 字段
SET @sql = (SELECT IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
     WHERE TABLE_SCHEMA = DATABASE() 
     AND TABLE_NAME = 'quiz_questions' 
     AND COLUMN_NAME = 'is_hidden') > 0,
    'SELECT 1', 
    'ALTER TABLE quiz_questions ADD COLUMN is_hidden BOOLEAN DEFAULT 0 NOT NULL COMMENT \'是否隐藏\''
));
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 为 users 表添加字段（如果表存在）
-- 添加 total_score 字段
SET @sql = (SELECT IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
     WHERE TABLE_SCHEMA = DATABASE() 
     AND TABLE_NAME = 'users' 
     AND COLUMN_NAME = 'total_score') > 0,
    'SELECT 1', 
    'ALTER TABLE users ADD COLUMN total_score INTEGER DEFAULT 0 NOT NULL COMMENT \'总积分\''
));
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 添加 is_verified 字段
SET @sql = (SELECT IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
     WHERE TABLE_SCHEMA = DATABASE() 
     AND TABLE_NAME = 'users' 
     AND COLUMN_NAME = 'is_verified') > 0,
    'SELECT 1', 
    'ALTER TABLE users ADD COLUMN is_verified BOOLEAN DEFAULT 0 NOT NULL COMMENT \'邮箱是否已验证\''
));
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 添加 last_login 字段
SET @sql = (SELECT IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
     WHERE TABLE_SCHEMA = DATABASE() 
     AND TABLE_NAME = 'users' 
     AND COLUMN_NAME = 'last_login') > 0,
    'SELECT 1', 
    'ALTER TABLE users ADD COLUMN last_login DATETIME NULL COMMENT \'最后登录时间\''
));
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 为 messages 表添加字段（如果表存在）
-- 添加 updated_at 字段
SET @sql = (SELECT IF(
    (SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS 
     WHERE TABLE_SCHEMA = DATABASE() 
     AND TABLE_NAME = 'messages' 
     AND COLUMN_NAME = 'updated_at') > 0,
    'SELECT 1', 
    'ALTER TABLE messages ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT \'更新时间\''
));
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- 查看表结构确认
SHOW COLUMNS FROM quiz_questions;
SHOW COLUMNS FROM users;
SHOW COLUMNS FROM messages;