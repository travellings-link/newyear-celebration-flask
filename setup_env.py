#!/usr/bin/env python3
"""
环境配置设置脚本
用于快速设置和验证 .env 配置
"""

import os
import secrets
from pathlib import Path

def setup_env():
    """设置环境配置"""
    print("🚀 开始配置环境...")
    
    # 检查 .env 文件是否存在
    env_file = Path('.env')
    env_example = Path('.env.example')
    
    if not env_file.exists():
        if env_example.exists():
            print("📋 复制 .env.example 到 .env")
            with open(env_example, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 生成随机密钥
            new_secret_key = secrets.token_hex(32)
            content = content.replace('dev-secret-key-change-in-production', new_secret_key)
            
            with open(env_file, 'w', encoding='utf-8') as f:
                f.write(content)
            
            print(f"🔐 已生成新的 SECRET_KEY: {new_secret_key[:16]}...")
        else:
            print("❌ .env.example 文件不存在")
            return False
    else:
        print("✅ .env 文件已存在")
    
    print("📝 请编辑 .env 文件，配置以下信息:")
    print("   - MAIL_USERNAME: 你的邮箱")
    print("   - MAIL_PASSWORD: 邮箱应用密码")
    print("   - DATABASE_URL: 数据库连接字符串（如果不是默认值）")
    
    return True

def verify_env():
    """验证环境配置"""
    print("\n🔍 验证环境配置...")
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        # 检查必要配置
        required_vars = ['SECRET_KEY', 'DATABASE_URL']
        missing_vars = []
        
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if missing_vars:
            print(f"❌ 缺少环境变量: {', '.join(missing_vars)}")
            return False
        
        # 测试应用加载
        try:
            from app import app
            print("✅ 应用配置加载成功")
            
            # 显示配置摘要
            print(f"📊 配置摘要:")
            print(f"   - 数据库: {app.config['SQLALCHEMY_DATABASE_URI'].split('@')[1] if '@' in app.config['SQLALCHEMY_DATABASE_URI'] else 'SQLite'}")
            print(f"   - 邮件服务器: {app.config['MAIL_SERVER']}")
            print(f"   - CSRF保护: {'启用' if os.getenv('ENABLE_CSRF', '1').lower() in ('true', '1', 'yes') else '禁用'}")
            print(f"   - 调试模式: {app.config['FLASK_DEBUG']}")
            
            return True
            
        except Exception as e:
            print(f"❌ 应用加载失败: {e}")
            return False
            
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("💡 请运行: pip install -r requirements.txt")
        return False

if __name__ == '__main__':
    if setup_env():
        if verify_env():
            print("\n🎉 环境配置完成！")
            print("\n📚 更多信息请查看:")
            print("   - ENV_CONFIGURATION.md: 详细配置说明")
            print("   - USER_SYSTEM_DEPLOYMENT.md: 用户系统部署说明")
        else:
            print("\n❌ 配置验证失败，请检查配置")
    else:
        print("\n❌ 配置设置失败")