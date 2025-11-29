# 新年庆祝网站

一个简单的新年庆祝网站，包含留言板、管理后台和烟花特效功能。

## 功能特性

- 🎊 **留言板页面**：网友可以提交新年留言（包含昵称、网址和留言内容）
- 🔐 **管理后台**：管理员可以审核和删除留言
- 🎆 **烟花特效**：点击"放烟花"按钮体验赛博烟花效果
- 📱 **响应式设计**：适配各种设备尺寸

## 技术栈

- **后端**：Python Flask
- **数据库**：MySQL
- **前端**：HTML, CSS, JavaScript
- **特效**：Canvas API

## 环境要求

- Python 3.7 或更高版本
- MySQL 5.7 或更高版本

## 安装步骤

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置数据库

修改 `app.py` 中的数据库连接信息：

```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://用户名:密码@localhost/数据库名?charset=utf8mb4'
```

例如：
```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:root@localhost/newyear_celebration?charset=utf8mb4'
```

### 3. 初始化数据库

运行初始化脚本：

```bash
python setup.py
```

或者直接运行应用（会自动初始化）：

```bash
python app.py
```

### 4. 启动应用

```bash
python app.py
```

应用将在 `http://localhost:5000` 启动。

### 5. 默认管理员账户

- **用户名**：`admin`
- **密码**：`admin123`

⚠️ **重要**：首次使用后请立即修改管理员密码！

## 文件结构

```
├── app.py              # Flask主应用文件
├── models.py           # 数据库模型
├── config.py           # 配置文件
├── setup.py            # 初始化脚本
├── requirements.txt    # Python依赖列表
├── database.sql        # 数据库结构文件（参考用）
├── templates/          # HTML模板目录
│   ├── base.html       # 基础模板
│   ├── index.html      # 留言板首页
│   ├── admin.html      # 管理后台
│   └── blank.html      # 留空页面
├── static/             # 静态文件目录
│   ├── style.css       # 样式文件
│   └── fireworks.js    # 烟花特效脚本
└── README.md           # 说明文档
```

## 使用说明

### 留言板功能

1. 访问首页，填写昵称（必填）、网址（可选）和留言内容（必填）
2. 点击"提交留言"按钮
3. 留言提交后需要管理员审核，审核通过后才会在页面上显示

### 管理后台

1. 访问 `/admin` 页面
2. 使用管理员账号登录
3. 可以查看所有留言（包括待审核、已通过、已删除）
4. 可以对留言进行"通过"或"删除"操作

### 烟花特效

点击导航栏中的"🎆 放烟花"按钮即可体验烟花特效。烟花会自动播放15秒。

## 开发说明

### 数据库迁移

如果需要修改数据库结构，可以使用 Flask-Migrate（可选）：

```bash
pip install Flask-Migrate
flask db init
flask db migrate -m "描述信息"
flask db upgrade
```

### 生产环境部署

建议使用 Gunicorn 或其他 WSGI 服务器：

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

或者使用 uWSGI、Waitress 等。

## 安全提示

1. **修改默认密码**：首次使用后请立即修改管理员密码
2. **数据库安全**：确保数据库连接信息的安全性，不要将密码提交到版本控制系统
3. **SECRET_KEY**：在生产环境中修改 `app.py` 中的 `SECRET_KEY`
4. **输入验证**：系统已包含基本的XSS防护和输入验证

## 注意事项

- 留言提交后需要管理员审核才会显示
- 网址字段是可选的，如果填写需要符合URL格式
- 留言内容最多2000字符
- 系统会记录访客的IP地址（仅用于安全审计）

## 许可证

本项目仅供学习和个人使用。
