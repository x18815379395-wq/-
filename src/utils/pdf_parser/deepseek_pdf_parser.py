"""
基于DeepSeek-OCR的PDF解析器
"""

import os
import json
import logging
from typing import List, Dict, Any, Optional
from PIL import Image
import pymupdf  # 用于PDF转图像

logger = logging.getLogger(__name__)

class DeepSeekOCRParser:
    """基于DeepSeek-OCR的PDF解析器"""
    
    def __init__(self, use_gpu: bool = False):
        """
        初始化DeepSeek-OCR解析器
        
        :param use_gpu: 是否使用GPU
        """
        self.use_gpu = use_gpu
        self.model = None
        self.tokenizer = None
        self._initialized = False
        
    def _initialize_model(self):
        """
        初始化DeepSeek-OCR模型和分词器
        """
        if self._initialized:
            return
        
        try:
            from transformers import AutoModel, AutoTokenizer
            import torch
            
            model_name = 'deepseek-ai/DeepSeek-OCR'
            
            logger.info(f"正在加载DeepSeek-OCR模型: {model_name}")
            
            # 加载分词器
            self.tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
            
            # 加载模型，使用bfloat16以提高性能
            attn_implementation = 'flash_attention_2' if self.use_gpu else 'eager'
            
            self.model = AutoModel.from_pretrained(
                model_name, 
                _attn_implementation=attn_implementation, 
                trust_remote_code=True, 
                use_safetensors=True
            )
            
            # 将模型移动到GPU或CPU
            device = torch.device('cuda' if self.use_gpu and torch.cuda.is_available() else 'cpu')
            self.model = self.model.eval().to(device).to(torch.bfloat16)
            
            self._initialized = True
            logger.info(f"DeepSeek-OCR模型加载成功，使用设备: {device}")
            
        except Exception as e:
            logger.error(f"加载DeepSeek-OCR模型失败: {str(e)}")
            raise
    
    def _pdf_to_images(self, pdf_path: str) -> List[Image.Image]:
        """
        将PDF文件转换为图像列表
        
        :param pdf_path: PDF文件路径
        :return: 图像列表
        """
        images = []
        
        try:
            # 使用PyMuPDF打开PDF文件
            pdf_doc = pymupdf.open(pdf_path)
            
            for page_num in range(len(pdf_doc)):
                # 获取页面
                page = pdf_doc[page_num]
                
                # 将页面转换为图像，设置分辨率为300DPI
                pix = page.get_pixmap(matrix=pymupdf.Matrix(300/72, 300/72))
                
                # 转换为PIL图像
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                images.append(img)
            
            pdf_doc.close()
            logger.info(f"PDF转换为图像成功，共 {len(images)} 页")
            
        except Exception as e:
            logger.error(f"PDF转换为图像失败: {str(e)}")
            raise
        
        return images
    
    def _ocr_image(self, image: Image.Image, prompt: str = "<image>\n<|grounding|>Convert the document to markdown.") -> str:
        """
        使用DeepSeek-OCR对图像进行OCR识别
        
        :param image: 输入图像
        :param prompt: 提示词
        :return: 识别结果
        """
        self._initialize_model()
        
        try:
            import torch
            
            # 调用模型进行推理
            res = self.model.infer(
                self.tokenizer, 
                prompt=prompt, 
                image_file=image, 
                output_path=None, 
                base_size=1024, 
                image_size=640, 
                crop_mode=True, 
                save_results=False, 
                test_compress=True
            )
            
            # 提取识别结果
            if isinstance(res, dict) and 'text' in res:
                return res['text']
            elif isinstance(res, str):
                return res
            else:
                return str(res)
                
        except Exception as e:
            logger.error(f"OCR识别失败: {str(e)}")
            raise
    
    def parse_pdf(self, pdf_path: str, output_dir: str = None) -> Dict[str, Any]:
        """
        解析PDF文件，提取结构化信息
        
        :param pdf_path: PDF文件路径
        :param output_dir: 输出目录，用于保存中间结果
        :return: 结构化解析结果
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")
        
        logger.info(f"使用DeepSeek-OCR解析PDF文件: {pdf_path}")
        
        try:
            # 将PDF转换为图像
            images = self._pdf_to_images(pdf_path)
            
            # 对每一页进行OCR识别
            all_text = []
            for i, image in enumerate(images):
                logger.info(f"正在识别第 {i+1}/{len(images)} 页")
                text = self._ocr_image(image)
                all_text.append(text)
            
            # 合并所有页的识别结果
            full_text = "\n\n".join(all_text)
            
            # 构建结构化结果
            structured_result = {
                "raw_text": full_text,
                "pages": [{
                    "page_number": i+1,
                    "text": text,
                    "tables": [],  # DeepSeek-OCR会在Markdown中输出表格，后续可以进一步解析
                    "images": []
                } for i, text in enumerate(all_text)],
                "balance_sheet": {},  # 后续可以添加表格提取逻辑
                "income_statement": {},
                "cash_flow_statement": {}
            }
            
            logger.info(f"DeepSeek-OCR解析完成，共识别 {len(images)} 页")
            
            return structured_result
            
        except Exception as e:
            logger.error(f"PDF解析失败: {str(e)}")
            raise
    
    def extract_text(self, pdf_path: str, page_numbers: List[int] = None) -> str:
        """
        从PDF文件中提取文本
        
        :param pdf_path: PDF文件路径
        :param page_numbers: 要提取的页面编号列表，None表示提取所有页面
        :return: 提取的文本内容
        """
        structured_result = self.parse_pdf(pdf_path)
        
        if page_numbers:
            # 提取指定页面的文本
            text = "\n\n".join(
                page["text"] for page in structured_result["pages"] 
                if page["page_number"] in page_numbers
            )
        else:
            # 提取所有页面的文本
            text = structured_result["raw_text"]
        
        return text
    
    def extract_tables(self, pdf_path: str, page_numbers: List[int] = None) -> List[Dict[str, Any]]:
        """
        从PDF文件中提取表格
        
        :param pdf_path: PDF文件路径
        :param page_numbers: 要提取的页面编号列表，None表示提取所有页面
        :return: 提取的表格列表
        """
        structured_result = self.parse_pdf(pdf_path)
        
        tables = []
        
        for page in structured_result["pages"]:
            if page_numbers and page["page_number"] not in page_numbers:
                continue
            
            # 这里可以添加从Markdown文本中提取表格的逻辑
            # 目前DeepSeek-OCR会将表格输出为Markdown格式，后续可以进一步解析
            tables.extend(page["tables"])
        
        return tables
    
    def to_json(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为JSON字符串
        
        :param structured_result: 结构化解析结果
        :return: JSON字符串
        """
        return json.dumps(structured_result, ensure_ascii=False, indent=2)
    
    def to_markdown(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为Markdown格式
        
        :param structured_result: 结构化解析结果
        :return: Markdown字符串
        """
        return structured_result["raw_text"]
    
    def to_html(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为HTML格式
        
        :param structured_result: 结构化解析结果
        :return: HTML字符串
        """
        # 将Markdown转换为HTML
        try:
            import markdown
            return markdown.markdown(structured_result["raw_text"])
        except ImportError:
            # 如果没有安装markdown库，返回原始文本
            return f"<pre>{structured_result['raw_text']}</pre>"
    
    def close(self):
        """
        关闭并释放资源
        """
        if self.model is not None:
            import torch
            # 清空CUDA缓存
            if self.use_gpu and torch.cuda.is_available():
                torch.cuda.empty_cache()
            
            self.model = None
            self.tokenizer = None
            self._initialized = False
            logger.info("DeepSeek-OCR模型已关闭")
    
    def __del__(self):
        """
        析构函数，自动关闭资源
        """
        self.close()
