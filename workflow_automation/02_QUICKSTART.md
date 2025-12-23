# 快速开始指南

## 🚀 5分钟快速上手

### 1. 安装依赖

```bash
cd workflow_automation
pip install -r requirements.txt
```

### 2. 配置API Key

方式1：编辑 `config.py` 文件（已包含默认API key）

方式2：设置环境变量：
```bash
export OPENROUTER_API_KEY="your_api_key_here"
```

### 3. 运行系统

```bash
python main.py
```

### 4. 输入你的需求

例如：
```
用户: 帮我创建一个多agent对话系统，包含一个老师和两个学生，讨论学习计划
```

系统将自动：
- ✅ 分析需求
- ✅ 规划任务
- ✅ 生成代码
- ✅ 执行验证

## 📝 使用示例

### 示例1：多Agent对话

```
用户: 创建一个三个agents的对话系统，让他们讨论AI的未来发展
```

### 示例2：数据处理Workflow

```
用户: 创建一个数据处理pipeline，读取CSV文件，清洗数据，生成统计报告
```

### 示例3：自动化任务

```
用户: 创建一个自动化系统，定期检查网站更新并发送通知
```

## 🔧 高级功能

### 状态恢复

如果系统中断，可以从保存的状态恢复：

```bash
python main.py --load_state ./workflow_states/run-20250101120000/state-*.json
```

### 查看生成的文件

生成的workflow代码在：
```
workflow_workspace/generated_workflows/workflow_<task_id>.py
```

### 自定义配置

修改 `config.py` 或使用命令行参数：
- 模型选择：`--model openai/gpt-4o` 或 `anthropic/claude-3.5-sonnet` 等
- API Key：`--api_key your_key` 或编辑 `config.py`
- 工作目录：在 `config.py` 中修改 `WORKFLOW_WORKSPACE_DIR`
- 重试次数：在 `config.py` 中修改 `MAX_RETRIES`

## 🐛 常见问题

### Q: 代码生成失败怎么办？
A: 系统会自动重试最多3次，如果仍然失败，检查错误信息并调整需求描述。

### Q: 如何查看详细的执行日志？
A: 修改 `main.py` 中的 `logger.setLevel("DEBUG")`

### Q: 生成的代码在哪里？
A: `workflow_workspace/generated_workflows/` 目录下

### Q: 如何修改重试次数？
A: 在 `ExecutionManager.review_and_execute_workflow_with_retry` 中修改 `max_retries` 参数

## 📚 下一步

- 阅读 [01_README.md](01_README.md) 了解详细架构
- 查看 [example_usage.py](example_usage.py) 了解编程式使用
- 参考 [AgentScope文档](https://doc.agentscope.io/) 了解框架细节

