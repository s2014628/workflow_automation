# -*- coding: utf-8 -*-
"""Workflow generator manager"""
import os
from agentscope.module import StateModule
from agentscope.tool import ToolResponse
from agentscope.message import TextBlock, Msg
from agentscope.model import ChatModelBase
from agentscope.formatter import FormatterBase

from ._planning_notebook import PlanningNotebook, TaskStatus, WorkflowPlan
from ._planning_utils import ensure_workflow_plan


class WorkflowGeneratorManager(StateModule):
    """Workflow生成管理器"""
    
    def __init__(
        self,
        planning_notebook: PlanningNotebook,
        output_dir: str,
        model: ChatModelBase | None = None,
        formatter: FormatterBase | None = None,
    ):
        super().__init__()
        self.planning_notebook = planning_notebook
        self.output_dir = output_dir
        self.model = model
        self.formatter = formatter
        os.makedirs(output_dir, exist_ok=True)
    
    async def generate_workflow_code(
        self,
        task_id: str,
        workflow_code: str,
    ) -> ToolResponse:
        """生成workflow代码文件
        
        Args:
            task_id: 任务ID
            workflow_code: 生成的代码内容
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
        
        if not task:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text=f"任务 {task_id} 不存在")]
            )
        
        # 生成文件路径
        file_name = f"workflow_{task_id}.py"
        file_path = os.path.join(self.output_dir, file_name)
        
        # 写入代码
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(workflow_code)
        
        # 更新notebook
        task.workflow_file_path = file_path
        self.planning_notebook.generated_files[task_id] = file_path
        
        return ToolResponse(
            metadata={"success": True, "file_path": file_path},
            content=[
                TextBlock(
                    type="text",
                    text=f"Workflow代码已生成: {file_path}"
                )
            ]
        )
    
    async def fix_workflow_code(
        self,
        task_id: str,
        error_info: str,
    ) -> ToolResponse:
        """基于错误信息修复workflow代码
        
        Args:
            task_id: 任务ID
            error_info: 错误信息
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
        
        # 找到任务
        task = None
        for t in self.planning_notebook.workflow_plan.tasks:
            if t.task_spec.task_id == task_id:
                task = t
                break
        
        if not task or not task.workflow_file_path:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text=f"任务 {task_id} 或文件不存在")]
            )
        
        # 读取当前代码
        with open(task.workflow_file_path, "r", encoding="utf-8") as f:
            current_code = f.read()
        
        # 如果有model，使用LLM修复代码
        if self.model and self.formatter:
            fix_prompt = f"""
请修复以下代码中的错误。错误信息：
{error_info}

当前代码：
```python
{current_code}
```

**CRITICAL: 必须修复以下常见错误：**

1. **导入路径错误**：
   - ❌ `from agentscope.agents import` → ✅ `from agentscope.agent import`
   - ❌ `from agentscope.models import` → ✅ `from agentscope.model import`
   - ❌ `from agentscope.pipelines import` → ✅ `from agentscope.pipeline import`

2. **ReActAgent参数缺失**：
   - ReActAgent REQUIRES: `model`, `formatter`, `memory` 三个必需参数
   - 必须提供完整的配置：
   ```python
   from agentscope.agent import ReActAgent
   from agentscope.model import OpenAIChatModel
   from agentscope.formatter import OpenAIChatFormatter
   from agentscope.memory import InMemoryMemory
   
   agent = ReActAgent(
       name="AgentName",
       sys_prompt="...",
       model=OpenAIChatModel(
           model_name="openai/gpt-4o",
           api_key=api_key,
           stream=False,  # 禁用流式输出
           client_args={{"base_url": "https://openrouter.ai/api/v1"}},
       ),
       formatter=OpenAIChatFormatter(),
       memory=InMemoryMemory(),
   )
   ```

3. **MsgHub使用**：
   ```python
   from agentscope.pipeline import MsgHub, sequential_pipeline
   async with MsgHub(participants=[agent1, agent2]) as hub:
       await sequential_pipeline([agent1, agent2])
   ```

4. **Agent调用（非常重要！）**：
   ```python
   from agentscope.message import Msg
   
   # 创建消息
   msg = Msg("user", "content", "user")  # role, content, name
   
   # ❌ 错误：不要使用 agent.run(msg) 或 agent.process(msg)
   # response = await agent.run(msg)  # ❌ 这会导致错误！
   
   # ✅ 正确：直接调用 agent
   response = await agent(msg)  # ✅ 这是唯一正确的方式！
   
   # 可选：使用 async context manager
   async with agent:
       response = await agent(msg)
   ```
   
   **重要：永远不要使用这些方法：**
   - ❌ `agent.run(msg)` - 不存在，会导致错误
   - ❌ `agent.process(msg)` - 不存在
   - ❌ `agent.execute(msg)` - 不存在
   - ✅ `await agent(msg)` - 唯一正确的调用方式

**CRITICAL: 修复 agent.run() 错误（非常重要！）：**
如果代码中有 `agent.run(msg)` 或 `await agent.run(msg)`，必须全部替换为 `await agent(msg)`。

错误示例：
```python
# ❌ 错误 - 这会导致 "OpenAI messages field expected type list" 错误
response = await agent.run(msg)
response = await teacher.run(msg)
response = await student.run(msg)
```

正确示例：
```python
# ✅ 正确
response = await agent(msg)
response = await teacher(msg)
response = await student(msg)

# 或者使用 async context manager（可选）
async with agent:
    response = await agent(msg)
```

请返回修复后的完整代码，确保：
1. 修复所有导入路径错误
2. 修复所有ReActAgent参数缺失问题
3. **修复所有 agent.run() 调用，改为 await agent(msg)**
4. **确保没有直接调用 model() 或 formatter()，必须通过 agent 调用**
5. 保持原有功能
6. 符合AgentScope框架规范
7. 代码可以直接执行
"""
            from agentscope.message import Msg
            # Create message and format it properly for the model
            msg = Msg("user", fix_prompt, "user")
            # Format messages using formatter (converts Msg to list of dicts)
            formatted_messages = await self.formatter.format([msg])
            # Call model with formatted messages (list of dicts, not Msg object)
            response = await self.model(formatted_messages)
            
            # Extract text content from response
            if isinstance(response, list):
                fixed_code = "\n".join(str(item) for item in response)
            elif hasattr(response, 'content'):
                # ChatResponse object
                content_blocks = response.content
                text_parts = []
                for block in content_blocks:
                    if hasattr(block, 'get') and block.get('type') == 'text':
                        text_parts.append(block.get('text', ''))
                    elif hasattr(block, 'text'):
                        text_parts.append(block.text)
                fixed_code = '\n'.join(text_parts) if text_parts else str(response)
            elif hasattr(response, 'get_text_content'):
                fixed_code = response.get_text_content()
            else:
                fixed_code = str(response)
            
            # 提取代码块
            import re
            code_match = re.search(r"```python\n(.*?)\n```", fixed_code, re.DOTALL)
            if code_match:
                fixed_code = code_match.group(1)
            
            # 写入修复后的代码
            with open(task.workflow_file_path, "w", encoding="utf-8") as f:
                f.write(fixed_code)
            
            return ToolResponse(
                metadata={"success": True, "file_path": task.workflow_file_path},
                content=[
                    TextBlock(
                        type="text",
                        text=f"代码已修复: {task.workflow_file_path}"
                    )
                ]
            )
        else:
            # 没有model，返回错误
            return ToolResponse(
                metadata={"success": False},
                content=[
                    TextBlock(
                        type="text",
                        text="无法自动修复：未提供model和formatter"
                    )
                ]
            )

