# -*- coding: utf-8 -*-
"""
Execution manager with auto-fix mechanism for workflow execution.
"""
import os
import time
import asyncio
from typing import Optional, Dict
from pathlib import Path

from agentscope.module import StateModule
from agentscope.tool import ToolResponse, execute_python_code
from agentscope.message import TextBlock
from agentscope.model import ChatModelBase
from agentscope.formatter import FormatterBase
from agentscope.message import Msg

from ._planning_notebook import PlanningNotebook, ExecutionResult

# Import validator - handle both relative and absolute imports
try:
    from ..tools.code_validator import AgentScopeCodeValidator
except ImportError:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from tools.code_validator import AgentScopeCodeValidator


class ExecutionManager(StateModule):
    """执行管理器（包含迭代修复机制）"""
    
    def __init__(
        self,
        planning_notebook: PlanningNotebook,
        model: Optional[ChatModelBase] = None,
        formatter: Optional[FormatterBase] = None,
    ):
        super().__init__()
        self.planning_notebook = planning_notebook
        self.model = model
        self.formatter = formatter
        self.validator = AgentScopeCodeValidator()
    
    async def review_code(
        self,
        file_path: str,
    ) -> ToolResponse:
        """审核代码
        
        Args:
            file_path: 代码文件路径
        """
        if not os.path.exists(file_path):
            return ToolResponse(
                metadata={"valid": False},
                content=[TextBlock(type="text", text=f"文件不存在: {file_path}")]
            )
        
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()
        
        validation_result = self.validator.validate(code)
        
        result_text = ""
        if validation_result["valid"]:
            result_text += "✓ 代码验证通过\n"
        else:
            result_text += "✗ 代码验证失败\n"
        
        if validation_result["errors"]:
            result_text += "\n错误:\n"
            for error in validation_result["errors"]:
                result_text += f"  - {error}\n"
        
        if validation_result["warnings"]:
            result_text += "\n警告:\n"
            for warning in validation_result["warnings"]:
                result_text += f"  - {warning}\n"
        
        if validation_result["suggestions"]:
            result_text += "\n建议:\n"
            for suggestion in validation_result["suggestions"]:
                result_text += f"  - {suggestion}\n"
        
        return ToolResponse(
            metadata={
                "valid": validation_result["valid"],
                "errors": validation_result["errors"],
                "warnings": validation_result["warnings"],
                "suggestions": validation_result["suggestions"],
            },
            content=[TextBlock(type="text", text=result_text)]
        )
    
    async def _fix_code_from_error(
        self,
        file_path: str,
        error_info: str,
    ) -> str:
        """基于执行错误修复代码
        
        Args:
            file_path: 代码文件路径
            error_info: 错误信息
            
        Returns:
            修复后的代码
        """
        if not self.model or not self.formatter:
            # 如果没有model，返回原代码
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        
        # 读取当前代码
        with open(file_path, "r", encoding="utf-8") as f:
            current_code = f.read()
        
        # 调用LLM修复代码
        fix_prompt = f"""
以下代码执行时出现错误：

错误信息：
{error_info}

请修复以下代码中的问题，返回修复后的完整代码：

```python
{current_code}
```

要求：
1. 保持代码的原有功能和结构
2. 只修复导致错误的部分
3. 确保修复后的代码可以直接运行
4. 保持AgentScope的使用规范
"""
        
        try:
            prompt = await self.formatter.format([
                {"role": "system", "content": "你是一个专业的Python代码修复专家，专门修复AgentScope代码。"},
                {"role": "user", "content": fix_prompt}
            ])
            
            response = await self.model(prompt)
            
            # 提取代码（可能需要从响应中解析）
            if isinstance(response.content, list):
                # 尝试从content blocks中提取
                fixed_code = ""
                for block in response.content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        fixed_code += block.get("text", "")
                    elif isinstance(block, str):
                        fixed_code += block
                
                # 如果提取到代码块
                if "```python" in fixed_code:
                    start = fixed_code.find("```python") + 9
                    end = fixed_code.find("```", start)
                    if end > start:
                        fixed_code = fixed_code[start:end].strip()
                elif "```" in fixed_code:
                    start = fixed_code.find("```") + 3
                    end = fixed_code.find("```", start)
                    if end > start:
                        fixed_code = fixed_code[start:end].strip()
            else:
                fixed_code = str(response.content)
            
            return fixed_code if fixed_code else current_code
            
        except Exception as e:
            # 如果修复失败，返回原代码
            return current_code
    
    async def review_and_execute_workflow_with_retry(
        self,
        task_id: str,
        max_retries: int = 3,
        timeout: float = 300.0,
    ) -> ToolResponse:
        """执行workflow，如果失败则自动修复
        
        Args:
            task_id: 任务ID
            max_retries: 最大重试次数
            timeout: 执行超时时间（秒）
        """
        if not self.planning_notebook.workflow_plan:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text="规划不存在")]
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
        
        file_path = task.workflow_file_path
        retry_count = 0
        last_error = None
        execution_result = ExecutionResult(
            task_id=task_id,
            success=False,
            retry_count=0,
        )
        
        while retry_count < max_retries:
            start_time = time.time()
            
            # 1. 代码审核
            review_result = await self.review_code(file_path)
            if not review_result.metadata.get("valid", False):
                errors = review_result.metadata.get("errors", [])
                if retry_count < max_retries - 1:
                    # 尝试修复
                    fixed_code = await self._fix_code_from_error(
                        file_path,
                        "\n".join(errors)
                    )
                    # 更新文件
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(fixed_code)
                    retry_count += 1
                    execution_result.retry_count = retry_count
                    continue
                else:
                    last_error = "\n".join(errors)
                    break
            
            # 2. 执行代码
            with open(file_path, "r", encoding="utf-8") as f:
                code = f.read()
            
            try:
                tool_response = await execute_python_code(code, timeout=timeout)
                
                # 解析执行结果
                output_text = ""
                if tool_response.content:
                    for block in tool_response.content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            output_text += block.get("text", "")
                
                # 检查返回码
                returncode = -1
                if "<returncode>" in output_text:
                    try:
                        start = output_text.find("<returncode>") + 12
                        end = output_text.find("</returncode>", start)
                        returncode = int(output_text[start:end])
                    except:
                        pass
                
                execution_time = time.time() - start_time
                
                if returncode == 0:
                    # 成功
                    execution_result.success = True
                    execution_result.output = output_text
                    execution_result.execution_time = execution_time
                    execution_result.retry_count = retry_count
                    
                    # 保存执行结果
                    self.planning_notebook.execution_results.append(execution_result)
                    
                    return ToolResponse(
                        metadata={
                            "success": True,
                            "execution_result": execution_result.model_dump(),
                        },
                        content=[
                            TextBlock(
                                type="text",
                                text=(
                                    f"✓ Workflow执行成功\n"
                                    f"执行时间: {execution_time:.2f}秒\n"
                                    f"重试次数: {retry_count}\n"
                                    f"输出:\n{output_text[:500]}..."
                                )
                            )
                        ]
                    )
                else:
                    # 执行失败
                    stderr_text = ""
                    if "<stderr>" in output_text:
                        try:
                            start = output_text.find("<stderr>") + 8
                            end = output_text.find("</stderr>", start)
                            stderr_text = output_text[start:end]
                        except:
                            pass
                    
                    last_error = stderr_text or output_text
                    execution_result.error = last_error
                    execution_result.execution_time = execution_time
                    
                    if retry_count < max_retries - 1:
                        # 尝试修复
                        fixed_code = await self._fix_code_from_error(
                            file_path,
                            last_error
                        )
                        # 更新文件
                        with open(file_path, "w", encoding="utf-8") as f:
                            f.write(fixed_code)
                        retry_count += 1
                        execution_result.retry_count = retry_count
                        continue
                    else:
                        break
                        
            except asyncio.TimeoutError:
                last_error = f"执行超时（超过{timeout}秒）"
                execution_result.error = last_error
                break
            except Exception as e:
                last_error = str(e)
                execution_result.error = last_error
                if retry_count < max_retries - 1:
                    fixed_code = await self._fix_code_from_error(file_path, last_error)
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(fixed_code)
                    retry_count += 1
                    execution_result.retry_count = retry_count
                    continue
                else:
                    break
        
        # 超过重试次数，失败
        execution_result.success = False
        execution_result.retry_count = retry_count
        self.planning_notebook.execution_results.append(execution_result)
        
        return ToolResponse(
            metadata={
                "success": False,
                "error": last_error,
                "execution_result": execution_result.model_dump(),
            },
            content=[
                TextBlock(
                    type="text",
                    text=(
                        f"✗ Workflow执行失败（已重试{retry_count}次）\n"
                        f"错误: {last_error}"
                    )
                )
            ]
        )
    
    async def review_and_execute_workflow(
        self,
        task_id: str,
    ) -> ToolResponse:
        """审核并执行workflow（对外接口）
        
        Args:
            task_id: 任务ID
        """
        return await self.review_and_execute_workflow_with_retry(task_id)
    
    async def execute_complete_workflow(
        self,
        timeout: float = 600.0,
    ) -> ToolResponse:
        """执行完整的workflow（自动检测并执行所有任务或统一执行脚本）
        
        优先查找并执行 run_workflow.py，如果没有则按顺序执行各个task的workflow文件。
        
        Args:
            timeout: 执行超时时间（秒）
        
        Returns:
            ToolResponse: 执行结果
        """
        from ._planning_utils import ensure_workflow_plan
        
        if not self.planning_notebook.workflow_plan:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text="规划不存在，无法执行完整workflow")]
            )
        
        # 确保workflow_plan是Pydantic模型对象
        self.planning_notebook.workflow_plan = ensure_workflow_plan(
            self.planning_notebook.workflow_plan
        )
        
        # 查找统一执行脚本 run_workflow.py
        # 优先使用 workflow_output_dir，否则从第一个task的文件路径推断
        if self.planning_notebook.workflow_output_dir:
            workflow_dir = Path(self.planning_notebook.workflow_output_dir)
        elif self.planning_notebook.workflow_plan.tasks and \
             self.planning_notebook.workflow_plan.tasks[0].workflow_file_path:
            workflow_dir = Path(self.planning_notebook.workflow_plan.tasks[0].workflow_file_path).parent
        else:
            workflow_dir = None
        
        if workflow_dir:
            run_workflow_path = workflow_dir / "run_workflow.py"
            if run_workflow_path.exists():
                # 执行统一脚本
                try:
                    with open(run_workflow_path, "r", encoding="utf-8") as f:
                        workflow_code = f.read()
                    
                    exec_result = await execute_python_code(workflow_code, timeout=timeout)
                    
                    # 解析执行结果（execute_python_code返回的格式：<returncode>...</returncode><stdout>...</stdout><stderr>...</stderr>）
                    result_text = ""
                    if exec_result.content:
                        for block in exec_result.content:
                            if isinstance(block, dict) and block.get("type") == "text":
                                result_text += block.get("text", "")
                            elif hasattr(block, "text"):
                                result_text += block.text
                            elif isinstance(block, str):
                                result_text += block
                    
                    import re
                    returncode_match = re.search(r'<returncode>(\d+)</returncode>', result_text)
                    stdout_match = re.search(r'<stdout>(.*?)</stdout>', result_text, re.DOTALL)
                    stderr_match = re.search(r'<stderr>(.*?)</stderr>', result_text, re.DOTALL)
                    
                    returncode = int(returncode_match.group(1)) if returncode_match else -1
                    stdout = stdout_match.group(1) if stdout_match else ""
                    stderr = stderr_match.group(1) if stderr_match else ""
                    
                    if returncode == 0:
                        return ToolResponse(
                            metadata={
                                "success": True,
                                "file_path": str(run_workflow_path),
                                "returncode": returncode,
                            },
                            content=[
                                TextBlock(
                                    type="text",
                                    text=(
                                        f"✓ 完整workflow执行成功\n"
                                        f"执行文件: {run_workflow_path}\n"
                                        f"输出:\n{stdout[:1000] if stdout else '无输出'}"
                                    )
                                )
                            ]
                        )
                    else:
                        return ToolResponse(
                            metadata={
                                "success": False,
                                "file_path": str(run_workflow_path),
                                "returncode": returncode,
                            },
                            content=[
                                TextBlock(
                                    type="text",
                                    text=(
                                        f"✗ 完整workflow执行失败\n"
                                        f"执行文件: {run_workflow_path}\n"
                                        f"返回码: {returncode}\n"
                                        f"错误: {stderr[:1000] if stderr else '未知错误'}"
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
                                text=f"执行统一脚本失败: {str(e)}"
                            )
                        ]
                    )
        
        # 如果没有统一脚本，按顺序执行各个task的workflow文件
        execution_order = self.planning_notebook.workflow_plan.execution_order or []
        executed_tasks = []
        failed_tasks = []
        
        for task_name in execution_order:
            # 找到对应的task
            task = None
            for t in self.planning_notebook.workflow_plan.tasks:
                if (hasattr(t.task_spec, 'task_id') and t.task_spec.task_id == task_name) or \
                   (hasattr(t.task_spec, 'name') and t.task_spec.name == task_name):
                    task = t
                    break
            
            if not task or not task.workflow_file_path:
                failed_tasks.append(f"{task_name} (文件不存在)")
                continue
            
            # 执行单个workflow文件
            try:
                with open(task.workflow_file_path, "r", encoding="utf-8") as f:
                    workflow_code = f.read()
                
                exec_result = await execute_python_code(workflow_code, timeout=timeout)
                
                # 解析执行结果
                result_text = ""
                if exec_result.content:
                    for block in exec_result.content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            result_text += block.get("text", "")
                        elif hasattr(block, "text"):
                            result_text += block.text
                        elif isinstance(block, str):
                            result_text += block
                
                import re
                returncode_match = re.search(r'<returncode>(\d+)</returncode>', result_text)
                returncode = int(returncode_match.group(1)) if returncode_match else -1
                
                if returncode == 0:
                    executed_tasks.append(task_name)
                else:
                    failed_tasks.append(f"{task_name} (返回码: {returncode})")
            except Exception as e:
                failed_tasks.append(f"{task_name} (错误: {str(e)})")
        
        # 返回汇总结果
        if not failed_tasks:
            return ToolResponse(
                metadata={"success": True, "executed_tasks": executed_tasks},
                content=[
                    TextBlock(
                        type="text",
                        text=(
                            f"✓ 完整workflow执行成功\n"
                            f"已执行任务数: {len(executed_tasks)}\n"
                            f"任务列表: {', '.join(executed_tasks)}"
                        )
                    )
                ]
            )
        else:
            return ToolResponse(
                metadata={
                    "success": False,
                    "executed_tasks": executed_tasks,
                    "failed_tasks": failed_tasks,
                },
                content=[
                    TextBlock(
                        type="text",
                        text=(
                            f"⚠ 完整workflow部分执行失败\n"
                            f"成功: {len(executed_tasks)} 个任务 ({', '.join(executed_tasks) if executed_tasks else '无'})\n"
                            f"失败: {len(failed_tasks)} 个任务 ({', '.join(failed_tasks)})"
                        )
                    )
                ]
            )

