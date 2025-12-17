#!/usr/bin/env python3
"""
RAG系统优化测试脚本
用于测试优化后的RAG系统性能和准确性
"""

import os
import time
from src.rag.rag_manager import RAGManager
from src.rag.document_processor import DocumentProcessor

# 测试配置
TEST_CONFIG = {
    'embedding_model': 'sentence-transformers/all-MiniLM-L6-v2',
    'chunk_size': 1000,
    'chunk_overlap': 200,
    'vector_store_path': 'data/test_vector_store',
    'use_hnsw': True,  # 测试HNSW索引
    'ef_construction': 200,
    'm': 16,
    'ef_search': 50
}

# 测试文本
TEST_TEXT = """
# 租赁公司财务分析报告

## 1. 公司概况

XYZ租赁公司成立于2010年，是国内领先的设备租赁服务商，主要业务包括工程机械租赁、医疗设备租赁和IT设备租赁。公司总部位于北京，在全国30个省市设有分支机构。

## 2. 财务状况

### 2.1 资产负债表

截至2024年6月30日，公司总资产为120亿元，较上年同期增长15%。其中，流动资产为50亿元，非流动资产为70亿元。负债总额为80亿元，所有者权益为40亿元。

### 2.2 利润表

2024年上半年，公司实现营业收入25亿元，同比增长20%；净利润3亿元，同比增长25%。毛利率为35%，净利率为12%。

### 2.3 现金流量表

2024年上半年，公司经营活动产生的现金流量净额为4亿元，投资活动产生的现金流量净额为-2亿元，筹资活动产生的现金流量净额为1亿元。

## 3. 财务指标分析

### 3.1 偿债能力指标

- 资产负债率：66.7%
- 流动比率：1.25
- 速动比率：0.95

### 3.2 运营能力指标

- 应收账款周转率：8.5次/年
- 存货周转率：12.3次/年
- 总资产周转率：0.42次/年

### 3.3 盈利能力指标

- 净资产收益率（ROE）：15%
- 总资产收益率（ROA）：5%
- 毛利率：35%
- 净利率：12%

## 4. 行业对比分析

XYZ租赁公司的财务表现优于行业平均水平。其中，ROE高于行业平均水平3个百分点，毛利率高于行业平均水平5个百分点。

## 5. 风险评估

### 5.1 市场风险

租赁行业竞争激烈，市场份额争夺加剧。公司需要不断创新业务模式，提高服务质量，以保持市场竞争力。

### 5.2 信用风险

部分客户可能面临财务困难，导致租金拖欠。公司需要加强客户信用评估和风险管理。

### 5.3 流动性风险

公司需要保持充足的现金流，以应对可能的流动性需求。

## 6. 发展建议

1. 扩大业务规模，拓展新的租赁领域
2. 加强风险管理，完善信用评估体系
3. 优化资产结构，提高资产运营效率
4. 加强人才培养，提高团队专业水平
5. 推进数字化转型，提高运营效率
"""

# 测试智能分块效果
def test_smart_chunking():
    """测试智能分块效果"""
    print("=" * 50)
    print("测试智能分块效果")
    print("=" * 50)
    
    # 创建文档处理器
    processor = DocumentProcessor(TEST_CONFIG)
    
    # 测试智能分块
    documents = processor.split_text(TEST_TEXT, {'source': 'test_report'})
    
    print(f"生成的文档块数量: {len(documents)}")
    print("\n文档块详情:")
    
    for i, doc in enumerate(documents):
        page_content = doc.page_content[:100] + "..." if len(doc.page_content) > 100 else doc.page_content
        print(f"\n块 {i+1}:")
        print(f"  内容: {page_content}")
        print(f"  元数据: {doc.metadata}")
        print(f"  长度: {len(doc.page_content)} 字符")
    
    return documents

# 测试RAG系统功能
def test_rag_system():
    """测试RAG系统功能"""
    print("\n" + "=" * 50)
    print("测试RAG系统功能")
    print("=" * 50)
    
    # 创建RAG管理器
    rag_manager = RAGManager(TEST_CONFIG)
    
    # 处理测试文本
    print("\n1. 处理测试文本...")
    start_time = time.time()
    result = rag_manager.process_and_store_pdf(TEST_TEXT, {'source': 'test_report'})
    end_time = time.time()
    
    print(f"处理结果: {'成功' if result else '失败'}")
    print(f"处理时间: {end_time - start_time:.3f} 秒")
    
    # 测试相关文档检索
    print("\n2. 测试相关文档检索...")
    
    test_queries = [
        "XYZ租赁公司的财务状况如何？",
        "租赁公司的风险评估包括哪些方面？",
        "公司的发展建议有哪些？",
        "行业对比分析结果是什么？"
    ]
    
    for query in test_queries:
        print(f"\n查询: {query}")
        start_time = time.time()
        relevant_content = rag_manager.get_relevant_content(query, k=3)
        end_time = time.time()
        
        print(f"检索时间: {end_time - start_time:.3f} 秒")
        if relevant_content:
            # 显示前200个字符
            display_content = relevant_content[:200] + "..." if len(relevant_content) > 200 else relevant_content
            print(f"相关内容: {display_content}")
        else:
            print("未找到相关内容")
    
    # 测试元数据过滤
    print("\n3. 测试元数据过滤...")
    # 注意：这里需要先确保向量存储中有带不同元数据的文档
    # 由于我们只有一个测试文档，这里只演示API调用
    try:
        relevant_content = rag_manager.get_relevant_content(
            "XYZ租赁公司的财务状况如何？", 
            k=3,
            metadata_filter={'source': 'test_report'}
        )
        print("元数据过滤测试完成")
    except Exception as e:
        print(f"元数据过滤测试失败: {str(e)}")
    
    # 测试提示词增强
    print("\n4. 测试提示词增强...")
    base_prompt = "请详细分析XYZ租赁公司的财务状况，并给出投资建议。"
    relevant_content = rag_manager.get_relevant_content("XYZ租赁公司的财务状况", k=3)
    enhanced_prompt = rag_manager.enhance_prompt_with_relevant_content(
        base_prompt, 
        relevant_content, 
        {'report_date': '2024-07-01', 'company_name': 'XYZ租赁公司'}
    )
    
    print("增强后的提示词（前300字符）:")
    print(enhanced_prompt[:300] + "...")
    
    # 清理测试数据
    rag_manager.clear_vector_store()
    
    return rag_manager

# 测试不同索引类型的性能
def test_index_performance():
    """测试不同索引类型的性能"""
    print("\n" + "=" * 50)
    print("测试不同索引类型的性能")
    print("=" * 50)
    
    index_configs = [
        {'name': 'FlatL2', 'use_hnsw': False},
        {'name': 'HNSW', 'use_hnsw': True}
    ]
    
    for config in index_configs:
        print(f"\n测试索引类型: {config['name']}")
        
        # 创建配置
        test_config = TEST_CONFIG.copy()
        test_config['use_hnsw'] = config['use_hnsw']
        test_config['vector_store_path'] = f"data/test_vector_store_{config['name'].lower()}"
        
        # 创建RAG管理器
        rag_manager = RAGManager(test_config)
        
        # 处理测试文本
        start_time = time.time()
        rag_manager.process_and_store_pdf(TEST_TEXT, {'source': 'test_report'})
        index_time = time.time() - start_time
        
        print(f"  索引构建时间: {index_time:.3f} 秒")
        
        # 测试检索性能
        query = "XYZ租赁公司的财务状况如何？"
        
        # 多次检索取平均时间
        total_retrieval_time = 0
        num_trials = 5
        
        for _ in range(num_trials):
            start_time = time.time()
            rag_manager.get_relevant_content(query, k=3)
            total_retrieval_time += time.time() - start_time
        
        avg_retrieval_time = total_retrieval_time / num_trials
        print(f"  平均检索时间: {avg_retrieval_time:.3f} 秒")
        
        # 清理测试数据
        rag_manager.clear_vector_store()

# 主函数
if __name__ == "__main__":
    print("RAG系统优化测试")
    print("=" * 50)
    
    # 运行测试
    test_smart_chunking()
    test_rag_system()
    test_index_performance()
    
    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)
