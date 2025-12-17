"""
文档处理器模块
负责文档分块、嵌入生成等功能
"""

import logging
from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
from langchain_core.documents import Document


class DocumentProcessor:
    """
    文档处理器
    负责文档分块和嵌入生成
    """
    def __init__(self, config: Dict[str, Any]):
        """
        初始化文档处理器
        :param config: 配置信息
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.logger.info("文档处理器初始化完成")
        
        # 初始化文本分块器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.get('chunk_size', 1000),
            chunk_overlap=config.get('chunk_overlap', 200),
            separators=["\n\n", "\n", " ", "", ".", "!"]
        )
        
        # 初始化嵌入模型
        embedding_model_name = config.get('embedding_model', 'sentence-transformers/all-MiniLM-L6-v2')
        embedding_timeout = config.get('embedding_timeout', 30)
        embedding_retries = config.get('embedding_retries', 3)
        
        import os
        import time
        from sentence_transformers import SentenceTransformer
        
        # 设置Hugging Face环境变量，增加超时和重试
        os.environ['HF_HUB_DOWNLOAD_TIMEOUT'] = str(embedding_timeout)
        os.environ['HF_HUB_MAX_RETRIES'] = str(embedding_retries)
        
        # 添加重试机制加载模型
        retry_count = 0
        max_retries = embedding_retries
        while retry_count <= max_retries:
            try:
                self.embedding_model = SentenceTransformer(
                    embedding_model_name,
                    cache_folder=os.path.join('data', 'embedding_models')  # 使用本地缓存目录
                )
                self.logger.info(f"成功加载嵌入模型: {embedding_model_name}")
                break
            except Exception as e:
                retry_count += 1
                if retry_count > max_retries:
                    self.logger.error(f"加载嵌入模型失败，已达到最大重试次数 {max_retries}: {e}")
                    # 使用一个简单的本地模型作为备选，或者抛出异常
                    raise Exception(f"无法加载嵌入模型 {embedding_model_name}: {e}")
                self.logger.warning(f"加载嵌入模型失败，正在重试 ({retry_count}/{max_retries}): {e}")
                time.sleep(2 ** retry_count)  # 指数退避
        
        # 初始化智能分块参数
        self.heading_patterns = [
            r'^#\s+',  # 一级标题
            r'^##\s+',  # 二级标题
            r'^###\s+',  # 三级标题
            r'^\d+\.\s+',  # 数字编号
            r'^[A-Z]+\.\s+',  # 字母编号
            r'^\([\dA-Za-z]\)\s+',  # 括号编号
            r'^-\s+',  # 无序列表
            r'^\*\s+',  # 无序列表
            r'^\+\s+'  # 无序列表
        ]
    
    def split_text(self, text: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """
        将文本分块
        :param text: 原始文本
        :param metadata: 元数据
        :return: 分块后的文档列表
        """
        if not text or not isinstance(text, str):
            self.logger.error("无效的文本输入")
            return []
        
        try:
            # 使用智能分块策略
            split_docs = self.smart_split_text(text, metadata)
            self.logger.info(f"文本分块完成，共生成{len(split_docs)}个块")
            return split_docs
        except Exception as e:
            self.logger.error(f"文本分块失败: {e}")
            return []
    
    def smart_split_text(self, text: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """
        智能文本分块，基于文档结构保留上下文
        :param text: 原始文本
        :param metadata: 元数据
        :return: 分块后的文档列表
        """
        import re
        
        if not text or not isinstance(text, str):
            self.logger.error("无效的文本输入")
            return []
        
        try:
            if not metadata:
                metadata = {}
            
            # 将文本按段落分割
            paragraphs = text.split('\n\n')
            if not paragraphs:
                return []
            
            # 智能分块
            chunks = []
            current_chunk = []
            current_chunk_size = 0
            
            # 遍历段落，构建智能块
            for para in paragraphs:
                para = para.strip()
                if not para:
                    continue
                
                # 检查段落是否为标题
                is_heading = any(re.match(pattern, para) for pattern in self.heading_patterns)
                para_size = len(para)
                
                # 如果当前块加上新段落超过大小限制，且当前块不为空
                if current_chunk and current_chunk_size + para_size > self.text_splitter._chunk_size:
                    # 保存当前块
                    chunk_text = '\n\n'.join(current_chunk)
                    chunks.append(chunk_text)
                    current_chunk = []
                    current_chunk_size = 0
                
                # 如果是标题且当前块不为空，考虑单独成块或添加到当前块
                if is_heading:
                    # 如果当前块不为空，保存当前块
                    if current_chunk:
                        chunk_text = '\n\n'.join(current_chunk)
                        chunks.append(chunk_text)
                        current_chunk = []
                        current_chunk_size = 0
                    
                    # 添加标题到新块
                    current_chunk.append(para)
                    current_chunk_size += para_size
                else:
                    # 添加普通段落到当前块
                    current_chunk.append(para)
                    current_chunk_size += para_size
            
            # 添加最后一个块
            if current_chunk:
                chunk_text = '\n\n'.join(current_chunk)
                chunks.append(chunk_text)
            
            # 转换为Document对象
            documents = [
                Document(
                    page_content=chunk,
                    metadata={
                        **metadata,
                        'chunk_index': i,
                        'total_chunks': len(chunks),
                        'is_heading': any(re.match(pattern, chunk.split('\n')[0]) for pattern in self.heading_patterns)
                    }
                )
                for i, chunk in enumerate(chunks)
            ]
            
            self.logger.info(f"智能分块完成，共生成{len(documents)}个块")
            return documents
        except Exception as e:
            self.logger.error(f"智能文本分块失败: {e}")
            # 回退到普通分块
            doc = Document(page_content=text, metadata=metadata)
            return self.text_splitter.split_documents([doc])
    
    def generate_embeddings(self, documents: List[Document]) -> List[List[float]]:
        """
        生成文档嵌入
        :param documents: 文档列表
        :return: 嵌入列表
        """
        if not documents:
            self.logger.error("无效的文档列表")
            return []
        
        try:
            # 提取文档内容
            texts = [doc.page_content for doc in documents]
            
            # 生成嵌入
            embeddings = self.embedding_model.encode(texts, convert_to_tensor=False)
            self.logger.info(f"嵌入生成完成，共生成{len(embeddings)}个嵌入")
            return embeddings.tolist()
        except Exception as e:
            self.logger.error(f"生成嵌入失败: {e}")
            return []
    
    def process_pdf_text(self, pdf_text: str, metadata: Dict[str, Any] = None) -> tuple:
        """
        处理PDF文本，包括分块和嵌入生成
        :param pdf_text: PDF文本内容
        :param metadata: 元数据
        :return: 分块后的文档列表和嵌入列表
        """
        if not pdf_text or not isinstance(pdf_text, str):
            self.logger.error("无效的PDF文本输入")
            return [], []
        
        try:
            # 分块
            documents = self.split_text(pdf_text, metadata)
            if not documents:
                return [], []
            
            # 生成嵌入
            embeddings = self.generate_embeddings(documents)
            if not embeddings:
                return documents, []
            
            self.logger.info("PDF文本处理完成")
            return documents, embeddings
        except Exception as e:
            self.logger.error(f"处理PDF文本失败: {e}")
            return [], []
