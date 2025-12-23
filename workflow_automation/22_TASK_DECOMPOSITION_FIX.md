# 任务分解问题修复说明

## 问题分析

`analyze_requirement_and_decompose` 工具被多次调用，但每次都返回"成功分析需求并分解为 0 个任务"。

### 根本原因

1. **工具使用方式错误**：
   - TaskPlanner 只传入了 `user_query` 参数
   - 没有提供包含 `tasks` 的 `workflow_plan` 参数
   - 工具创建了默认的 `WorkflowPlan`，但 `tasks` 是空列表

2. **系统提示词不够明确**：
   - 没有明确说明必须提供包含 `tasks` 的 `workflow_plan`
   - 没有说明如何正确创建 `workflow_plan`

## 修复方案

### 1. 更新系统提示词 (`task_planner_sys_prompt.md`)

明确说明：
- **CRITICAL**: 必须先生成包含 `tasks` 的 `workflow_plan`，然后再调用 `analyze_requirement_and_decompose`
- 提供了完整的 `workflow_plan` 示例
- 说明了错误的用法（只传入 `user_query` 会导致 0 个任务）
- 给出了具体的任务分解建议

### 2. 改进错误提示 (`_task_decomposition_manager.py`)

当 `tasks` 为空时，返回详细的错误信息：
- 明确说明错误原因
- 提供解决方案
- 给出具体的任务分解建议
- 说明如何正确调用工具

### 3. 增强成功反馈

当成功分解任务时，显示：
- 任务数量
- 工作流类型和复杂度
- 任务列表（每个任务的ID和描述）

## 正确的使用方式

### Step 1: 分析需求并创建 workflow_plan

TaskPlanner 应该先分析用户需求，然后创建包含任务的 `workflow_plan`：

```python
# 对于"多agent的对话系统，需要两个老师一个学生"
workflow_plan = {
    "original_requirement": {
        "workflow_type": "multi_agent",
        "complexity": "medium",
        "description": "多agent的对话系统，需要两个老师一个学生",
        "key_components": ["teacher1", "teacher2", "student"]
    },
    "workflow_structure": "多agent对话系统",
    "tasks": [
        {
            "task_spec": {
                "task_id": "task1",
                "description": "创建Teacher1 agent",
                "output_format": "Python code file",
                "agent_nodes": [],
                "dependencies": []
            },
            "status": "Planned"
        },
        {
            "task_spec": {
                "task_id": "task2",
                "description": "创建Teacher2 agent",
                "output_format": "Python code file",
                "agent_nodes": [],
                "dependencies": []
            },
            "status": "Planned"
        },
        {
            "task_spec": {
                "task_id": "task3",
                "description": "创建Student agent",
                "output_format": "Python code file",
                "agent_nodes": [],
                "dependencies": []
            },
            "status": "Planned"
        },
        {
            "task_spec": {
                "task_id": "task4",
                "description": "创建对话流程，连接所有agents",
                "output_format": "Python code file",
                "agent_nodes": [],
                "dependencies": ["task1", "task2", "task3"]
            },
            "status": "Planned"
        }
    ],
    "agent_nodes": [],
    "execution_order": ["task1", "task2", "task3", "task4"]
}
```

### Step 2: 调用 analyze_requirement_and_decompose

```python
analyze_requirement_and_decompose(
    user_query="用户需求：多agent的对话系统，需要两个老师一个学生。",
    workflow_plan=workflow_plan  # MUST include tasks!
)
```

## 错误提示示例

如果只传入 `user_query`，现在会返回：

```
❌ 错误：任务列表为空（0个任务）！

原因：`analyze_requirement_and_decompose` 方法需要你提供包含 `tasks` 的 `workflow_plan` 参数。

解决方案：
1. 首先分析用户需求：'多agent的对话系统，需要两个老师一个学生'
2. 根据需求创建包含任务的 `workflow_plan`，例如：
   - 对于'多agent的对话系统，需要两个老师一个学生'，应该创建至少3-4个任务：
     * task1: 创建Teacher1 agent
     * task2: 创建Teacher2 agent
     * task3: 创建Student agent
     * task4: 创建对话流程，连接所有agents
3. 然后调用 `analyze_requirement_and_decompose(user_query=..., workflow_plan=workflow_plan)`

请重新分析需求并创建包含任务的workflow_plan。
```

## 成功反馈示例

如果正确提供了 `workflow_plan`，会返回：

```
✅ 成功分析需求并分解为 4 个任务。
工作流类型: multi_agent
复杂度: medium
任务列表:
  - 1. task1: 创建Teacher1 agent
  - 2. task2: 创建Teacher2 agent
  - 3. task3: 创建Student agent
  - 4. task4: 创建对话流程，连接所有agents
```

## 任务分解建议

对于不同的需求类型，应该创建相应的任务：

### 多Agent对话系统
- 为每个agent创建一个任务
- 为对话流程创建一个任务

### 数据处理工作流
- 数据输入任务
- 数据处理任务
- 数据输出任务

### 自动化流程
- 初始化任务
- 执行任务
- 清理任务

## 更新日期

2025-11-19

