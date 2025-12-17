"""
测试 PDF 解析 API 的脚本
"""

import requests
import os
import sys

# API 端点
API_URL = "http://localhost:5000/api/parse_pdf"

# 测试用的 PDF 文件路径
if len(sys.argv) > 1:
    PDF_PATH = sys.argv[1]
else:
    # 从 temp_uploads 目录中选择一个示例 PDF 文件
    temp_dir = r"d:\code\leasing-due-diligence\temp_uploads"
    pdf_files = [f for f in os.listdir(temp_dir) if f.endswith('.pdf')]
    if not pdf_files:
        print("错误：在 temp_uploads 目录中未找到 PDF 文件")
        sys.exit(1)
    PDF_PATH = os.path.join(temp_dir, pdf_files[0])

print(f"使用测试文件: {PDF_PATH}")

# 测试 JSON 格式输出
def test_json_output():
    print("\n测试 JSON 格式输出...")
    try:
        with open(PDF_PATH, 'rb') as f:
            files = {'file': ('test.pdf', f, 'application/pdf')}
            data = {'output_format': 'json', 'use_gpu': 'false'}
            response = requests.post(API_URL, files=files, data=data)
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print("✓ JSON 测试成功")
                print(f"  解析页数: {len(result['data']['pages'])}")
                print(f"  解析引擎: {result['data']['metadata']['parsing_engine']}")
                return True
            else:
                print(f"✗ JSON 测试失败: {result.get('error')}")
        else:
            print(f"✗ JSON 测试失败，HTTP 状态码: {response.status_code}")
            print(f"  响应内容: {response.text}")
    except Exception as e:
        print(f"✗ JSON 测试异常: {str(e)}")
    return False

# 测试 Markdown 格式输出
def test_markdown_output():
    print("\n测试 Markdown 格式输出...")
    try:
        with open(PDF_PATH, 'rb') as f:
            files = {'file': ('test.pdf', f, 'application/pdf')}
            data = {'output_format': 'markdown', 'use_gpu': 'false'}
            response = requests.post(API_URL, files=files, data=data)
        
        if response.status_code == 200:
            print("✓ Markdown 测试成功")
            print(f"  响应长度: {len(response.text)} 字符")
            print(f"  内容预览: {response.text[:200]}...")
            return True
        else:
            print(f"✗ Markdown 测试失败，HTTP 状态码: {response.status_code}")
            print(f"  响应内容: {response.text}")
    except Exception as e:
        print(f"✗ Markdown 测试异常: {str(e)}")
    return False

# 测试 HTML 格式输出
def test_html_output():
    print("\n测试 HTML 格式输出...")
    try:
        with open(PDF_PATH, 'rb') as f:
            files = {'file': ('test.pdf', f, 'application/pdf')}
            data = {'output_format': 'html', 'use_gpu': 'false'}
            response = requests.post(API_URL, files=files, data=data)
        
        if response.status_code == 200:
            print("✓ HTML 测试成功")
            print(f"  响应长度: {len(response.text)} 字符")
            print(f"  内容预览: {response.text[:200]}...")
            return True
        else:
            print(f"✗ HTML 测试失败，HTTP 状态码: {response.status_code}")
            print(f"  响应内容: {response.text}")
    except Exception as e:
        print(f"✗ HTML 测试异常: {str(e)}")
    return False

# 主测试函数
def main():
    print("开始测试 PDF 解析 API...")
    
    # 检查服务器是否运行
    try:
        response = requests.get("http://localhost:5000/")
        print(f"✓ 服务器运行正常，状态码: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("✗ 服务器未运行，请先启动 web 应用")
        print("  启动命令: python web_app.py")
        return
    
    # 运行所有测试
    tests = [
        test_json_output,
        test_markdown_output,
        test_html_output
    ]
    
    results = [test() for test in tests]
    
    print("\n" + "="*50)
    print("测试总结:")
    print(f"  总测试数: {len(results)}")
    print(f"  成功数: {sum(results)}")
    print(f"  失败数: {len(results) - sum(results)}")
    
    if all(results):
        print("\n🎉 所有测试通过！")
    else:
        print("\n❌ 部分测试失败，请检查日志")

if __name__ == "__main__":
    main()
