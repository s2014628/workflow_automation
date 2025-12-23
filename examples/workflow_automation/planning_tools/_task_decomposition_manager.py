# -*- coding: utf-8 -*-
"""Task decomposition manager"""
from agentscope.module import StateModule
from agentscope.tool import ToolResponse
from agentscope.message import TextBlock

from ._planning_notebook import (
    PlanningNotebook,
    WorkflowRequirement,
    WorkflowPlan,
    TaskStatus,
    TaskSpec,
)
from ._planning_utils import ensure_workflow_plan


class TaskDecompositionManager(StateModule):
    """任务分解管理器（参考RoadmapManager）"""
    
    def __init__(self, planning_notebook: PlanningNotebook):
        super().__init__()
        self.planning_notebook = planning_notebook
    
    async def analyze_requirement_and_decompose(
        self,
        user_query: str,
        workflow_requirement: WorkflowRequirement | dict,
        workflow_plan: WorkflowPlan | dict,
    ) -> ToolResponse:
        """分析需求并分解任务（类似decompose_task_and_build_roadmap）
        
        Args:
            user_query: 用户查询
            workflow_requirement: 需求分析结果（可以是dict或WorkflowRequirement对象）
            workflow_plan: 任务规划结果（可以是dict或WorkflowPlan对象）
        """
        # 将字典转换为Pydantic模型对象
        if isinstance(workflow_requirement, dict):
            workflow_requirement = WorkflowRequirement(**workflow_requirement)
        workflow_plan = ensure_workflow_plan(workflow_plan)
        
        self.planning_notebook.user_input.append(user_query)
        self.planning_notebook.requirement = workflow_requirement
        self.planning_notebook.workflow_plan = workflow_plan
        
        return ToolResponse(
            metadata={"success": True},
            content=[
                TextBlock(
                    type="text",
                    text=f"成功分析需求并分解为 {len(workflow_plan.tasks)} 个任务"
                )
            ]
        )
    
    async def get_next_unfinished_task(self) -> ToolResponse:
        """获取下一个未完成的任务"""
        if not self.planning_notebook.workflow_plan:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text="尚未创建workflow规划")]
            )
        
        # 确保workflow_plan是Pydantic模型对象
        self.planning_notebook.workflow_plan = ensure_workflow_plan(
            self.planning_notebook.workflow_plan
        )
        
        idx, task = self.planning_notebook.workflow_plan.next_unfinished_task()
        
        if idx is None or task is None:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text="所有任务已完成")]
            )
        
        return ToolResponse(
            metadata={"success": True, "task": task, "task_idx": idx},
            content=[
                TextBlock(
                    type="text",
                    text=f"下一个未完成任务 (索引: {idx}):\n{task.model_dump_json(indent=2)}"
                )
            ]
        )
    
    async def update_task_status(
        self,
        task_id: str,
        status: str,
        workflow_file_path: str | None = None,
        execution_result: str | None = None,
        error_message: str | None = None,
    ) -> ToolResponse:
        """更新任务状态（类似revise_roadmap）
        
        Args:
            task_id: 任务ID
            status: 新状态 ("Planned", "In-process", "Done")
            workflow_file_path: workflow文件路径
            execution_result: 执行结果
            error_message: 错误信息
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
        
        for task in self.planning_notebook.workflow_plan.tasks:
            if task.task_spec.task_id == task_id:
                task.status = status  # type: ignore
                if workflow_file_path:
                    task.workflow_file_path = workflow_file_path
                if error_message:
                    task.error_message = error_message
                    task.retry_count += 1
                
                return ToolResponse(
                    metadata={"success": True},
                    content=[
                        TextBlock(
                            type="text",
                            text=f"任务 {task_id} 状态已更新为 {status}"
                        )
                    ]
                )
        
        return ToolResponse(
            metadata={"success": False},
            content=[TextBlock(type="text", text=f"任务 {task_id} 不存在")]
        )

