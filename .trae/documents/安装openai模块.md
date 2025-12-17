## 安装openai模块计划

### 问题分析
当前系统中缺少openai模块，导致在调用大模型时出现`No module named 'openai'`错误。为了使用完整的大模型功能，需要安装openai模块。

### 安装计划
1. **使用pip安装openai模块**
   - 执行命令：`pip install openai`
   - 目的：安装最新版本的openai模块

2. **验证安装结果**
   - 执行命令：`pip list | Select-String -Pattern "openai"`
   - 目的：确认openai模块已成功安装

3. **更新requirements.txt文件**
   - 将openai添加到依赖列表中
   - 执行命令：`echo "openai>=1.0.0" >> requirements.txt`
   - 目的：确保项目依赖记录完整，便于其他环境部署

### 预期效果
- openai模块成功安装，系统能够正常调用大模型API
- 大模型生成的洞察功能可用，不再使用简化版报告
- 项目依赖记录完整，便于后续维护和部署

### 风险评估
- 安装过程简单，风险较低
- 如遇网络问题，可尝试使用国内镜像源
- 安装后可能需要重启后端服务以加载新模块