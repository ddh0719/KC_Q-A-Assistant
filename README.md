# ES 智能保险问答系统

## 项目概述
基于 Elasticsearch + Qwen3-Embedding 的智能保险问答系统，支持关键词检索、向量检索和混合检索三种模式。

## 核心功能
1. **文档管理**: 自动解析 PDF/TXT 文档，智能分块并索引到 ES
2. **向量化**: 使用 Qwen3-Embedding 为所有文档生成语义向量
3. **智能检索**: 
   - 关键词检索：精准匹配
   - 向量检索：语义理解
   - 混合检索：两者结合（推荐）
4. **Web 界面**: 基于 Gradio 的聊天界面，支持流式输出
5. **多用户支持**: 局域网内多用户可同时访问

## 技术架构
```
用户 → Gradio WebUI → ESVirtualMemoryAgent → ESVectorSearch → Elasticsearch + Qwen3-Embedding → DeepSeek-V3 LLM → 答案
```

## 快速开始

### 1. 启动 Web 服务
```bash
python es_agent_vector_gui.py
```

### 2. 访问界面
- 本机访问: http://127.0.0.1:7860
- 局域网访问: http://你的IP:7860

### 3. 开始提问
在浏览器中输入保险相关问题，系统会自动检索并回答。

## 当前状态
- ✅ ES 连接: 成功连接到 ES 9.3.3 (HTTPS)
- ✅ 索引创建: insurance_docs 索引已就绪
- ✅ 文档索引: 113 个文档块已完成索引
- ✅ 向量化: 所有文档已生成 1024 维向量
- ✅ 混合检索: 关键词(40%) + 向量(60%) 综合排序
- ✅ Web 服务: 可通过浏览器访问
- ✅ 语义理解: 支持"差异"→"区别"等语义匹配

## 配置说明

### 环境变量
需要设置 DashScope API Key:
```bash
# Windows PowerShell
$env:DASHSCOPE_API_KEY="your-api-key"

# Linux/Mac
export DASHSCOPE_API_KEY="your-api-key"
```

### ES 配置
- 主机: localhost:9200 (HTTPS)
- 用户名: elastic
- 密码: N4vK*Nqi-Ctr7K=ALm2L
- 索引: insurance_docs

### LLM 配置
- 模型: deepseek-v3
- API: DashScope 兼容模式

## 项目结构

### 核心代码
- `es_document_processor_final_solution.py` - 文档处理和索引脚本
- `add_vector_field_mapping.py` - 为 ES 添加向量字段
- `add_vectors_to_documents.py` - 批量生成文档向量
- `es_agent_vector_gui.py` - Web GUI 启动脚本（**当前使用**）
- `es_agent_gui.py` - 关键词版 Web GUI（备选）

### Agent 和工具
- `qwen_agent/agents/es_virtual_memory_agent.py` - 向量检索增强版 Agent
- `qwen_agent/agents/es_agent.py` - 关键词检索版 Agent
- `qwen_agent/tools/es_vector_search.py` - 向量检索工具
- `qwen_agent/tools/es_retrieval.py` - 关键词检索工具

### 数据
- `docs/` - 保险文档目录（12个文件，拆分为113个文档块）
- `workspace/` - 工具工作目录

## 示例问题
- 工伤保险和雇主险有什么区别？
- 雇主责任险的优势是什么？
- 施工保的适用范围有哪些？
- 平安商业综合责任保险主要保障哪些风险？