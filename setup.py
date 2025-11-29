"""
初始化脚本 - 用于创建数据库和设置管理员账户
首次安装时运行此脚本
"""

from app import app, db, Admin
from werkzeug.security import generate_password_hash

def init_database():
    """初始化数据库"""
    with app.app_context():
        print("正在初始化数据库...")
        
        # 创建所有数据表
        db.create_all()
        print("✓ 数据表创建成功")
        
        # 检查是否已有管理员
        admin = Admin.query.filter_by(username='admin').first()
        if not admin:
            # 创建默认管理员（密码：admin123）
            admin = Admin(
                username='admin',
                password=generate_password_hash('admin123')
            )
            db.session.add(admin)
            db.session.commit()
            print("✓ 默认管理员账户创建成功")
            print("  用户名: admin")
            print("  密码: admin123")
            print("  ⚠️  请登录后立即修改密码！")
        else:
            print("ℹ 管理员账户已存在，跳过创建")
        
        print("\n初始化完成！")
        print("您现在可以运行 'python app.py' 启动网站了。")

if __name__ == '__main__':
    init_database()

