# 用户系统部署说明

## 🎯 功能概述

完整的用户系统，包含：
- 📧 邮箱验证注册（SMTP）
- 🔐 三种登录方式（邮箱+密码、用户名+密码、邮箱+验证码）
- 🏆 答题积分系统
- 📊 排行榜功能
- 👤 Cravatar头像支持

## 📋 数据库表结构

### 新增表：
1. **users** - 用户信息表
   - id, username, email, password, is_verified, total_score, created_at, last_login

2. **email_verifications** - 邮箱验证码表
   - id, email, code, purpose, created_at, used, expires_at

3. **user_scores** - 用户答题记录表
   - id, user_id, question_id, score, answered_at

### 修改表：
- **quiz_questions** 新增 `score` 字段（题目分值，默认5分）

## ⚙️ 环境配置

### 邮件服务配置（必需）
设置以下环境变量配置SMTP服务：

```bash
# Gmail配置示例
export MAIL_SERVER=smtp.gmail.com
export MAIL_PORT=587
export MAIL_USE_TLS=True
export MAIL_USE_SSL=False
export MAIL_USERNAME=your-email@gmail.com
export MAIL_PASSWORD=your-app-password
export MAIL_DEFAULT_SENDER=your-email@gmail.com

# 其他邮件服务商
# QQ邮箱: smtp.qq.com:587
# 163邮箱: smtp.163.com:587
# Outlook: smtp-mail.outlook.com:587
```

### 数据库配置
确保MySQL数据库正常运行，应用会自动创建新表。

## 🚀 部署步骤

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置邮件服务
设置上述环境变量，确保邮件服务可用。

### 3. 初始化数据库
```bash
python -c "from app import init_db; init_db()"
```

### 4. 启动应用
```bash
# 开发环境
python app.py

# 生产环境
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## 🎨 页面功能

### 1. 用户注册 (`/register`)
- 用户名验证（3-20位，字母数字下划线）
- 邮箱格式验证
- 密码强度验证（至少6位）
- 邮箱验证码发送和验证
- 防重复注册检查

### 2. 用户登录 (`/login`)
- **密码登录**：支持用户名或邮箱+密码
- **验证码登录**：邮箱+验证码
- 自动识别登录类型

### 3. 答题系统 (`/puzzle`)
- 显示用户信息和当前积分
- 显示每道题分值
- 登录用户答对题目获得积分
- 防重复积分（每题只获得一次积分）

### 4. 排行榜 (`/leaderboard`)
- 显示用户积分排名
- Cravatar头像显示
- 统计信息（总用户数、总积分、平均积分、最高积分）
- 分页显示（每页20人）

### 5. 管理后台增强
- 题目分值设置（1-100分）
- 题目列表显示分值
- 用户管理预留接口

## 🔒 安全特性

1. **CSRF保护**：自定义CSRF令牌系统
2. **密码加密**：使用Werkzeug安全哈希
3. **验证码保护**：6位随机数字，带过期时间
4. **速率限制**：邮件发送频率限制（1分钟内只能发送一次）
5. **XSS防护**：输入过滤和输出转义

## 📧 邮件模板

系统会发送两种邮件：
1. **注册验证邮件**：包含6位验证码，有效期10分钟
2. **登录验证邮件**：包含6位验证码，有效期5分钟

## 🎯 积分规则

- 每道题设置1-100分不等的分值
- 用户答对题目获得对应积分
- 每题只能获得一次积分
- 排行榜按总积分排序

## 🛠️ 故障排除

### 邮件发送失败
1. 检查SMTP配置是否正确
2. 确认邮箱密码/应用密码正确
3. 检查网络连接和防火墙设置

### 用户注册后收不到邮件
1. 检查垃圾邮件文件夹
2. 验证邮箱地址是否正确
3. 确认SMTP服务配置

### 数据库错误
1. 确认MySQL服务运行正常
2. 检查数据库连接配置
3. 运行数据库初始化脚本

## 📱 移动端适配

所有页面均支持响应式设计，在移动设备上正常显示和操作。

## 🔮 后续扩展

系统预留了以下扩展接口：
- 用户权限管理
- 答题统计
- 成就系统
- 社交功能
- 邮件模板自定义

现在你的网站已经拥有完整的用户系统！🎉