#!/usr/bin/env python3
"""
测试文件解析功能
支持多种文件类型：PDF、Excel、Markdown、JSON
"""

import os
import sys
import json
import tempfile
from src.utils.file_parser import get_file_parser

# 测试用的简单数据
TEST_JSON_DATA = {
    "company_name": "测试租赁公司",
    "financial_data": {
        "year": 2024,
        "total_assets": 10000000,
        "total_liabilities": 5000000,
        "net_income": 1000000
    }
}

TEST_MD_DATA = """# 测试租赁公司

## 基本信息
- 公司名称：测试租赁公司
- 成立日期：2020-01-01
- 注册资本：1000万元

## 财务数据
| 指标 | 2022 | 2023 | 2024 |
|------|------|------|------|
| 资产总额 | 8000万 | 9000万 | 1亿 |
| 负债总额 | 4000万 | 4500万 | 5000万 |
| 净利润 | 800万 | 900万 | 1000万 |
"""

def create_test_files():
    """
    创建测试用的各种文件
    """
    test_files = {}
    
    # 创建临时JSON文件
    json_fd, json_path = tempfile.mkstemp(suffix='.json')
    with os.fdopen(json_fd, 'w', encoding='utf-8') as f:
        json.dump(TEST_JSON_DATA, f, ensure_ascii=False, indent=2)
    test_files['json'] = json_path
    print(f"创建测试JSON文件: {json_path}")
    
    # 创建临时Markdown文件
    md_fd, md_path = tempfile.mkstemp(suffix='.md')
    with os.fdopen(md_fd, 'w', encoding='utf-8') as f:
        f.write(TEST_MD_DATA)
    test_files['markdown'] = md_path
    print(f"创建测试Markdown文件: {md_path}")
    
    return test_files

def test_file_parser():
    """
    测试文件解析功能
    """
    print("=" * 50)
    print("测试文件解析功能")
    print("=" * 50)
    
    # 创建测试文件
    test_files = create_test_files()
    
    try:
        # 初始化文件解析器
        parser = get_file_parser(use_gpu=False)
        
        # 测试JSON文件解析
        print("\n1. 测试JSON文件解析")
        print("-" * 30)
        json_result = parser.parse_file(test_files['json'])
        print(f"JSON解析成功: {json_result['file_info']['filename']}")
        print(f"数据类型: {type(json_result['data'])}")
        print(f"公司名称: {json_result['data']['company_name']}")
        print(f"2024年资产总额: {json_result['data']['financial_data']['total_assets']}")
        
        # 测试Markdown文件解析
        print("\n2. 测试Markdown文件解析")
        print("-" * 30)
        md_result = parser.parse_file(test_files['markdown'])
        print(f"Markdown解析成功: {md_result['file_info']['filename']}")
        print(f"标题数量: {len(md_result['structure']['headings'])}")
        print(f"表格数量: {len(md_result['structure']['tables'])}")
        print(f"列表数量: {len(md_result['structure']['lists'])}")
        
        # 测试Markdown转JSON
        print("\n3. 测试Markdown转JSON")
        print("-" * 30)
        md_json_result = parser.parse_file(test_files['markdown'], output_format='json')
        print(f"Markdown转JSON成功")
        print(f"结果类型: {type(md_json_result)}")
        
        # 测试Markdown直接输出
        print("\n4. 测试Markdown直接输出")
        print("-" * 30)
        md_raw_result = parser.parse_file(test_files['markdown'], output_format='markdown')
        print(f"Markdown直接输出成功")
        print(f"输出类型: {type(md_raw_result)}")
        print(f"内容前100字符: {md_raw_result[:100]}...")
        
        print("\n" + "=" * 50)
        print("所有测试通过！文件解析功能正常工作。")
        print("=" * 50)
        
    finally:
        # 清理测试文件
        for file_path in test_files.values():
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"清理测试文件: {file_path}")

if __name__ == "__main__":
    test_file_parser()
