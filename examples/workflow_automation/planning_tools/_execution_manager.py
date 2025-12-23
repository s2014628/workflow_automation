# -*- coding: utf-8 -*-
"""Execution manager for workflow code"""
import os
import time
import asyncio
from agentscope.module import StateModule
from agentscope.tool import ToolResponse, execute_python_code
from agentscope.message import TextBlock

from ._planning_notebook import PlanningNotebook, ExecutionResult, WorkflowPlan
from ._planning_utils import ensure_workflow_plan
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ._workflow_generator_manager import WorkflowGeneratorManager

# Import tools - using absolute import from parent directory
import sys
from pathlib import Path
parent_dir = Path(__file__).parent.parent
if str(parent_dir) not in sys.path:
    sys.path.insert(0, str(parent_dir))

from tools.code_validator import AgentScopeCodeValidator
from tools.code_security_checker import check_code_security
from tools.dependency_manager import DependencyManager

# Import config for default values
try:
    from config import MAX_FAILURES
except ImportError:
    MAX_FAILURES = 2  # 默认值：最大连续失败2次后跳过任务


class ExecutionManager(StateModule):
    """Workflow执行管理器"""
    
    def __init__(
        self,
        planning_notebook: PlanningNotebook,
        agent_working_dir: str = "",
        workflow_generator_manager: "WorkflowGeneratorManager | None" = None,
    ):
        super().__init__()
        self.planning_notebook = planning_notebook
        self.agent_working_dir = agent_working_dir
        self.code_validator = AgentScopeCodeValidator()
        self.workflow_generator_manager = workflow_generator_manager
        self.dependency_manager = DependencyManager()
    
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
        
        # 1. AgentScope API验证
        validation_result = self.code_validator.validate(code)
        
        # 2. 安全性检查
        security_result = check_code_security(code)
        
        # 3. 依赖检查
        dependency_result = self.dependency_manager.check_dependencies(code)
        
        # 组合结果
        all_valid = (
            validation_result["valid"] and
            security_result["safe"]
        )
        
        messages = []
        if not validation_result["valid"]:
            messages.append(f"代码验证失败: {'; '.join(validation_result['errors'])}")
        if validation_result["warnings"]:
            messages.append(f"警告: {'; '.join(validation_result['warnings'])}")
        if not security_result["safe"]:
            messages.append(f"安全警告: {'; '.join(security_result['warnings'])}")
        if dependency_result["needs_check"]:
            messages.append(f"需要检查依赖: {', '.join(dependency_result['needs_check'])}")
        
        if all_valid:
            messages.insert(0, "代码审核通过")
        
        return ToolResponse(
            metadata={
                "valid": all_valid,
                "validation": validation_result,
                "security": security_result,
                "dependencies": dependency_result,
            },
            content=[TextBlock(type="text", text="\n".join(messages))]
        )
    
    async def execute_workflow(
        self,
        file_path: str,
        timeout: float = 300,
    ) -> ToolResponse:
        """执行workflow代码
        
        Args:
            file_path: 代码文件路径
            timeout: 超时时间（秒）
        """
        if not os.path.exists(file_path):
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text=f"文件不存在: {file_path}")]
            )
        
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()
        
        start_time = time.time()
        
        # 执行代码
        exec_result = await execute_python_code(code, timeout=timeout)
        
        execution_time = time.time() - start_time
        
        # 解析执行结果
        result_text = exec_result.content[0]["text"] if exec_result.content else ""
        
        # 提取returncode, stdout, stderr
        import re
        returncode_match = re.search(r"<returncode>(\d+)</returncode>", result_text)
        stdout_match = re.search(r"<stdout>(.*?)</stdout>", result_text, re.DOTALL)
        stderr_match = re.search(r"<stderr>(.*?)</stderr>", result_text, re.DOTALL)
        
        returncode = int(returncode_match.group(1)) if returncode_match else -1
        stdout = stdout_match.group(1) if stdout_match else ""
        stderr = stderr_match.group(1) if stderr_match else ""
        
        success = returncode == 0
        
        return ToolResponse(
            metadata={
                "success": success,
                "returncode": returncode,
                "stdout": stdout,
                "stderr": stderr,
                "execution_time": execution_time,
            },
            content=[
                TextBlock(
                    type="text",
                    text=f"执行{'成功' if success else '失败'}\n"
                    f"返回码: {returncode}\n"
                    f"输出: {stdout[:500] if stdout else '无'}\n"
                    f"错误: {stderr[:500] if stderr else '无'}"
                )
            ]
        )
    
    async def review_and_execute_workflow(
        self,
        task_id: str,
        max_retries: int = 3,
        max_failures: int | None = None,  # 最大连续失败次数，达到后跳过任务
        timeout: float = 300,
    ) -> ToolResponse:
        """审核并执行workflow，支持自动修复重试
        
        Args:
            task_id: 任务ID
            max_retries: 最大重试次数（每次执行时的内部重试）
            max_failures: 最大连续失败次数（达到后跳过任务，默认从config.py读取或2次）
            timeout: 执行超时时间
        """
        # 如果没有指定max_failures，使用配置文件的默认值
        if max_failures is None:
            max_failures = MAX_FAILURES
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
        
        if not task:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text=f"任务 {task_id} 不存在")]
            )
        
        if not task.workflow_file_path:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text=f"任务 {task_id} 的文件路径不存在，请先使用 generate_workflow_code 生成代码")]
            )
        
        # 更新任务状态为 "In-process"（如果还是 "Planned"）
        if task.status == "Planned":
            task.status = "In-process"
        
        file_path = task.workflow_file_path
        retry_count = task.retry_count  # 从任务状态中获取已重试次数
        last_error = task.error_message  # 从任务状态中获取上次错误
        
        while retry_count < max_retries:
            # 1. 代码审核
            review_result = await self.review_code(file_path)
            review_metadata = review_result.metadata or {}
            
            if not review_metadata.get("valid", False):
                # 审核失败，需要修复
                errors = review_metadata.get("validation", {}).get("errors", [])
                warnings = review_metadata.get("validation", {}).get("warnings", [])
                error_info = "; ".join(errors) if errors else "代码验证失败（未提供具体错误信息）"
                if warnings:
                    error_info += f"; 警告: {'; '.join(warnings)}"
                
                # 尝试修复（如果有WorkflowGeneratorManager）
                if self.workflow_generator_manager and retry_count < max_retries:
                    fix_result = await self.workflow_generator_manager.fix_workflow_code(
                        task_id=task_id,
                        error_info=f"代码验证失败: {error_info}"
                    )
                    if fix_result.metadata.get("success", False):
                        retry_count += 1
                        continue  # 重新审核修复后的代码
                
                retry_count += 1
                last_error = error_info or "代码验证失败（未知错误）"
                if retry_count >= max_retries:
                    break
                continue
            
            # 2. 执行代码
            exec_result = await self.execute_workflow(file_path, timeout)
            exec_metadata = exec_result.metadata or {}
            
            if exec_metadata.get("success", False):
                # 执行成功 - 自动更新任务状态
                execution_result = ExecutionResult(
                    task_id=task_id,
                    success=True,
                    output=exec_metadata.get("stdout", ""),
                    execution_time=exec_metadata.get("execution_time", 0.0),
                )
                self.planning_notebook.execution_results.append(execution_result)
                
                # 更新任务状态为 "Done"
                task.status = "Done"
                task.execution_result = execution_result
                task.error_message = None
                task.failure_count = 0  # 重置失败计数（执行成功）
                
                return ToolResponse(
                    metadata={"success": True, "execution_result": execution_result.model_dump()},
                    content=[
                        TextBlock(
                            type="text",
                            text=f"任务 {task_id} 执行成功（状态已更新为 Done）\n输出: {exec_metadata.get('stdout', '')[:200]}"
                        )
                    ]
                )
            else:
                # 执行失败
                stderr = exec_metadata.get("stderr", "") or ""
                stdout = exec_metadata.get("stdout", "") or ""
                returncode = exec_metadata.get("returncode", -1)
                
                # 构建详细的错误信息
                error_parts = []
                if returncode != -1:
                    error_parts.append(f"返回码: {returncode}")
                if stderr:
                    error_parts.append(f"错误输出: {stderr[:500]}")
                if stdout:
                    error_parts.append(f"标准输出: {stdout[:500]}")
                
                last_error = "; ".join(error_parts) if error_parts else "执行失败（未知原因）"
                
                # 如果还有重试机会，尝试修复代码
                if self.workflow_generator_manager and retry_count < max_retries:
                    fix_result = await self.workflow_generator_manager.fix_workflow_code(
                        task_id=task_id,
                        error_info=f"执行失败: {last_error}"
                    )
                    if fix_result.metadata.get("success", False):
                        retry_count += 1
                        continue  # 重新审核和执行修复后的代码
                
                retry_count += 1
                if retry_count >= max_retries:
                    break
                continue
        
        # 超过重试次数 - 自动更新任务状态
        # 确保 last_error 不为 None 或空
        final_error = str(last_error) if last_error else "任务执行失败（未提供错误信息）"
        
        execution_result = ExecutionResult(
            task_id=task_id,
            success=False,
            error=final_error,
            execution_time=0.0,
        )
        self.planning_notebook.execution_results.append(execution_result)
        
        # 增加失败计数
        task.failure_count = task.failure_count + 1
        
        # 检查是否达到最大失败次数（退出机制）
        if task.failure_count >= max_failures:
            # 达到最大失败次数，标记为 "Skipped" 并跳过
            task.status = "Skipped"
            task.execution_result = execution_result
            task.error_message = f"{final_error}（已失败 {task.failure_count} 次，跳过此任务）"
            task.retry_count = retry_count
            
            return ToolResponse(
                metadata={
                    "success": False,
                    "error": final_error,
                    "retry_count": retry_count,
                    "failure_count": task.failure_count,
                    "execution_result": execution_result.model_dump(),
                    "task_status_updated": True,
                    "task_skipped": True,  # 标记任务已跳过
                },
                content=[
                    TextBlock(
                        type="text",
                        text=f"任务 {task_id} 已跳过（连续失败 {task.failure_count} 次，达到最大失败次数 {max_failures}）\n"
                        f"最后错误: {final_error}\n"
                        f"提示：系统将自动继续处理下一个任务"
                    )
                ]
            )
        
        # 未达到最大失败次数，保持 "In-process" 状态，等待 Planner 决定下一步
        task.status = "In-process"
        task.execution_result = execution_result
        task.error_message = final_error
        task.retry_count = retry_count
        
        return ToolResponse(
            metadata={
                "success": False,
                "error": final_error,
                "retry_count": retry_count,
                "failure_count": task.failure_count,
                "execution_result": execution_result.model_dump(),
                "task_status_updated": True,  # 标记状态已更新
            },
            content=[
                TextBlock(
                    type="text",
                    text=f"任务 {task_id} 执行失败（已重试 {retry_count} 次，连续失败 {task.failure_count} 次，状态已更新）\n"
                    f"错误: {final_error}\n"
                    f"提示：如果代码文件已存在，请使用 fix_workflow_code 修复代码，而不是重新生成\n"
                    f"注意：如果失败次数达到 {max_failures} 次，任务将被自动跳过"
                )
            ]
        )

