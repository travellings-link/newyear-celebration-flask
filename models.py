"""
数据库模型
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone, timedelta
from flask import request

# 东八区时区
CHINA_TZ = timezone(timedelta(hours=8))

def now_china():
    """获取当前东八区时间"""
    return datetime.now(CHINA_TZ)

db = SQLAlchemy()


class Message(db.Model):
    """留言模型"""
    __tablename__ = 'messages'

    id = db.Column(db.Integer, primary_key=True)
    nickname = db.Column(db.String(100), nullable=False, comment='昵称')
    website = db.Column(db.String(255), nullable=True, comment='网址')
    content = db.Column(db.Text, nullable=False, comment='留言内容')
    status = db.Column(db.Integer, default=0, comment='状态：0-待审核，1-已通过，2-已删除')
    ip_address = db.Column(db.String(45), nullable=True, comment='IP地址')
    created_at = db.Column(db.DateTime, default=now_china, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=now_china, onupdate=now_china, comment='更新时间')

    def __repr__(self):
        return f'<Message {self.id}: {self.nickname}>'


class Admin(db.Model):
    """管理员模型"""
    __tablename__ = 'admins'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, comment='管理员用户名')
    password = db.Column(db.String(255), nullable=False, comment='管理员密码（加密）')
    created_at = db.Column(db.DateTime, default=now_china, comment='创建时间')

    def __repr__(self):
        return f'<Admin {self.username}>'


class QuizQuestion(db.Model):
    """答题题目"""
    __tablename__ = 'quiz_questions'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False, comment='题目标题')
    prompt = db.Column(db.Text, nullable=False, comment='题干（支持Markdown）')
    answer = db.Column(db.String(255), nullable=False, comment='标准答案')
    author = db.Column(db.String(100), nullable=True, comment='出题人')
    success_text = db.Column(db.Text, nullable=False, comment='答对后显示的内容')
    score = db.Column(db.Integer, default=5, nullable=False, comment='题目分值')
    is_hidden = db.Column(db.Boolean, default=False, nullable=False, comment='是否隐藏')
    created_at = db.Column(db.DateTime, default=now_china, comment='创建时间')
    updated_at = db.Column(db.DateTime, default=now_china, onupdate=now_china, comment='更新时间')

    def __repr__(self):
        return f'<QuizQuestion {self.id}: {self.title} ({self.score}pts)>'


class User(db.Model):
    """用户模型"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, comment='用户名')
    email = db.Column(db.String(120), unique=True, nullable=False, comment='邮箱')
    password = db.Column(db.String(255), nullable=False, comment='密码（加密）')
    is_verified = db.Column(db.Boolean, default=False, nullable=False, comment='邮箱是否已验证')
    total_score = db.Column(db.Integer, default=0, nullable=False, comment='总积分')
    created_at = db.Column(db.DateTime, default=now_china, comment='创建时间')
    last_login = db.Column(db.DateTime, nullable=True, comment='最后登录时间')

    def __repr__(self):
        return f'<User {self.username}>'
    
    @property
    def is_authenticated(self):
        """用户是否已认证"""
        return True
    
    def get_cravatar_url(self, size=80):
        """获取Cravatar头像URL"""
        import hashlib
        email_hash = hashlib.md5(self.email.lower().encode('utf-8')).hexdigest()
        return f'https://cravatar.cn/avatar/{email_hash}?s={size}&d=identicon'


class EmailVerification(db.Model):
    """邮箱验证码模型"""
    __tablename__ = 'email_verifications'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False, comment='邮箱地址')
    code = db.Column(db.String(6), nullable=False, comment='验证码')
    purpose = db.Column(db.String(20), nullable=False, comment='用途：register/login')
    created_at = db.Column(db.DateTime, default=now_china, comment='创建时间')
    used = db.Column(db.Boolean, default=False, nullable=False, comment='是否已使用')
    expires_at = db.Column(db.DateTime, nullable=False, comment='过期时间')

    def __repr__(self):
        return f'<EmailVerification {self.email}: {self.purpose}>'


class UserScore(db.Model):
    """用户答题记录模型"""
    __tablename__ = 'user_scores'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, comment='用户ID')
    question_id = db.Column(db.Integer, db.ForeignKey('quiz_questions.id'), nullable=False, comment='题目ID')
    score = db.Column(db.Integer, nullable=False, comment='获得积分')
    answered_at = db.Column(db.DateTime, default=now_china, comment='答题时间')

    # 关系
    user = db.relationship('User', backref=db.backref('scores', lazy=True))
    question = db.relationship('QuizQuestion', backref=db.backref('user_scores', lazy=True))

    def __repr__(self):
        return f'<UserScore User:{self.user_id} Q:{self.question_id} Score:{self.score}>'


def get_client_ip():
    """获取客户端IP地址"""
    if request.headers.get('X-Forwarded-For'):
        ip = request.headers.get('X-Forwarded-For').split(',')[0]
    elif request.headers.get('X-Real-IP'):
        ip = request.headers.get('X-Real-IP')
    else:
        ip = request.remote_addr
    return ip or '0.0.0.0'

