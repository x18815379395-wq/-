"""
租赁公司尽调报告自动生成系统
主入口文件
"""

import logging
import sys
from src.data.data_processor import DataProcessor
from src.reports.report_generator import ReportGenerator
from src.utils.config_loader import ConfigLoader


def main():
    """
    主函数：执行尽调报告生成流程
    """
    try:
        # 加载配置
        config = ConfigLoader.load_config('config.yaml')
        
        # 初始化日志
        logging.basicConfig(level=logging.INFO)
        logger = logging.getLogger(__name__)
        
        # 数据处理
        data_processor = DataProcessor(config)
        processed_data = data_processor.process_all_data()
        
        # 生成报告
        report_generator = ReportGenerator(config)
        report_generator.generate_report(processed_data)
        
        logger.info("尽调报告生成完成")
        
    except Exception as e:
        print(f"执行过程中出现错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()