#!/usr/bin/env python3
"""
验证CSRF修复是否完成
"""

import os

def verify_csrf_removal():
    """验证CSRF相关代码是否已完全移除"""
    
    print("🔍 检查CSRF移除状态...")
    
    # 检查app.py中是否还有Flask-WTF相关代码
    with open('app.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 检查是否有CSRFProtect导入
    if 'CSRFProtect' in content:
        print("❌ 仍然存在CSRFProtect导入")
        return False
    else:
        print("✅ CSRFProtect导入已移除")
    
    # 检查是否有自定义CSRF函数
    if 'def generate_csrf_token():' in content:
        print("✅ 自定义CSRF令牌生成函数已添加")
    else:
        print("❌ 缺少自定义CSRF令牌生成函数")
        return False
    
    # 检查是否有CSRF验证函数
    if 'def validate_csrf_token(' in content:
        print("✅ 自定义CSRF验证函数已添加")
    else:
        print("❌ 缺少自定义CSRF验证函数")
        return False
    
    # 检查是否有CSRF装饰器
    if 'def require_csrf_token(' in content:
        print("✅ CSRF验证装饰器已添加")
    else:
        print("❌ 缺少CSRF验证装饰器")
        return False
    
    # 检查是否将csrf_token添加到模板上下文
    if "'csrf_token': generate_csrf_token" in content:
        print("✅ csrf_token已添加到模板上下文")
    else:
        print("❌ csrf_token未添加到模板上下文")
        return False
    
    # 检查主要路由是否有CSRF保护
    if '@require_csrf_token' in content:
        print("✅ 主要路由已添加CSRF保护装饰器")
    else:
        print("❌ 主要路由缺少CSRF保护装饰器")
        return False
    
    # 检查API路由是否有手动CSRF验证
    if 'validate_csrf_token(token)' in content:
        print("✅ API路由已添加手动CSRF验证")
    else:
        print("❌ API路由缺少手动CSRF验证")
        return False
    
    print("\n🎉 所有CSRF相关检查通过！")
    print("\n📋 修复摘要:")
    print("- 移除了Flask-WTF CSRFProtect依赖")
    print("- 添加了自定义CSRF令牌生成和验证函数")
    print("- 添加了CSRF验证装饰器")
    print("- 为主要路由添加了CSRF保护")
    print("- 为API路由添加了手动CSRF验证")
    print("- 将csrf_token函数添加到模板上下文")
    
    return True

if __name__ == '__main__':
    if verify_csrf_removal():
        print("\n✅ CSRF系统重构完成！应用现在使用自定义CSRF保护。")
    else:
        print("\n❌ 还需要进一步修复。")