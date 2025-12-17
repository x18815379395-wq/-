"""
PDF 解析核心模块，基于 PaddlePaddle PP-StructureV3
支持：文本提取、表格识别、图像提取、布局分析
"""

import os
import json
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

# 尝试导入 Paddle 相关模块，若失败则设置标志
_AVAILABLE = False
PPStructure = None

try:
    from paddleocr import PPStructureV3 as PPStructure
    _AVAILABLE = True
except ImportError as e:
    logger.warning(f"PaddlePaddle 相关模块导入失败: {str(e)}")
    logger.warning("请安装 PaddlePaddle 和 PaddleOCR 以使用 PDF 解析功能")
    logger.warning("GPU版本安装命令: pip install paddlepaddle-gpu paddleocr")
    logger.warning("CPU版本安装命令: pip install paddlepaddle paddleocr")

class PaddlePDFParser:
    """基于 PaddlePaddle PP-StructureV3 的 PDF 解析器"""
    
    def _check_availability(self):
        """检查 PaddlePaddle 是否可用"""
        if not _AVAILABLE:
            raise RuntimeError(
                "PaddlePaddle 模块不可用，无法使用 PDF 解析功能。\n" +
                "请安装 PaddlePaddle 和 PaddleOCR 以使用完整功能：\n" +
                "GPU版本安装命令: pip install paddlepaddle-gpu paddleocr\n" +
                "CPU版本安装命令: pip install paddlepaddle paddleocr"
            )
    
    def __init__(self, use_gpu: bool = False, model_dir: str = None, lang: str = 'ch', table_max_len: int = 4096, 
                 layout_type: str = 'kie', det_limit_side_len: int = 960, det_db_thresh: float = 0.3, 
                 det_db_box_thresh: float = 0.6, det_db_unclip_ratio: float = 1.5, rec_batch_num: int = 6, 
                 use_angle_cls: bool = True, cls_batch_num: int = 6, enable_mkldnn: bool = False, 
                 cpu_threads: int = 4, enable_mkldnn_accuracy: bool = False):
        """
        初始化 PDF 解析器
        
        :param use_gpu: 是否使用 GPU 推理
        :param model_dir: 本地模型目录路径，用于指定模型权重位置
        :param lang: 语言，默认中文
        :param table_max_len: 表格最大长度
        :param layout_type: 布局分析类型，可选 'kie' 或 'table'
        :param det_limit_side_len: 检测模型限制的边长
        :param det_db_thresh: 检测模型的阈值
        :param det_db_box_thresh: 检测模型的框阈值
        :param det_db_unclip_ratio: 检测模型的扩展比例
        :param rec_batch_num: 识别批量大小
        :param use_angle_cls: 是否使用角度分类
        :param cls_batch_num: 角度分类批量大小
        :param enable_mkldnn: 是否启用 MKL-DNN 加速
        :param cpu_threads: CPU 线程数
        :param enable_mkldnn_accuracy: 是否启用 MKL-DNN 精度模式
        """
        self.use_gpu = use_gpu
        self.model_dir = model_dir
        self.lang = lang
        self.table_max_len = table_max_len
        self.layout_type = layout_type
        self.det_limit_side_len = det_limit_side_len
        self.det_db_thresh = det_db_thresh
        self.det_db_box_thresh = det_db_box_thresh
        self.det_db_unclip_ratio = det_db_unclip_ratio
        self.rec_batch_num = rec_batch_num
        self.use_angle_cls = use_angle_cls
        self.cls_batch_num = cls_batch_num
        self.enable_mkldnn = enable_mkldnn
        self.cpu_threads = cpu_threads
        self.enable_mkldnn_accuracy = enable_mkldnn_accuracy
        self.engine = None
        self.model_cache = {}  # 模型缓存
        
    def _initialize_engine(self):
        """初始化 PPStructureV3 引擎"""
        if not self.engine:
            self._check_availability()
            try:
                logger.info(f"正在初始化 PPStructureV3 引擎，使用 GPU: {self.use_gpu}")
                
                # 生成缓存键，基于所有配置参数
                cache_key = f"{self.use_gpu}_{self.model_dir}_{self.lang}_{self.table_max_len}_{self.layout_type}_{self.det_limit_side_len}_{self.det_db_thresh}_{self.det_db_box_thresh}_{self.det_db_unclip_ratio}_{self.rec_batch_num}_{self.use_angle_cls}_{self.cls_batch_num}_{self.enable_mkldnn}_{self.cpu_threads}_{self.enable_mkldnn_accuracy}"
                
                # 检查缓存中是否已存在该配置的引擎
                if cache_key in self.model_cache:
                    logger.info("从缓存中加载 PPStructureV3 引擎")
                    self.engine = self.model_cache[cache_key]
                    logger.info("PPStructureV3 引擎加载成功")
                    return
                
                # 配置参数
                config = {
                    'use_gpu': self.use_gpu,
                    'lang': self.lang,
                    'table_max_len': self.table_max_len,
                    'layout_type': self.layout_type,
                    'det_limit_side_len': self.det_limit_side_len,
                    'det_db_thresh': self.det_db_thresh,
                    'det_db_box_thresh': self.det_db_box_thresh,
                    'det_db_unclip_ratio': self.det_db_unclip_ratio,
                    'rec_batch_num': self.rec_batch_num,
                    'use_angle_cls': self.use_angle_cls,
                    'cls_batch_num': self.cls_batch_num,
                    'enable_mkldnn': self.enable_mkldnn,
                    'cpu_threads': self.cpu_threads,
                    'enable_mkldnn_accuracy': self.enable_mkldnn_accuracy
                }
                
                # 如果提供了本地模型目录，添加到配置中
                if self.model_dir and os.path.exists(self.model_dir):
                    config['model_dir'] = self.model_dir
                    logger.info(f"使用本地模型目录: {self.model_dir}")
                
                # 初始化 PPStructureV3 引擎
                self.engine = PPStructure(**config)
                
                # 将引擎缓存起来
                self.model_cache[cache_key] = self.engine
                
                logger.info("PPStructureV3 引擎初始化成功")
            except Exception as e:
                logger.error(f"初始化 PPStructureV3 引擎失败: {str(e)}")
                # 详细记录错误信息，便于调试
                logger.exception("PPStructureV3 引擎初始化异常详情:")
                raise Exception(f"PDF 解析引擎初始化失败: {str(e)}")
    
    def parse_pdf(self, pdf_path: str, output_dir: str = None, dpi: int = 300, max_retries: int = 2) -> Dict[str, Any]:
        """
        解析 PDF 文件，提取结构化信息
        
        :param pdf_path: PDF 文件路径
        :param output_dir: 输出目录，用于保存中间结果
        :param dpi: PDF 渲染 DPI，建议 300-400
        :param max_retries: 最大重试次数
        :return: 结构化解析结果
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF 文件不存在: {pdf_path}")
        
        import time
        
        # 初始化引擎
        self._initialize_engine()
        
        # 重试机制
        for retry in range(max_retries + 1):
            try:
                logger.info(f"开始解析 PDF 文件: {pdf_path} (重试: {retry}/{max_retries})")
                start_time = time.time()
                
                # 调用 PPStructure 进行解析
                result = self.engine(pdf_path)
                
                # 保存结构结果（如果提供了输出目录）
                if output_dir:
                    from paddleocr import save_structure_res
                    os.makedirs(output_dir, exist_ok=True)
                    save_structure_res(result, output_dir, os.path.basename(pdf_path))
                    logger.info(f"解析结果已保存到: {output_dir}")
                
                # 转换为统一的结构化格式
                structured_result = self._convert_to_structured_format(result)
                
                parse_time = time.time() - start_time
                logger.info(f"PDF 文件解析完成，共提取 {len(structured_result['pages'])} 页，耗时: {parse_time:.2f}秒")
                
                # 添加性能指标到结果中
                structured_result["metadata"]["parse_time_seconds"] = round(parse_time, 2)
                structured_result["metadata"]["retry_count"] = retry
                structured_result["metadata"]["engine_config"] = {
                    "use_gpu": self.use_gpu,
                    "lang": self.lang,
                    "layout_type": self.layout_type
                }
                
                return structured_result
                
            except Exception as e:
                logger.error(f"PDF 解析失败 (重试: {retry}/{max_retries}): {str(e)}")
                logger.exception("PDF 解析异常详情:")
                
                # 如果是最后一次重试，抛出异常
                if retry == max_retries:
                    raise Exception(f"PDF 解析失败，已重试 {max_retries} 次: {str(e)}")
                
                # 否则，等待一段时间后重试
                wait_time = 2 ** retry  # 指数退避策略
                logger.info(f"等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
                
                # 尝试重新初始化引擎
                logger.info("重新初始化 PPStructureV3 引擎...")
                self.engine = None
                self._initialize_engine()
    
    def _convert_to_structured_format(self, raw_result: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        将 PPStructure 原始结果转换为统一的结构化格式
        
        :param raw_result: PPStructure 原始解析结果
        :return: 统一结构化格式的解析结果
        """
        structured_result = {
            "metadata": {
                "total_pages": len(raw_result),
                "parsing_engine": "PaddlePaddle PP-StructureV3"
            },
            "pages": []
        }
        
        for page_num, page_result in enumerate(raw_result):
            page_data = {
                "page_number": page_num + 1,
                "elements": [],
                "reading_order": []
            }
            
            element_id_counter = 0
            
            for item in page_result:
                element = {
                    "id": f"element_{page_num+1}_{element_id_counter}",
                    "type": item["type"],
                    "bbox": item.get("bbox", []),
                    "confidence": item.get("confidence", 0.0),
                    "page_number": page_num + 1
                }
                
                if item["type"] == "table":
                    # 表格类型
                    element["content"] = item["res"].get("html", "")
                    element["cells"] = item["res"].get("cells", [])
                    element["rows"] = item["res"].get("rows", 0)
                    element["cols"] = item["res"].get("cols", 0)
                    # 提取表格内容为二维数组，便于后续处理
                    table_array = []
                    for i in range(element["rows"]):
                        row_data = []
                        for j in range(element["cols"]):
                            cell_text = ""
                            for cell in element["cells"]:
                                if cell["row_idx"] == i and cell["col_idx"] == j:
                                    cell_text = cell.get("text", "")
                                    break
                            row_data.append(cell_text)
                        table_array.append(row_data)
                    element["table_array"] = table_array
                    
                elif item["type"] in ["text", "title", "paragraph", "list", "header", "footer", "caption"]:
                    # 文本类型和布局元素类型
                    text_lines = item["res"]
                    element["content"] = "\n".join([line["text"] for line in text_lines])
                    element["lines"] = text_lines
                    # 提取单行文本的坐标信息，便于证据追溯
                    element["line_bboxes"] = [line.get("bbox", []) for line in text_lines]
                    
                elif item["type"] == "image":
                    # 图像类型
                    element["path"] = item.get("img_path", "")
                    element["width"] = item.get("img_width", 0)
                    element["height"] = item.get("img_height", 0)
                
                # 添加到页面元素列表
                page_data["elements"].append(element)
                # 添加到阅读顺序列表
                page_data["reading_order"].append(element["id"])
                
                element_id_counter += 1
            
            structured_result["pages"].append(page_data)
        
        return structured_result
    
    def to_json(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为 JSON 字符串
        
        :param structured_result: 结构化解析结果
        :return: JSON 字符串
        """
        return json.dumps(structured_result, ensure_ascii=False, indent=2)
    
    def to_markdown(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为 Markdown 格式
        
        :param structured_result: 结构化解析结果
        :return: Markdown 字符串
        """
        md_content = "# PDF 解析结果\n\n"
        
        for page in structured_result["pages"]:
            md_content += f"## 第 {page['page_number']} 页\n\n"
            
            for element in page["elements"]:
                if element["type"] == "title":
                    md_content += f"# {element['content']}\n\n"
                elif element["type"] == "paragraph":
                    md_content += f"{element['content']}\n\n"
                elif element["type"] == "list":
                    lines = element["content"].split("\n")
                    for line in lines:
                        md_content += f"- {line}\n"
                    md_content += "\n"
                elif element["type"] == "table":
                    md_content += f"{element['content']}\n\n"
                elif element["type"] == "image":
                    md_content += f"![图像]({element['path']})\n\n"
                elif element["type"] == "header":
                    md_content += f"> **页眉**: {element['content']}\n\n"
                elif element["type"] == "footer":
                    md_content += f"> **页脚**: {element['content']}\n\n"
        
        return md_content
    
    def to_html(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为 HTML 格式
        
        :param structured_result: 结构化解析结果
        :return: HTML 字符串
        """
        html_content = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PDF 解析结果</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .page { margin-bottom: 40px; padding: 20px; border: 1px solid #ddd; }
        .title { font-size: 24px; font-weight: bold; margin: 10px 0; }
        .paragraph { margin: 10px 0; line-height: 1.6; }
        .table { margin: 20px 0; border-collapse: collapse; width: 100%; }
        .table td, .table th { border: 1px solid #ddd; padding: 8px; text-align: left; }
        .table th { background-color: #f2f2f2; }
        .image { margin: 20px 0; text-align: center; }
        .header { color: #666; font-size: 14px; margin: 5px 0; }
        .footer { color: #666; font-size: 14px; margin: 5px 0; text-align: right; }
        .list { margin: 10px 0; padding-left: 20px; }
    </style>
</head>
<body>
    <h1>PDF 解析结果</h1>
"""
        
        for page in structured_result["pages"]:
            html_content += f"<div class='page'><h2>第 {page['page_number']} 页</h2>"
            
            for element in page["elements"]:
                if element["type"] == "title":
                    html_content += f"<div class='title'>{element['content']}</div>"
                elif element["type"] == "paragraph":
                    html_content += f"<div class='paragraph'>{element['content']}</div>"
                elif element["type"] == "list":
                    html_content += f"<ul class='list'><li>{element['content'].replace('\n', '</li><li>')}</li></ul>"
                elif element["type"] == "table":
                    html_content += f"<div class='table-container'>{element['content']}</div>"
                elif element["type"] == "image":
                    html_content += f"<div class='image'><img src='{element['path']}' alt='图像' /></div>"
                elif element["type"] == "header":
                    html_content += f"<div class='header'>页眉: {element['content']}</div>"
                elif element["type"] == "footer":
                    html_content += f"<div class='footer'>页脚: {element['content']}</div>"
            
            html_content += "</div>"
        
        html_content += "</body></html>"
        return html_content
    
    def close(self):
        """关闭并释放资源"""
        # 释放模型引擎
        if hasattr(self, 'engine') and self.engine:
            # PPStructure 当前版本没有显式的 close 方法，但可以尝试释放资源
            logger.info("关闭 PDF 解析引擎...")
            try:
                # 尝试释放引擎资源
                if hasattr(self.engine, 'close'):
                    self.engine.close()
                elif hasattr(self.engine, '__del__'):
                    self.engine.__del__()
            except Exception as e:
                logger.warning(f"释放引擎资源时出错: {str(e)}")
            finally:
                self.engine = None
            logger.info("PDF 解析引擎已关闭")
        
        # 清理模型缓存
        if hasattr(self, 'model_cache') and self.model_cache:
            logger.info(f"清理模型缓存，共 {len(self.model_cache)} 个模型实例")
            try:
                for cache_key, cached_engine in self.model_cache.items():
                    if cached_engine:
                        try:
                            if hasattr(cached_engine, 'close'):
                                cached_engine.close()
                            elif hasattr(cached_engine, '__del__'):
                                cached_engine.__del__()
                        except Exception as e:
                            logger.warning(f"释放缓存模型 {cache_key} 时出错: {str(e)}")
            except Exception as e:
                logger.warning(f"清理模型缓存时出错: {str(e)}")
            finally:
                self.model_cache.clear()
            logger.info("模型缓存已清理")
        
        # 清理 GPU 内存（如果使用 GPU）
        if hasattr(self, 'use_gpu') and self.use_gpu:
            try:
                import paddle
                # 释放未使用的 GPU 内存
                paddle.device.cuda.empty_cache()
                logger.info("GPU 内存已清理")
            except Exception as e:
                logger.warning(f"清理 GPU 内存时出错: {str(e)}")
    
    def __del__(self):
        """析构函数，自动关闭资源"""
        self.close()


def get_pdf_parser(use_gpu: bool = False, model_dir: str = None, lang: str = 'ch', table_max_len: int = 4096, 
                 layout_type: str = 'kie', det_limit_side_len: int = 960, det_db_thresh: float = 0.3, 
                 det_db_box_thresh: float = 0.6, det_db_unclip_ratio: float = 1.5, rec_batch_num: int = 6, 
                 use_angle_cls: bool = True, cls_batch_num: int = 6, enable_mkldnn: bool = False, 
                 cpu_threads: int = 4, enable_mkldnn_accuracy: bool = False) -> PaddlePDFParser:
    """
    获取 PDF 解析器实例
    
    :param use_gpu: 是否使用 GPU 推理
    :param model_dir: 本地模型目录路径，用于指定模型权重位置
    :param lang: 语言，默认中文
    :param table_max_len: 表格最大长度
    :param layout_type: 布局分析类型，可选 'kie' 或 'table'
    :param det_limit_side_len: 检测模型限制的边长
    :param det_db_thresh: 检测模型的阈值
    :param det_db_box_thresh: 检测模型的框阈值
    :param det_db_unclip_ratio: 检测模型的扩展比例
    :param rec_batch_num: 识别批量大小
    :param use_angle_cls: 是否使用角度分类
    :param cls_batch_num: 角度分类批量大小
    :param enable_mkldnn: 是否启用 MKL-DNN 加速
    :param cpu_threads: CPU 线程数
    :param enable_mkldnn_accuracy: 是否启用 MKL-DNN 精度模式
    :return: PDF 解析器实例
    """
    return PaddlePDFParser(
        use_gpu=use_gpu,
        model_dir=model_dir,
        lang=lang,
        table_max_len=table_max_len,
        layout_type=layout_type,
        det_limit_side_len=det_limit_side_len,
        det_db_thresh=det_db_thresh,
        det_db_box_thresh=det_db_box_thresh,
        det_db_unclip_ratio=det_db_unclip_ratio,
        rec_batch_num=rec_batch_num,
        use_angle_cls=use_angle_cls,
        cls_batch_num=cls_batch_num,
        enable_mkldnn=enable_mkldnn,
        cpu_threads=cpu_threads,
        enable_mkldnn_accuracy=enable_mkldnn_accuracy
    )
