"""
RAG管理器模块
负责协调文档处理和向量存储，实现RAG核心功能
"""

import logging
from typing import List, Dict, Any, Tuple
from langchain_core.documents import Document
from sentence_transformers import SentenceTransformer
from .document_processor import DocumentProcessor
from .vector_store import VectorStoreManager


class RAGManager:
    """
    RAG管理器
    负责协调文档处理和向量存储，实现RAG核心功能
    """
    def __init__(self, config: Dict[str, Any]):
        """
        初始化RAG管理器
        :param config: 配置信息
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.logger.info("RAG管理器初始化完成")
        
        # 初始化文档处理器
        self.document_processor = DocumentProcessor(config)
        
        # 初始化向量存储管理器
        self.vector_store_manager = VectorStoreManager(config)
        
        # 初始化查询嵌入模型
        embedding_model_name = config.get('embedding_model', 'sentence-transformers/all-MiniLM-L6-v2')
        embedding_timeout = config.get('embedding_timeout', 30)
        embedding_retries = config.get('embedding_retries', 3)
        
        import os
        import time
        
        # 设置Hugging Face环境变量，增加超时和重试
        os.environ['HF_HUB_DOWNLOAD_TIMEOUT'] = str(embedding_timeout)
        os.environ['HF_HUB_MAX_RETRIES'] = str(embedding_retries)
        
        # 添加重试机制加载模型
        retry_count = 0
        max_retries = embedding_retries
        while retry_count <= max_retries:
            try:
                self.query_embedding_model = SentenceTransformer(
                    embedding_model_name,
                    cache_folder=os.path.join('data', 'embedding_models')  # 使用本地缓存目录
                )
                self.logger.info(f"成功加载查询嵌入模型: {embedding_model_name}")
                break
            except Exception as e:
                retry_count += 1
                if retry_count > max_retries:
                    self.logger.error(f"加载查询嵌入模型失败，已达到最大重试次数 {max_retries}: {e}")
                    # 使用一个简单的本地模型作为备选，或者抛出异常
                    raise Exception(f"无法加载查询嵌入模型 {embedding_model_name}: {e}")
                self.logger.warning(f"加载查询嵌入模型失败，正在重试 ({retry_count}/{max_retries}): {e}")
                time.sleep(2 ** retry_count)  # 指数退避
    
    def process_and_store_pdf(self, pdf_text: str, metadata: Dict[str, Any] = None):
        """
        处理PDF文本并存储到向量数据库
        :param pdf_text: PDF文本内容
        :param metadata: 元数据
        :return: 是否处理和存储成功
        """
        if not pdf_text or not isinstance(pdf_text, str):
            self.logger.error("无效的PDF文本输入")
            return False
        
        try:
            # 处理PDF文本，包括分块和嵌入生成
            documents, embeddings = self.document_processor.process_pdf_text(pdf_text, metadata)
            
            if not documents or not embeddings:
                self.logger.error("PDF文本处理失败，未生成有效的文档或嵌入")
                return False
            
            # 添加文档和嵌入到向量存储
            if self.vector_store_manager.add_documents(documents, embeddings):
                self.logger.info("PDF文本处理和存储成功")
                return True
            else:
                self.logger.error("PDF文本存储到向量数据库失败")
                return False
        except Exception as e:
            self.logger.error(f"处理和存储PDF文本失败: {e}")
            return False
    
    def generate_query_embedding(self, query: str) -> List[float]:
        """
        生成查询的嵌入
        :param query: 查询文本
        :return: 查询嵌入
        """
        if not query or not isinstance(query, str):
            self.logger.error("无效的查询输入")
            return []
        
        try:
            # 生成查询嵌入
            embedding = self.query_embedding_model.encode(query, convert_to_tensor=False)
            self.logger.info("查询嵌入生成成功")
            return embedding.tolist()
        except Exception as e:
            self.logger.error(f"生成查询嵌入失败: {e}")
            return []
    
    def retrieve_relevant_documents(self, query: str, k: int = 5, metadata_filter: Dict[str, Any] = None) -> List[Tuple[Document, float]]:
        """
        检索与查询相关的文档
        :param query: 查询文本
        :param k: 返回的相关文档数量
        :param metadata_filter: 元数据过滤条件，键值对形式
        :return: 相关文档列表，包含文档和相似度分数
        """
        # 生成查询嵌入
        query_embedding = self.generate_query_embedding(query)
        if not query_embedding:
            return []
        
        # 搜索相似文档，支持元数据过滤
        relevant_documents = self.vector_store_manager.search_similar(query_embedding, k, metadata_filter)
        return relevant_documents
    
    def get_relevant_content(self, query: str, k: int = 5, metadata_filter: Dict[str, Any] = None) -> str:
        """
        获取与查询相关的内容
        :param query: 查询文本
        :param k: 返回的相关文档数量
        :param metadata_filter: 元数据过滤条件，键值对形式
        :return: 相关内容字符串
        """
        # 检索相关文档
        relevant_documents = self.retrieve_relevant_documents(query, k, metadata_filter)
        
        if not relevant_documents:
            self.logger.info("未找到相关文档")
            return ""
        
        # 构建相关内容字符串，包含相似度分数和元数据
        relevant_content = []
        for i, (doc, similarity) in enumerate(relevant_documents):
            # 计算余弦相似度（L2距离转换为相似度）
            similarity_score = 1 / (1 + similarity) if similarity > 0 else 0
            
            # 获取文档元数据
            metadata = doc.metadata
            chunk_info = f"块索引: {metadata.get('chunk_index', 'N/A')}"
            is_heading = metadata.get('is_heading', False)
            
            # 构建内容块
            content_block = f"[相关内容 {i+1}]"
            content_block += f"\n相似度: {similarity_score:.3f}"
            if is_heading:
                content_block += " [标题]"
            content_block += f"\n{chunk_info}"
            content_block += f"\n{doc.page_content}"
            content_block += "\n" + "="*50
            
            relevant_content.append(content_block)
        
        # 合并所有内容块
        final_content = "\n\n".join(relevant_content)
        self.logger.info(f"获取到{len(relevant_documents)}个相关文档的内容")
        return final_content
    
    def clear_vector_store(self):
        """
        清空向量存储
        :return: 是否清空成功
        """
        return self.vector_store_manager.clear_vector_store()
    
    def get_vector_store_stats(self) -> Dict[str, int]:
        """
        获取向量存储的统计信息
        :return: 统计信息字典
        """
        return {
            'document_count': self.vector_store_manager.get_document_count(),
            'index_size': self.vector_store_manager.get_index_size()
        }
    
    def enhance_prompt_with_relevant_content(self, base_prompt: str, relevant_content: str, metadata: Dict[str, Any] = None) -> str:
        """
        使用相关内容增强提示词
        :param base_prompt: 基础提示词
        :param relevant_content: 相关内容
        :param metadata: 额外的元数据，用于增强提示词
        :return: 增强后的提示词
        """
        if not relevant_content:
            return base_prompt
        
        # 构建元数据上下文
        metadata_context = ""
        if metadata:
            metadata_items = []
            for key, value in metadata.items():
                metadata_items.append(f"{key}: {value}")
            if metadata_items:
                metadata_context = f"文档元数据：\n{chr(10).join(metadata_items)}\n\n"
        
        # 构建增强的提示词
        enhanced_prompt = f"""# 背景信息
{metadata_context}
## 相关文档内容
{relevant_content}

# 任务要求
请基于以上背景信息和你作为金融分析师的专业知识，完成以下任务：

{base_prompt}

# 输出要求
1. 回答必须基于提供的背景信息，确保准确性和相关性
2. 保持专业的金融分析风格，使用准确的术语
3. 结构清晰，逻辑严谨，包含必要的分析和结论
4. 如有引用，注明来源
5. 输出格式规范，易于阅读
"""
        
        return enhanced_prompt
