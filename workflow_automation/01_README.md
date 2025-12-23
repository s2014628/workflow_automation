# Workflow Automation System

基于 AgentScope 的通用自动化 workflow 生成、编排和执行系统。

## ✨ 功能特性

- **需求分析**：理解用户自然语言描述，识别工作流类型和复杂度
- **任务规划**：将复杂任务分解为可执行的子任务
- **代码生成**：自动生成符合 AgentScope 规范的 Python 代码
- **自动修复**：代码执行失败时自动修复并重试
- **状态持久化**：支持断点续传，可恢复中断的任务
- **代码验证**：自动验证代码语法和 AgentScope API 使用

## 🏗️ 系统架构

```
用户Query
    ↓
[需求分析Agent] → workflow类型、关键信息
    ↓
[任务规划Agent] → 分解任务、任务清单
    ↓
[Workflow生成Agent] → Python代码文件
    ↓
[Workflow执行Agent] → 审核 + 执行（自动修复）
    ↓
结果反馈
```

## 📁 项目结构

```
workflow_automation/
├── agents/                      # Agent类
│   ├── task_planner.py         # 主规划Agent
│   ├── requirement_analyzer.py  # 需求分析Agent
│   ├── workflow_generator.py   # Workflow生成Agent
│   └── workflow_executor.py    # Workflow执行Agent
├── planning_tools/              # 规划工具模块
│   ├── _planning_notebook.py   # 数据模型
│   ├── _task_decomposition_manager.py  # 任务分解管理器
│   ├── _workflow_generator_manager.py  # 代码生成管理器
│   └── _execution_manager.py   # 执行管理器（含自动修复）
├── tools/                       # 通用工具
│   ├── code_validator.py       # 代码验证工具
│   └── dependency_manager.py   # 依赖管理工具
├── built_in_prompts/           # 系统提示词
│   └── task_planner_sys_prompt.md
├── main.py                     # 主入口文件
└── 01_README.md               # 本文档
```

## 🚀 快速开始

### 环境要求

- Python 3.10+
- AgentScope
- OpenRouter API Key（或其他支持的模型API）

### 安装依赖

```bash
cd workflow_automation
pip install agentscope
```

### 配置API Key

方式1：编辑 `config.py` 文件，设置你的 OpenRouter API key：
```python
OPENROUTER_API_KEY = "your_api_key_here"
```

方式2：设置环境变量：
```bash
export OPENROUTER_API_KEY="your_api_key"
```

### 运行系统

```bash
# 使用默认配置运行
python main.py

# 或指定模型和API key
python main.py --model openai/gpt-4o --api_key your_api_key
```

### 从保存的状态恢复

```bash
python main.py --load_state ./workflow_states/run-YYYYMMDDHHMMSS/state-*.json
```

## 💡 使用示例

### 示例1：创建多Agent对话系统

```
用户: 帮我创建一个多agent对话系统，包含三个agents：一个老师、一个学生、一个裁判，让他们讨论数学问题
```

系统将：
1. 分析需求 → 识别为"多agent协作"类型
2. 分解任务 → 创建agent、设置对话流程、执行对话
3. 生成代码 → 使用 MsgHub 和 sequential_pipeline
4. 执行验证 → 自动运行并测试

### 示例2：数据处理Workflow

```
用户: 创建一个数据处理workflow，读取CSV文件，进行数据清洗，然后生成可视化图表
```

系统将：
1. 识别需要的工具（文件读取、数据处理、可视化）
2. 创建对应的agents和tools
3. 生成完整的workflow代码
4. 执行并验证

## 🔧 核心组件说明

### 1. TaskPlanner
主规划Agent，协调整个workflow生成和执行流程。

**关键特性：**
- 状态持久化和恢复
- Hook系统支持自定义逻辑
- 工具组管理

### 2. PlanningNotebook
数据模型，存储规划状态：
- 用户输入历史
- 需求分析结果
- 任务规划
- 执行结果

### 3. ExecutionManager
执行管理器，包含自动修复机制：
- 代码审核
- 自动执行
- 错误修复（最多3次重试）
- 结果收集

### 4. CodeValidator
代码验证工具：
- AgentScope API使用验证
- 语法检查
- 安全性检查
- 最佳实践建议

## 📝 工作流程

1. **用户输入** → 自然语言描述需求
2. **需求分析** → RequirementAnalyzer 分析需求
3. **任务规划** → TaskPlanner 分解任务
4. **代码生成** → WorkflowGenerator 生成Python代码
5. **代码审核** → ExecutionManager 验证代码
6. **执行测试** → 自动执行并修复错误
7. **状态更新** → 更新任务状态，继续下一个任务

## 🛠️ 自定义配置

### 修改模型

在 `config.py` 中修改默认模型，或在运行时指定：

```bash
# 使用不同的模型
python main.py --model anthropic/claude-3.5-sonnet
python main.py --model google/gemini-pro-1.5
python main.py --model meta-llama/llama-3.1-70b-instruct
```

支持的模型列表见 `config.py` 中的 `AVAILABLE_MODELS`。

### 修改工作目录

```python
agent_working_dir = "./custom_workspace"
state_saving_dir = "./custom_states"
```

### 修改重试次数

在 `ExecutionManager` 中：

```python
await self.review_and_execute_workflow_with_retry(
    task_id,
    max_retries=5,  # 修改重试次数
)
```

## 🔍 调试和问题排查

### 查看生成的文件

生成的workflow代码保存在：
```
workflow_workspace/generated_workflows/workflow_<task_id>.py
```

### 查看状态文件

状态文件保存在：
```
workflow_states/run-YYYYMMDDHHMMSS/state-*.json
```

### 日志级别

修改日志级别：
```python
logger.setLevel("DEBUG")  # INFO, DEBUG, WARNING, ERROR
```

## 📚 参考

- [AgentScope 文档](https://doc.agentscope.io/)
- [Meta Planner Agent 示例](../examples/meta_planner_agent/)

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

Apache License 2.0

