"""
新年庆祝网站 - Flask应用主文件
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash, get_flashed_messages, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Mail, Message as MailMessage
from dotenv import load_dotenv
import os
import json
import threading
import time
import secrets
from datetime import datetime, timedelta
from markdown import markdown as md
from markupsafe import Markup, escape
from models import CHINA_TZ, db, Message, Admin, QuizQuestion, User, EmailVerification, UserScore, get_client_ip
from cache_queue import CacheQueue
import re
import requests
import bleach
from werkzeug.middleware.proxy_fix import ProxyFix
from collections import defaultdict, deque
import hashlib
import math

# 加载环境变量
load_dotenv()

app = Flask(__name__)

# Flask 基础配置
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['FLASK_ENV'] = os.getenv('FLASK_ENV', 'development')
app.config['FLASK_DEBUG'] = os.getenv('FLASK_DEBUG', 'True').lower() in ('true', '1', 'yes')

# 数据库配置
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///messages.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 邮件配置
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', '587'))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True').lower() in ('true', '1', 'yes')
app.config['MAIL_USE_SSL'] = os.getenv('MAIL_USE_SSL', 'False').lower() in ('true', '1', 'yes')
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME', '')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD', '')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER', os.getenv('MAIL_USERNAME', ''))

# 代理配置
trusted_proxies = int(os.getenv('TRUSTED_PROXIES', '1'))

# Session Cookie 配置
app.config['SESSION_COOKIE_SECURE'] = os.getenv('SESSION_COOKIE_SECURE', '1').lower() in ('true', '1', 'yes')
app.config['SESSION_COOKIE_HTTPONLY'] = os.getenv('SESSION_COOKIE_HTTPONLY', 'True').lower() in ('true', '1', 'yes')
app.config['SESSION_COOKIE_SAMESITE'] = os.getenv('SESSION_COOKIE_SAMESITE', 'Lax')
cookie_domain = os.getenv('SESSION_COOKIE_DOMAIN')
if cookie_domain:
    app.config['SESSION_COOKIE_DOMAIN'] = cookie_domain

# CSRF 开关
ENABLE_CSRF = os.getenv('ENABLE_CSRF', '1').lower() in ('true', '1', 'yes')

# 初始化邮件
mail = Mail(app)







# 自定义CSRF保护
def generate_csrf_token():
    """生成CSRF令牌"""
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']

def validate_csrf_token(token):
    """验证CSRF令牌"""
    if '_csrf_token' not in session:
        return False
    return secrets.compare_digest(session['_csrf_token'], token)

# 邮件发送功能
def send_verification_email(email, code, purpose='register'):
    """发送验证邮件"""
    try:
        if purpose == 'register':
            subject = '验证您的邮箱地址 - 新年庆祝网站'
            html_body = f'''
            <h2>欢迎加入新年庆祝网站！</h2>
            <p>感谢您的注册，请使用以下验证码完成邮箱验证：</p>
            <h3 style="background-color: #f0f0f0; padding: 10px; display: inline-block;">{code}</h3>
            <p>验证码有效期为10分钟，请及时使用。</p>
            <p>如果这不是您的操作，请忽略此邮件。</p>
            '''
        else:  # login
            subject = '登录验证码 - 新年庆祝网站'
            html_body = f'''
            <h2>登录验证</h2>
            <p>您正在尝试登录新年庆祝网站，请使用以下验证码：</p>
            <h3 style="background-color: #f0f0f0; padding: 10px; display: inline-block;">{code}</h3>
            <p>验证码有效期为5分钟，请及时使用。</p>
            <p>如果这不是您的操作，请忽略此邮件。</p>
            '''
        
        msg = MailMessage(
            subject=subject,
            recipients=[email],
            html=html_body,
            sender=app.config['MAIL_DEFAULT_SENDER']
        )
        
        mail.send(msg)
        return True
    except Exception as e:
        print(f"发送邮件失败: {e}")
        return False

def generate_verification_code():
    """生成6位验证码"""
    return ''.join([str(secrets.randbelow(10)) for _ in range(6)])

def clean_expired_verifications():
    """清理过期的验证码"""
    try:
        expired = EmailVerification.query.filter(
            EmailVerification.expires_at < datetime.now(CHINA_TZ)
        ).all()
        for verification in expired:
            db.session.delete(verification)
        db.session.commit()
        return len(expired)
    except Exception as e:
        print(f"清理过期验证码失败: {e}")
        return 0

# 在通过 CDN / 反向代理部署时，确保 Flask 能正确识别原始请求协议和主机
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=trusted_proxies, x_proto=trusted_proxies, x_host=trusted_proxies)

# 初始化数据库
db.init_app(app)

# 初始化SQLite缓存队列（削峰用）
cache_queue = CacheQueue()

# 简化的速率限制器
class SimpleRateLimiter:
    def __init__(self):
        self.submissions = defaultdict(deque)
    
    def is_rate_limited(self, ip_address, window_minutes=5, max_attempts=3):
        """检查是否超过速率限制"""
        now = datetime.now()
        window_start = now - timedelta(minutes=window_minutes)
        
        while self.submissions[ip_address] and self.submissions[ip_address][0] < window_start:
            self.submissions[ip_address].popleft()
        
        recent_count = len(self.submissions[ip_address])
        if recent_count >= max_attempts:
            return True, f"提交过于频繁，请{window_minutes}分钟后再试"
        return False, ""
    
    def record_submission(self, ip_address):
        """记录提交"""
        self.submissions[ip_address].append(datetime.now())

rate_limiter = SimpleRateLimiter()





@app.before_request
def generate_csp_nonce():
    """为每个请求生成唯一的CSP nonce"""
    g.csp_nonce = secrets.token_urlsafe(32)

# 添加安全HTTP响应头和缓存控制
@app.after_request
def add_security_headers(response):
    """为所有响应添加安全HTTP头和缓存控制"""
    # 防止点击劫持
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    # 防止MIME类型嗅探
    response.headers['X-Content-Type-Options'] = 'nosniff'
    # 禁用已弃用的X-XSS-Protection（现代浏览器使用CSP，该头在旧浏览器中可能导致安全问题）
    response.headers['X-XSS-Protection'] = '0'
    # 内容安全策略 - 使用nonce代替unsafe-inline用于脚本，更安全
    # 样式保持unsafe-inline（因为style属性无法使用nonce）
    # 允许HTTPS来源的图片和媒体（管理员通过Markdown添加的资源）
    nonce = getattr(g, 'csp_nonce', None)
    if nonce:
        # 使用nonce保护脚本
        script_src = f"'self' 'nonce-{nonce}'"
    else:
        # 如果nonce不可用，回退到unsafe-inline（不应发生）
        script_src = "'self' 'unsafe-inline'"
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        f"script-src {script_src}; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: https:; "
        "media-src 'self' https:; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "frame-ancestors 'self';"
    )
    
    # 根据请求路径设置Cache-Control
    request_path = getattr(request, 'endpoint', '')
    
    # 静态资源 - 长期缓存
    if request.path.startswith('/static/'):
        if request.path.endswith(('.js', '.css', '.woff', '.woff2', '.ttf', '.eot')):
            response.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
        elif request.path.endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.ico')):
            response.headers['Cache-Control'] = 'public, max-age=86400'
        else:
            response.headers['Cache-Control'] = 'public, max-age=3600'
    
    # API接口缓存策略
    elif request.path.startswith('/api/'):
        if request.path == '/api/travellings/all':
            # Travellings代理接口 - 中期缓存
            response.headers['Cache-Control'] = 'public, max-age=3600, s-maxage=7200'
        else:
            # 其他API接口 - 不缓存
            response.headers['Cache-Control'] = 'private, no-cache, no-store, must-revalidate'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
    
    # 页面缓存策略
    else:
        if request.endpoint == 'index':
            # 首页 - 短期缓存，允许stale-while-revalidate
            response.headers['Cache-Control'] = 'public, max-age=300, s-maxage=600, stale-while-revalidate=30'
        elif request.endpoint == 'puzzle':
            # 答题页面 - 中期缓存
            response.headers['Cache-Control'] = 'public, max-age=600, s-maxage=1800, stale-while-revalidate=60'
        elif request.endpoint == 'admin':
            # 管理页面 - 不缓存
            response.headers['Cache-Control'] = 'private, no-cache, no-store, must-revalidate'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
            # 添加Vary头，基于Cookie差异化缓存
            response.headers['Vary'] = 'Cookie'
        else:
            # 其他页面 - 默认短期缓存
            response.headers['Cache-Control'] = 'public, max-age=300'
    
    return response

@app.context_processor
def inject_csp_nonce():
    """注入CSP nonce到模板上下文"""
    current_user = get_current_user()
    # 调试模板上下文
    if current_user:
        print(f"模板上下文中的用户: {current_user.username}, is_authenticated: {current_user.is_authenticated}")
    else:
        print("模板上下文中没有用户")
    
    return {
        'csp_nonce': getattr(g, 'csp_nonce', ''), 
        'csrf_token': generate_csrf_token,
        'current_user': current_user
    }

def get_current_user():
    """获取当前登录用户"""
    if session.get('user_logged_in') and session.get('user_id'):
        user_id = session.get('user_id')
        user = db.session.get(User, user_id)
        # 调试信息
        if user:
            print(f"当前用户: {user.username}, ID: {user.id}, 积分: {user.total_score}")
        else:
            print(f"用户ID {user_id} 不存在")
        return user
    return None

# 加载网站配置
def load_site_config():
    """加载网站配置"""
    config_path = 'site_config.json'
    default_config = {
        'site_name': '新年庆祝网站',
        'menu_items': [
            {'name': '留言板', 'url': '/', 'type': 'route'},
            {'name': '答题闯关', 'url': '/blank', 'type': 'route'},
            {'name': '🎆 放烟花', 'url': '#', 'type': 'button', 'class': 'fireworks-btn'}
        ],
        'footer_text': '祝大家新年快乐！'
    }
    
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载配置文件失败，使用默认配置: {e}")
            return default_config
    else:
        # 创建默认配置文件
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(default_config, f, ensure_ascii=False, indent=2)
        return default_config

site_config = load_site_config()

@app.template_filter('datetime')
def datetime_filter(value):
    """日期时间格式化过滤器"""
    if isinstance(value, str):
        return value
    return value.strftime('%Y-%m-%d %H:%M')

@app.template_filter('nl2br')
def nl2br_filter(value):
    """将换行符转换为HTML的<br>标签，同时防止XSS"""
    if value is None:
        return ''
    # 先对内容进行HTML转义，防止XSS攻击
    escaped_value = escape(value)
    # 然后将换行符替换为<br>标签
    result = str(escaped_value).replace('\n', '<br>')
    return Markup(result)


# 允许的安全HTML标签和属性（用于Markdown渲染）
ALLOWED_TAGS = [
    'p', 'br', 'strong', 'em', 'u', 's', 'del', 'ins',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'ul', 'ol', 'li', 'blockquote', 'code', 'pre',
    'a', 'img', 'hr', 'table', 'thead', 'tbody', 'tr', 'th', 'td',
    'sup', 'sub', 'abbr', 'dl', 'dt', 'dd'
]
ALLOWED_ATTRIBUTES = {
    'a': ['href', 'title', 'rel', 'target'],
    'img': ['src', 'alt', 'title', 'width', 'height'],
    'abbr': ['title'],
    '*': ['class']
}

def add_link_attributes(attrs, new=False):
    """为外部链接添加安全属性"""
    href = attrs.get((None, 'href'), '')
    if href.startswith('http'):
        attrs[(None, 'rel')] = 'noopener noreferrer'
        attrs[(None, 'target')] = '_blank'
    return attrs

@app.template_filter('markdown')
def markdown_filter(value):
    """将Markdown转换成HTML，同时防止XSS"""
    if not value:
        return ''
    # 先将Markdown转换为HTML
    html = md(value, extensions=['extra'])
    # 使用bleach清理HTML，只允许安全的标签和属性
    clean_html = bleach.clean(
        html, 
        tags=ALLOWED_TAGS, 
        attributes=ALLOWED_ATTRIBUTES,
        strip=True
    )
    # 为链接添加安全属性
    clean_html = bleach.linkify(clean_html, callbacks=[add_link_attributes])
    return Markup(clean_html)

def init_db():
    """初始化数据库"""
    with app.app_context():
        db.create_all()
        
        # 自动迁移：检查并添加缺失的字段
        try:
            inspector = db.inspect(db.engine)
            
            # 检查 quiz_questions 表
            quiz_columns = [col['name'] for col in inspector.get_columns('quiz_questions')]
            
            if 'author' not in quiz_columns:
                if db.engine.name == 'sqlite':
                    db.session.execute(db.text("ALTER TABLE quiz_questions ADD COLUMN author VARCHAR(100) NULL"))
                elif db.engine.name in ('mysql', 'mariadb'):
                    db.session.execute(db.text("ALTER TABLE quiz_questions ADD COLUMN author VARCHAR(100) NULL COMMENT '出题人'"))
                else:
                    db.session.execute(db.text("ALTER TABLE quiz_questions ADD COLUMN author VARCHAR(100) NULL"))
                print("数据库已添加字段 quiz_questions.author")
            
            if 'score' not in quiz_columns:
                if db.engine.name == 'sqlite':
                    db.session.execute(db.text("ALTER TABLE quiz_questions ADD COLUMN score INTEGER DEFAULT 5 NOT NULL"))
                elif db.engine.name in ('mysql', 'mariadb'):
                    db.session.execute(db.text("ALTER TABLE quiz_questions ADD COLUMN score INTEGER DEFAULT 5 NOT NULL COMMENT '题目分值'"))
                else:
                    db.session.execute(db.text("ALTER TABLE quiz_questions ADD COLUMN score INTEGER DEFAULT 5 NOT NULL"))
                print("数据库已添加字段 quiz_questions.score")
            
            if 'is_hidden' not in quiz_columns:
                if db.engine.name == 'sqlite':
                    db.session.execute(db.text("ALTER TABLE quiz_questions ADD COLUMN is_hidden BOOLEAN DEFAULT 0 NOT NULL"))
                elif db.engine.name in ('mysql', 'mariadb'):
                    db.session.execute(db.text("ALTER TABLE quiz_questions ADD COLUMN is_hidden BOOLEAN DEFAULT 0 NOT NULL COMMENT '是否隐藏'"))
                else:
                    db.session.execute(db.text("ALTER TABLE quiz_questions ADD COLUMN is_hidden BOOLEAN DEFAULT 0 NOT NULL"))
                print("数据库已添加字段 quiz_questions.is_hidden")
                
            # 检查 users 表
            if inspector.has_table('users'):
                user_columns = [col['name'] for col in inspector.get_columns('users')]
                
                if 'total_score' not in user_columns:
                    if db.engine.name == 'sqlite':
                        db.session.execute(db.text("ALTER TABLE users ADD COLUMN total_score INTEGER DEFAULT 0 NOT NULL"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(db.text("ALTER TABLE users ADD COLUMN total_score INTEGER DEFAULT 0 NOT NULL COMMENT '总积分'"))
                    else:
                        db.session.execute(db.text("ALTER TABLE users ADD COLUMN total_score INTEGER DEFAULT 0 NOT NULL"))
                    print("数据库已添加字段 users.total_score")
                
                if 'is_verified' not in user_columns:
                    if db.engine.name == 'sqlite':
                        db.session.execute(db.text("ALTER TABLE users ADD COLUMN is_verified BOOLEAN DEFAULT 0 NOT NULL"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(db.text("ALTER TABLE users ADD COLUMN is_verified BOOLEAN DEFAULT 0 NOT NULL COMMENT '邮箱是否已验证'"))
                    else:
                        db.session.execute(db.text("ALTER TABLE users ADD COLUMN is_verified BOOLEAN DEFAULT 0 NOT NULL"))
                    print("数据库已添加字段 users.is_verified")
                
                if 'last_login' not in user_columns:
                    if db.engine.name == 'sqlite':
                        db.session.execute(db.text("ALTER TABLE users ADD COLUMN last_login DATETIME NULL"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(db.text("ALTER TABLE users ADD COLUMN last_login DATETIME NULL COMMENT '最后登录时间'"))
                    else:
                        db.session.execute(db.text("ALTER TABLE users ADD COLUMN last_login DATETIME NULL"))
                    print("数据库已添加字段 users.last_login")
            
            # 检查 messages 表
            if inspector.has_table('messages'):
                message_columns = [col['name'] for col in inspector.get_columns('messages')]
                
                if 'updated_at' not in message_columns:
                    if db.engine.name == 'sqlite':
                        db.session.execute(db.text("ALTER TABLE messages ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP"))
                    elif db.engine.name in ('mysql', 'mariadb'):
                        db.session.execute(db.text("ALTER TABLE messages ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'"))
                    else:
                        db.session.execute(db.text("ALTER TABLE messages ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP"))
                    print("数据库已添加字段 messages.updated_at")
            
            db.session.commit()
                
        except Exception as e:
            db.session.rollback()
            print(f"检查/添加数据库字段失败：{e}")
            
        # 创建默认管理员账户（如果不存在）
        if not Admin.query.filter_by(username='admin').first():
            admin = Admin(
                username='admin',
                password=generate_password_hash('admin123')
            )
            db.session.add(admin)
            db.session.commit()
            print("默认管理员账户创建成功：用户名 admin，密码 admin123")
        
        print("数据库初始化完成")

@app.context_processor
def inject_year():
    """注入当前年份和网站配置到模板"""
    from datetime import datetime, timezone, timedelta
    
    # 东八区时区
    CHINA_TZ = timezone(timedelta(hours=8))
    
    return {
        'current_year': datetime.now(CHINA_TZ).year,
        'site_config': site_config,
        'site_name': site_config.get('site_name', '新年庆祝网站'),
        'menu_items': site_config.get('menu_items', []),
        'footer_text': site_config.get('footer_text', '祝大家新年快乐！')
    }

def require_csrf_token(f):
    """CSRF令牌验证装饰器 - CDN和代理环境增强版"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 检查CSRF是否启用
        if not ENABLE_CSRF:
            return f(*args, **kwargs)
            
        if request.method == 'POST':
            token = request.form.get('csrf_token')
            
            # 在CDN/代理环境下更宽松的验证
            if not token:
                # 检查是否为AJAX请求
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    # AJAX请求如果没有CSRF token，检查Referer
                    referer = request.headers.get('Referer')
                    if referer:
                        # 验证Referer是否为同源
                        from urllib.parse import urlparse
                        host = request.headers.get('Host', '').split(':')[0]
                        referer_host = urlparse(referer).netloc.split(':')[0]
                        if host and referer_host and host == referer_host:
                            return f(*args, **kwargs)
                
                # 非AJAX或同源检查失败，才验证CSRF token
                if not token or not validate_csrf_token(token):
                    flash('安全验证失败，请重试', 'error')
                    return redirect(request.url or url_for('index'))
            
            elif not validate_csrf_token(token):
                # 有token但验证失败
                flash('安全验证失败，请重试', 'error')
                return redirect(request.url or url_for('index'))
                
        return f(*args, **kwargs)
    return decorated_function

def clean_input(data):
    """清理输入，防止XSS攻击"""
    if data is None:
        return ''
    return re.sub(r'<[^>]+>', '', data.strip())

def is_valid_url(url):
    """验证URL格式"""
    if not url or url.strip() == '':
        return True  # 网址是可选的
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return url_pattern.match(url) is not None

def add_cache_clear_headers(response, cache_tags=None):
    """添加缓存清除相关的头部信息"""
    if cache_tags:
        response.headers['Cache-Tag'] = ','.join(cache_tags)
    return response

@app.route('/', methods=['GET', 'POST'])
@require_csrf_token
def index():
    """首页 - 留言板"""
    error = None
    success = None
    
    # 获取flash消息
    messages_flash = get_flashed_messages(with_categories=True)
    for category, message in messages_flash:
        if category == 'error':
            error = message
        elif category == 'success':
            success = message
    
    # 处理留言提交
    if request.method == 'POST':
        nickname = clean_input(request.form.get('nickname', ''))
        website = clean_input(request.form.get('website', ''))
        content = clean_input(request.form.get('content', ''))
        
        # 验证输入
        if not nickname:
            error = '请输入昵称'
        elif not content:
            error = '请输入留言内容'
        elif len(nickname) > 100:
            error = '昵称过长'
        elif len(content) > 2000:
            error = '留言内容过长'
        elif not is_valid_url(website):
            error = '网址格式不正确'
        else:
            try:
                ip = get_client_ip()
                
                # 先尝试直接写入MySQL，如果失败则写入SQLite队列（削峰）
                try:
                    message = Message(
                        nickname=nickname,
                        website=website if website else None,
                        content=content,
                        ip_address=ip,
                        status=0  # 待审核
                    )
                    db.session.add(message)
                    db.session.commit()
                    flash('留言提交成功！等待审核通过后即可显示。', 'success')
                    return redirect(url_for('index'))
                except Exception as mysql_error:
                    # MySQL写入失败，使用SQLite队列削峰
                    db.session.rollback()
                    cache_queue.add_message(
                        nickname=nickname,
                        website=website if website else None,
                        content=content,
                        ip_address=ip,
                        status=0
                    )
                    flash('留言已提交，系统正在处理中。', 'success')
                    return redirect(url_for('index'))
                    
            except Exception as e:
                error = '提交失败，请稍后再试。'
    
    # 分页参数
    page = request.args.get('page', 1, type=int)
    per_page = 10  # 每页显示10条留言
    
    # 获取已通过的留言
    messages_query = Message.query.filter_by(status=1).order_by(Message.created_at.desc())
    pagination = messages_query.paginate(page=page, per_page=per_page, error_out=False)
    messages = pagination.items
    
    return render_template('index.html', 
                         error=error, 
                         success=success, 
                         messages=messages,
                         pagination=pagination,
                         page_title='留言板')

@app.route('/admin', methods=['GET', 'POST'])
@require_csrf_token
def admin():
    """管理后台"""
    error = None
    success = None
    
    # 获取flash消息
    messages_flash = get_flashed_messages(with_categories=True)
    for category, message in messages_flash:
        if category == 'error':
            error = message
        elif category == 'success':
            success = message
    
    # 处理登录
    if request.method == 'POST' and 'login' in request.form:
        username = clean_input(request.form.get('username', ''))
        password = request.form.get('password', '')
        
        admin_user = Admin.query.filter_by(username=username).first()
        if admin_user and check_password_hash(admin_user.password, password):
            session['admin_logged_in'] = True
            session['admin_id'] = admin_user.id
            session['admin_username'] = admin_user.username
            flash('登录成功！', 'success')
            return redirect(url_for('admin'))
        else:
            error = '用户名或密码错误'
    
    # 检查是否已登录
    logged_in = session.get('admin_logged_in', False)
    
    # 处理留言及题库操作
    if logged_in and request.method == 'POST':
        admin_user = db.session.get(Admin, session.get('admin_id'))
        if 'approve' in request.form:
            msg_id = int(request.form.get('id', 0))
            try:
                message = Message.query.get_or_404(msg_id)
                message.status = 1
                db.session.commit()
                
                # 检查是否为AJAX请求
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': True, 'message': '留言已通过审核'})
                else:
                    flash('留言已通过审核', 'success')
                    return redirect(url_for('admin'))
            except Exception:
                error = '操作失败'
                db.session.rollback()
                
                # AJAX请求返回错误
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': False, 'message': '操作失败'})
        elif 'delete' in request.form:
            msg_id = int(request.form.get('id', 0))
            try:
                message = Message.query.get_or_404(msg_id)
                db.session.delete(message)
                db.session.commit()
                
                # 检查是否为AJAX请求
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': True, 'message': '留言已删除'})
                else:
                    flash('留言已删除', 'success')
                    return redirect(url_for('admin'))
            except Exception:
                error = '操作失败'
                db.session.rollback()
                
                # AJAX请求返回错误
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': False, 'message': '操作失败'})
        elif 'update_account' in request.form:
            current_password = request.form.get('current_password', '')
            new_username = request.form.get('new_username', '').strip()
            new_password = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')

            if not admin_user or not check_password_hash(admin_user.password, current_password):
                error = '当前密码不正确'
            else:
                updated = False
                if new_username and new_username != admin_user.username:
                    if Admin.query.filter_by(username=new_username).first():
                        error = '新用户名已存在'
                    else:
                        admin_user.username = new_username
                        session['admin_username'] = new_username
                        updated = True
                if new_password:
                    if len(new_password) < 6:
                        error = '新密码至少6位'
                    elif new_password != confirm_password:
                        error = '两次输入的密码不一致'
                    else:
                        admin_user.password = generate_password_hash(new_password)
                        updated = True
                if not error:
                    if updated:
                        try:
                            db.session.commit()
                            flash('账户信息已更新', 'success')
                            return redirect(url_for('admin'))
                        except Exception:
                            error = '更新失败，请稍后再试'
                            db.session.rollback()
                    else:
                        error = '请填写需要更新的内容'
        elif 'add_admin' in request.form:
            new_username = request.form.get('username', '').strip()
            new_password = request.form.get('password', '')
            confirm_password = request.form.get('confirm_password', '')
            if not new_username or not new_password:
                error = '用户名和密码均不能为空'
            elif len(new_password) < 6:
                error = '密码至少6位'
            elif new_password != confirm_password:
                error = '两次输入的密码不一致'
            elif Admin.query.filter_by(username=new_username).first():
                error = '该用户名已存在'
            else:
                try:
                    new_admin = Admin(username=new_username, password=generate_password_hash(new_password))
                    db.session.add(new_admin)
                    db.session.commit()
                    flash('管理员创建成功', 'success')
                    return redirect(url_for('admin'))
                except Exception:
                    error = '创建管理员失败，请稍后再试'
                    db.session.rollback()
        elif 'reset_admin_password' in request.form:
            target_admin_id = int(request.form.get('admin_id', 0))
            new_password = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')
            if len(new_password) < 6:
                error = '新密码至少6位'
            elif new_password != confirm_password:
                error = '两次输入的密码不一致'
            else:
                target_admin = db.session.get(Admin, target_admin_id)
                if not target_admin:
                    error = '管理员不存在'
                else:
                    try:
                        target_admin.password = generate_password_hash(new_password)
                        db.session.commit()
                        if target_admin.id == session.get('admin_id'):
                            flash('密码已重置，请留意新的登录信息。', 'success')
                        else:
                            flash(f'已重置管理员 {target_admin.username} 的密码', 'success')
                        return redirect(url_for('admin'))
                    except Exception:
                        error = '重置密码失败，请稍后再试'
                        db.session.rollback()
        elif 'create_question' in request.form:
            title = request.form.get('title', '').strip()
            prompt = request.form.get('prompt', '').strip()
            answer = request.form.get('answer', '').strip()
            author = request.form.get('author', '').strip()
            success_text = request.form.get('success_text', '').strip()
            score = request.form.get('score', '5').strip()
            if not title or not prompt or not answer or not success_text:
                error = '题目所有字段均不能为空'
            elif not score or not score.isdigit() or int(score) < 1 or int(score) > 100:
                error = '题目分值必须是1-100之间的整数'
            else:
                try:
                    question = QuizQuestion(
                        title=title,
                        prompt=prompt,
                        answer=answer,
                        author=author or None,
                        success_text=success_text,
                        score=int(score)
                    )
                    db.session.add(question)
                    db.session.commit()
                    flash('题目创建成功', 'success')
                    return redirect(url_for('admin'))
                except Exception:
                    error = '创建题目失败，请稍后再试'
                    db.session.rollback()
        elif 'update_question' in request.form:
            question_id = int(request.form.get('question_id', 0))
            title = request.form.get('title', '').strip()
            prompt = request.form.get('prompt', '').strip()
            answer = request.form.get('answer', '').strip()
            author = request.form.get('author', '').strip()
            success_text = request.form.get('success_text', '').strip()
            score = request.form.get('score', '5').strip()
            question = db.session.get(QuizQuestion, question_id)
            if not question:
                error = '题目不存在'
            elif not title or not prompt or not answer or not success_text:
                error = '题目所有字段均不能为空'
            elif not score or not score.isdigit() or int(score) < 1 or int(score) > 100:
                error = '题目分值必须是1-100之间的整数'
            else:
                try:
                    question.title = title
                    question.prompt = prompt
                    question.answer = answer
                    question.author = author or None
                    question.success_text = success_text
                    question.score = int(score)
                    db.session.commit()
                    flash('题目已更新', 'success')
                    return redirect(url_for('admin'))
                except Exception:
                    error = '更新题目失败，请稍后再试'
                    db.session.rollback()
        elif 'toggle_question' in request.form:
            question_id = int(request.form.get('question_id', 0))
            question = db.session.get(QuizQuestion, question_id)
            if not question:
                error = '题目不存在'
            else:
                try:
                    question.is_hidden = not question.is_hidden
                    db.session.commit()
                    state_text = '已隐藏' if question.is_hidden else '已取消隐藏'
                    flash(f'题目{state_text}', 'success')
                    return redirect(url_for('admin'))
                except Exception:
                    error = '更新题目状态失败'
                    db.session.rollback()
        elif 'delete_question' in request.form:
            question_id = int(request.form.get('question_id', 0))
            question = db.session.get(QuizQuestion, question_id)
            if not question:
                error = '题目不存在'
            else:
                try:
                    db.session.delete(question)
                    db.session.commit()
                    flash('题目已删除', 'success')
                    return redirect(url_for('admin'))
                except Exception:
                    error = '删除题目失败'
                    db.session.rollback()
        elif 'refresh_cache' in request.form:
            try:
                # 清理过期缓存
                deleted = cache_queue.cleanup_expired_cache()
                flash(f'已清理 {deleted} 条过期缓存数据', 'success')
                return redirect(url_for('admin'))
            except Exception as e:
                error = f'清理缓存失败：{str(e)}'
    
    # 获取筛选条件
    filter_type = request.args.get('filter', 'all')
    
    # 分页参数
    page = request.args.get('page', 1, type=int)
    per_page = 20  # 每页显示20条留言
    
    # 获取留言列表（删除状态不再显示）
    if filter_type == 'pending':
        messages_query = Message.query.filter_by(status=0).order_by(Message.created_at.desc())
    elif filter_type == 'approved':
        messages_query = Message.query.filter_by(status=1).order_by(Message.created_at.desc())
    elif filter_type == 'deleted':
        messages_query = None  # 已改为物理删除，不再显示
    else:
        # 全部只显示待审核和已通过的
        messages_query = Message.query.filter(Message.status.in_([0, 1])).order_by(Message.created_at.desc())
    
    if messages_query:
        paginated_messages = messages_query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        all_messages = paginated_messages.items
        pagination = paginated_messages
    else:
        all_messages = []
        pagination = None
    
    # 统计信息（删除状态不再统计）
    stats = {
        'pending': Message.query.filter_by(status=0).count(),
        'approved': Message.query.filter_by(status=1).count(),
        'deleted': 0,  # 已改为物理删除，不再统计
        'total': Message.query.count()
    }
    
    quiz_questions = QuizQuestion.query.order_by(QuizQuestion.created_at.desc()).all() if logged_in else []
    admins = Admin.query.order_by(Admin.created_at.asc()).all() if logged_in else []

    return render_template('admin.html',
                         logged_in=logged_in,
                         error=error,
                         success=success,
                         all_messages=all_messages,
                         pagination=pagination,
                         stats=stats,
                         filter_type=filter_type,
                         quiz_questions=quiz_questions,
                         admins=admins,
                         page_title='管理后台')

@app.route('/logout')
def logout():
    """用户登出"""
    session.clear()
    flash('已成功退出', 'success')
    return redirect(url_for('index'))

@app.route('/register', methods=['GET', 'POST'])
@require_csrf_token
def register():
    """用户注册"""
    error = None
    success = None
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        verification_code = request.form.get('verification_code', '').strip()
        
        # 验证输入
        if not username:
            error = '请输入用户名'
        elif not email:
            error = '请输入邮箱地址'
        elif not password:
            error = '请输入密码'
        elif not confirm_password:
            error = '请确认密码'
        elif not verification_code:
            error = '请输入邮箱验证码'
        elif len(username) < 3 or len(username) > 20:
            error = '用户名长度必须在3-20位之间'
        elif not re.match(r'^[a-zA-Z0-9_]+$', username):
            error = '用户名只能包含字母、数字和下划线'
        elif not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
            error = '邮箱格式不正确'
        elif len(password) < 6:
            error = '密码至少6位'
        elif password != confirm_password:
            error = '两次输入的密码不一致'
        else:
            try:
                # 检查用户名和邮箱是否已存在
                if User.query.filter_by(username=username).first():
                    error = '用户名已存在'
                elif User.query.filter_by(email=email).first():
                    error = '邮箱已被注册'
                else:
                    # 验证邮箱验证码
                    verification = EmailVerification.query.filter_by(
                        email=email, 
                        code=verification_code, 
                        purpose='register',
                        used=False
                    ).filter(EmailVerification.expires_at > datetime.now(CHINA_TZ)).first()
                    
                    if not verification:
                        error = '验证码不正确或已过期'
                    else:
                        # 创建用户
                        user = User(
                            username=username,
                            email=email,
                            password=generate_password_hash(password),
                            is_verified=True
                        )
                        
                        # 标记验证码已使用
                        verification.used = True
                        
                        db.session.add(user)
                        db.session.commit()
                        
                        success = '注册成功！请登录'
                        flash('注册成功！请登录', 'success')
                        return redirect(url_for('user_login'))
                        
            except Exception as e:
                db.session.rollback()
                error = '注册失败，请稍后再试'
    
    # 保存用户输入的数据用于回显
    form_data = {
        'username': request.form.get('username', '').strip() if request.method == 'POST' else '',
        'email': request.form.get('email', '').strip() if request.method == 'POST' else '',
        'password': request.form.get('password', '') if request.method == 'POST' else '',
        'confirm_password': request.form.get('confirm_password', '') if request.method == 'POST' else '',
        'verification_code': request.form.get('verification_code', '').strip() if request.method == 'POST' else ''
    } if error else {}
    
    return render_template('register.html', error=error, success=success, page_title='用户注册', form_data=form_data)

@app.route('/login', methods=['GET', 'POST'])
@require_csrf_token
def user_login():
    """用户登录"""
    error = None
    success = None
    
    if request.method == 'POST':
        login_type = request.form.get('login_type', 'password')
        
        if login_type == 'password':
            # 密码登录
            identifier = request.form.get('identifier', '').strip()
            password = request.form.get('password', '')
            
            if not identifier or not password:
                error = '请输入用户名/邮箱和密码'
            else:
                # 尝试用用户名登录
                user = User.query.filter_by(username=identifier).first()
                if not user:
                    # 尝试用邮箱登录
                    user = User.query.filter_by(email=identifier).first()
                
                if user and check_password_hash(user.password, password):
                    # 登录成功
                    session['user_logged_in'] = True
                    session['user_id'] = user.id
                    session['username'] = user.username
                    session['email'] = user.email
                    
                    # 更新最后登录时间
                    user.last_login = datetime.now(CHINA_TZ)
                    db.session.commit()
                    
                    flash(f'欢迎回来，{user.username}！', 'success')
                    return redirect(url_for('puzzle'))
                else:
                    error = '用户名/邮箱或密码错误'
        
        elif login_type == 'code':
            # 验证码登录
            email = request.form.get('email', '').strip()
            verification_code = request.form.get('verification_code', '').strip()
            
            if not email or not verification_code:
                error = '请输入邮箱和验证码'
            elif not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
                error = '邮箱格式不正确'
            else:
                # 验证邮箱验证码
                verification = EmailVerification.query.filter_by(
                    email=email, 
                    code=verification_code, 
                    purpose='login',
                    used=False
                ).filter(EmailVerification.expires_at > datetime.now(CHINA_TZ)).first()
                
                if not verification:
                    error = '验证码不正确或已过期'
                else:
                    # 查找用户
                    user = User.query.filter_by(email=email).first()
                    if not user:
                        error = '该邮箱尚未注册'
                    else:
                        # 标记验证码已使用
                        verification.used = True
                        
                        # 更新最后登录时间
                        user.last_login = datetime.now(CHINA_TZ)
                        db.session.commit()
                        
                        # 登录成功
                        session['user_logged_in'] = True
                        session['user_id'] = user.id
                        session['username'] = user.username
                        session['email'] = user.email
                        
                        flash(f'欢迎回来，{user.username}！', 'success')
                        return redirect(url_for('puzzle'))
    
    # 保存用户输入的数据用于回显
    form_data = {
        'identifier': request.form.get('identifier', '').strip() if request.method == 'POST' else '',
        'password': request.form.get('password', '') if request.method == 'POST' else '',
        'email': request.form.get('email', '').strip() if request.method == 'POST' else '',
        'verification_code': request.form.get('verification_code', '').strip() if request.method == 'POST' else '',
        'login_type': request.form.get('login_type', 'password') if request.method == 'POST' else 'password'
    } if error else {}
    
    return render_template('login.html', error=error, success=success, page_title='用户登录', form_data=form_data)

@app.route('/api/send_verification_code', methods=['POST'])
def send_verification_code():
    """发送验证码API"""
    # 检查CSRF是否启用
    if not ENABLE_CSRF:
        # CSRF保护已禁用，跳过验证
        pass
    else:
        # 验证CSRF token
        token = request.form.get('csrf_token')
        if not token:
            # 检查是否为AJAX请求且Referer同源
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                referer = request.headers.get('Referer')
                if referer:
                    from urllib.parse import urlparse
                    host = request.headers.get('Host', '').split(':')[0]
                    referer_host = urlparse(referer).netloc.split(':')[0]
                    if host and referer_host and host == referer_host:
                        pass  # 同源AJAX请求，允许
                    else:
                        return jsonify({'success': False, 'message': '请求来源验证失败'})
                else:
                    return jsonify({'success': False, 'message': '安全验证失败'})
            else:
                return jsonify({'success': False, 'message': '安全验证失败'})
        elif not validate_csrf_token(token):
            return jsonify({'success': False, 'message': '安全验证失败'})
    
    email = request.form.get('email', '').strip()
    purpose = request.form.get('purpose', 'register')
    
    if not email or not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
        return jsonify({'success': False, 'message': '邮箱格式不正确'})
    
    if purpose not in ['register', 'login']:
        return jsonify({'success': False, 'message': '无效的请求类型'})
    
    try:
        # 清理过期验证码
        clean_expired_verifications()
        
        # 检查发送频率（1分钟内只能发送一次）
        recent = EmailVerification.query.filter_by(email=email, purpose=purpose).filter(
            EmailVerification.created_at > datetime.now(CHINA_TZ) - timedelta(minutes=1)
        ).first()
        
        if recent:
            return jsonify({'success': False, 'message': '发送过于频繁，请1分钟后再试'})
        
        # 对于注册，检查邮箱是否已存在
        if purpose == 'register':
            if User.query.filter_by(email=email).first():
                return jsonify({'success': False, 'message': '该邮箱已被注册'})
        
        # 对于登录，检查邮箱是否存在
        if purpose == 'login':
            if not User.query.filter_by(email=email).first():
                return jsonify({'success': False, 'message': '该邮箱尚未注册'})
        
        # 生成验证码
        code = generate_verification_code()
        expires_at = datetime.now(CHINA_TZ) + timedelta(minutes=10 if purpose == 'register' else 5)
        
        # 保存验证码
        verification = EmailVerification(
            email=email,
            code=code,
            purpose=purpose,
            expires_at=expires_at
        )
        db.session.add(verification)
        db.session.commit()
        
        # 发送邮件
        if send_verification_email(email, code, purpose):
            return jsonify({'success': True, 'message': '验证码已发送'})
        else:
            return jsonify({'success': False, 'message': '邮件发送失败，请稍后重试'})
            
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': '发送失败，请稍后重试'})

@app.route('/leaderboard')
def leaderboard():
    """排行榜页面"""
    page = request.args.get('page', 1, type=int)
    per_page = 20  # 每页显示20个用户
    
    # 只显示有积分的用户，按积分降序排列
    pagination = User.query.filter(User.total_score > 0).order_by(
        User.total_score.desc(), 
        User.created_at.asc()  # 积分相同时按注册时间排序
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    users = pagination.items
    
    # 统计信息
    total_users = User.query.count()
    total_score = db.session.query(db.func.sum(User.total_score)).scalar() or 0
    average_score = int(total_score / total_users) if total_users > 0 else 0
    top_score = User.query.order_by(User.total_score.desc()).first().total_score if User.query.first() else 0
    
    return render_template('leaderboard.html',
                         users=users,
                         pagination=pagination,
                         total_users=total_users,
                         total_score=total_score,
                         average_score=average_score,
                         top_score=top_score,
                         page_title='排行榜')

@app.route('/puzzle', methods=['GET', 'POST'])
@require_csrf_token
def puzzle():
    """答题页面"""
    questions = QuizQuestion.query.filter_by(is_hidden=False).order_by(QuizQuestion.created_at.asc()).all()
    feedback = {}
    answers = {}
    current_user = get_current_user()

    if request.method == 'POST':
        try:
            question_id = int(request.form.get('question_id', 0))
        except (TypeError, ValueError):
            question_id = 0
        user_answer = request.form.get('answer', '').strip()
        answers[question_id] = user_answer
        question = db.session.get(QuizQuestion, question_id)
        
        if not question or question.is_hidden:
            feedback[question_id] = {'status': 'error', 'message': '题目不存在或已被隐藏'}
        elif user_answer == question.answer.strip():
            feedback[question_id] = {'status': 'success', 'message': question.success_text}
            
            # 如果用户已登录，记录积分
            if current_user:
                try:
                    # 检查是否已经答过这道题
                    existing_score = UserScore.query.filter_by(
                        user_id=current_user.id, 
                        question_id=question.id
                    ).first()
                    
                    if not existing_score:
                        # 创建积分记录
                        user_score = UserScore(
                            user_id=current_user.id,
                            question_id=question.id,
                            score=question.score
                        )
                        db.session.add(user_score)
                        
                        # 先提交积分记录
                        db.session.commit()
                        print(f"积分记录已提交，用户ID: {current_user.id}, 题目ID: {question.id}, 积分: {question.score}")
                        
                        # 更新用户总积分 - 重新查询确保数据一致性
                        user_from_db = db.session.get(User, current_user.id)
                        user_from_db.total_score += question.score
                        db.session.commit()
                        print(f"用户总分更新，提交前: {current_user.total_score}, 提交后: {user_from_db.total_score}")
                        
                        # 刷新当前用户对象
                        current_user.total_score = user_from_db.total_score
                        
                        feedback[question_id]['message'] = f"{question.success_text} 获得积分：{question.score}pts"
                        print(f"用户 {current_user.username} 答对题目 {question.id}，获得积分 {question.score}，当前总分：{current_user.total_score}")
                    else:
                        feedback[question_id]['message'] = f"{question.success_text} （该题已获得过积分：{question.score}pts）"
                        
                except Exception as e:
                    db.session.rollback()
                    print(f"记录积分失败: {e}")
                    import traceback
                    traceback.print_exc()
                    feedback[question_id]['message'] = f"{question.success_text} （积分记录失败，但答题正确）"
        else:
            feedback[question_id] = {'status': 'error', 'message': '回答不正确，请检查题干提示后再试。'}

    return render_template('puzzle.html',
                         page_title='答题闯关',
                         questions=questions,
                         feedback=feedback,
                         answers=answers,
                         current_user=current_user)

@app.route('/api/submit_message', methods=['POST'])
def submit_message():
    """AJAX留言提交接口"""
    # 检查CSRF是否启用
    if not ENABLE_CSRF:
        # CSRF保护已禁用，跳过验证
        pass
    else:
        # 验证CSRF token
        token = request.form.get('csrf_token')
        if not token:
            # 检查是否为AJAX请求且Referer同源
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                referer = request.headers.get('Referer')
                if referer:
                    from urllib.parse import urlparse
                    host = request.headers.get('Host', '').split(':')[0]
                    referer_host = urlparse(referer).netloc.split(':')[0]
                    if host and referer_host and host == referer_host:
                        pass  # 同源AJAX请求，允许
                    else:
                        return jsonify({'success': False, 'message': '请求来源验证失败'})
                else:
                    return jsonify({'success': False, 'message': '安全验证失败'})
            else:
                return jsonify({'success': False, 'message': '安全验证失败'})
        elif not validate_csrf_token(token):
            return jsonify({'success': False, 'message': '安全验证失败，请重试'})
    
    ip = get_client_ip()
    
    # 基础验证
    nickname = clean_input(request.form.get('nickname', ''))
    website = clean_input(request.form.get('website', ''))
    content = clean_input(request.form.get('content', ''))
    
    # 输入验证
    if not nickname:
        return jsonify({'success': False, 'message': '请输入昵称'})
    elif not content:
        return jsonify({'success': False, 'message': '请输入留言内容'})
    elif len(nickname) > 100:
        return jsonify({'success': False, 'message': '昵称过长'})
    elif len(content) > 2000:
        return jsonify({'success': False, 'message': '留言内容过长'})
    elif len(content) < 5:
        return jsonify({'success': False, 'message': '留言内容过短，至少需要5个字符'})
    elif not is_valid_url(website):
        return jsonify({'success': False, 'message': '网址格式不正确'})
    
    # 简单的速率限制检查
    is_limited, limit_message = rate_limiter.is_rate_limited(ip)
    if is_limited:
        return jsonify({'success': False, 'message': limit_message})
    
    try:
        # 记录提交
        rate_limiter.record_submission(ip)
        
        # 先尝试直接写入MySQL，如果失败则写入SQLite队列（削峰）
        try:
            message = Message(
                nickname=nickname,
                website=website if website else None,
                content=content,
                ip_address=ip,
                status=0  # 待审核
            )
            db.session.add(message)
            db.session.commit()
            return jsonify({'success': True, 'message': '留言提交成功！等待审核通过后即可显示。'})
        except Exception as mysql_error:
            # MySQL写入失败，使用SQLite队列削峰
            db.session.rollback()
            cache_queue.add_message(
                nickname=nickname,
                website=website if website else None,
                content=content,
                ip_address=ip,
                status=0
            )
            return jsonify({'success': True, 'message': '留言已提交，系统正在处理中。'})
            
    except Exception as e:
        return jsonify({'success': False, 'message': '提交失败，请稍后再试。'})

@app.route('/api/submit_answer', methods=['POST'])
def submit_answer():
    """AJAX答题提交接口"""
    # 检查CSRF是否启用
    if not ENABLE_CSRF:
        # CSRF保护已禁用，跳过验证
        pass
    else:
        # 验证CSRF token
        token = request.form.get('csrf_token')
        if not token:
            # 检查是否为AJAX请求且Referer同源
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                referer = request.headers.get('Referer')
                if referer:
                    from urllib.parse import urlparse
                    host = request.headers.get('Host', '').split(':')[0]
                    referer_host = urlparse(referer).netloc.split(':')[0]
                    if host and referer_host and host == referer_host:
                        pass  # 同源AJAX请求，允许
                    else:
                        return jsonify({'success': False, 'message': '请求来源验证失败'})
                else:
                    return jsonify({'success': False, 'message': '安全验证失败'})
            else:
                return jsonify({'success': False, 'message': '安全验证失败'})
        elif not validate_csrf_token(token):
            return jsonify({'success': False, 'message': '安全验证失败，请重试'})
    
    try:
        question_id = int(request.form.get('question_id', 0))
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': '无效的题目ID'})
    
    user_answer = request.form.get('answer', '').strip()
    
    if not user_answer:
        return jsonify({'success': False, 'message': '请输入答案'})
    
    question = db.session.get(QuizQuestion, question_id)
    if not question or question.is_hidden:
        return jsonify({'success': False, 'message': '题目不存在或已被隐藏'})
    
    current_user = get_current_user()
    
    if user_answer == question.answer.strip():
        # 如果用户已登录，记录积分
        score_message = question.success_text
        if current_user:
            try:
                # 检查是否已经答过这道题
                existing_score = UserScore.query.filter_by(
                    user_id=current_user.id, 
                    question_id=question.id
                ).first()
                
                if not existing_score:
                    # 创建积分记录
                    user_score = UserScore(
                        user_id=current_user.id,
                        question_id=question.id,
                        score=question.score
                    )
                    db.session.add(user_score)
                    
                    # 更新用户总积分
                    user_from_db = db.session.get(User, current_user.id)
                    user_from_db.total_score += question.score
                    db.session.commit()
                    
                    # 刷新当前用户对象
                    current_user.total_score = user_from_db.total_score
                    
                    score_message = f"{question.success_text} 获得积分：{question.score}pts"
                    print(f"用户 {current_user.username} 答对题目 {question.id}，获得积分 {question.score}，当前总分：{current_user.total_score}")
                else:
                    score_message = f"{question.success_text} （该题已获得过积分：{question.score}pts）"
                    
            except Exception as e:
                db.session.rollback()
                print(f"记录积分失败: {e}")
                import traceback
                traceback.print_exc()
                score_message = f"{question.success_text} （积分记录失败，但答题正确）"
        
        return jsonify({
            'success': True, 
            'status': 'success', 
            'message': score_message,
            'score': current_user.total_score if current_user else 0
        })
    else:
        return jsonify({
            'success': True, 
            'status': 'error', 
            'message': '回答不正确，请检查题干提示后再试。',
            'score': current_user.total_score if current_user else 0
        })

@app.route('/api/edit_message', methods=['POST'])
def edit_message():
    """留言编辑接口 - 仅限提交后短时间内编辑"""
    # 检查CSRF是否启用
    if not ENABLE_CSRF:
        # CSRF保护已禁用，跳过验证
        pass
    else:
        # 验证CSRF token
        token = request.form.get('csrf_token')
        if not token:
            # 检查是否为AJAX请求且Referer同源
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                referer = request.headers.get('Referer')
                if referer:
                    from urllib.parse import urlparse
                    host = request.headers.get('Host', '').split(':')[0]
                    referer_host = urlparse(referer).netloc.split(':')[0]
                    if host and referer_host and host == referer_host:
                        pass  # 同源AJAX请求，允许
                    else:
                        return jsonify({'success': False, 'message': '请求来源验证失败'})
                else:
                    return jsonify({'success': False, 'message': '安全验证失败'})
            else:
                return jsonify({'success': False, 'message': '安全验证失败'})
        elif not validate_csrf_token(token):
            return jsonify({'success': False, 'message': '安全验证失败，请重试'})
    
    try:
        message_id = int(request.form.get('message_id', 0))
        new_content = clean_input(request.form.get('content', ''))
        ip_address = get_client_ip()
        
        # 验证输入
        if not message_id:
            return jsonify({'success': False, 'message': '无效的留言ID'})
        elif not new_content:
            return jsonify({'success': False, 'message': '内容不能为空'})
        elif len(new_content) > 2000:
            return jsonify({'success': False, 'message': '内容过长'})
        elif len(new_content) < 5:
            return jsonify({'success': False, 'message': '内容过短，至少需要5个字符'})
        
        # 查找留言
        message = db.session.get(Message, message_id)
        if not message:
            return jsonify({'success': False, 'message': '留言不存在'})
        
        # 验证IP地址匹配
        if message.ip_address != ip_address:
            return jsonify({'success': False, 'message': '无权限编辑此留言'})
        
        # 检查时间限制（提交后10分钟内可编辑）
        created_time = message.created_at
        if created_time.tzinfo is None:
            created_time = created_time.replace(tzinfo=datetime.timezone.utc)
        
        current_time = datetime.now(datetime.timezone.utc)
        time_diff = (current_time - created_time).total_seconds()
        
        if time_diff > 600:  # 10分钟
            return jsonify({'success': False, 'message': '留言提交时间过久，无法编辑'})
        
        # 简单的内容检查
        if len(set(new_content.replace(' ', ''))) < len(new_content) * 0.3:
            return jsonify({'success': False, 'message': '内容包含过多重复字符'})
        
        # 速率限制检查
        is_limited, limit_message = rate_limiter.is_rate_limited(ip_address)
        if is_limited:
            return jsonify({'success': False, 'message': limit_message})
        
        # 更新内容
        old_content = message.content
        message.content = new_content
        message.updated_at = current_time
        
        # 如果是已审核通过的留言，重新设为待审核
        if message.status == 1:
            message.status = 0
        
        db.session.commit()
        
        # 记录编辑操作
        rate_limiter.record_submission(ip_address)
        
        return jsonify({
            'success': True, 
            'message': '留言已更新，如果是已审核通过的留言需要重新审核。',
            'old_content': old_content,
            'new_content': new_content,
            'needs_review': message.status == 0
        })
        
    except ValueError:
        return jsonify({'success': False, 'message': '无效的参数'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': '更新失败，请稍后再试。'})

@app.route('/api/travellings/all')
def travellings_proxy():
    """代理开往API，并添加缓存"""
    
    # 首先尝试从缓存获取数据
    cached_data = cache_queue.get_travellings_cache()
    if cached_data:
        return jsonify(cached_data)
    
    try:
        response = requests.get('https://api.travellings.cn/all', timeout=10)
        response.raise_for_status()
        # 获取原始JSON数据
        result = response.json()
        
        # 缓存数据（默认24小时有效期）
        cache_queue.set_travellings_cache(result, hours=24)
        
        # 定期清理过期缓存
        cache_queue.cleanup_expired_cache()
        
        return jsonify(result)
    except requests.exceptions.RequestException as e:
        # 如果请求失败，返回错误信息
        return jsonify({
            'code': 500,
            'message': '获取数据失败',
            'data': []
        }), 500

def start_sync_thread():
    """启动后台同步线程"""
    def sync_worker():
        time.sleep(5)  # 等待应用启动
        from sync_queue import sync_queue_to_mysql
        sync_queue_to_mysql()
    
    sync_thread = threading.Thread(target=sync_worker, daemon=True)
    sync_thread.start()

if __name__ == '__main__':
    # 初始化数据库
    init_db()
    
    # 启动后台同步线程（削峰）
    start_sync_thread()
    
    app.run(debug=True, host='0.0.0.0', port=5000)

