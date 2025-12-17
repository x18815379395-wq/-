"""
向量存储模块
负责FAISS向量数据库的操作
"""

import logging
import os
import pickle
from typing import List, Dict, Any, Tuple
import faiss
import numpy as np
from langchain_core.documents import Document


class VectorStoreManager:
    """
    向量存储管理器
    负责FAISS向量数据库的创建、更新和查询
    """
    def __init__(self, config: Dict[str, Any]):
        """
        初始化向量存储管理器
        :param config: 配置信息
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.logger.info("向量存储管理器初始化完成")
        
        # 向量存储路径
        self.vector_store_path = config.get('vector_store_path', 'data/vector_store')
        os.makedirs(self.vector_store_path, exist_ok=True)
        
        # 索引和文档路径
        self.index_path = os.path.join(self.vector_store_path, 'faiss_index.bin')
        self.documents_path = os.path.join(self.vector_store_path, 'documents.pkl')
        
        # 初始化FAISS索引和文档列表
        self.index = None
        self.documents = []
        
        # 索引优化参数
        self.use_hnsw = config.get('use_hnsw', False)  # 是否使用HNSW索引
        self.ef_construction = config.get('ef_construction', 200)  # HNSW构建参数
        self.m = config.get('m', 16)  # HNSW M参数
        self.ef_search = config.get('ef_search', 50)  # HNSW搜索参数
        
        # 加载现有的向量存储
        self._load_vector_store()
    
    def _load_vector_store(self):
        """
        加载现有的向量存储
        """
        try:
            if os.path.exists(self.index_path) and os.path.exists(self.documents_path):
                # 加载FAISS索引
                self.index = faiss.read_index(self.index_path)
                
                # 加载文档
                with open(self.documents_path, 'rb') as f:
                    self.documents = pickle.load(f)
                
                self.logger.info(f"成功加载向量存储，包含{len(self.documents)}个文档")
            else:
                self.logger.info("未找到现有的向量存储，将创建新的向量存储")
        except Exception as e:
            self.logger.error(f"加载向量存储失败: {e}")
            # 重置索引和文档列表
            self.index = None
            self.documents = []
    
    def _save_vector_store(self):
        """
        保存向量存储到磁盘
        """
        try:
            if self.index and self.documents:
                # 保存FAISS索引
                faiss.write_index(self.index, self.index_path)
                
                # 保存文档
                with open(self.documents_path, 'wb') as f:
                    pickle.dump(self.documents, f)
                
                self.logger.info(f"向量存储已保存到磁盘，包含{len(self.documents)}个文档")
        except Exception as e:
            self.logger.error(f"保存向量存储失败: {e}")
    
    def add_documents(self, documents: List[Document], embeddings: List[List[float]]):
        """
        添加文档和嵌入到向量存储
        :param documents: 文档列表
        :param embeddings: 嵌入列表
        :return: 是否添加成功
        """
        if not documents or not embeddings or len(documents) != len(embeddings):
            self.logger.error("无效的文档或嵌入输入")
            return False
        
        try:
            # 将嵌入转换为numpy数组
            embeddings_np = np.array(embeddings, dtype=np.float32)
            
            # 如果索引不存在，创建新索引
            if self.index is None:
                embedding_dim = embeddings_np.shape[1]
                
                # 根据配置选择索引类型
                if self.use_hnsw:
                    # 创建HNSW索引，适合大规模数据检索
                    # 使用正确的构造函数参数：维度、M
                    self.index = faiss.IndexHNSWFlat(embedding_dim, self.m, faiss.METRIC_L2)
                    
                    # 设置HNSW参数
                    faiss.ParameterSpace().set_index_parameter(self.index, "efConstruction", self.ef_construction)
                    faiss.ParameterSpace().set_index_parameter(self.index, "efSearch", self.ef_search)
                    
                    self.logger.info(f"创建新的HNSW索引，维度: {embedding_dim}, M: {self.m}, efConstruction: {self.ef_construction}")
                else:
                    # 创建FlatL2索引，适合小规模数据
                    self.index = faiss.IndexFlatL2(embedding_dim)
                    self.logger.info(f"创建新的FAISS FlatL2索引，维度: {embedding_dim}")
            
            # 添加嵌入到索引
            self.index.add(embeddings_np)
            
            # 添加文档到文档列表
            self.documents.extend(documents)
            
            # 保存向量存储
            self._save_vector_store()
            
            self.logger.info(f"成功添加{len(documents)}个文档到向量存储")
            return True
        except Exception as e:
            self.logger.error(f"添加文档到向量存储失败: {e}")
            return False
    
    def search_similar(self, query_embedding: List[float], k: int = 5, metadata_filter: Dict[str, Any] = None) -> List[Tuple[Document, float]]:
        """
        搜索相似文档
        :param query_embedding: 查询嵌入
        :param k: 返回的相似文档数量
        :param metadata_filter: 元数据过滤条件，键值对形式
        :return: 相似文档列表，包含文档和相似度分数
        """
        if not query_embedding or not self.index:
            self.logger.error("无效的查询嵌入或索引不存在")
            return []
        
        try:
            # 将查询嵌入转换为numpy数组
            query_np = np.array([query_embedding], dtype=np.float32)
            
            # 设置HNSW搜索参数
            if self.use_hnsw:
                faiss.ParameterSpace().set_index_parameter(self.index, "efSearch", self.ef_search)
            
            # 执行相似性搜索，获取更多结果以便过滤
            search_k = k * 3  # 获取更多结果，用于后续过滤
            distances, indices = self.index.search(query_np, search_k)
            
            # 构建结果列表
            results = []
            for i in range(len(indices[0])):
                idx = indices[0][i]
                distance = distances[0][i]
                
                if idx < len(self.documents):
                    document = self.documents[idx]
                    
                    # 应用元数据过滤
                    if metadata_filter:
                        match = True
                        for key, value in metadata_filter.items():
                            if key not in document.metadata or document.metadata[key] != value:
                                match = False
                                break
                        if not match:
                            continue
                    
                    results.append((document, distance))
                    
                    # 如果已经收集到足够的结果，提前结束
                    if len(results) >= k:
                        break
            
            self.logger.info(f"相似性搜索完成，找到{len(results)}个相似文档")
            return results
        except Exception as e:
            self.logger.error(f"搜索相似文档失败: {e}")
            return []
    
    def clear_vector_store(self):
        """
        清空向量存储
        :return: 是否清空成功
        """
        try:
            # 重置索引和文档列表
            self.index = None
            self.documents = []
            
            # 删除磁盘上的向量存储文件
            if os.path.exists(self.index_path):
                os.remove(self.index_path)
            if os.path.exists(self.documents_path):
                os.remove(self.documents_path)
            
            self.logger.info("向量存储已清空")
            return True
        except Exception as e:
            self.logger.error(f"清空向量存储失败: {e}")
            return False
    
    def get_document_count(self) -> int:
        """
        获取文档数量
        :return: 文档数量
        """
        return len(self.documents)
    
    def get_index_size(self) -> int:
        """
        获取索引大小
        :return: 索引大小
        """
        if self.index:
            return self.index.ntotal
        return 0
