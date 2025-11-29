# 环境配置说明

## 📋 .env 文件配置

所有应用配置现在都通过 `.env` 文件管理，提供更好的安全性和可配置性。

### 🔧 配置步骤

1. **复制环境配置模板**
   ```bash
   cp .env.example .env
   ```

2. **编辑 .env 文件**
   根据你的实际环境修改配置值。

### 📝 配置项说明

#### 🔐 基础应用配置
```env
# Flask 应用密钥，生产环境请务必修改
SECRET_KEY=your-secret-key-change-in-production

# 运行环境
FLASK_ENV=development  # production for production
FLASK_DEBUG=True       # False for production
```

#### 🗄️ 数据库配置
```env
# MySQL 数据库连接
DATABASE_URL=mysql+pymysql://root:root@localhost/newyear_celebration?charset=utf8mb4

# SQLite (开发环境备用)
# DATABASE_URL=sqlite:///messages.db
```

#### 📧 邮件服务配置
```env
# Gmail 示例
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USE_SSL=False
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password  # 使用应用专用密码
MAIL_DEFAULT_SENDER=your-email@gmail.com

# 其他邮件服务商:
# QQ邮箱: smtp.qq.com:587
# 163邮箱: smtp.163.com:587
# Outlook: smtp-mail.outlook.com:587
```

#### 🌐 代理配置
```env
# 反向代理层数
TRUSTED_PROXIES=1
```

#### 🍪 Session 配置
```env
# HTTPS 环境启用
SESSION_COOKIE_SECURE=1      # 1=True, 0=False

# 防止 JavaScript 访问
SESSION_COOKIE_HTTPONLY=True

# SameSite 策略
SESSION_COOKIE_SAMESITE=Lax   # Strict/Lax/None

# Cookie 域名（可选）
# SESSION_COOKIE_DOMAIN=.example.com
```

#### 🛡️ 安全配置
```env
# 启用 CSRF 保护
ENABLE_CSRF=1                # 1=True, 0=False
```

### 🚀 部署环境配置示例

#### 开发环境 (.env)
```env
SECRET_KEY=dev-secret-key
FLASK_ENV=development
FLASK_DEBUG=True
DATABASE_URL=sqlite:///dev.db
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=dev@gmail.com
MAIL_PASSWORD=app-password
ENABLE_CSRF=1
```

#### 生产环境 (.env)
```env
SECRET_KEY=super-secure-production-key-change-this
FLASK_ENV=production
FLASK_DEBUG=False
DATABASE_URL=mysql+pymysql://user:password@localhost/production_db?charset=utf8mb4
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=noreply@yourdomain.com
MAIL_PASSWORD=secure-app-password
SESSION_COOKIE_SECURE=1
SESSION_COOKIE_SAMESITE=Strict
ENABLE_CSRF=1
```

### 🔒 安全建议

1. **生产环境**：
   - 使用强随机 SECRET_KEY
   - 设置 FLASK_DEBUG=False
   - 启用 SESSION_COOKIE_SECURE=1
   - 使用 HTTPS

2. **邮件配置**：
   - 使用应用专用密码，不是登录密码
   - 启用 TLS 加密

3. **数据库**：
   - 使用强密码
   - 限制数据库用户权限

### 🔄 环境变量加载顺序

1. `.env` 文件（最高优先级）
2. 系统环境变量
3. 代码中的默认值（最低优先级）

### 📦 依赖安装

确保安装了 `python-dotenv`：
```bash
pip install python-dotenv
```

或者安装所有依赖：
```bash
pip install -r requirements.txt
```

### 🧪 测试配置

启动应用并检查配置：
```bash
python -c "from app import app; print('Database URL:', app.config['SQLALCHEMY_DATABASE_URI']); print('Mail Server:', app.config['MAIL_SERVER'])"
```

### 🚨 重要提醒

- **绝对不要**将 `.env` 文件提交到版本控制系统
- **绝对不要**在生产环境中使用默认的 SECRET_KEY
- **定期更换**邮件应用密码和数据库密码
- **备份**重要的配置信息

现在所有配置都集中管理，更安全、更易于维护！🎉