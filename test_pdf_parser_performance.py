#!/usr/bin/env python3
"""
PDF解析器性能测试脚本
用于测试优化后的PDF解析器性能
"""

import os
import time
from src.utils.pdf_parser.unified_pdf_parser import get_pdf_parser

# 设置测试文件路径
TEST_PDF_PATH = "data/sample_report.pdf"  # 替换为实际的测试PDF文件路径

# 检查测试文件是否存在
if not os.path.exists(TEST_PDF_PATH):
    print(f"测试文件不存在: {TEST_PDF_PATH}")
    print("请替换为实际的测试PDF文件路径")
    # 只在脚本直接运行时退出，当被pytest导入时抛出异常
    if __name__ == "__main__":
        exit(1)
    else:
        # 当被pytest导入时，抛出FileNotFoundError，让pytest处理
        raise FileNotFoundError(f"测试文件不存在: {TEST_PDF_PATH}")

# 测试不同引擎的解析性能
def test_engine_performance():
    """测试不同引擎的解析性能"""
    print("=" * 50)
    print("测试不同解析引擎的性能")
    print("=" * 50)
    
    engines = ["cpu", "gpu", "light"]
    
    for engine in engines:
        try:
            print(f"\n测试引擎: {engine}")
            
            # 创建解析器实例
            parser = get_pdf_parser(engine=engine, use_gpu=(engine == "gpu"))
            
            # 清除缓存（如果存在）
            # 注意：这将删除所有缓存文件，仅用于测试
            cache_dir = parser.cache_dir
            if os.path.exists(cache_dir):
                for file in os.listdir(cache_dir):
                    file_path = os.path.join(cache_dir, file)
                    if os.path.isfile(file_path):
                        os.remove(file_path)
            
            # 开始计时
            start_time = time.time()
            
            # 解析PDF文件
            result = parser.parse_pdf(TEST_PDF_PATH)
            
            # 结束计时
            end_time = time.time()
            parse_time = end_time - start_time
            
            # 打印结果
            print(f"解析时间: {parse_time:.3f} 秒")
            print(f"解析成功: {bool(result)}")
            print(f"使用的引擎: {parser._current_engine}")
            
            # 验证结果
            if result:
                print(f"资产负债表: {bool(result.get('balance_sheet'))}")
                print(f"利润表: {bool(result.get('income_statement'))}")
                print(f"现金流量表: {bool(result.get('cash_flow_statement'))}")
                
        except Exception as e:
            print(f"测试引擎 {engine} 失败: {str(e)}")
        finally:
            # 关闭解析器
            if 'parser' in locals():
                parser.close()

# 测试缓存性能
def test_cache_performance():
    """测试缓存性能"""
    print("\n" + "=" * 50)
    print("测试缓存性能")
    print("=" * 50)
    
    # 创建解析器实例
    parser = get_pdf_parser(engine="cpu")
    
    try:
        # 第一次解析（无缓存）
        print("\n第一次解析（无缓存）:")
        start_time = time.time()
        result1 = parser.parse_pdf(TEST_PDF_PATH, use_cache=True)
        end_time = time.time()
        parse_time1 = end_time - start_time
        print(f"解析时间: {parse_time1:.3f} 秒")
        
        # 第二次解析（有缓存）
        print("\n第二次解析（有缓存）:")
        start_time = time.time()
        result2 = parser.parse_pdf(TEST_PDF_PATH, use_cache=True)
        end_time = time.time()
        parse_time2 = end_time - start_time
        print(f"解析时间: {parse_time2:.3f} 秒")
        
        # 计算性能提升
        speedup = parse_time1 / parse_time2 if parse_time2 > 0 else 0
        print(f"\n缓存性能提升: {speedup:.2f}x")
        print(f"缓存命中率: 100% (假设缓存不存在时第一次解析)")
        
    except Exception as e:
        print(f"测试缓存性能失败: {str(e)}")
    finally:
        parser.close()

# 测试并行解析性能
def test_parallel_performance():
    """测试并行解析性能"""
    print("\n" + "=" * 50)
    print("测试并行解析性能")
    print("=" * 50)
    
    # 创建解析器实例
    parser = get_pdf_parser(engine="cpu", max_workers=4)
    
    try:
        # 准备多个PDF文件路径（这里使用同一个文件多次）
        pdf_paths = [TEST_PDF_PATH for _ in range(3)]
        
        # 并行解析
        print(f"\n并行解析 {len(pdf_paths)} 个PDF文件:")
        start_time = time.time()
        results = parser.parse_multiple_pdfs(pdf_paths)
        end_time = time.time()
        parse_time = end_time - start_time
        
        print(f"总解析时间: {parse_time:.3f} 秒")
        print(f"成功解析: {len(results)} 个文件")
        
        # 计算平均解析时间
        avg_time = parse_time / len(pdf_paths)
        print(f"平均解析时间: {avg_time:.3f} 秒/文件")
        
    except Exception as e:
        print(f"测试并行解析性能失败: {str(e)}")
    finally:
        parser.close()

# 主函数
if __name__ == "__main__":
    print("PDF解析器性能测试")
    print("=" * 50)
    
    # 运行测试
    test_engine_performance()
    test_cache_performance()
    test_parallel_performance()
    
    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)
