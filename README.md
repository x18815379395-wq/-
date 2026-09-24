

# 租赁公司尽调报告自动生成系统

## 项目概述

本项目是一个智能化的租赁公司尽职调查报告生成系统，能够自动处理审计报告、分析财务数据、评估风险，并生成专业的尽调报告。系统支持命令行和Web应用两种运行模式，提供直观的用户界面和丰富的分析功能。

## 核心功能

- **多模态PDF处理**：支持上传和解析三年一期审计报告PDF文件，包含多种PDF解析引擎
- **财务数据分析**：自动计算财务比率，评估财务健康状况
- **风险评估**：多维度风险评估（信用风险、市场风险、操作风险）
- **机器学习风险模型**：基于机器学习的风险预测模型
- **情感分析**：对财务报告文本进行情感分析
- **市场数据集成**：获取和分析市场数据
- **RAG增强分析**：结合检索增强生成技术，提升报告质量
- **智能报告生成**：自动生成专业的尽调报告（支持DOCX格式）
- **数据可视化**：财务数据可视化展示
- **模型监控**：模型性能监控和管理
- **双模式运行**：支持命令行模式和Web应用模式
- **访问控制**：基于角色的用户认证和授权系统
- **敏感数据保护**：数据加密和哈希处理，保护敏感信息
- **权限管理**：细粒度的API权限控制
- **安全登录**：支持多种用户角色，提供安全的登录机制

## 项目结构

```
leasing-due-diligence/
├── .github/                 # CI/CD配置
│   └── workflows/           # GitHub Actions工作流
├── .pdf_cache/              # PDF解析缓存
├── __pycache__/             # Python编译缓存
├── output/                  # 生成的报告文件
├── src/                     # 源代码目录
│   ├── data/                # 数据处理模块
│   │   ├── data_processor.py         # 数据处理器
│   │   └── data_quality_checker.py   # 数据质量检查
│   ├── llm/                 # 大语言模型集成模块
│   │   ├── adapters/        # 不同模型提供商的适配器
│   │   │   ├── generic_openai.py     # 通用OpenAI适配器
│   │   │   ├── grok.py               # Grok适配器
│   │   │   ├── openai.py             # OpenAI适配器
│   │   │   └── openrouter.py         # OpenRouter适配器
│   │   ├── client.py        # LLM客户端
│   │   └── factory.py       # LLM工厂类
│   ├── market_data/         # 市场数据模块
│   │   └── market_data_fetcher.py    # 市场数据获取器
│   ├── models/              # 财务分析和风险评估模型
│   │   ├── financial_analyzer.py     # 财务分析器
│   │   ├── ml_risk_model.py          # 机器学习风险模型
│   │   ├── mlflow_integration.py     # MLflow集成
│   │   └── risk_assessor.py          # 风险评估器
│   ├── monitoring/          # 监控模块
│   │   └── model_monitor.py          # 模型监控器
│   ├── rag/                 # 检索增强生成模块
│   │   ├── document_processor.py     # 文档处理器
│   │   ├── rag_manager.py            # RAG管理器
│   │   └── vector_store.py           # 向量存储
│   ├── reports/             # 报告生成模块
│   │   └── report_generator.py       # 报告生成器
│   ├── sentiment/           # 情感分析模块
│   │   └── sentiment_analyzer.py     # 情感分析器
│   ├── utils/               # 工具函数
│   │   ├── config_loader.py          # 配置加载器
│   │   ├── pdf_parser_class.py       # PDF解析器基类
│   │   └── pdf_parser/               # PDF解析工具包
│   │       ├── account_standardizer.py    # 账户标准化器
│   │       ├── cpu_pdf_parser.py          # CPU PDF解析器
│   │       ├── data_cleaner.py            # 数据清洗器
│   │       ├── financial_report_parser.py # 财务报告解析器
│   │       ├── image_preprocessor.py      # 图像预处理器
│   │       ├── light_pdf_parser.py        # 轻量PDF解析器
│   │       ├── paddle_pdf_parser.py       # PaddlePDF解析器
│   │       ├── period_detector.py         # 期间检测器
│   │       ├── table_extractor.py         # 表格提取器
│   │       ├── table_processor.py         # 表格处理器
│   │       └── unified_pdf_parser.py      # 统一PDF解析器
│   └── visualization/       # 可视化模块
│       └── financial_visualizer.py      # 财务可视化器
├── static/                  # Web应用静态资源
│   └── css/                 # CSS样式
├── templates/               # HTML模板和报告模板
├── temp_uploads/            # 临时上传文件存储
├── tests/                   # 测试文件
├── .env                     # 环境变量配置（本地）
├── .env.example             # 环境变量示例
├── config.yaml              # 配置文件
├── DEVELOPMENT_DOCS.md      # 开发文档
├── IMPLEMENTATION_SUMMARY.md # 实现摘要
├── README.md                # 项目说明文档
├── WEB_APP_README.md        # Web应用快速启动指南
├── convert_data.py          # 数据转换脚本
├── main.py                  # 命令行模式入口
├── model_config.json        # 模型配置
├── requirements.txt         # 项目依赖
├── run_web_app.bat          # Windows快速启动脚本
├── sample_data.json         # 示例数据
├── simple_test.py           # 简单测试脚本
├── start_system.py          # 系统启动脚本
├── test_config.py           # 测试配置
└── web_app.py               # Web应用模式入口
```

## 技术栈

- **Python 3.8+**：核心开发语言
- **Flask**：Web应用框架
- **PDF解析引擎**：
  - PyPDF2/PDFMiner：基础PDF解析
  - PaddlePaddle：PDF表格提取和OCR（支持CPU和GPU版本）
  - 自定义CPU和轻量PDF解析器
- **大语言模型集成**：支持OpenAI、Grok、OpenRouter等多种模型提供商
- **机器学习**：
  - Scikit-learn：传统机器学习
  - PyTorch/TensorFlow：深度学习
  - MLflow：模型管理和监控
- **数据处理**：
  - Pandas：数据处理和分析
  - NumPy：数值计算
- **数据可视化**：Matplotlib/Seaborn
- **RAG技术**：
  - FAISS：向量存储
  - LangChain：LLM应用框架
- **报告生成**：
  - python-docx：Word报告生成
- **环境变量管理**：python-dotenv
- **配置管理**：PyYAML
- **测试框架**：pytest
- **CI/CD**：GitHub Actions

## 安装说明

### 1. 安装Python环境

- 下载并安装Python 3.8或更高版本：[Python官网](https://www.python.org/downloads/)
- 确保在命令行中可以使用 `python` 和 `pip` 命令

### 2. 安装项目依赖

```bash
pip install -r requirements.txt
```

### 3. 配置环境变量

系统使用环境变量管理敏感配置（如API密钥），您可以通过以下方式配置：

#### 方式一：使用.env文件（推荐）

1. 复制.env.example文件为.env：
   ```bash
   cp .env.example .env
   ```

2. 编辑.env文件，添加您的API密钥和其他配置：
   ```bash
   # LLM配置
   LLM_DEFAULT_PROVIDER=openai
   OPENAI_API_KEY=your_openai_api_key_here
   OPENAI_BASE_URL=https://api.openai.com/v1
   OPENAI_MODEL_1=gpt-4o
   OPENAI_MODEL_2=gpt-4o-mini
   
   # 其他模型提供商配置（可选）
   GROK_API_KEY=your_grok_api_key_here
   OPENROUTER_API_KEY=your_openrouter_api_key_here
   ```

#### 方式二：直接设置环境变量

在命令行中直接设置环境变量：

```bash
# Windows
set OPENAI_API_KEY=your_openai_api_key_here

# Linux/Mac
export OPENAI_API_KEY=your_openai_api_key_here
```

## 配置说明

系统使用 `config.yaml` 文件进行配置，主要配置项包括：

### 1. 数据源配置

- **data_sources**：指定财务数据、业务信息和风险指标的文件路径

### 2. 报告配置

- **report**：报告生成参数
  - `template_path`：报告模板路径
  - `output_format`：输出格式（PDF或DOCX）
  - `output_dir`：报告输出目录
  - `title`：报告标题

### 3. 分析配置

- **analysis**：财务分析和风险评估阈值
  - `financial_ratios`：财务比率阈值（资产负债率、流动比率、ROE等）
  - `risk_assessment`：风险评估阈值（低风险、中风险等）

### 4. 公司信息字段

- **company_fields**：指定需要包含在报告中的公司信息字段

### 5. 大语言模型配置

- **llm**：大语言模型相关配置
  - `default_provider`：默认模型提供商
  - `fallback_order`：模型调用失败时的回退顺序
  - `providers`：各模型提供商的详细配置
    - `openai`：OpenAI模型配置
      - `type`：模型类型
      - `api_key`：API密钥（通过环境变量注入）
      - `base_url`：API基础URL
      - `models`：可用模型列表
    - `grok`：Grok模型配置
      - 类似OpenAI的配置结构
    - `openrouter`：OpenRouter模型配置
      - 类似OpenAI的配置结构
    - `ollama`：本地Ollama模型配置
      - 类似OpenAI的配置结构
    - `deepseek`：DeepSeek模型配置
      - 类似OpenAI的配置结构

### 6. 环境变量注入

配置文件支持通过环境变量注入配置值，格式为 `${ENV_VAR:-default_value}`。例如：
- `${OPENAI_API_KEY}`：注入OPENAI_API_KEY环境变量
- `${OPENAI_MODEL_1:-gpt-4o}`：注入OPENAI_MODEL_1环境变量，默认为gpt-4o

## 使用说明

### 模式一：Web应用模式（推荐）

#### 快速启动（Windows）

1. 双击运行 `run_web_app.bat` 文件
2. 在浏览器中访问 `http://localhost:5000`

#### 手动启动

1. 启动Web服务器：
   ```bash
   python web_app.py
   ```

2. 在浏览器中访问 `http://localhost:5000`

#### Web应用使用流程

1. 在主页面点击"选择文件"按钮，上传三年一期审计报告PDF文件
2. 等待系统自动处理文件（进度条显示处理状态）
3. 查看生成的财务分析和风险评估结果
4. （可选）在模型选择界面选择不同的大语言模型
5. 点击"下载报告"按钮获取DOCX格式报告

#### API端点说明

Web应用提供以下API端点：

- `GET /api/get_available_models`：获取所有可用的模型配置
- `POST /api/set_model_preference`：设置用户模型偏好
- `POST /upload`：上传文件并生成报告
- `GET /download/<filename>`：下载生成的报告

### 模式二：命令行模式

1. 配置系统参数：
   - 修改 `config.yaml` 文件，设置数据文件路径和分析参数
   - 确保审计报告PDF文件路径正确配置
   - 配置环境变量或.env文件，设置LLM API密钥

2. 运行主程序：
   ```bash
   python main.py
   ```

3. 查看生成的报告：
   - 生成的报告将保存在 `output/` 目录下

## 模块说明

### 数据处理模块 (src/data)

- **DataProcessor**：负责加载和预处理审计报告数据
- **DataQualityChecker**：检查数据质量，确保数据完整性和准确性

### PDF解析模块 (src/utils/pdf_parser)

- **UnifiedPDFParser**：统一的PDF解析接口，封装多种解析引擎
- **CPUPDFParser**：基于CPU的PDF解析引擎
- **LightPDFParser**：轻量PDF解析引擎
- **PaddlePDFParser**：基于PaddlePaddle的PDF解析引擎
- **FinancialReportParser**：财务报告专用解析器
- **TableExtractor**：PDF表格提取器
- **TableProcessor**：表格数据处理器
- **AccountStandardizer**：账户数据标准化器
- **PeriodDetector**：报告期间检测器

### 大语言模型模块 (src/llm)

- **LLMFactory**：LLM客户端工厂，根据配置创建不同提供商的客户端
- **LLMClient**：统一的LLM客户端接口
- **模型适配器**：支持OpenAI、Grok、OpenRouter等多种模型提供商

### 财务分析模块 (src/models)

- **FinancialAnalyzer**：计算财务比率，评估财务健康状况
- **RiskAssessor**：多维度风险评估
- **MLRiskModel**：基于机器学习的风险预测模型
- **MLflowIntegration**：MLflow集成，用于模型管理和监控

### 市场数据模块 (src/market_data)

- **MarketDataFetcher**：获取和处理市场数据

### 情感分析模块 (src/sentiment)

- **SentimentAnalyzer**：对财务报告文本进行情感分析

### RAG模块 (src/rag)

- **DocumentProcessor**：文档处理和索引
- **VectorStore**：向量存储和检索
- **RAGManager**：RAG流程管理器

### 报告生成模块 (src/reports)

- **ReportGenerator**：生成格式化的尽调报告
- 支持DOCX格式输出

### 可视化模块 (src/visualization)

- **FinancialVisualizer**：财务数据可视化

### 监控模块 (src/monitoring)

- **ModelMonitor**：模型性能监控和管理

## 输出报告说明

生成的尽调报告包含以下主要内容：

1. **公司基本信息**
2. **财务数据分析**
   - 财务比率计算
   - 财务健康状况评估
   - 趋势分析
3. **风险评估**
   - 信用风险评估
   - 市场风险评估
   - 操作风险评估
   - 综合风险评分
4. **市场数据分析**
5. **情感分析结果**
6. **机器学习风险预测**
7. **建议和结论**

## 安全功能

### 登录功能

系统提供安全的登录机制，支持不同用户角色的权限管理。访问Web应用时，用户需要先登录才能访问系统功能。

#### 登录页面

1. 访问 `http://localhost:5000` 自动重定向到登录页面
2. 输入用户名和密码登录系统
3. 支持三种用户角色：
   - **admin**：管理员角色，拥有所有权限
   - **user**：普通用户角色，拥有上传、下载和API访问权限
   - **guest**：访客角色，仅拥有上传权限

#### 默认登录信息

| 用户名 | 密码 | 角色 | 权限 |
|--------|------|------|------|
| admin  | admin123 | 管理员 | 所有权限 |
| user   | user123  | 普通用户 | 上传、下载、API访问 |
| guest  | guest123 | 访客 | 仅上传 |

### 权限控制

系统实现了细粒度的权限控制，确保不同角色的用户只能访问其权限范围内的资源。

#### API权限

| API端点 | 所需权限 |
|---------|----------|
| GET /api/get_available_models | api_access |
| POST /api/set_model_preference | api_access |
| POST /api/test_model_connection | api_access |
| GET /api/get_report_status | download |
| POST /upload | upload |
| GET /download/<filename> | download |
| GET /api/batch_download | download |
| GET /api/preview_report | download |
| POST /api/process_data | upload |
| POST /api/parse_pdf | api_access |

### 敏感数据保护

系统实现了敏感数据保护功能，确保敏感信息在存储和传输过程中得到有效保护。

#### 敏感字段配置

在 `config.yaml` 文件中可以配置敏感字段：

```yaml
data_protection:
  sensitive_fields: ["customer_name", "id_card", "phone_number", "email", "bank_account", "salary", "income", "registered_capital"]
```

#### 数据保护方法

系统支持两种敏感数据保护方法：

1. **哈希处理**：对敏感字段进行SHA-256哈希处理，不可逆
2. **加密处理**：使用Fernet加密算法对敏感字段进行加密，可解密

#### 数据加密机制

- 自动生成或从配置中获取加密密钥
- 支持对敏感字段进行加密和解密
- 确保数据在传输和存储过程中的安全性
- 可配置加密强度和加密算法

## 系统限制

- 仅支持PDF格式的审计报告
- 单次上传文件大小限制为200MB
- 建议上传三年一期的审计报告（共4个文件）
- LLM调用受API速率限制，取决于所选模型提供商的限制
- 部分模型可能对生成内容长度有限制
- 本地Ollama模型需要额外的本地资源（CPU/GPU内存）
- 模型响应时间可能因网络状况和模型复杂度而异
- 环境变量配置是可选的，但使用LLM功能时必须配置相应的API密钥

## 故障排除

### 常见问题

1. **Web应用无法启动**
   - 检查Python版本是否符合要求
   - 确保所有依赖已正确安装
   - 检查端口5000是否被占用
   - 检查.env文件配置是否正确

2. **PDF文件解析失败**
   - 确保PDF文件未加密
   - 确保PDF文件包含可提取的文本内容
   - 尝试重新扫描或转换PDF文件
   - 检查PDF文件是否为三年一期的完整审计报告

3. **报告生成失败**
   - 检查审计报告是否完整
   - 查看日志输出获取详细错误信息
   - 检查LLM API密钥是否正确配置
   - 检查网络连接是否正常

4. **LLM连接失败**
   - 检查.env文件中的API密钥是否正确
   - 确保网络连接正常，能够访问LLM提供商的API
   - 检查LLM提供商的服务状态
   - 尝试使用其他模型提供商
   - 检查API速率限制是否被触发

5. **模型选择界面无模型可用**
   - 检查.env文件是否正确配置
   - 确保至少配置了一个LLM提供商的API密钥
   - 查看日志输出获取详细错误信息

6. **本地Ollama模型无法使用**
   - 确保本地已安装Ollama
   - 确保Ollama服务正在运行
   - 检查.env文件中的Ollama配置是否正确
   - 确保本地有足够的资源（CPU/GPU内存）

## 开发说明

### 添加新的分析模型

1. 在 `src/models/` 目录下创建新的模型文件
2. 实现分析逻辑和评估方法
3. 在主程序中集成新模型

### 自定义报告模板

1. 修改 `templates/` 目录下的报告模板
2. 按照现有格式调整模板内容
3. 重新运行程序生成新报告

### 添加新的LLM模型提供商

1. 在 `src/llm/adapters/` 目录下创建新的适配器文件
2. 实现 `LLMClient` 接口
3. 在 `src/llm/factory.py` 中注册新的适配器
4. 在 `config.yaml` 中添加新提供商的配置
5. 确保在 `.env.example` 中添加相应的环境变量示例

### 扩展PDF解析功能

1. 在 `src/utils/pdf_parser/` 目录下创建新的解析器文件
2. 实现PDF解析逻辑
3. 在 `UnifiedPDFParser` 中集成新的解析器

### 扩展API功能

1. 在 `web_app.py` 中添加新的路由
2. 实现API处理逻辑
3. 更新前端界面以使用新API
4. 确保API端点有适当的错误处理

### 测试新功能

1. 在 `tests/` 目录下创建新的测试文件
2. 编写单元测试和集成测试
3. 运行测试确保功能正常
   ```bash
   python -m pytest tests/
   ```

## 测试

项目包含以下测试文件：

- `test_config_loader.py`：配置加载测试
- `test_data_cleaner.py`：数据清洗测试
- `test_optimized_pdf_parser.py`：优化的PDF解析器测试
- `test_parsing.py`：PDF解析测试
- `test_pdf_api.py`：PDF解析API测试
- `test_pdf_direct_analysis.py`：PDF直接分析测试
- `test_pdf_parser_performance.py`：PDF解析器性能测试
- `test_rag_optimization.py`：RAG优化测试
- `test_report_generator.py`：报告生成测试
- `test_system.py`：系统集成测试

运行所有测试：

```bash
python -m pytest tests/
```

运行特定测试文件：

```bash
python -m pytest tests/test_config_loader.py
```

## CI/CD

项目使用GitHub Actions进行CI/CD，包含以下工作流：

- **ci.yml**：持续集成工作流，运行测试和代码检查
- **cd.yml**：持续部署工作流，部署应用到生产环境

## 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 联系方式

如有问题或建议，请联系项目团队。

## 作者

stormchaser
