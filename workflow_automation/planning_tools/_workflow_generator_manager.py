# -*- coding: utf-8 -*-
"""
Workflow generator manager for creating workflow code files.
"""
import os
from datetime import datetime
from typing import Optional
from pathlib import Path
from agentscope.module import StateModule
from agentscope.tool import ToolResponse
from agentscope.message import TextBlock
from agentscope.model import ChatModelBase
from agentscope.formatter import FormatterBase
from ._planning_notebook import PlanningNotebook, TaskStatus
from ._planning_utils import ensure_workflow_plan


class WorkflowGeneratorManager(StateModule):
    """Workflow生成管理器"""
    
    def __init__(
        self, 
        planning_notebook: PlanningNotebook, 
        output_dir: str,
        code_generation_model: Optional[ChatModelBase] = None,
        formatter: Optional[FormatterBase] = None,
    ):
        super().__init__()
        self.planning_notebook = planning_notebook
        self.base_output_dir = output_dir  # 基础输出目录
        self.code_generation_model = code_generation_model
        self.formatter = formatter
        os.makedirs(output_dir, exist_ok=True)
        self._ensure_workflow_subdir()  # 确保有workflow子目录
    
    def _ensure_workflow_subdir(self) -> str:
        """确保有workflow子目录，如果不存在则创建新的"""
        if self.planning_notebook.workflow_output_dir:
            # 如果已有子目录，检查是否存在
            if os.path.exists(self.planning_notebook.workflow_output_dir):
                return self.planning_notebook.workflow_output_dir
        
        # 创建新的子目录（使用时间戳）
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        workflow_subdir = os.path.join(self.base_output_dir, f"workflow_{timestamp}")
        os.makedirs(workflow_subdir, exist_ok=True)
        
        # 更新notebook
        self.planning_notebook.workflow_output_dir = workflow_subdir
        
        return workflow_subdir
    
    @property
    def output_dir(self) -> str:
        """当前使用的输出目录（子目录）"""
        return self._ensure_workflow_subdir()
    
    def _generate_readme(self) -> Optional[str]:
        """生成workflow说明文件（README.md）
        
        Returns:
            README文件路径，如果生成失败则返回None
        """
        if not self.planning_notebook.workflow_plan:
            return None
        
        try:
            workflow_plan = ensure_workflow_plan(self.planning_notebook.workflow_plan)
            requirement = workflow_plan.original_requirement
            
            readme_content = self._build_readme_content(workflow_plan, requirement)
            readme_path = os.path.join(self.output_dir, "README.md")
            
            with open(readme_path, "w", encoding="utf-8") as f:
                f.write(readme_content)
            
            return readme_path
        except Exception as e:
            # 如果生成README失败，不影响主流程，只记录错误
            print(f"Warning: Failed to generate README: {e}")
            return None
    
    def _build_readme_content(self, workflow_plan, requirement) -> str:
        """构建README内容"""
        from datetime import datetime
        
        # 构建任务列表
        task_list = []
        for i, task in enumerate(workflow_plan.tasks, 1):
            task_status_icon = {
                "Planned": "📋",
                "In-process": "🔄",
                "Done": "✅",
                "Failed": "❌",
                "Skipped": "⏭️"
            }.get(task.status, "📝")
            
            task_file = os.path.basename(task.workflow_file_path) if task.workflow_file_path else "未生成"
            task_list.append(
                f"{i}. **{task.task_spec.task_id}** {task_status_icon}\n"
                f"   - 描述: {task.task_spec.description}\n"
                f"   - 文件: `{task_file}`\n"
                f"   - 状态: {task.status}"
            )
        
        # 检查是否有run_workflow.py
        run_workflow_exists = os.path.exists(os.path.join(self.output_dir, "run_workflow.py"))
        
        # 构建执行顺序文本
        execution_order_text = ""
        if workflow_plan.execution_order:
            execution_order_text = "\n".join(
                f"{i+1}. {task_id}" for i, task_id in enumerate(workflow_plan.execution_order)
            )
        else:
            execution_order_text = "未定义执行顺序"
        
        # 构建关键组件文本
        key_components_text = ', '.join(requirement.key_components) if requirement.key_components else '无'
        
        # 构建统一执行脚本部分
        run_workflow_section = ""
        if run_workflow_exists:
            run_workflow_section = "### 统一执行脚本\n\n`run_workflow.py` - **统一执行脚本（推荐使用）**"
        
        # 构建项目根目录路径
        try:
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(self.output_dir)))
        except:
            project_root = "项目根目录"
        
        readme_template = f"""# Workflow 说明文档

> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 📋 Workflow 概述

### 需求描述
{requirement.description}

### 工作流类型
{requirement.workflow_type}

### 复杂度
{requirement.complexity}

### 关键组件
{key_components_text}

### 工作流结构
{workflow_plan.workflow_structure}

## 📁 文件说明

本目录包含以下自动生成的workflow文件：

{chr(10).join(task_list)}

{run_workflow_section}

## 🚀 执行方式

### 方式1: 使用统一执行脚本（推荐）

如果存在 `run_workflow.py`，可以直接执行：

```bash
cd {self.output_dir}
python run_workflow.py
```

这个脚本会：
1. 自动从项目根目录的 `config.py` 读取API配置
2. 按顺序执行所有workflow步骤
3. 显示详细的执行日志和结果

### 方式2: 单独执行各个workflow文件

如果需要单独执行某个任务文件：

```bash
cd {self.output_dir}
python workflow_<task_id>.py
```

**注意**: 
- 某些文件可能需要先执行依赖任务
- 确保API key已正确配置
- 检查文件中的执行入口（可能需要取消注释 `asyncio.run(...)` 等）

## ⚙️ 配置说明

执行脚本会自动从项目根目录的 `config.py` 读取以下配置：
- `OPENROUTER_API_KEY` - OpenRouter API密钥
- `OPENROUTER_BASE_URL` - API基础URL  
- `DEFAULT_MODEL` - 默认使用的模型

如果需要修改配置，请编辑项目根目录的 `config.py` 文件。

## 📊 执行顺序

按照以下顺序执行任务：

{execution_order_text}

## 📝 依赖关系

任务依赖关系：
{self._format_dependencies(workflow_plan)}

## ✅ 执行状态

| 任务ID | 状态 | 文件路径 |
|--------|------|----------|
{self._format_task_status_table(workflow_plan)}

## 🔧 故障排除

如果遇到问题：

1. **API Key错误**: 检查 `config.py` 中的 `OPENROUTER_API_KEY` 是否正确
2. **导入错误**: 确保已安装 AgentScope: `pip install agentscope`
3. **执行超时**: 检查网络连接和API服务状态
4. **文件不存在**: 检查所有workflow文件是否已正确生成
5. **依赖问题**: 确保按照执行顺序运行，或先执行依赖任务

## 📚 相关文档

- AgentScope 文档: https://github.com/modelscope/agentscope
- 项目根目录: `{project_root}`

---
*本文档由 Workflow Automation System 自动生成*
"""
        return readme_template
    
    def _format_dependencies(self, workflow_plan) -> str:
        """格式化依赖关系"""
        deps = []
        for task in workflow_plan.tasks:
            if hasattr(task.task_spec, 'dependencies') and task.task_spec.dependencies:
                deps.append(f"- **{task.task_spec.task_id}** 依赖于: {', '.join(task.task_spec.dependencies)}")
        
        return '\n'.join(deps) if deps else '无依赖关系'
    
    def _format_task_status_table(self, workflow_plan) -> str:
        """格式化任务状态表格"""
        rows = []
        for task in workflow_plan.tasks:
            file_name = os.path.basename(task.workflow_file_path) if task.workflow_file_path else "未生成"
            status_icon = {
                "Planned": "📋",
                "In-process": "🔄", 
                "Done": "✅",
                "Failed": "❌",
                "Skipped": "⏭️"
            }.get(task.status, "❓")
            rows.append(f"| {task.task_spec.task_id} | {status_icon} {task.status} | `{file_name}` |")
        
        return '\n'.join(rows) if rows else '| - | - | - |'
    
    def _clean_workflow_code(self, code: str) -> str:
        """清理和修复工作流代码格式
        
        主要处理：
        1. 将转义的换行符（\\n）转换为实际换行符
        2. 移除多余的转义字符
        3. 确保代码格式正确
        4. 验证代码完整性
        
        Args:
            code: 原始代码字符串
            
        Returns:
            清理后的代码字符串
        """
        if not code:
            return ""
        
        # 1. 处理转义的换行符：将字符串中的 \n 转换为实际换行符
        # 但要注意：如果代码本身就是正确的Python代码，不应该替换字符串字面量中的 \n
        # 这里我们只处理明显被错误转义的情况（整个代码在一行上，包含大量 \n）
        
        # 检查是否包含大量转义的换行符（说明代码被错误转义了）
        if code.count('\\n') > 10 and '\n' not in code[:100]:
            # 代码被错误转义，需要修复
            # 将 \\n 替换为实际换行符，但要小心处理字符串字面量
            import re
            
            # 先尝试简单的替换：如果整个代码看起来是被转义的字符串
            # 使用 ast.literal_eval 安全地处理转义的字符串
            try:
                import ast
                # 如果代码看起来像是一个被转义的字符串（以引号开始和结束）
                if (code.strip().startswith('"') and code.strip().endswith('"')) or \
                   (code.strip().startswith("'") and code.strip().endswith("'")):
                    # 尝试解析为字符串字面量
                    cleaned = ast.literal_eval(code)
                    if isinstance(cleaned, str):
                        return cleaned
            except (ValueError, SyntaxError):
                pass
            
            # 如果 ast.literal_eval 失败，使用正则表达式替换
            # 替换 \\n 为实际换行符（但要避免替换字符串字面量中的 \n）
            # 简单方法：直接替换所有 \\n（因为如果代码格式正确，不应该有这么多 \\n）
            cleaned_code = code.replace('\\n', '\n')
            
            # 清理其他转义字符
            cleaned_code = cleaned_code.replace('\\t', '\t')
            cleaned_code = cleaned_code.replace('\\r', '\r')
            
            # 移除多余的转义反斜杠（但保留必要的）
            # 这个比较复杂，先不做过度处理
            
            return cleaned_code
        
        # 2. 如果代码格式看起来正常，直接返回
        # 检查代码是否包含实际的换行符
        if '\n' in code:
            # 代码格式正常，但可能需要清理一些多余的空行
            lines = code.split('\n')
            # 移除末尾的空行
            while lines and not lines[-1].strip():
                lines.pop()
            return '\n'.join(lines)
        
        # 3. 如果代码没有换行符但也不包含转义的 \n，可能是单行代码
        # 这种情况下，代码可能有问题，但先返回原样
        return code
    
    async def _generate_code_with_model(
        self,
        task_id: str,
        task: TaskStatus,
    ) -> str:
        """使用专门的代码生成模型生成代码
        
        Args:
            task_id: 任务ID
            task: 任务状态对象
            
        Returns:
            生成的代码字符串
        """
        if not self.code_generation_model or not self.formatter:
            return ""
        
        # 获取任务信息和需求信息
        task_spec = task.task_spec
        requirement = self.planning_notebook.requirement
        
        # 读取严格代码模板
        template_path = os.path.join(
            Path(__file__).parent.parent.parent,
            "built_in_prompts",
            "code_template_strict.py"
        )
        template_content = ""
        if os.path.exists(template_path):
            with open(template_path, "r", encoding="utf-8") as f:
                template_content = f.read()
        
        # 构建代码生成提示词
        generation_prompt = f"""
## 任务信息
任务ID: {task_id}
任务描述: {task_spec.description if hasattr(task_spec, 'description') else '未指定'}

## 需求信息
工作流类型: {requirement.workflow_type if requirement else '未指定'}
关键组件: {requirement.key_components if requirement and requirement.key_components else '未指定'}
复杂度: {requirement.complexity if requirement else '未指定'}

## CRITICAL: 必须严格遵守代码模板

你必须严格按照以下模板生成代码，每个导入、每个参数都必须完全匹配：

{template_content}

## 代码生成要求

1. **导入顺序必须严格按照模板（CRITICAL: 顺序不能错！）**：
   - 标准库导入（sys, os, pathlib）
   - **项目路径设置（必须在 config 导入之前！）**
   - Config导入（在路径设置之后）
   - AgentScope导入（每个导入必须单独一行）
   
   **CRITICAL: 路径设置必须在 config 导入之前！**
   
   config.py 文件位置：`workflow_automation/config.py`（项目根目录）
   
   生成的工作流文件位置：`workflow_automation/workflow_workspace/generated_workflows/workflow_TIMESTAMP/file.py`
   
   从生成的文件到 config.py 需要向上 4 层：
   - file.py → workflow_TIMESTAMP → generated_workflows → workflow_workspace → workflow_automation (根目录，config.py在这里)
   
   **正确的代码顺序（必须严格遵守）：**
   ```python
   # 1. 标准库导入
   import sys
   import os
   from pathlib import Path
   
   # 2. 路径设置（必须在 config 导入之前！）
   project_root = Path(__file__).parent.parent.parent.parent
   sys.path.insert(0, str(project_root))
   
   # 3. Config导入（在路径设置之后）
   try:
       from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, DEFAULT_MODEL
   except ImportError:
       ...
   
   # 4. AgentScope导入
   from agentscope import init
   ...
   ```
   
   **绝对禁止的顺序：**
   ```python
   # ❌ 错误：config 导入在路径设置之前
   try:
       from config import ...  # 无法找到 config.py！
   except ImportError:
       ...
   import sys
   from pathlib import Path
   project_root = Path(__file__).parent.parent.parent.parent
   sys.path.insert(0, str(project_root))
   ```

2. **AgentScope导入路径（严格规定，必须严格遵守）**：
   - ✅ `from agentscope.agent import ReActAgent` (单数agent，不是agents)
   - ✅ `from agentscope.model import OpenAIChatModel` (单数model，不是models)
   - ✅ `from agentscope.formatter import OpenAIChatFormatter` (从formatter导入，不是从model导入)
   - ✅ `from agentscope.memory import InMemoryMemory`
   - ✅ `from agentscope.message import Msg`
   - ❌ **绝对禁止**：`from agentscope.model import OpenAIChatFormatter` (这是错误的！会导致导入失败！)
   - ❌ **绝对禁止**：`from agentscope.model import OpenAIChatModel, OpenAIChatFormatter` (这是错误的！必须分开导入！)
   - ❌ 禁止：`from agentscope.agents import ReActAgent` (错误！)
   - ❌ 禁止：`from agentscope.models import OpenAIChatModel` (错误！)
   
   **CRITICAL**: OpenAIChatFormatter 必须从 agentscope.formatter 导入，绝对不能从 agentscope.model 导入！
   如果同时导入 OpenAIChatModel 和 OpenAIChatFormatter，必须使用两行：
   ```python
   from agentscope.model import OpenAIChatModel
   from agentscope.formatter import OpenAIChatFormatter
   ```
   绝对不能写成：
   ```python
   from agentscope.model import OpenAIChatModel, OpenAIChatFormatter  # ❌ 错误！
   ```

2.1. **CRITICAL: 必须包含所有使用的组件的导入**：
   
   如果代码中使用了以下组件，必须包含对应的导入：
   - 使用 `InMemoryMemory()` → 必须导入 `from agentscope.memory import InMemoryMemory`
   - 使用 `Msg(...)` → 必须导入 `from agentscope.message import Msg`
   - 使用 `init(...)` → 必须导入 `from agentscope import init`
   - 使用 `UserAgent(...)` → 必须导入 `from agentscope.agent import UserAgent`（可以与 ReActAgent 一起导入：`from agentscope.agent import ReActAgent, UserAgent`）
   - 使用 `ReActAgent(...)` → 必须导入 `from agentscope.agent import ReActAgent`
   - 使用 `OpenAIChatModel(...)` → 必须导入 `from agentscope.model import OpenAIChatModel`
   - 使用 `OpenAIChatFormatter()` → 必须导入 `from agentscope.formatter import OpenAIChatFormatter`
   
   **检查清单**：生成代码后，确保：
   1. 代码中使用的每个 AgentScope 组件都有对应的导入
   2. 所有导入路径都是正确的（单数形式：agent, model, formatter, memory）
   3. OpenAIChatFormatter 从 formatter 导入，不是从 model 导入
   4. 如果使用了 `memory=InMemoryMemory()`，必须有 `from agentscope.memory import InMemoryMemory`
   5. 如果使用了 `Msg(...)`，必须有 `from agentscope.message import Msg`

2.2. **CRITICAL: Msg 的 role 参数（必须严格遵守）**：
   
   **Msg 的 role 参数只能是以下三个值之一：**
   - ✅ `"user"` - 用户消息
   - ✅ `"assistant"` - 助手/Agent 消息
   - ✅ `"system"` - 系统消息
   
   **绝对禁止使用其他值：**
   - ❌ `role="teacher"` - 错误！会导致 AssertionError
   - ❌ `role="student"` - 错误！
   - ❌ `role="admin"` - 错误！
   - ❌ 任何其他自定义角色值都是错误的！
   
   **正确的用法：**
   ```python
   from agentscope.message import Msg
   
   # ✅ 正确：使用 name 字段区分不同身份，role 使用标准值
   teacher_msg = Msg(name="Teacher", content="Hello students", role="user")  # ✅
   student_msg = Msg(name="Student1", content="Hello teacher", role="user")  # ✅
   agent_msg = Msg(name="Assistant", content="I can help", role="assistant")  # ✅
   
   # ❌ 错误：role 不能是自定义值
   teacher_msg = Msg(name="Teacher", content="Hello", role="teacher")  # ❌ AssertionError!
   ```
   
   **重要说明：**
   - `name` 字段用于区分不同的身份（如 "Teacher", "Student1", "Agent1" 等）
   - `role` 字段必须是 `"user"`, `"assistant"`, 或 `"system"` 之一
   - 不要混淆 `name` 和 `role`：`name` 可以是任何字符串，但 `role` 只能是这三个标准值

3. **ReActAgent创建（必须包含所有参数）**：
   ```python
   agent = ReActAgent(
       name="AgentName",
       sys_prompt="Your prompt",
       model=model,  # 必需
       formatter=OpenAIChatFormatter(),  # 必需
       memory=InMemoryMemory(),  # 必需
   )
   ```

4. **代码结构**：
   - 使用实际换行符，不要使用转义的\\n
   - 必须包含 `async def main():` 函数
   - 必须包含 `if __name__ == "__main__":` 块
   - 必须包含 `asyncio.run(main())`

5. **禁止使用的模式**：
   - ❌ `from agentscope.cache import disable_generic_caches` (不存在)
   - ❌ `disable_generic_caches()` (不存在)
   - ❌ `agent.run(msg)` (使用 `await agent(msg)` 代替)
   - ❌ 硬编码API密钥或模型名称
   - ❌ 生成单次消息的工作流（必须使用交互式对话循环）

6. **交互式对话要求（MANDATORY - 使用AgentScope Studio）**：
   - ✅ 必须导入 `init`：`from agentscope import init`
   - ✅ 必须在创建agents之前调用 `init(studio_url="http://localhost:3000")`
   - ✅ 必须包含 `UserAgent` 导入：`from agentscope.agent import ReActAgent, UserAgent`
   - ✅ 必须在 `init()` 之后创建 `UserAgent` 实例：`user = UserAgent("User")`
   - ✅ 必须使用 `while True:` 循环实现持续对话
   - ✅ 必须获取用户输入：`user_msg = await user()` (从Studio Web界面获取)
   - ✅ 必须检查退出命令：`if user_input.lower() in ['退出', 'exit', 'quit', 'q']: break`
   - ✅ 必须处理agent响应：`response = await agent(user_msg)`
   - ✅ 必须打印响应：`print(f"\\n{response.get_text_content()}\\n")`
   - ✅ 必须提供清晰的用户提示和输出分隔符

   交互式对话示例结构（使用AgentScope Studio）：
   ```python
   from agentscope import init
   from agentscope.agent import ReActAgent, UserAgent
   
   # Initialize Studio connection (MUST be before creating agents)
   init(
       project="workflow_project",
       name="workflow_run",
       studio_url="http://localhost:3000"
   )
   
   # Create agents (after init())
   agent = ReActAgent(...)
   user = UserAgent("User")  # Will use Studio's web interface
   
   async def main():
       print("\\n工作流已启动，请在AgentScope Studio中与agent交互（输入'退出'或'exit'结束对话）\\n")
       
       while True:
           user_msg = await user()  # Get input from Studio web interface
           user_input = user_msg.get_text_content().strip()
           if user_input.lower() in ['退出', 'exit', 'quit', 'q']:
               print("\\n对话已结束，再见！")
               break
           
           response = await agent(user_msg)
           print(f"\\n{response.get_text_content()}\\n")
           print("-" * 60)
   ```

   禁止生成单次消息的工作流。所有工作流必须支持在AgentScope Studio中的交互式对话。

请严格按照模板生成完整的Python代码，直接返回代码内容（不要用代码块包裹）。
"""
        
        try:
            from agentscope.message import Msg
            
            # 创建消息
            msg = Msg("user", generation_prompt, "user")
            
            # 格式化消息
            system_prompt = """你是一位经验丰富的AgentScope框架开发者，拥有深厚的AgentScope使用经验和专业知识。

你的专业背景：
- 精通AgentScope框架的所有组件和API
- 熟悉AgentScope的最佳实践和设计模式
- 了解AgentScope的导入路径、参数要求和调用方式
- 能够生成高质量、可直接运行的AgentScope代码
- 严格遵守AgentScope的代码规范和结构要求

你的任务：
- 根据需求生成完整、正确、可直接执行的AgentScope workflow代码
- 确保所有导入路径、参数配置都完全符合AgentScope规范
- 生成的代码应该遵循AgentScope的最佳实践
- 代码应该结构清晰、易于理解和维护
- **CRITICAL**: 生成的workflow必须支持交互式对话，使用UserAgent和while True循环实现持续的用户交互

你的优势：
- 对AgentScope框架有深入理解，知道每个组件的正确用法
- 能够避免常见的错误和陷阱
- 生成的代码质量高，可以直接运行
- 严格遵守代码模板和规范要求
- 总是生成支持用户交互的workflow代码，包含UserAgent和交互式对话循环"""
            
            formatted_messages = await self.formatter.format([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": generation_prompt}
            ])
            
            # 调用模型
            response = await self.code_generation_model(formatted_messages)
            
            # 提取代码内容
            if hasattr(response, 'content'):
                content_blocks = response.content
                if isinstance(content_blocks, list):
                    text_parts = []
                    for block in content_blocks:
                        if isinstance(block, dict):
                            if block.get('type') == 'text':
                                text_parts.append(block.get('text', ''))
                            else:
                                text_parts.append(str(block))
                        elif hasattr(block, 'text'):
                            text_parts.append(block.text)
                        else:
                            text_parts.append(str(block))
                    generated_code = '\n'.join(text_parts)
                else:
                    generated_code = str(content_blocks)
            elif hasattr(response, 'get_text_content'):
                generated_code = response.get_text_content()
            else:
                generated_code = str(response)
            
            # 提取代码块（如果被代码块包裹）
            import re
            code_match = re.search(r"```python\n(.*?)\n```", generated_code, re.DOTALL)
            if code_match:
                generated_code = code_match.group(1)
            else:
                # 尝试提取其他格式的代码块
                code_match = re.search(r"```\n(.*?)\n```", generated_code, re.DOTALL)
                if code_match:
                    generated_code = code_match.group(1)
            
            return generated_code.strip()
            
        except Exception as e:
            # 如果生成失败，记录错误并返回空字符串
            import traceback
            error_msg = f"代码生成异常: {str(e)}\n{traceback.format_exc()}"
            print(f"ERROR in _generate_code_with_model for task {task_id}: {error_msg}")
            return ""
    
    def _validate_python_syntax(self, code: str) -> Optional[str]:
        """验证Python代码语法
        
        Args:
            code: Python代码字符串
            
        Returns:
            如果有语法错误，返回错误信息；否则返回None
        """
        try:
            import ast
            # 尝试解析代码
            ast.parse(code)
            return None
        except SyntaxError as e:
            # 返回语法错误信息
            return f"第 {e.lineno} 行: {e.msg}"
        except Exception as e:
            # 其他错误（如编码问题）
            return f"代码解析错误: {str(e)}"
    
    def _auto_fix_common_issues(self, code: str) -> str:
        """自动修复代码中的常见问题
        
        Args:
            code: Python代码字符串
            
        Returns:
            修复后的代码字符串
        """
        if not code:
            return code
        
        import re
        
        # 1. 删除不存在的agentscope.cache导入和调用
        code = re.sub(r'.*from agentscope\.cache import.*\n?', '', code)
        code = re.sub(r'.*import agentscope\.cache.*\n?', '', code)
        code = re.sub(r'.*disable_generic_caches\(\)\s*\n?', '', code)
        
        # 2. 修复OpenAIChatFormatter导入错误（使用更强大的正则表达式）
        # 匹配所有可能的格式：from agentscope.model import ... OpenAIChatFormatter ...
        def fix_formatter_import(match):
            full_line = match.group(0)
            import_content = match.group(1).strip() if match.lastindex >= 1 else ""
            
            # 提取所有导入项（处理各种分隔符）
            # 先移除括号，然后按逗号分割
            clean_content = import_content.replace('(', '').replace(')', '').strip()
            items = [item.strip() for item in clean_content.split(',') if item.strip()]
            
            # 分离模型项和Formatter
            model_items = [item for item in items if item != 'OpenAIChatFormatter' and item]
            has_formatter = 'OpenAIChatFormatter' in items
            
            result = []
            if model_items:
                result.append(f'from agentscope.model import {", ".join(model_items)}')
            if has_formatter:
                result.append('from agentscope.formatter import OpenAIChatFormatter')
            
            return '\n'.join(result) if result else full_line
        
        # 使用更精确的正则表达式，匹配整行
        pattern = r'from\s+agentscope\.model\s+import\s+([^\n#]+)'
        code = re.sub(pattern, fix_formatter_import, code, flags=re.MULTILINE)
        
        # 再次检查，确保没有遗漏（处理多行导入等情况）
        if "from agentscope.model import" in code and "OpenAIChatFormatter" in code:
            # 逐行检查并修复
            lines = code.split('\n')
            fixed_lines = []
            i = 0
            while i < len(lines):
                line = lines[i]
                if "from agentscope.model import" in line and "OpenAIChatFormatter" in line:
                    # 提取导入项
                    import_part = line.split("import", 1)[1].strip() if "import" in line else ""
                    items = [item.strip() for item in import_part.split(',') if item.strip()]
                    model_items = [item for item in items if item != 'OpenAIChatFormatter' and item]
                    has_formatter = 'OpenAIChatFormatter' in items
                    if model_items:
                        fixed_lines.append(f'from agentscope.model import {", ".join(model_items)}')
                    if has_formatter:
                        fixed_lines.append('from agentscope.formatter import OpenAIChatFormatter')
                else:
                    fixed_lines.append(line)
                i += 1
            code = '\n'.join(fixed_lines)
        
        # 3. 修复导入路径错误（agents -> agent, models -> model）
        code = code.replace("from agentscope.agents import", "from agentscope.agent import")
        code = code.replace("from agentscope.models import", "from agentscope.model import")
        
        # 4. 修复路径（如果使用了错误的路径）
        if "Path(__file__).parent.parent" in code and "Path(__file__).parent.parent.parent.parent" not in code:
            code = code.replace("Path(__file__).parent.parent", "Path(__file__).parent.parent.parent.parent")
            code = code.replace("workflow_dir", "project_root")
        
        # 5. 修复环境变量名
        code = code.replace("'openrouter_proxy'", "'OPENROUTER_BASE_URL'")
        code = code.replace('"openrouter_proxy"', '"OPENROUTER_BASE_URL"')
        code = code.replace("os.getenv('openrouter_proxy'", "os.getenv('OPENROUTER_BASE_URL'")
        code = code.replace('os.getenv("openrouter_proxy"', 'os.getenv("OPENROUTER_BASE_URL"')
        
        # 6. 如果缺少config导入，自动添加
        if "from config import" not in code and "import config" not in code:
            # 检查是否有路径设置
            has_path_setup = "sys.path.insert" in code or "sys.path.append" in code
            has_pathlib = "from pathlib import Path" in code or "import pathlib" in code
            has_sys = "import sys" in code
            
            # 如果没有必要的导入，添加它们
            lines = code.split('\n')
            insert_index = 0
            
            # 找到第一个非注释、非空行之后的位置
            for i, line in enumerate(lines):
                if line.strip() and not line.strip().startswith('#'):
                    insert_index = i
                    break
            
            # 准备要插入的代码
            insert_lines = []
            
            # 如果没有sys导入，添加
            if not has_sys:
                insert_lines.append("import sys")
            
            # 如果没有pathlib导入，添加
            if not has_pathlib:
                insert_lines.append("from pathlib import Path")
            
            # 如果没有路径设置，添加
            if not has_path_setup:
                insert_lines.append("")
                insert_lines.append("# Add project root to Python path")
                insert_lines.append("# File structure: workflow_automation/workflow_workspace/generated_workflows/workflow_TIMESTAMP/file.py")
                insert_lines.append("# Need to go up 4 levels: file.py -> workflow_TIMESTAMP -> generated_workflows -> workflow_workspace -> workflow_automation (root)")
                insert_lines.append("project_root = Path(__file__).parent.parent.parent.parent")
                insert_lines.append("sys.path.insert(0, str(project_root))")
            
            # 添加config导入
            insert_lines.append("")
            insert_lines.append("try:")
            insert_lines.append("    from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, DEFAULT_MODEL")
            insert_lines.append("except ImportError:")
            insert_lines.append("    # Fallback to environment variables")
            insert_lines.append("    import os")
            insert_lines.append("    OPENROUTER_API_KEY = os.getenv(\"OPENROUTER_API_KEY\", \"\")")
            insert_lines.append("    OPENROUTER_BASE_URL = os.getenv(\"OPENROUTER_BASE_URL\", \"https://openrouter.ai/api/v1\")")
            insert_lines.append("    DEFAULT_MODEL = os.getenv(\"DEFAULT_MODEL\", \"qwen/qwen3-32b\")")
            insert_lines.append("    if not OPENROUTER_API_KEY:")
            insert_lines.append("        raise ValueError(\"OPENROUTER_API_KEY not found! Please check config.py or set OPENROUTER_API_KEY environment variable.\")")
            
            # 插入代码
            lines = lines[:insert_index] + insert_lines + lines[insert_index:]
            code = '\n'.join(lines)
        
        # 7. 修复硬编码的API密钥
        if "api_key=" in code and "OPENROUTER_API_KEY" not in code:
            code = re.sub(r"api_key\s*=\s*['\"][^'\"]+['\"]", "api_key=OPENROUTER_API_KEY", code)
        
        # 8. 自动检测并添加缺失的必要导入
        lines = code.split('\n')
        import_section_end = -1  # 找到导入部分的结束位置
        
        # 找到最后一个AgentScope导入语句的位置
        for i, line in enumerate(lines):
            stripped = line.strip()
            # 检查是否是AgentScope导入语句
            if stripped.startswith('from agentscope') or stripped.startswith('import agentscope'):
                import_section_end = i
        
        # 如果找到了导入部分，检查缺失的导入
        if import_section_end >= 0:
            missing_imports = []
            
            # 检查 InMemoryMemory
            if 'InMemoryMemory()' in code and 'from agentscope.memory import InMemoryMemory' not in code:
                missing_imports.append('from agentscope.memory import InMemoryMemory')
            
            # 检查 Msg
            if 'Msg(' in code and 'from agentscope.message import Msg' not in code:
                missing_imports.append('from agentscope.message import Msg')
            
            # 检查 init
            if 'init(' in code and 'from agentscope import init' not in code and 'import agentscope' not in code:
                missing_imports.append('from agentscope import init')
            
            # 检查 UserAgent
            if 'UserAgent(' in code:
                # 检查是否在 ReActAgent 导入中
                has_useragent_import = False
                for line in lines[:import_section_end+1]:
                    if 'from agentscope.agent import' in line and 'UserAgent' in line:
                        has_useragent_import = True
                        break
                if not has_useragent_import:
                    # 尝试添加到现有的 ReActAgent 导入中
                    found_react_import = False
                    for i, line in enumerate(lines[:import_section_end+1]):
                        if 'from agentscope.agent import ReActAgent' in line and 'UserAgent' not in line:
                            lines[i] = line.replace('from agentscope.agent import ReActAgent', 
                                                   'from agentscope.agent import ReActAgent, UserAgent')
                            found_react_import = True
                            break
                    if not found_react_import:
                        missing_imports.append('from agentscope.agent import UserAgent')
            
            # 添加缺失的导入
            if missing_imports:
                # 在导入部分之后插入
                insert_pos = import_section_end + 1
                # 确保有空行分隔（如果下一行不是空行）
                if insert_pos < len(lines) and lines[insert_pos].strip():
                    missing_imports.insert(0, '')
                lines = lines[:insert_pos] + missing_imports + lines[insert_pos:]
                code = '\n'.join(lines)
        
        # 9. 修复导入顺序：确保路径设置在 config 导入之前（关键修复）
        # config.py 位于项目根目录：workflow_automation/config.py
        # 生成的文件位置：workflow_automation/workflow_workspace/generated_workflows/workflow_TIMESTAMP/file.py
        # 从生成的文件到 config.py 需要向上 4 层
        if ("from config import" in code or "import config" in code) and "sys.path.insert" in code:
            lines = code.split('\n')
            config_import_start = -1
            path_setup_start = -1
            
            # 找到 config 导入和路径设置的位置
            for i, line in enumerate(lines):
                stripped = line.strip()
                # 找到 config 导入的开始
                if config_import_start == -1:
                    if "from config import" in stripped or "import config" in stripped:
                        config_import_start = i
                        # 如果是 try 块，向上找到 try:
                        if i > 0 and "try:" in lines[i-1].strip():
                            config_import_start = i - 1
                    elif "try:" in stripped and i < len(lines) - 1:
                        # 检查下一行是否是 config 导入
                        if "from config import" in lines[i+1] or "import config" in lines[i+1]:
                            config_import_start = i
                
                # 找到路径设置的开始（sys.path.insert 或 sys.path.append）
                if path_setup_start == -1 and ("sys.path.insert" in stripped or "sys.path.append" in stripped):
                    path_setup_start = i
                    # 向上找到路径设置的开始（包括注释和 Path 设置）
                    for j in range(i - 1, -1, -1):
                        if (lines[j].strip().startswith('#') or 
                            "Path(__file__)" in lines[j] or 
                            "project_root" in lines[j] or
                            "from pathlib" in lines[j] or
                            "import sys" in lines[j]):
                            path_setup_start = j
                        elif lines[j].strip() and not lines[j].strip().startswith('#'):
                            break
            
            # 如果 config 导入在路径设置之前，需要重新排序
            if config_import_start >= 0 and path_setup_start >= 0 and config_import_start < path_setup_start:
                # 找到 config 导入块的结束位置
                config_import_end = config_import_start
                in_try_block = "try:" in lines[config_import_start]
                
                if in_try_block:
                    # 找到对应的 except 块结束
                    try_indent = len(lines[config_import_start]) - len(lines[config_import_start].lstrip())
                    for i in range(config_import_start + 1, len(lines)):
                        if lines[i].strip() and not lines[i].strip().startswith('#'):
                            current_indent = len(lines[i]) - len(lines[i].lstrip())
                            if current_indent <= try_indent:
                                if "except" in lines[i] or "finally" in lines[i]:
                                    # 找到 except 块的结束
                                    for j in range(i + 1, len(lines)):
                                        if lines[j].strip() and not lines[j].strip().startswith('#'):
                                            if len(lines[j]) - len(lines[j].lstrip()) <= try_indent:
                                                config_import_end = j - 1
                                                break
                                    if config_import_end == config_import_start:
                                        config_import_end = len(lines) - 1
                                    break
                
                # 找到路径设置块的开始和结束
                path_setup_end = path_setup_start
                # 向上找到路径设置块的开始
                for i in range(path_setup_start - 1, -1, -1):
                    if (lines[i].strip().startswith('#') or 
                        "import sys" in lines[i] or 
                        "from pathlib" in lines[i] or
                        "import os" in lines[i]):
                        path_setup_start = i
                    elif not lines[i].strip():
                        path_setup_start = i + 1
                        break
                    else:
                        break
                # 向下找到路径设置块的结束
                for i in range(path_setup_end + 1, len(lines)):
                    if not lines[i].strip() or (lines[i].strip().startswith('#') and "config" not in lines[i].lower() and "agent" not in lines[i].lower()):
                        path_setup_end = i - 1
                        break
                
                # 提取块
                path_block = lines[path_setup_start:path_setup_end + 1]
                config_block = lines[config_import_start:config_import_end + 1]
                
                # 移除原来的块
                min_start = min(config_import_start, path_setup_start)
                max_end = max(config_import_end, path_setup_end)
                remaining_lines = lines[:min_start] + lines[max_end + 1:]
                
                # 在正确的位置插入（在标准库导入之后，AgentScope导入之前）
                insert_pos = 0
                for i, line in enumerate(remaining_lines):
                    stripped = line.strip()
                    if stripped.startswith('import ') or stripped.startswith('from '):
                        if 'sys' in stripped or 'os' in stripped or 'pathlib' in stripped:
                            insert_pos = i + 1
                        elif not stripped.startswith('from agentscope') and not stripped.startswith('import agentscope'):
                            if insert_pos == 0:
                                insert_pos = i
                
                # 插入路径设置和 config 导入
                new_lines = (
                    remaining_lines[:insert_pos] + 
                    path_block + 
                    [''] + 
                    config_block + 
                    [''] + 
                    remaining_lines[insert_pos:]
                )
                code = '\n'.join(new_lines)
        
        # 10. 修复 Msg 的无效 role 参数（关键修复）
        # Msg 的 role 只能是 "user", "assistant", "system" 之一
        import re
        # 匹配 Msg(...) 调用中的 role 参数
        msg_pattern = r'Msg\s*\([^)]*role\s*=\s*["\']([^"\']+)["\']'
        matches = re.finditer(msg_pattern, code)
        
        # 从后往前替换，避免位置偏移
        lines = code.split('\n')
        for match in reversed(list(matches)):
            invalid_role = match.group(1)
            if invalid_role not in ["user", "assistant", "system"]:
                # 找到匹配的行
                line_num = code[:match.start()].count('\n')
                line = lines[line_num]
                
                # 根据 name 字段的值或上下文推断正确的 role
                # 如果 name 包含 "agent" 或类似词，使用 "assistant"
                # 否则使用 "user"
                name_match = re.search(r'name\s*=\s*["\']([^"\']+)["\']', line)
                if name_match:
                    name_value = name_match.group(1).lower()
                    if any(keyword in name_value for keyword in ["agent", "assistant", "bot", "ai"]):
                        correct_role = "assistant"
                    else:
                        correct_role = "user"
                else:
                    # 默认使用 "user"
                    correct_role = "user"
                
                # 替换无效的 role 值
                old_role_pattern = r'role\s*=\s*["\']' + re.escape(invalid_role) + r'["\']'
                new_role = f'role="{correct_role}"'
                lines[line_num] = re.sub(old_role_pattern, new_role, lines[line_num])
        
        code = '\n'.join(lines)
        
        return code
    
    def _validate_config_import(self, code: str) -> Optional[str]:
        """验证代码是否包含正确的config导入和AgentScope导入
        
        Args:
            code: Python代码字符串
            
        Returns:
            如果有问题，返回错误信息；否则返回None
        """
        # 检查是否包含无效的导入（agentscope.cache不存在）
        if "from agentscope.cache import" in code or "import agentscope.cache" in code:
            return "代码中使用了不存在的模块 'agentscope.cache'。AgentScope没有这个模块，请删除相关导入和调用。"
        
        if "disable_generic_caches" in code:
            return "代码中使用了不存在的函数 'disable_generic_caches'。请删除此调用。"
        
        # 检查错误的导入路径：OpenAIChatFormatter不应该从agentscope.model导入
        # 使用更精确的检查，避免误报（检查整行，而不是分开检查）
        import re
        # 检查是否有 from agentscope.model import ... OpenAIChatFormatter ... 的模式
        pattern = r'from\s+agentscope\.model\s+import\s+[^#\n]*OpenAIChatFormatter[^#\n]*'
        if re.search(pattern, code, re.MULTILINE):
            return "导入错误：'OpenAIChatFormatter' 应该从 'agentscope.formatter' 导入，而不是 'agentscope.model'。正确写法：'from agentscope.formatter import OpenAIChatFormatter'"
        
        # 检查是否包含必要的导入
        if "from config import" not in code and "import config" not in code:
            return "代码中缺少config导入语句。必须包含 'from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, DEFAULT_MODEL'"
        
        # 检查AgentScope导入路径是否正确
        if "from agentscope.agents import" in code:
            return "导入路径错误：应该使用 'from agentscope.agent import' (单数)，而不是 'from agentscope.agents import' (复数)"
        
        if "from agentscope.models import" in code:
            return "导入路径错误：应该使用 'from agentscope.model import' (单数)，而不是 'from agentscope.models import' (复数)"
        
        # 检查必要的AgentScope导入（这些不是关键错误，只作为警告）
        # 注释掉这些检查，因为它们不是必须的（代码可能使用其他方式）
        # if "from agentscope.agent import ReActAgent" not in code:
        #     return "代码中缺少必要的导入：'from agentscope.agent import ReActAgent'"
        # 
        # if "from agentscope.model import OpenAIChatModel" not in code:
        #     return "代码中缺少必要的导入：'from agentscope.model import OpenAIChatModel'"
        # 
        # if "from agentscope.formatter import OpenAIChatFormatter" not in code:
        #     return "代码中缺少必要的导入：'from agentscope.formatter import OpenAIChatFormatter'"
        # 
        # if "from agentscope.memory import InMemoryMemory" not in code:
        #     return "代码中缺少必要的导入：'from agentscope.memory import InMemoryMemory'"
        
        # 检查路径设置（放宽检查，只要有路径设置就允许）
        # 不再强制要求特定的路径层级，因为不同的文件位置可能需要不同的路径
        # 只检查是否有路径设置的尝试
        has_path_setup = (
            "sys.path.insert" in code or 
            "sys.path.append" in code or
            "Path(__file__)" in code
        )
        # 如果有路径设置，就不报错（即使路径可能不完全正确，也可以后续修复）
        # 如果没有路径设置，也不报错（可能使用其他方式，如相对导入）
        
        # 检查代码中使用的组件是否有对应的导入（关键检查）
        # 如果代码中使用了 InMemoryMemory() 但缺少导入，这是关键错误
        if 'InMemoryMemory()' in code and 'from agentscope.memory import InMemoryMemory' not in code:
            return "代码中使用了 InMemoryMemory() 但缺少导入。必须包含 'from agentscope.memory import InMemoryMemory'"
        
        # 如果代码中使用了 Msg 但缺少导入
        if 'Msg(' in code and 'from agentscope.message import Msg' not in code:
            return "代码中使用了 Msg 但缺少导入。必须包含 'from agentscope.message import Msg'"
        
        # 检查 Msg 的 role 参数是否有效（非关键错误，只记录警告，不阻止生成）
        # 注意：自动修复逻辑（_auto_fix_common_issues 第10步）会自动修复无效的 role 值
        import re
        msg_role_pattern = r'Msg\s*\([^)]*role\s*=\s*["\']([^"\']+)["\']'
        invalid_roles = []
        for match in re.finditer(msg_role_pattern, code):
            role_value = match.group(1)
            if role_value not in ["user", "assistant", "system"]:
                line_num = code[:match.start()].count('\n') + 1
                invalid_roles.append(f"Line {line_num}: role='{role_value}'")
        
        if invalid_roles:
            # 这是非关键错误，只记录警告日志，不返回错误（自动修复会处理）
            print(f"⚠️ 警告: 检测到无效的 Msg role 参数: {', '.join(invalid_roles)}。将自动修复为有效值。")
        
        # 如果代码中使用了 init() 但缺少导入
        if 'init(' in code and 'from agentscope import init' not in code and 'import agentscope' not in code:
            return "代码中使用了 init() 但缺少导入。必须包含 'from agentscope import init'"
        
        # 如果代码中使用了 UserAgent 但缺少导入
        if 'UserAgent(' in code:
            has_useragent_import = False
            for line in code.split('\n'):
                if 'from agentscope.agent import' in line and 'UserAgent' in line:
                    has_useragent_import = True
                    break
            if not has_useragent_import:
                return "代码中使用了 UserAgent() 但缺少导入。必须包含 'from agentscope.agent import UserAgent'（可以与 ReActAgent 一起导入）"
        
        # 检查是否包含OPENROUTER_API_KEY
        if "OPENROUTER_API_KEY" not in code:
            return "代码中缺少OPENROUTER_API_KEY配置"
        
        # 检查环境变量名是否正确
        if "openrouter_proxy" in code:
            return "环境变量名错误。应该使用 'OPENROUTER_BASE_URL' 而不是 'openrouter_proxy'"
        
        # 检查是否包含错误处理
        if "except ImportError" not in code and "os.getenv" not in code:
            return "代码中缺少config导入失败时的错误处理（fallback到环境变量）"
        
        # 检查ReActAgent是否包含必需的参数
        if "ReActAgent(" in code:
            if "model=" not in code or "formatter=" not in code or "memory=" not in code:
                return "ReActAgent创建时缺少必需的参数。必须包含：model=, formatter=, memory="
        
        return None
    
    async def generate_workflow_code(
        self,
        task_id: str,
        workflow_code: Optional[str] = None,
    ) -> ToolResponse:
        """生成workflow代码文件
        
        Args:
            task_id: 任务ID
            workflow_code: 生成的代码字符串（可选，如果为None则使用专门的模型生成）
        """
        if not self.planning_notebook.workflow_plan:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text="规划不存在")]
            )
        
        # 确保workflow_plan是Pydantic模型对象
        self.planning_notebook.workflow_plan = ensure_workflow_plan(
            self.planning_notebook.workflow_plan
        )
        
        # 找到对应的任务（支持使用task_spec.name或task_spec.task_id匹配）
        task = None
        for t in self.planning_notebook.workflow_plan.tasks:
            if (hasattr(t.task_spec, 'task_id') and t.task_spec.task_id == task_id) or \
               (hasattr(t.task_spec, 'name') and t.task_spec.name == task_id):
                task = t
                break
        
        if not task:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text=f"任务 {task_id} 不存在")]
            )
        
        # 如果未提供代码，使用专门的模型生成代码
        if workflow_code is None or not workflow_code.strip():
            if self.code_generation_model and self.formatter:
                workflow_code = await self._generate_code_with_model(task_id, task)
                # 检查代码生成是否成功
                if not workflow_code or not workflow_code.strip():
                    return ToolResponse(
                        metadata={"success": False, "error": "代码生成失败"},
                        content=[
                            TextBlock(
                                type="text",
                                text=f"错误: 代码生成失败，生成的代码为空。任务ID: {task_id}。请检查代码生成模型配置和网络连接。"
                            )
                        ]
                    )
            else:
                return ToolResponse(
                    metadata={"success": False, "error": "未提供代码且未配置代码生成模型"},
                    content=[
                        TextBlock(
                            type="text",
                            text="错误: 未提供代码内容，且未配置代码生成模型。请提供代码或配置代码生成模型。"
                        )
                    ]
            )
        
        # 生成文件路径
        file_name = f"workflow_{task_id}.py"
        file_path = os.path.join(self.output_dir, file_name)
        
        # 清理和修复代码格式
        cleaned_code = self._clean_workflow_code(workflow_code)
        
        # 自动修复常见问题
        cleaned_code = self._auto_fix_common_issues(cleaned_code)
        
        # 验证代码不为空
        if not cleaned_code or len(cleaned_code.strip()) < 50:
            return ToolResponse(
                metadata={"success": False, "error": "生成的代码为空或过短"},
                content=[
                    TextBlock(
                        type="text",
                        text=f"错误: 生成的代码为空或过短（{len(cleaned_code) if cleaned_code else 0} 字符）。请检查代码生成过程。"
                    )
                ]
            )
        
        # 验证代码语法（基本检查）
        syntax_error = self._validate_python_syntax(cleaned_code)
        if syntax_error:
            return ToolResponse(
                metadata={"success": False, "error": f"代码语法错误: {syntax_error}"},
                content=[
                    TextBlock(
                        type="text",
                        text=f"错误: 生成的代码包含语法错误: {syntax_error}\n请修复代码后重试。"
                    )
                ]
            )
        
        # 验证API配置导入（如果失败，尝试自动修复）
        max_fix_attempts = 3  # 最多尝试修复3次
        fix_attempt = 0
        
        while fix_attempt < max_fix_attempts:
            config_import_error = self._validate_config_import(cleaned_code)
            if not config_import_error:
                # 没有错误，退出循环
                break
            
            # 判断是否为关键错误
            critical_errors = [
                "代码中缺少config导入",
                "代码中缺少OPENROUTER_API_KEY",
                "workflow_plan不能为None",
            ]
            is_critical = any(critical in config_import_error for critical in critical_errors)
            
            if is_critical:
                # 关键错误，无法自动修复，返回错误
                return ToolResponse(
                    metadata={"success": False, "error": f"API配置导入错误: {config_import_error}"},
                    content=[
                        TextBlock(
                            type="text",
                            text=f"错误: {config_import_error}\n生成的代码必须正确导入config.py。这是关键错误，无法自动修复。请检查代码生成过程。"
                        )
                    ]
                )
            
            # 非关键错误，尝试自动修复
            print(f"检测到非关键错误（尝试 {fix_attempt + 1}/{max_fix_attempts}）: {config_import_error}")
            print("正在尝试自动修复...")
            
            # 运行自动修复
            cleaned_code = self._auto_fix_common_issues(cleaned_code)
            
            # 如果是config导入错误，进行额外修复
            if "代码中缺少config导入" in config_import_error or "缺少OPENROUTER_API_KEY" in config_import_error:
                # _auto_fix_common_issues 应该已经添加了config导入，但再次确保
                if "from config import" not in cleaned_code and "import config" not in cleaned_code:
                    # 在文件开头添加config导入
                    lines = cleaned_code.split('\n')
                    # 找到第一个非注释行
                    insert_pos = 0
                    for i, line in enumerate(lines):
                        if line.strip() and not line.strip().startswith('#'):
                            insert_pos = i
                            break
                    
                    # 准备config导入代码
                    config_import = [
                        "import sys",
                        "from pathlib import Path",
                        "",
                        "# Add project root to Python path",
                        "project_root = Path(__file__).parent.parent.parent.parent",
                        "sys.path.insert(0, str(project_root))",
                        "",
                        "try:",
                        "    from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, DEFAULT_MODEL",
                        "except ImportError:",
                        "    import os",
                        "    OPENROUTER_API_KEY = os.getenv(\"OPENROUTER_API_KEY\", \"\")",
                        "    OPENROUTER_BASE_URL = os.getenv(\"OPENROUTER_BASE_URL\", \"https://openrouter.ai/api/v1\")",
                        "    DEFAULT_MODEL = os.getenv(\"DEFAULT_MODEL\", \"qwen/qwen3-32b\")",
                        "    if not OPENROUTER_API_KEY:",
                        "        raise ValueError(\"OPENROUTER_API_KEY not found! Please check config.py or set OPENROUTER_API_KEY environment variable.\")",
                        ""
                    ]
                    
                    lines = lines[:insert_pos] + config_import + lines[insert_pos:]
                    cleaned_code = '\n'.join(lines)
                    print("已自动添加config导入代码")
            
            # 如果是导入路径错误（agents vs agent），进行额外修复
            if "导入路径错误" in config_import_error:
                # 修复 agents -> agent
                cleaned_code = cleaned_code.replace("from agentscope.agents import", "from agentscope.agent import")
                # 修复 models -> model
                cleaned_code = cleaned_code.replace("from agentscope.models import", "from agentscope.model import")
            
            fix_attempt += 1
        
        # 最终验证
        final_error = self._validate_config_import(cleaned_code)
        if final_error:
            # 判断最终错误是否为关键错误
            critical_errors = [
                "代码中缺少config导入",
                "代码中缺少OPENROUTER_API_KEY",
                "workflow_plan不能为None",
            ]
            is_critical = any(critical in final_error for critical in critical_errors)
            
            if is_critical:
                return ToolResponse(
                    metadata={"success": False, "error": f"API配置导入错误: {final_error}"},
                    content=[
                        TextBlock(
                            type="text",
                            text=f"错误: {final_error}\n生成的代码必须正确导入config.py。已尝试自动修复，但仍存在问题。请检查代码生成过程。"
                        )
                    ]
                )
            else:
                # 非关键错误，记录警告但继续生成文件
                print(f"WARNING: 经过 {max_fix_attempts} 次自动修复后，仍存在问题（非关键）: {final_error}")
                print("继续生成文件，代码可能需要在运行时修复。")
        
        # 写入代码
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(cleaned_code)
            
            # 验证文件确实被写入
            if not os.path.exists(file_path):
                return ToolResponse(
                    metadata={"success": False, "error": "文件写入失败"},
                    content=[
                        TextBlock(
                            type="text",
                            text=f"错误: 文件写入失败，文件不存在: {file_path}"
                        )
                    ]
                )
            
            # 验证文件大小
            file_size = os.path.getsize(file_path)
            if file_size < 50:
                return ToolResponse(
                    metadata={"success": False, "error": "文件过小"},
                    content=[
                        TextBlock(
                            type="text",
                            text=f"错误: 写入的文件过小（{file_size} 字节），可能写入失败: {file_path}"
                        )
                    ]
                )
            
            # 更新notebook
            task.workflow_file_path = file_path
            self.planning_notebook.generated_files[task_id] = file_path
            
            # 检查是否所有任务都已完成代码生成，如果是则生成README
            all_tasks_have_files = all(
                t.workflow_file_path for t in self.planning_notebook.workflow_plan.tasks
            )
            if all_tasks_have_files:
                readme_path = self._generate_readme()
                if readme_path:
                    return ToolResponse(
                        metadata={"success": True, "file_path": file_path, "readme_path": readme_path},
                        content=[
                            TextBlock(
                                type="text",
                                text=(
                                    f"Workflow代码已生成: {file_path}\n"
                                    f"文件大小: {len(cleaned_code)} 字符\n"
                                    f"代码行数: {len(cleaned_code.splitlines())} 行\n"
                                    f"说明文件已生成: {readme_path}"
                                )
                            )
                        ]
                    )
            
            return ToolResponse(
                metadata={"success": True, "file_path": file_path},
                content=[
                    TextBlock(
                        type="text",
                        text=(
                            f"Workflow代码已生成: {file_path}\n"
                                    f"文件大小: {len(cleaned_code)} 字符\n"
                                    f"代码行数: {len(cleaned_code.splitlines())} 行"
                        )
                    )
                ]
            )
        except Exception as e:
            return ToolResponse(
                metadata={"success": False, "error": str(e)},
                content=[
                    TextBlock(
                        type="text",
                        text=f"生成文件失败: {str(e)}"
                    )
                ]
            )
    
    async def update_workflow_code(
        self,
        task_id: str,
        new_code: str,
    ) -> ToolResponse:
        """更新已存在的workflow代码
        
        Args:
            task_id: 任务ID
            new_code: 新的代码字符串
        """
        if not self.planning_notebook.workflow_plan:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text="规划不存在")]
            )
        
        # 确保workflow_plan是Pydantic模型对象
        self.planning_notebook.workflow_plan = ensure_workflow_plan(
            self.planning_notebook.workflow_plan
        )
        
        # 找到对应的任务
        task = None
        for t in self.planning_notebook.workflow_plan.tasks:
            if t.task_spec.task_id == task_id:
                task = t
                break
        
        if not task or not task.workflow_file_path:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text=f"任务 {task_id} 的workflow文件不存在")]
            )
        
        # 清理和修复代码格式
        cleaned_code = self._clean_workflow_code(new_code)
        
        # 验证代码不为空
        if not cleaned_code or len(cleaned_code.strip()) < 50:
            return ToolResponse(
                metadata={"success": False, "error": "更新的代码为空或过短"},
                content=[
                    TextBlock(
                        type="text",
                        text=f"错误: 更新的代码为空或过短（{len(cleaned_code) if cleaned_code else 0} 字符）。请检查代码生成过程。"
                    )
                ]
            )
        
        # 更新文件
        try:
            with open(task.workflow_file_path, "w", encoding="utf-8") as f:
                f.write(cleaned_code)
            
            # 更新后重新生成README（如果所有任务都有文件）
            all_tasks_have_files = all(
                t.workflow_file_path for t in self.planning_notebook.workflow_plan.tasks
            )
            readme_path = None
            if all_tasks_have_files:
                readme_path = self._generate_readme()
            
            response_text = f"Workflow代码已更新: {task.workflow_file_path}"
            if readme_path:
                response_text += f"\n说明文件已更新: {readme_path}"
            
            return ToolResponse(
                metadata={"success": True, "file_path": task.workflow_file_path, "readme_path": readme_path},
                content=[
                    TextBlock(
                        type="text",
                        text=response_text
                    )
                ]
            )
        except Exception as e:
            return ToolResponse(
                metadata={"success": False, "error": str(e)},
                content=[
                    TextBlock(
                        type="text",
                        text=f"更新文件失败: {str(e)}"
                    )
                ]
            )

