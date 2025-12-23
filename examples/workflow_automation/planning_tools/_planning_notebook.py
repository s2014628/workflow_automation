# -*- coding: utf-8 -*-
"""Planning notebook data structures for workflow automation"""
from datetime import datetime
from typing import List, Literal, Optional, Dict
from pydantic import BaseModel, Field


def get_current_time_message() -> str:
    """Returns the current time as a formatted string."""
    return f"Current time is {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"


class WorkflowRequirement(BaseModel):
    """需求分析结果"""
    workflow_type: str = Field(description="工作流类型，如：数据处理、多agent协作、自动化流程等")
    key_components: List[str] = Field(description="关键组件列表")
    complexity: str = Field(description="复杂度：simple/medium/complex")
    description: str = Field(description="需求详细描述")


class TaskSpec(BaseModel):
    """任务规格"""
    task_id: str = Field(description="任务ID")
    description: str = Field(description="任务描述")
    required_agents: List[str] = Field(description="需要的agent类型列表")
    required_tools: List[str] = Field(description="需要的工具列表")
    dependencies: List[str] = Field(default_factory=list, description="依赖的其他任务ID")
    output_format: str = Field(description="期望的输出格式")


class ExecutionResult(BaseModel):
    """执行结果"""
    task_id: str
    success: bool
    output: Optional[str] = None
    error: Optional[str] = None
    execution_time: float = 0.0
    logs: List[str] = Field(default_factory=list)
    generated_files: Dict[str, str] = Field(default_factory=dict)


class TaskStatus(BaseModel):
    """任务状态"""
    task_spec: TaskSpec
    status: Literal["Planned", "In-process", "Done", "Failed", "Skipped"] = "Planned"
    workflow_file_path: Optional[str] = None
    execution_result: Optional[ExecutionResult] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    failure_count: int = 0  # 记录连续失败次数（用于退出机制）


class WorkflowPlan(BaseModel):
    """Workflow规划"""
    original_requirement: WorkflowRequirement
    tasks: List[TaskStatus] = Field(default_factory=list)
    execution_order: List[str] = Field(default_factory=list)
    workflow_structure: str = Field(description="workflow结构描述（用于代码生成）")
    
    def next_unfinished_task(
        self,
    ) -> tuple[Optional[int], Optional[TaskStatus]]:
        """Find the next unfinished task.
        
        跳过状态为 "Done", "Failed", "Skipped" 的任务
        """
        for i, task in enumerate(self.tasks):
            if task.status in ["Planned", "In-process"]:
                return i, task
        return None, None


class PlanningNotebook(BaseModel):
    """规划笔记本（类似PlannerNoteBook）"""
    time: str = Field(default_factory=get_current_time_message)
    user_input: List[str] = Field(default_factory=list)
    requirement: Optional[WorkflowRequirement] = None
    workflow_plan: Optional[WorkflowPlan] = None
    generated_files: Dict[str, str] = Field(default_factory=dict)
    execution_results: List[ExecutionResult] = Field(default_factory=list)
    full_tool_list: List[dict] = Field(default_factory=list)
    
    def get_task_output(self, task_id: str) -> Optional[str]:
        """获取任务的输出，用于后续任务"""
        for result in self.execution_results:
            if result.task_id == task_id and result.success:
                return result.output
        return None

