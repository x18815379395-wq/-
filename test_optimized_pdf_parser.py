"""
测试优化后的PDF解析系统
"""

import os
import sys
import time
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath('.'))

from src.utils.pdf_parser import UnifiedPDFParser, get_pdf_parser

def test_pdf_parser_engines(pdf_path: str):
    """
    测试不同解析引擎的性能和结果
    
    :param pdf_path: PDF文件路径
    """
    if not os.path.exists(pdf_path):
        logger.error(f"PDF文件不存在: {pdf_path}")
        return
    
    logger.info(f"开始测试PDF解析系统，使用文件: {pdf_path}")
    
    # 测试引擎列表
    engines = [
        ("cpu", "纯CPU引擎（pdfplumber + PyMuPDF）"),
        ("light", "轻量级引擎（PyMuPDF）")
    ]
    
    for engine, description in engines:
        logger.info(f"\n=== 测试 {description} ===")
        
        try:
            # 初始化解析器
            parser = get_pdf_parser(engine=engine, use_gpu=False)
            
            # 测试解析性能
            start_time = time.time()
            result = parser.parse_pdf(pdf_path)
            end_time = time.time()
            
            # 输出解析结果摘要
            logger.info(f"解析耗时: {end_time - start_time:.2f} 秒")
            logger.info(f"总页数: {result['metadata']['total_pages']}")
            logger.info(f"解析引擎: {result['metadata']['parsing_engine']}")
            
            # 统计元素数量
            total_elements = 0
            total_tables = 0
            total_text = 0
            total_images = 0
            
            for page in result['pages']:
                page_elements = len(page['elements'])
                total_elements += page_elements
                
                # 统计不同类型的元素
                for element in page['elements']:
                    if element['type'] == 'table':
                        total_tables += 1
                    elif element['type'] == 'text':
                        total_text += 1
                    elif element['type'] == 'image':
                        total_images += 1
            
            logger.info(f"总元素数: {total_elements}")
            logger.info(f"表格数: {total_tables}")
            logger.info(f"文本块数: {total_text}")
            logger.info(f"图像数: {total_images}")
            
            # 测试文本提取
            logger.info("\n测试文本提取...")
            start_time = time.time()
            text = parser.extract_text(pdf_path)
            end_time = time.time()
            logger.info(f"文本提取耗时: {end_time - start_time:.2f} 秒")
            logger.info(f"提取文本长度: {len(text)} 字符")
            logger.info(f"文本预览: {text[:200]}...")
            
            # 测试表格提取
            logger.info("\n测试表格提取...")
            start_time = time.time()
            tables = parser.extract_tables(pdf_path)
            end_time = time.time()
            logger.info(f"表格提取耗时: {end_time - start_time:.2f} 秒")
            logger.info(f"提取表格数: {len(tables)}")
            
            if tables:
                # 输出第一个表格的信息
                table = tables[0]
                logger.info(f"第一个表格 - 页码: {table['page_num']}")
                logger.info(f"第一个表格 - 行数: {len(table['table_data'])}")
                logger.info(f"第一个表格 - 列数: {len(table['table_data'][0]) if table['table_data'] else 0}")
                logger.info(f"第一个表格 - 质量评分: {table.get('quality_score', 0.0):.2f}")
            
            logger.info(f"=== {description} 测试完成 ===")
            
        except Exception as e:
            logger.error(f"测试 {description} 失败: {str(e)}")
            logger.exception(e)

def test_parser_with_cache(pdf_path: str):
    """
    测试解析结果缓存功能
    
    :param pdf_path: PDF文件路径
    """
    if not os.path.exists(pdf_path):
        logger.error(f"PDF文件不存在: {pdf_path}")
        return
    
    logger.info(f"\n=== 测试解析结果缓存 ===")
    
    try:
        # 初始化解析器
        parser = get_pdf_parser(engine="cpu", use_gpu=False)
        
        # 第一次解析（应该没有缓存）
        logger.info("第一次解析（无缓存）...")
        start_time = time.time()
        result1 = parser.parse_pdf(pdf_path, use_cache=True)
        end_time = time.time()
        logger.info(f"第一次解析耗时: {end_time - start_time:.2f} 秒")
        
        # 第二次解析（应该使用缓存）
        logger.info("第二次解析（使用缓存）...")
        start_time = time.time()
        result2 = parser.parse_pdf(pdf_path, use_cache=True)
        end_time = time.time()
        logger.info(f"第二次解析耗时: {end_time - start_time:.2f} 秒")
        
        # 验证两次结果是否一致
        if result1['metadata']['total_pages'] == result2['metadata']['total_pages']:
            logger.info("✓ 两次解析结果一致")
        else:
            logger.error("✗ 两次解析结果不一致")
        
        logger.info("=== 缓存测试完成 ===")
        
    except Exception as e:
        logger.error(f"缓存测试失败: {str(e)}")
        logger.exception(e)

def test_automatic_engine_selection(pdf_path: str):
    """
    测试自动引擎选择功能
    
    :param pdf_path: PDF文件路径
    """
    if not os.path.exists(pdf_path):
        logger.error(f"PDF文件不存在: {pdf_path}")
        return
    
    logger.info(f"\n=== 测试自动引擎选择 ===")
    
    try:
        # 初始化解析器，不指定引擎，让系统自动选择
        parser = get_pdf_parser(use_gpu=False)
        
        # 解析PDF文件
        start_time = time.time()
        result = parser.parse_pdf(pdf_path)
        end_time = time.time()
        
        logger.info(f"解析耗时: {end_time - start_time:.2f} 秒")
        logger.info(f"自动选择的引擎: {result['metadata']['parsing_engine']}")
        logger.info(f"总页数: {result['metadata']['total_pages']}")
        
        logger.info("=== 自动引擎选择测试完成 ===")
        
    except Exception as e:
        logger.error(f"自动引擎选择测试失败: {str(e)}")
        logger.exception(e)

if __name__ == "__main__":
    # 查找测试用的PDF文件
    test_files = []
    
    # 检查temp_uploads目录
    temp_dir = "temp_uploads"
    if os.path.exists(temp_dir):
        pdf_files = [f for f in os.listdir(temp_dir) if f.endswith('.pdf')]
        if pdf_files:
            test_files.append(os.path.join(temp_dir, pdf_files[0]))
    
    # 如果没有找到测试文件，提示用户
    if not test_files:
        logger.error("未找到测试用的PDF文件，请将PDF文件放入temp_uploads目录")
        sys.exit(1)
    
    # 运行所有测试
    for pdf_file in test_files:
        logger.info(f"\n" + "="*60)
        logger.info(f"使用测试文件: {pdf_file}")
        logger.info("="*60)
        
        # 测试不同解析引擎
        test_pdf_parser_engines(pdf_file)
        
        # 测试缓存功能
        test_parser_with_cache(pdf_file)
        
        # 测试自动引擎选择
        test_automatic_engine_selection(pdf_file)
        
        logger.info("\n" + "="*60)
        logger.info(f"测试完成: {pdf_file}")
        logger.info("="*60)
