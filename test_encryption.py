#!/usr/bin/env python3
"""
敏感数据保护功能测试脚本
"""

import pandas as pd
from src.data.data_processor import DataProcessor

# 创建测试配置
test_config = {
    'data_sources': {
        'audit_reports': [],
        'financial_statements': '',
        'business_info': '',
        'risk_indicators': ''
    },
    'data_protection': {
        'sensitive_fields': [
            'customer_name', 'id_card', 'phone_number', 'email',
            'bank_account', 'salary', 'income', 'registered_capital'
        ]
    }
}

# 创建测试数据
test_data = {
    'customer_name': ['张三', '李四', '王五'],
    'id_card': ['110101199001011234', '110101199002022345', '110101199003033456'],
    'phone_number': ['13800138001', '13800138002', '13800138003'],
    'email': ['zhangsan@example.com', 'lisi@example.com', 'wangwu@example.com'],
    'bank_account': ['6222021234567890123', '6222021234567890456', '6222021234567890789'],
    'salary': [10000, 15000, 20000],
    'income': [120000, 180000, 240000],
    'registered_capital': [1000000, 2000000, 3000000],
    'normal_field': ['A', 'B', 'C']
}

test_df = pd.DataFrame(test_data)

print("原始测试数据:")
print(test_df)
print("\n" + "="*50 + "\n")

# 创建DataProcessor实例
processor = DataProcessor(test_config)

# 测试哈希处理敏感字段
print("哈希处理后的敏感数据:")
hashed_df = processor.hash_sensitive_fields(test_df)
print(hashed_df)
print("\n" + "="*50 + "\n")

# 测试加密处理敏感字段
print("加密处理后的敏感数据:")
encrypted_df = processor.protect_sensitive_data(test_df, method='encrypt')
print(encrypted_df)
print("\n" + "="*50 + "\n")

# 测试解密功能（仅对加密数据有效）
print("解密处理后的敏感数据:")
decrypted_df = encrypted_df.copy()
for col in decrypted_df.columns:
    if col in test_config['data_protection']['sensitive_fields']:
        decrypted_df[col] = decrypted_df[col].apply(processor.decrypt_data)
print(decrypted_df)
print("\n" + "="*50 + "\n")

# 测试原始数据和处理后数据的比较
print("测试结果验证:")
print(f"原始数据行数: {len(test_df)}")
print(f"哈希处理后行数: {len(hashed_df)}")
print(f"加密处理后行数: {len(encrypted_df)}")
print(f"解密处理后行数: {len(decrypted_df)}")

# 检查解密后的数据内容是否与原始数据相同
print("\n解密后与原始数据内容比较:")
for col in test_df.columns:
    original_values = test_df[col].tolist()
    decrypted_values = decrypted_df[col].tolist()
    
    # 转换为字符串进行比较，处理数据类型差异
    original_str = [str(v) for v in original_values]
    decrypted_str = [str(v) for v in decrypted_values]
    
    print(f"{col}: {'相同' if original_str == decrypted_str else '不同'}")
    if original_str != decrypted_str:
        print(f"  原始值: {original_values}")
        print(f"  解密值: {decrypted_values}")

# 检查敏感字段是否被正确保护
print("\n敏感字段保护检查:")
sensitive_fields = test_config['data_protection']['sensitive_fields']
for col in test_df.columns:
    if col in sensitive_fields:
        original_values = test_df[col].tolist()
        hashed_values = hashed_df[col].tolist()
        encrypted_values = encrypted_df[col].tolist()
        
        # 检查哈希值是否与原始值不同
        hashed_protected = all(str(v) != str(original_values[i]) for i, v in enumerate(hashed_values))
        # 检查加密值是否与原始值不同
        encrypted_protected = all(str(v) != str(original_values[i]) for i, v in enumerate(encrypted_values))
        
        print(f"{col}: 哈希保护={'成功' if hashed_protected else '失败'}, 加密保护={'成功' if encrypted_protected else '失败'}")

print("\n测试完成!")