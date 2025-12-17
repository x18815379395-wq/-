# 租赁公司尽调报告自动生成系统 - Web应用版

## 简介

本文件提供Web应用版的快速启动说明。详细的系统文档请参考 [README.md](README.md)。

## 快速启动

### 前提条件

- Python 3.8或更高版本
- 已安装项目依赖（参考README.md的安装说明）
- 已配置环境变量（参考README.md的配置说明）

### 启动方式

#### 方式一：Windows快速启动

1. 双击运行 `run_web_app.bat` 文件
2. 在浏览器中访问 `http://localhost:5000`

#### 方式二：手动启动

1. 启动Web服务器：
   ```bash
   python web_app.py
   ```

2. 在浏览器中访问 `http://localhost:5000`

## Web应用使用流程

1. 在主页面点击"选择文件"按钮，上传三年一期审计报告PDF文件
2. 等待系统自动处理文件（进度条显示处理状态）
3. 查看生成的财务分析和风险评估结果
4. （可选）在模型选择界面选择不同的大语言模型
5. 点击"下载报告"按钮获取DOCX格式报告
6. 可选择下载PDF格式报告（如果转换成功）

## API端点

Web应用提供以下API端点：

- `GET /api/get_available_models`：获取所有可用的模型配置
- `POST /api/set_model_preference`：设置用户模型偏好
- `POST /upload`：上传文件并生成报告
- `GET /download/<filename>`：下载生成的报告

## 系统要求

- Python 3.8或更高版本
- 支持现代Web浏览器（Chrome、Firefox、Safari、Edge）
- 足够的网络带宽（用于LLM调用）

## 详细文档

请参考主文档 [README.md](README.md) 获取完整的：
- 安装说明
- 配置指南
- 模块说明
- 故障排除
- 开发指南

## 联系方式

如有问题或建议，请联系项目团队。