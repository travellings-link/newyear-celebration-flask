-- 完整的数据库迁移脚本 - 创建表并添加缺失字段
-- 请在MySQL数据库中执行

-- 先检查并创建所有必需的表

-- 创建 users 表（如果不存在）
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL COMMENT '用户名',
    email VARCHAR(120) UNIQUE NOT NULL COMMENT '邮箱',
    password VARCHAR(255) NOT NULL COMMENT '密码（加密）',
    is_verified BOOLEAN DEFAULT 0 NOT NULL COMMENT '邮箱是否已验证',
    total_score INTEGER DEFAULT 0 NOT NULL COMMENT '总积分',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    last_login DATETIME NULL COMMENT '最后登录时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 创建 email_verifications 表（如果不存在）
CREATE TABLE IF NOT EXISTS email_verifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(120) NOT NULL COMMENT '邮箱地址',
    code VARCHAR(6) NOT NULL COMMENT '验证码',
    purpose VARCHAR(20) NOT NULL COMMENT '用途：register/login',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    used BOOLEAN DEFAULT 0 NOT NULL COMMENT '是否已使用',
    expires_at DATETIME NOT NULL COMMENT '过期时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 创建 user_scores 表（如果不存在）
CREATE TABLE IF NOT EXISTS user_scores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    question_id INT NOT NULL COMMENT '题目ID',
    score INTEGER NOT NULL COMMENT '获得积分',
    answered_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '答题时间',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES quiz_questions(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 为现有表添加缺失字段（兼容不支持 IF NOT EXISTS 的版本）

-- 为 quiz_questions 表添加字段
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

-- 为 messages 表添加字段（如果表存在）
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

-- 查看所有表结构确认
SHOW TABLES;
DESCRIBE quiz_questions;
DESCRIBE users;
DESCRIBE email_verifications;
DESCRIBE user_scores;
DESCRIBE messages;