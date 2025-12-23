# 系统架构文档

## 🏗️ 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                  用户输入 (Natural Language)              │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│              TaskPlanner (主协调Agent)                   │
│  ┌─────────────────────────────────────────────────┐  │
│  │  PlanningNotebook (状态存储)                      │  │
│  │  - user_input                                    │  │
│  │  - requirement                                   │  │
│  │  - workflow_plan                               │  │
│  │  - execution_results                             │  │
│  └─────────────────────────────────────────────────┘  │
│                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐│
│  │ TaskDecomp   │  │ WorkflowGen   │  │ Execution    ││
│  │ Manager      │  │ Manager       │  │ Manager      ││
│  └──────────────┘  └──────────────┘  └──────────────┘│
│         │                  │                  │        │
│         └──────────────────┴──────────────────┘        │
│                      │                                    │
└──────────────────────┼────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ Requirement │ │ Workflow    │ │ Workflow    │
│ Analyzer    │ │ Generator   │ │ Executor    │
└─────────────┘ └─────────────┘ └─────────────┘
        │              │              │
        └──────────────┴──────────────┘
                       │
                       ▼
              ┌─────────────────┐
              │ 生成的Python代码  │
              │ (AgentScope)    │
              └─────────────────┘
```

## 📦 模块详解

### 1. TaskPlanner (agents/task_planner.py)

**职责**: 主协调Agent，管理整个workflow生成和执行流程

**关键特性**:
- 继承自 `ReActAgent`
- 使用 `PlanningNotebook` 存储状态
- 管理三个Manager（TaskDecomposition, WorkflowGenerator, Execution）
- Hook系统实现状态管理和消息处理
- 支持状态持久化和恢复

**关键方法**:
- `prepare_planner_tools()` - 初始化工具管理器
- `resume_planner_tools()` - 恢复工具（状态恢复时调用）
- `_update_sys_prompt()` - 动态更新系统提示词

### 2. PlanningNotebook (_planning_notebook.py)

**职责**: 数据模型，存储所有规划和执行状态

**核心数据结构**:
- `WorkflowRequirement` - 需求分析结果
- `WorkflowPlan` - 完整的任务规划
- `TaskStatus` - 单个任务的状态
- `ExecutionResult` - 执行结果记录

**状态管理**:
- 所有字段支持Pydantic序列化
- 可完整保存和恢复

### 3. TaskDecompositionManager

**职责**: 任务分解和状态跟踪

**核心方法**:
- `analyze_requirement_and_decompose()` - 分析需求并创建规划
- `get_next_unfinished_task()` - 获取下一个待处理任务
- `update_task_status()` - 更新任务状态

### 4. WorkflowGeneratorManager

**职责**: 管理workflow代码文件的生成和更新

**核心方法**:
- `generate_workflow_code()` - 生成新的workflow文件
- `update_workflow_code()` - 更新已存在的workflow文件

### 5. ExecutionManager ⭐

**职责**: 代码审核、执行和自动修复

**核心方法**:
- `review_code()` - 审核代码（语法、API使用、安全性）
- `review_and_execute_workflow_with_retry()` - **自动修复机制**
  - 最多重试3次
  - 每次失败后调用LLM修复代码
  - 记录详细执行信息

**自动修复流程**:
```
执行代码
   ↓
失败？
   ↓ 是
调用LLM修复
   ↓
更新代码文件
   ↓
重试（最多3次）
```

### 6. AgentScopeCodeValidator

**职责**: 验证代码是否符合AgentScope规范

**检查项**:
- ✅ 必要的imports
- ✅ 语法正确性
- ✅ AgentScope API使用模式
- ✅ 安全性问题
- ✅ 最佳实践建议

### 7. RequirementAnalyzer

**职责**: 分析用户需求，识别workflow类型

**输出**: `WorkflowRequirement` 结构化数据

### 8. WorkflowGenerator

**职责**: 根据任务规划生成Python代码

**特点**:
- 使用AgentScope最佳实践
- 生成可直接执行的代码
- 支持文件操作工具

### 9. WorkflowExecutor

**职责**: 审核和执行生成的代码

**特点**:
- 代码审核
- 安全执行
- 结果收集

## 🔄 执行流程

### 完整流程

```
1. 用户输入query
   │
   ├─> Hook: update_user_input_pre_reply_hook
   │   └─> 记录到notebook.user_input
   │
   ├─> Hook: planner_compose_reasoning_msg_pre_reasoning_hook
   │   └─> 组合上下文信息到memory
   │
   ├─> ReAct循环开始
   │   │
   │   ├─> Reasoning: LLM推理
   │   │   └─> 调用工具函数
   │   │
   │   ├─> Acting: 执行工具
   │   │   ├─> analyze_requirement_and_decompose
   │   │   ├─> generate_workflow_code
   │   │   └─> review_and_execute_workflow
   │   │
   │   └─> 检查是否完成
   │
   ├─> Hook: planner_remove_reasoning_msg_post_reasoning_hook
   │   └─> 清理临时消息
   │
   └─> Hook: planner_save_post_reasoning_state
       └─> 保存状态到文件
```

### 代码生成和执行流程

```
任务规划
   ↓
generate_workflow_code(task_id, code)
   ├─> 创建文件: workflow_{task_id}.py
   └─> 更新notebook
   ↓
review_and_execute_workflow(task_id)
   ├─> review_code() - 验证代码
   │   ├─> 语法检查
   │   ├─> API使用检查
   │   └─> 安全性检查
   │
   ├─> execute_python_code() - 执行代码
   │   ├─> 成功 → 返回结果
   │   └─> 失败 → 进入修复流程
   │
   └─> 自动修复（如果失败）
       ├─> _fix_code_from_error() - LLM修复
       ├─> 更新代码文件
       └─> 重试（最多3次）
```

## 🔧 技术实现细节

### 1. 状态持久化

**保存时机**:
- 每次reasoning后
- 每次action后（可选）

**保存内容**:
- PlanningNotebook（完整状态）
- Planner模式
- 所有Manager的状态

**恢复流程**:
```python
# 加载状态
with open(state_file, "r") as f:
    state_dict = json.load(f)
planner.load_state_dict(state_dict)

# 恢复工具（重要！）
planner.resume_planner_tools()
```

### 2. Hook系统

**Hook类型**:
- `pre_reply` - 回复前
- `pre_reasoning` - 推理前
- `post_reasoning` - 推理后
- `post_acting` - 执行后

**Hook用途**:
- 状态管理
- 消息处理
- 上下文组合
- 临时数据清理

### 3. 工具组管理

**工具组**: `planning`

**动态激活**:
- `dynamic` 模式: 需要时激活
- `enforced` 模式: 始终激活

**工具列表**:
- `analyze_requirement_and_decompose`
- `get_next_unfinished_task`
- `update_task_status`
- `generate_workflow_code`
- `update_workflow_code`
- `review_code`
- `review_and_execute_workflow`

### 4. 代码修复机制

**修复策略**:
1. 分析错误信息
2. 读取当前代码
3. 调用LLM生成修复建议
4. 更新代码文件
5. 重新验证和执行

**修复提示词模板**:
```
以下代码执行时出现错误：
{error_info}

请修复以下代码：
{current_code}

要求：
1. 保持代码的原有功能和结构
2. 只修复导致错误的部分
3. 确保修复后的代码可以直接运行
4. 保持AgentScope的使用规范
```

## 📊 数据流

### 数据模型关系

```
PlanningNotebook
    ├── WorkflowRequirement
    │   ├── workflow_type
    │   ├── key_components
    │   └── complexity
    │
    ├── WorkflowPlan
    │   ├── original_requirement
    │   ├── tasks: List[TaskStatus]
    │   │   ├── task_spec: TaskSpec
    │   │   ├── status
    │   │   ├── workflow_file_path
    │   │   └── execution_result: ExecutionResult
    │   └── execution_order
    │
    └── execution_results: List[ExecutionResult]
```

### 消息传递

```
UserAgent → TaskPlanner
    ↓
TaskPlanner.reply()
    ↓
Hook: pre_reasoning → 组合上下文
    ↓
Reasoning: LLM推理
    ↓
Acting: 调用工具
    ↓
Manager方法执行
    ↓
Hook: post_reasoning → 保存状态
    ↓
返回结果
```

## 🎯 设计模式

### 1. Manager模式
- 将工具逻辑封装在Manager类中
- Manager继承StateModule支持状态管理
- Manager方法注册为工具函数

### 2. Notebook模式
- 使用Pydantic模型存储状态
- 支持完整的序列化/反序列化
- 嵌套数据结构支持

### 3. Hook模式
- 在关键位置插入钩子
- 实现横切关注点（状态管理、日志等）
- 不影响核心逻辑

### 4. 工具组模式
- 动态管理工具可用性
- 支持按需激活/停用
- 便于模式切换

## 🔐 安全性考虑

### 代码执行安全
- 使用临时目录执行代码
- 超时控制（默认300秒）
- 进程隔离

### 代码生成安全
- 安全性检查（eval, exec等）
- 文件操作限制
- 网络访问控制（可配置）

## 📈 性能优化

### 状态保存
- 异步保存，不阻塞主流程
- 增量保存（可选）

### 代码执行
- 超时控制防止死循环
- 资源清理

### 内存管理
- 及时清理临时消息
- Notebook定期清理历史数据（可选）

## 🐛 错误处理

### 代码生成错误
- 语法错误 → 自动修复
- API使用错误 → 验证器提示
- 逻辑错误 → 执行时发现并修复

### 执行错误
- 超时 → 记录并跳过
- 运行时错误 → 自动修复重试
- 依赖缺失 → 提示安装

### 状态恢复错误
- 状态文件损坏 → 从头开始
- 版本不兼容 → 提示更新

## 🔄 扩展点

### 添加新的工具
1. 在Manager中添加方法
2. 注册到Toolkit
3. 添加到工具组

### 添加新的Agent
1. 继承ReActAgent或AgentBase
2. 实现必要方法
3. 集成到TaskPlanner流程

### 自定义验证规则
1. 扩展AgentScopeCodeValidator
2. 添加新的检查规则
3. 更新验证逻辑

## 📚 参考实现

本项目参考了以下AgentScope示例：
- `examples/meta_planner_agent/` - Planner架构
- `examples/workflows/` - Workflow编排模式
- `src/agentscope/agent/` - Agent基类实现

