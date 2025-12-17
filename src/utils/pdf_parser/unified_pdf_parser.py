"""
统一PDF解析器接口
支持多种解析引擎：纯CPU引擎（pdfplumber + PyMuPDF）和GPU加速引擎（PaddlePaddle PP-StructureV3）
"""

import os
import json
import hashlib
import concurrent.futures
from typing import List, Dict, Any, Optional, Callable
import logging

logger = logging.getLogger(__name__)

class UnifiedPDFParser:
    """统一PDF解析器接口"""
    
    # 解析引擎类型
    ENGINE_CPU = "cpu"
    ENGINE_GPU = "gpu"
    ENGINE_LIGHT = "light"
    ENGINE_DEEPSEEK = "deepseek"
    
    def __init__(self, engine: str = None, use_gpu: bool = False, cache_dir: str = None, max_workers: int = None):
        """
        初始化统一PDF解析器
        
        :param engine: 解析引擎类型，可选值：cpu, gpu, light
        :param use_gpu: 是否使用GPU
        :param cache_dir: 缓存目录路径
        :param max_workers: 最大并行工作线程数
        """
        self.engine = engine
        self.use_gpu = use_gpu
        self.cache_dir = cache_dir or os.path.join(os.getcwd(), ".pdf_cache")
        self.max_workers = max_workers or min(4, os.cpu_count())
        
        # 确保缓存目录存在
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # 当前使用的解析器实例
        self._parser_instance = None
        self._current_engine = None
        
    def _get_parser(self, pdf_path: str = None) -> Any:
        """
        获取解析器实例，根据配置自动选择合适的解析引擎
        
        :param pdf_path: PDF文件路径，用于自动检测最佳解析引擎
        :return: 解析器实例
        """
        if self._parser_instance is not None:
            return self._parser_instance
        
        # 根据配置或自动检测选择解析引擎
        engine = self.engine
        if engine is None:
            engine = self._auto_detect_engine(pdf_path)
        
        self._current_engine = engine
        logger.info(f"选择解析引擎: {engine}")
        
        # 根据选择的引擎创建解析器实例
        if engine == self.ENGINE_CPU:
            from .cpu_pdf_parser import CPUPDFParser
            self._parser_instance = CPUPDFParser()
        elif engine == self.ENGINE_GPU:
            from .paddle_pdf_parser import PaddlePDFParser
            self._parser_instance = PaddlePDFParser(use_gpu=self.use_gpu)
        elif engine == self.ENGINE_LIGHT:
            from .light_pdf_parser import LightPDFParser
            self._parser_instance = LightPDFParser()
        elif engine == self.ENGINE_DEEPSEEK:
            from .deepseek_pdf_parser import DeepSeekOCRParser
            self._parser_instance = DeepSeekOCRParser(use_gpu=self.use_gpu)
        else:
            raise ValueError(f"不支持的解析引擎类型: {engine}")
        
        return self._parser_instance
    
    def _auto_detect_engine(self, pdf_path: str = None) -> str:
        """
        自动检测最佳解析引擎
        
        :param pdf_path: PDF文件路径，用于检测PDF类型
        :return: 最佳解析引擎类型
        """
        # 检测是否安装了PaddlePaddle
        has_paddle = False
        try:
            import paddle
            paddle.disable_signal_handler()
            has_paddle = True
        except ImportError:
            has_paddle = False
        
        # 检测是否安装了DeepSeek-OCR所需的依赖
        has_transformers = False
        try:
            import transformers
            has_transformers = True
        except ImportError:
            has_transformers = False
        
        # 检测GPU是否可用
        gpu_available = False
        try:
            import torch
            gpu_available = torch.cuda.is_available()
        except Exception as e:
            logger.warning(f"检测GPU可用性时出错: {str(e)}")
            gpu_available = False
        
        logger.info(f"环境状态: PaddlePaddle已安装={has_paddle}, Transformers已安装={has_transformers}, GPU可用={gpu_available}, 要求使用GPU={self.use_gpu}")
        
        # 如果没有提供PDF路径，使用默认引擎
        if pdf_path is None:
            if has_paddle:
                return self.ENGINE_CPU  # 即使安装了PaddlePaddle，默认也使用CPU引擎，避免GPU问题
            else:
                return self.ENGINE_CPU
        
        # 分析PDF文件特性
        pdf_size = os.path.getsize(pdf_path)
        
        try:
            # 检查PDF页数
            import PyPDF2
            with open(pdf_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                num_pages = len(pdf_reader.pages)
            
            # 尝试检测PDF是否为扫描版（通过检查文本内容）
            is_scanned = False
            if num_pages > 0:
                first_page = pdf_reader.pages[0]
                text = first_page.extract_text()
                # 如果第一页文本非常少，可能是扫描版PDF
                if len(text.strip()) < 100:
                    is_scanned = True
            
            # 根据PDF特性选择引擎
            if is_scanned and has_transformers:
                # 扫描版PDF，优先使用DeepSeek-OCR
                logger.info(f"检测到扫描版PDF，将使用DeepSeek-OCR引擎")
                return self.ENGINE_DEEPSEEK
            elif pdf_size < 10 * 1024 * 1024 and num_pages < 50:
                # 小文件，使用轻量级引擎
                return self.ENGINE_LIGHT
            elif pdf_size < 50 * 1024 * 1024 and num_pages < 200:
                # 中等大小文件，使用CPU引擎
                return self.ENGINE_CPU
            else:
                # 大文件，优先使用GPU引擎（如果可用）
                if has_paddle and self.use_gpu and gpu_available:
                    # 检查GPU内存是否足够
                    try:
                        import torch
                        gpu_memory = torch.cuda.get_device_properties(0).total_memory
                        # 如果GPU内存小于2GB，使用CPU引擎
                        if gpu_memory < 2 * 1024 * 1024 * 1024:
                            logger.info(f"GPU内存不足({gpu_memory / (1024*1024*1024):.2f}GB)，将使用CPU引擎")
                            return self.ENGINE_CPU
                        logger.info(f"GPU可用且内存充足，将使用GPU引擎")
                        return self.ENGINE_GPU
                    except Exception as e:
                        logger.warning(f"无法检测GPU内存: {str(e)}，将使用CPU引擎")
                        return self.ENGINE_CPU
                else:
                    return self.ENGINE_CPU
        except Exception as e:
            logger.warning(f"无法分析PDF文件特性: {str(e)}，将使用默认引擎")
            return self.ENGINE_CPU
    
    def _get_cache_key(self, pdf_path: str, operation: str = "parse", params: Dict[str, Any] = None) -> str:
        """
        获取PDF文件的缓存键
        
        :param pdf_path: PDF文件路径
        :param operation: 操作类型（parse, text, tables等）
        :param params: 操作参数，用于生成更精确的缓存键
        :return: 缓存键
        """
        # 计算PDF文件的SHA256哈希值
        sha256_hash = hashlib.sha256()
        with open(pdf_path, "rb") as f:
            # 分块读取文件，避免内存占用过大
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        
        # 获取解析器版本信息，用于缓存验证
        parser_version = "1.0"  # 实际应用中可以从版本文件或配置中获取
        
        # 结合多种因素生成缓存键
        cache_components = [
            sha256_hash.hexdigest(),
            self._current_engine,
            operation,
            parser_version
        ]
        
        # 添加参数信息到缓存键
        if params:
            # 对参数进行排序，确保相同参数生成相同的缓存键
            sorted_params = sorted(params.items())
            param_str = "_".join([f"{k}_{v}" for k, v in sorted_params])
            cache_components.append(param_str)
        
        cache_key = "_".join(cache_components)
        return cache_key
    
    def _get_cache_file(self, pdf_path: str, operation: str = "parse", params: Dict[str, Any] = None, extension: str = "json") -> str:
        """
        获取缓存文件路径
        
        :param pdf_path: PDF文件路径
        :param operation: 操作类型（parse, text, tables等）
        :param params: 操作参数，用于生成更精确的缓存键
        :param extension: 缓存文件扩展名
        :return: 缓存文件路径
        """
        cache_key = self._get_cache_key(pdf_path, operation, params)
        return os.path.join(self.cache_dir, f"{cache_key}.{extension}")
    
    def _record_performance_metrics(self, pdf_path: str, parse_time: float, pdf_size: int, engine: str, from_cache: bool) -> None:
        """
        记录解析性能指标
        
        :param pdf_path: PDF文件路径
        :param parse_time: 解析时间（秒）
        :param pdf_size: PDF文件大小（字节）
        :param engine: 使用的解析引擎
        :param from_cache: 是否来自缓存
        """
        import os
        import json
        from datetime import datetime
        
        # 生成指标记录
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "pdf_path": pdf_path,
            "pdf_filename": os.path.basename(pdf_path),
            "pdf_size_bytes": pdf_size,
            "pdf_size_mb": round(pdf_size / (1024 * 1024), 2),
            "parse_time_seconds": round(parse_time, 3),
            "engine_used": engine,
            "from_cache": from_cache,
            "system_cpu_count": os.cpu_count(),
            "max_workers": self.max_workers
        }
        
        # 记录日志
        logger.info(f"PDF解析性能指标: {json.dumps(metrics, ensure_ascii=False)}")
        
        # 保存指标到文件（可选，用于后续分析）
        metrics_file = os.path.join(self.cache_dir, "parse_metrics.jsonl")
        try:
            with open(metrics_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(metrics, ensure_ascii=False) + "\n")
        except Exception as e:
            logger.warning(f"保存性能指标失败: {str(e)}")
    
    def _read_cache(self, pdf_path: str, operation: str = "parse", params: Dict[str, Any] = None, extension: str = "json") -> Optional[Any]:
        """
        读取缓存的解析结果
        
        :param pdf_path: PDF文件路径
        :param operation: 操作类型（parse, text, tables等）
        :param params: 操作参数，用于生成更精确的缓存键
        :param extension: 缓存文件扩展名
        :return: 缓存的解析结果，如果不存在则返回None
        """
        cache_file = self._get_cache_file(pdf_path, operation, params, extension)
        if not os.path.exists(cache_file):
            return None
        
        try:
            if extension == "json":
                with open(cache_file, "r", encoding="utf-8") as f:
                    result = json.load(f)
            else:
                with open(cache_file, "r", encoding="utf-8") as f:
                    result = f.read()
            logger.info(f"从缓存中读取解析结果: {cache_file}")
            return result
        except Exception as e:
            logger.warning(f"读取缓存失败: {str(e)}")
            return None
    
    def _write_cache(self, pdf_path: str, result: Any, operation: str = "parse", params: Dict[str, Any] = None, extension: str = "json") -> None:
        """
        写入解析结果到缓存
        
        :param pdf_path: PDF文件路径
        :param result: 解析结果
        :param operation: 操作类型（parse, text, tables等）
        :param params: 操作参数，用于生成更精确的缓存键
        :param extension: 缓存文件扩展名
        """
        cache_file = self._get_cache_file(pdf_path, operation, params, extension)
        try:
            if extension == "json":
                with open(cache_file, "w", encoding="utf-8") as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
            else:
                with open(cache_file, "w", encoding="utf-8") as f:
                    f.write(result)
            logger.info(f"解析结果已缓存到: {cache_file}")
        except Exception as e:
            logger.warning(f"写入缓存失败: {str(e)}")
    
    def parse_pdf(self, pdf_path: str, output_dir: str = None, use_cache: bool = True, max_retries: int = 2) -> Dict[str, Any]:
        """
        解析PDF文件，提取结构化信息
        
        :param pdf_path: PDF文件路径
        :param output_dir: 输出目录，用于保存中间结果
        :param use_cache: 是否使用缓存
        :param max_retries: 最大重试次数
        :return: 结构化解析结果
        """
        import time
        
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")
        
        # 记录PDF文件信息
        pdf_size = os.path.getsize(pdf_path)
        start_time = time.time()
        from_cache = False
        
        # 检查缓存
        if use_cache:
            cached_result = self._read_cache(pdf_path, "parse")
            if cached_result is not None:
                from_cache = True
                end_time = time.time()
                # 记录缓存命中性能指标
                parse_time = end_time - start_time
                self._record_performance_metrics(pdf_path, parse_time, pdf_size, self._current_engine, from_cache)
                return cached_result
        
        # 尝试使用不同的引擎进行解析
        engines_to_try = [self._auto_detect_engine(pdf_path)]
        
        # 添加备选引擎
        if engines_to_try[0] == self.ENGINE_GPU:
            engines_to_try.extend([self.ENGINE_CPU, self.ENGINE_LIGHT, self.ENGINE_DEEPSEEK])
        elif engines_to_try[0] == self.ENGINE_CPU:
            engines_to_try.extend([self.ENGINE_LIGHT, self.ENGINE_GPU if self.use_gpu else None, self.ENGINE_DEEPSEEK])
        elif engines_to_try[0] == self.ENGINE_LIGHT:
            engines_to_try.extend([self.ENGINE_CPU, self.ENGINE_GPU if self.use_gpu else None, self.ENGINE_DEEPSEEK])
        elif engines_to_try[0] == self.ENGINE_DEEPSEEK:
            engines_to_try.extend([self.ENGINE_CPU, self.ENGINE_LIGHT, self.ENGINE_GPU if self.use_gpu else None])
        
        # 移除重复和None值
        engines_to_try = list(filter(None, list(dict.fromkeys(engines_to_try))))
        
        result = None
        selected_engine = None
        
        # 尝试不同的引擎解析
        for engine in engines_to_try[:max_retries + 1]:
            try:
                logger.info(f"尝试使用引擎 {engine} 解析PDF文件: {pdf_path}")
                
                # 创建新的解析器实例
                if engine == self.ENGINE_CPU:
                    from .cpu_pdf_parser import CPUPDFParser
                    parser = CPUPDFParser()
                elif engine == self.ENGINE_GPU:
                    from .paddle_pdf_parser import PaddlePDFParser
                    parser = PaddlePDFParser(use_gpu=self.use_gpu)
                elif engine == self.ENGINE_LIGHT:
                    from .light_pdf_parser import LightPDFParser
                    parser = LightPDFParser()
                elif engine == self.ENGINE_DEEPSEEK:
                    from .deepseek_pdf_parser import DeepSeekOCRParser
                    parser = DeepSeekOCRParser(use_gpu=self.use_gpu)
                else:
                    continue
                
                # 更新当前引擎
                self._current_engine = engine
                
                # 解析PDF文件
                result = parser.parse_pdf(pdf_path, output_dir)
                
                # 验证结果
                if result and (result.get("balance_sheet") or result.get("income_statement") or result.get("cash_flow_statement")):
                    selected_engine = engine
                    logger.info(f"使用引擎 {engine} 成功解析PDF文件: {pdf_path}")
                    break
                else:
                    logger.warning(f"引擎 {engine} 解析结果不完整: {pdf_path}")
                    continue
                    
            except Exception as e:
                logger.error(f"使用引擎 {engine} 解析PDF文件失败: {pdf_path}, 错误: {str(e)}")
                continue
        
        if not result:
            raise Exception(f"尝试所有可用引擎后，仍无法解析PDF文件: {pdf_path}")
        
        # 写入缓存
        if use_cache:
            self._write_cache(pdf_path, result, "parse")
        
        # 记录性能指标
        end_time = time.time()
        parse_time = end_time - start_time
        self._record_performance_metrics(pdf_path, parse_time, pdf_size, selected_engine, from_cache)
        
        return result
    
    def parse_pdf_parallel(self, pdf_path: str, output_dir: str = None, use_cache: bool = True, max_retries: int = 2) -> Dict[str, Any]:
        """
        并行解析PDF文件，提取结构化信息
        
        :param pdf_path: PDF文件路径
        :param output_dir: 输出目录，用于保存中间结果
        :param use_cache: 是否使用缓存
        :param max_retries: 最大重试次数
        :return: 结构化解析结果
        """
        # 直接调用parse_pdf方法，利用其现有的重试逻辑
        return self.parse_pdf(pdf_path, output_dir, use_cache, max_retries)
    
    def extract_text(self, pdf_path: str, page_numbers: List[int] = None, use_cache: bool = True) -> str:
        """
        从PDF文件中提取文本
        
        :param pdf_path: PDF文件路径
        :param page_numbers: 要提取的页面编号列表，None表示提取所有页面
        :param use_cache: 是否使用缓存
        :return: 提取的文本内容
        """
        # 检查缓存
        if use_cache:
            params = {"page_numbers": page_numbers}
            cached_text = self._read_cache(pdf_path, "text", params, "txt")
            if cached_text is not None:
                return cached_text
        
        # 获取解析器实例
        parser = self._get_parser(pdf_path)
        
        # 提取文本
        text = parser.extract_text(pdf_path, page_numbers)
        
        # 写入缓存
        if use_cache:
            params = {"page_numbers": page_numbers}
            self._write_cache(pdf_path, text, "text", params, "txt")
        
        return text
    
    def extract_tables(self, pdf_path: str, page_numbers: List[int] = None, use_cache: bool = True) -> List[Dict[str, Any]]:
        """
        从PDF文件中提取表格
        
        :param pdf_path: PDF文件路径
        :param page_numbers: 要提取的页面编号列表，None表示提取所有页面
        :param use_cache: 是否使用缓存
        :return: 提取的表格列表
        """
        # 检查缓存
        if use_cache:
            params = {"page_numbers": page_numbers}
            cached_tables = self._read_cache(pdf_path, "tables", params, "json")
            if cached_tables is not None:
                return cached_tables
        
        # 获取解析器实例
        parser = self._get_parser(pdf_path)
        
        # 提取表格
        tables = parser.extract_tables(pdf_path, page_numbers)
        
        # 写入缓存
        if use_cache:
            params = {"page_numbers": page_numbers}
            self._write_cache(pdf_path, tables, "tables", params, "json")
        
        return tables
    
    def parse_multiple_pdfs(self, pdf_paths: List[str], output_dir: str = None, use_cache: bool = True) -> Dict[str, Dict[str, Any]]:
        """
        并行解析多个PDF文件
        
        :param pdf_paths: PDF文件路径列表
        :param output_dir: 输出目录，用于保存中间结果
        :param use_cache: 是否使用缓存
        :return: 解析结果字典，键为PDF文件路径，值为解析结果
        """
        if not isinstance(pdf_paths, list) or len(pdf_paths) == 0:
            raise ValueError("PDF文件路径列表不能为空")
        
        # 过滤不存在的文件
        valid_pdf_paths = []
        for pdf_path in pdf_paths:
            if os.path.exists(pdf_path):
                valid_pdf_paths.append(pdf_path)
            else:
                logger.warning(f"PDF文件不存在，将跳过: {pdf_path}")
        
        if not valid_pdf_paths:
            raise ValueError("没有有效的PDF文件路径")
        
        # 使用线程池并行解析PDF文件
        results = {}
        
        def parse_single_pdf(pdf_path):
            """解析单个PDF文件"""
            try:
                return pdf_path, self.parse_pdf(pdf_path, output_dir, use_cache)
            except Exception as e:
                logger.error(f"解析PDF文件失败: {pdf_path}, 错误: {str(e)}")
                return pdf_path, None
        
        # 并行处理
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_pdf = {
                executor.submit(parse_single_pdf, pdf_path): pdf_path
                for pdf_path in valid_pdf_paths
            }
            
            # 处理结果
            for future in concurrent.futures.as_completed(future_to_pdf):
                pdf_path, result = future.result()
                if result:
                    results[pdf_path] = result
                else:
                    logger.warning(f"PDF文件解析结果为空: {pdf_path}")
        
        return results
    
    def to_json(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为JSON字符串
        
        :param structured_result: 结构化解析结果
        :return: JSON字符串
        """
        parser = self._get_parser()
        return parser.to_json(structured_result)
    
    def to_markdown(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为Markdown格式
        
        :param structured_result: 结构化解析结果
        :return: Markdown字符串
        """
        parser = self._get_parser()
        return parser.to_markdown(structured_result)
    
    def to_html(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为HTML格式
        
        :param structured_result: 结构化解析结果
        :return: HTML字符串
        """
        parser = self._get_parser()
        return parser.to_html(structured_result)
    
    def close(self):
        """关闭并释放资源"""
        if self._parser_instance is not None:
            self._parser_instance.close()
            self._parser_instance = None
            logger.info("PDF解析器已关闭")
    
    def __del__(self):
        """析构函数，自动关闭资源"""
        self.close()


def get_pdf_parser(engine: str = None, use_gpu: bool = False, cache_dir: str = None, max_workers: int = None) -> UnifiedPDFParser:
    """
    获取统一PDF解析器实例
    
    :param engine: 解析引擎类型，可选值：cpu, gpu, light
    :param use_gpu: 是否使用GPU
    :param cache_dir: 缓存目录路径
    :param max_workers: 最大并行工作线程数
    :return: 统一PDF解析器实例
    """
    return UnifiedPDFParser(engine=engine, use_gpu=use_gpu, cache_dir=cache_dir, max_workers=max_workers)
