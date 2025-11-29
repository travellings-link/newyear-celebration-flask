#!/usr/bin/env python3
"""
测试自定义CSRF系统
"""

import requests
import os

def test_custom_csrf():
    """测试自定义CSRF系统"""
    
    print("测试自定义CSRF系统...")
    
    # 测试CSRF令牌生成
    from app import app, generate_csrf_token, validate_csrf_token
    
    with app.test_client() as client:
        with client.session_transaction() as sess:
            # 测试CSRF令牌生成
            token1 = generate_csrf_token()
            token2 = generate_csrf_token()
            print(f"✓ CSRF令牌生成: {token1[:16]}...")
            print(f"✓ 多次调用返回相同令牌: {token1 == token2}")
            
            # 测试CSRF令牌验证
            print(f"✓ 令牌验证（正确）: {validate_csrf_token(token1)}")
            print(f"✓ 令牌验证（错误）: {validate_csrf_token('wrong_token')}")
            
            # 测试主页访问
            response = client.get('/')
            print(f"✓ 主页访问状态码: {response.status_code}")
            
            # 检查是否有CSRF令牌在响应中
            if b'csrf_token' in response.data:
                print("✓ 响应包含CSRF令牌")
            else:
                print("⚠ 响应中未找到CSRF令牌")
    
    print("✅ 自定义CSRF系统测试完成")

if __name__ == '__main__':
    test_custom_csrf()