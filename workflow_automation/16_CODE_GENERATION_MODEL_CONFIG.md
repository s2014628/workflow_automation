# 代码生成模型配置说明

## 修改内容

已将写Python代码的agent调用的模型修改为 `google/gemini-2.5-flash-lite-preview-09-2025`。

## 修改的文件

### 1. `config.py`

添加了专门的代码生成模型配置：

```python
# Code generation model - specifically for generating and fixing Python code
CODE_GENERATION_MODEL = "google/gemini-2.5-flash-lite-preview-09-2025"
```

### 2. `agents/task_planner.py`

添加了 `_create_code_generation_model()` 方法，创建专门用于代码生成和修复的模型：

```python
def _create_code_generation_model(self) -> ChatModelBase:
    """创建专门用于代码生成和修复的模型"""
    from config import CODE_GENERATION_MODEL, OPENROUTER_API_KEY, OPENROUTER_BASE_URL
    from agentscope.model import OpenAIChatModel
    
    code_model = OpenAIChatModel(
        model_name=CODE_GENERATION_MODEL,
        api_key=OPENROUTER_API_KEY,
        stream=False,
        client_args={
            "base_url": OPENROUTER_BASE_URL,
            "default_headers": {
                "HTTP-Referer": "https://github.com/agentscope-ai/agentscope",
                "X-Title": "AgentScope Code Generation",
            },
            "timeout": 300.0,
            "max_retries": 3,
        }
    )
    return code_model
```

修改了 `prepare_planner_tools()` 方法，为 ExecutionManager 和 WorkflowGeneratorManager 传递专门的代码生成模型：

```python
# 为代码生成和修复创建专门的模型
code_generation_model = self._create_code_generation_model()

self.workflow_generator_manager = WorkflowGeneratorManager(
    planning_notebook=self.planning_notebook,
    output_dir=output_dir,
    code_generation_model=code_generation_model,
    formatter=self.formatter,
)

self.execution_manager = ExecutionManager(
    planning_notebook=self.planning_notebook,
    model=code_generation_model,
    formatter=self.formatter,
)
```

### 3. `planning_tools/_workflow_generator_manager.py`

修改了 `__init__` 方法，接受代码生成模型参数：

```python
def __init__(
    self, 
    planning_notebook: PlanningNotebook, 
    output_dir: str,
    code_generation_model: Optional[ChatModelBase] = None,
    formatter: Optional[FormatterBase] = None,
):
    self.code_generation_model = code_generation_model
    self.formatter = formatter
```

添加了 `_generate_code_with_model()` 方法，使用专门的模型生成代码：

```python
async def _generate_code_with_model(
    self,
    task_id: str,
    task: TaskStatus,
) -> str:
    """使用专门的代码生成模型生成代码"""
    # 使用 self.code_generation_model 生成代码
```

修改了 `generate_workflow_code()` 方法，支持自动代码生成：

```python
async def generate_workflow_code(
    self,
    task_id: str,
    workflow_code: Optional[str] = None,  # 可选，如果为None则自动生成
) -> ToolResponse:
    # 如果未提供代码，使用专门的模型生成代码
    if workflow_code is None or not workflow_code.strip():
        if self.code_generation_model and self.formatter:
            workflow_code = await self._generate_code_with_model(task_id, task)
```

### 4. `built_in_prompts/task_planner_sys_prompt.md`

更新了系统提示词，说明可以使用自动代码生成功能：

```
- **IMPORTANT**: You can call `generate_workflow_code(task_id, workflow_code=None)` without providing code, and the system will automatically use a specialized code generation model to generate the code for you
```

## 使用方式

### 方式1：自动代码生成（推荐）

TaskPlanner 可以调用 `generate_workflow_code(task_id, workflow_code=None)`，系统会自动使用专门的代码生成模型生成代码。

### 方式2：手动提供代码

TaskPlanner 也可以生成代码内容，然后调用 `generate_workflow_code(task_id, workflow_code="...")` 传入代码。

## 代码生成和修复流程

### 代码生成

1. **TaskPlanner 调用工具**：`generate_workflow_code(task_id, workflow_code=None)`
2. **WorkflowGeneratorManager 检测**：如果 `workflow_code` 为 None，使用专门的模型生成代码
3. **使用专门的模型**：`google/gemini-2.5-flash-lite-preview-09-2025`
4. **代码清理和验证**：自动清理格式、验证语法
5. **写入文件**：保存到工作流目录

### 代码修复

1. **ExecutionManager 检测错误**：代码执行失败
2. **调用修复方法**：`_fix_code_from_error(file_path, error_info)`
3. **使用专门的模型**：`google/gemini-2.5-flash-lite-preview-09-2025`
4. **生成修复代码**：基于错误信息生成修复后的代码
5. **更新文件**：写入修复后的代码

## 模型配置

### 当前配置

- **代码生成模型**：`google/gemini-2.5-flash-lite-preview-09-2025`
- **代码修复模型**：`google/gemini-2.5-flash-lite-preview-09-2025`
- **TaskPlanner 模型**：使用 `DEFAULT_MODEL`（`qwen/qwen3-32b`）

### 修改模型

如果需要修改代码生成模型，编辑 `config.py`：

```python
CODE_GENERATION_MODEL = "your-model-name"
```

## 优势

1. **专门的代码生成模型**：使用专门优化的模型生成代码，提高代码质量
2. **统一的代码生成和修复**：代码生成和修复使用同一个模型，保持一致性
3. **灵活的代码生成方式**：支持自动生成或手动提供代码
4. **自动格式清理**：自动修复转义字符等格式问题

## 注意事项

1. **模型可用性**：确保 `google/gemini-2.5-flash-lite-preview-09-2025` 在 OpenRouter 上可用
2. **API Key**：确保 `OPENROUTER_API_KEY` 配置正确
3. **模型兼容性**：Gemini 模型通过 OpenRouter 的 OpenAI 兼容接口使用

## 更新日期

2025-11-19

