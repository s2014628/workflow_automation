# Workflow Automation System

一个基于AgentScope的通用自动化workflow生成、编排和执行系统。

## 概述

这个系统通过输入用户query，自动完成以下流程：
1. **需求分析** - 理解用户想要构建的workflow类型
2. **任务规划** - 将需求分解为可执行的任务
3. **Workflow生成** - 使用AgentScope框架生成Python代码
4. **Workflow执行** - 审核并执行生成的代码

## 核心特性

- ✅ **智能需求分析** - 自动识别workflow类型和复杂度
- ✅ **任务自动分解** - 将复杂任务分解为可管理的子任务
- ✅ **代码自动生成** - 使用AgentScope框架生成可执行的workflow代码
- ✅ **代码验证** - AgentScope API验证、安全性检查、依赖检查
- ✅ **自动修复重试** - 执行失败时自动修复代码并重试
- ✅ **状态持久化** - 支持保存和恢复执行状态
- ✅ **多Agent协作** - 支持生成多agent协作的workflow

## 项目结构

```
workflow_automation/
├── agents/                    # Agent类
│   ├── task_planner.py       # 主规划Agent
│   └── requirement_analyzer.py # 需求分析Agent
├── planning_tools/            # 规划工具（参考meta_planner）
│   ├── _planning_notebook.py  # 规划状态数据模型
│   ├── _task_decomposition_manager.py  # 任务分解管理器
│   ├── _workflow_generator_manager.py   # Workflow生成管理器
│   └── _execution_manager.py  # 执行管理器
├── tools/                     # 通用工具
│   ├── code_validator.py      # 代码验证工具
│   ├── code_security_checker.py  # 安全性检查
│   └── dependency_manager.py  # 依赖管理
├── built_in_prompts/          # 系统提示词
│   └── task_planner_sys_prompt.md
├── main.py                    # 主入口文件
└── README.md
```

## 使用方法

### 基本使用

```bash
cd examples/workflow_automation
python main.py
```

### 从保存的状态恢复

```bash
python main.py --load_state ./workflow_states/run-YYYYMMDDHHMMSS/state-*.json
```

## 环境变量

```bash
export DASHSCOPE_API_KEY="your_api_key"
export AGENT_OPERATION_DIR="/path/to/working/dir"  # 可选
```

## 示例交互

```
User: 创建一个多agent辩论系统，讨论"AI是否会取代人类工作"

[系统自动执行]
1. 需求分析 → 识别为"多agent协作workflow"
2. 任务分解 → 
   - 任务1: 创建辩论者agents
   - 任务2: 创建主持人agent
   - 任务3: 设置MsgHub和pipeline
   - 任务4: 执行辩论流程
3. 代码生成 → 为每个任务生成Python代码
4. 代码审核 → 验证AgentScope API使用
5. 执行 → 运行生成的workflow
6. 结果收集 → 返回辩论结果
```

## 技术亮点

### 1. 代码迭代修复机制
- 执行失败时自动分析错误
- 使用LLM修复代码
- 最多重试3次

### 2. AgentScope API验证
- 检查必要的imports
- 验证代码模式（async/await, Msg, ReActAgent等）
- 检查最佳实践

### 3. 状态恢复机制
- 支持保存和恢复执行状态
- 可以从任意断点继续执行
- 参考meta_planner的成熟模式

### 4. 依赖管理
- 自动提取代码依赖
- 检查标准库vs第三方库
- 生成requirements.txt

## 工作流程

```
用户Query
    ↓
[需求分析Agent] → WorkflowRequirement
    ↓
[任务规划Agent] → WorkflowPlan (分解任务)
    ↓
[Workflow生成Agent] → Python代码文件
    ↓
[代码验证] → 检查AgentScope API、安全性、依赖
    ↓
[Workflow执行Agent] → 执行代码
    ↓
[错误处理] → 如果失败，自动修复并重试
    ↓
结果反馈
```

## 参考架构

本系统参考了`meta_planner_agent`的架构设计：
- PlanningNotebook数据模型
- Manager类管理工具
- Hook系统处理状态和消息
- 状态持久化和恢复机制

## 开发计划

- [x] 基础架构
- [x] 需求分析和任务规划
- [x] Workflow代码生成
- [x] 代码验证和执行
- [x] 自动修复机制
- [x] 状态持久化
- [ ] 更多workflow模板
- [ ] 可视化界面
- [ ] 性能优化

## License

Apache License 2.0

