"""
配置文件 (已弃用 - 现在使用 .env 文件)
"""
from dotenv import load_dotenv
import os

# 加载环境变量
load_dotenv()

class Config:
    """基础配置 - 现在通过 .env 文件管理"""
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'mysql+pymysql://root:root@localhost/newyear_celebration?charset=utf8mb4')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SITE_NAME = '新年庆祝网站'