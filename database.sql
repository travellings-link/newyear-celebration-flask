-- 新年庆祝网站数据库结构

CREATE DATABASE IF NOT EXISTS newyear_celebration DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE newyear_celebration;

-- 留言表
CREATE TABLE IF NOT EXISTS messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nickname VARCHAR(100) NOT NULL COMMENT '昵称',
    website VARCHAR(255) DEFAULT NULL COMMENT '网址',
    content TEXT NOT NULL COMMENT '留言内容',
    status TINYINT DEFAULT 0 COMMENT '状态：0-待审核，1-已通过，2-已删除',
    ip_address VARCHAR(45) DEFAULT NULL COMMENT 'IP地址',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='留言表';

-- 管理员表
CREATE TABLE IF NOT EXISTS admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '管理员用户名',
    password VARCHAR(255) NOT NULL COMMENT '管理员密码（加密）',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='管理员表';

-- 答题题库
CREATE TABLE IF NOT EXISTS quiz_questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL COMMENT '题目标题',
    prompt TEXT NOT NULL COMMENT '题干（Markdown）',
    answer VARCHAR(255) NOT NULL COMMENT '标准答案',
    success_text TEXT NOT NULL COMMENT '答对后的显示内容',
    is_hidden TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否隐藏',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='答题题库';

-- 注意：请使用 setup.php 脚本来初始化数据库和管理员账户
-- 或者手动运行以下SQL并替换密码哈希值：
-- INSERT INTO admins (username, password) VALUES 
-- ('admin', '这里需要PHP的password_hash()生成的密码哈希') 
-- ON DUPLICATE KEY UPDATE username=username;

