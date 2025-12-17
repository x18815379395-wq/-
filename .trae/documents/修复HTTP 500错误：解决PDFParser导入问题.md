## 问题分析

从日志中发现错误信息：`cannot import name 'PDFParser' from 'src.utils.pdf_parser'`

这是因为存在命名冲突：
- `src/utils/pdf_parser.py` 文件和 `src/utils/pdf_parser/` 目录都叫 pdf_parser
- 当执行 `from src.utils.pdf_parser import PDFParser` 时，Python 优先导入 `src/utils/pdf_parser/__init__.py` 目录，而不是 `src/utils/pdf_parser.py` 文件
- 但在 `src/utils/pdf_parser/__init__.py` 中没有导出 `PDFParser` 类

## 解决方案

修改 `src/data/data_processor.py` 文件中的导入语句，使用相对导入或更明确的导入路径，确保导入的是 `src/utils/pdf_parser.py` 文件中的 `PDFParser` 类

## 修复步骤

1. **修改 `src/data/data_processor.py`**：
   - 将 `from src.utils.pdf_parser import PDFParser` 改为 `from ..utils.pdf_parser import PDFParser`
   - 使用相对导入，明确指定从父级目录的 utils 模块导入

2. **重启 web 应用程序**：
   - 确保修改生效
   - 测试 API 端点是否正常工作

## 预期效果

- HTTP 500 错误消失
- `/api/process_data` 端点正常响应
- 系统能够正常解析 PDF 文件并生成报告

## 风险评估

- 修复方案简单明确，只修改一行代码
- 不影响其他功能
- 保持了代码的兼容性

## 测试建议

- 重启应用后，测试 `/api/get_available_models` 端点，确保模型列表能正常返回
- 测试 `/api/set_model_preference` 端点，确保模型选择功能正常
- 测试文件上传和报告生成功能，确保 PDF 解析和报告生成正常工作