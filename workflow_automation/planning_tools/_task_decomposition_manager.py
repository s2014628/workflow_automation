# -*- coding: utf-8 -*-
"""
Task decomposition manager for workflow automation.
"""
from typing import Optional, Literal
from agentscope.module import StateModule
from agentscope.tool import ToolResponse
from agentscope.message import TextBlock
from ._planning_notebook import (
    PlanningNotebook,
    WorkflowRequirement,
    WorkflowPlan,
    TaskStatus,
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
        workflow_requirement: WorkflowRequirement | dict | None = None,
        workflow_plan: WorkflowPlan | dict | None = None,
    ) -> ToolResponse:
        """分析需求并分解任务（类似decompose_task_and_build_roadmap）
        
        Args:
            user_query: 用户查询（必需）
            workflow_requirement: 需求分析结果（可选，可以是dict或WorkflowRequirement对象）
            workflow_plan: 工作流规划（可选，可以是dict或WorkflowPlan对象）
        
        注意：如果 workflow_requirement 或 workflow_plan 为 None，系统会根据 user_query 自动生成。
        """
        # 如果 workflow_requirement 为 None，尝试从 planning_notebook 获取或创建默认值
        if workflow_requirement is None:
            if self.planning_notebook.requirement:
                workflow_requirement = self.planning_notebook.requirement
            else:
                # 创建默认的 WorkflowRequirement
                workflow_requirement = WorkflowRequirement(
                    workflow_type="multi_agent",
                    complexity="medium",
                    description=user_query,
                    key_components=[],
                )
        
        # 如果 workflow_plan 为 None，尝试从 planning_notebook 获取或创建默认值
        if workflow_plan is None:
            if self.planning_notebook.workflow_plan:
                workflow_plan = self.planning_notebook.workflow_plan
            else:
                # 创建默认的 WorkflowPlan
                from ._planning_notebook import TaskSpec, TaskStatus
                workflow_plan = WorkflowPlan(
                    original_requirement=workflow_requirement if isinstance(workflow_requirement, WorkflowRequirement) else WorkflowRequirement(**workflow_requirement),
                    workflow_structure="待生成",
                    tasks=[],
                    agent_nodes=[],
                    execution_order=[],
                )
        
        # 将字典转换为Pydantic模型对象
        if isinstance(workflow_requirement, dict):
            workflow_requirement = WorkflowRequirement(**workflow_requirement)
        workflow_plan = ensure_workflow_plan(workflow_plan)
        
        if workflow_plan is None:
            return ToolResponse(
                metadata={"success": False},
                content=[TextBlock(type="text", text="workflow_plan不能为None，且无法自动创建")]
            )
        
        # 如果 workflow_plan 没有 tasks 或 tasks 为空，尝试从其他字段提取任务信息
        if not workflow_plan.tasks:
            # 尝试从 execution_order 或其他字段创建 tasks
            from ._planning_notebook import TaskSpec
            tasks = []
            
            # 如果 execution_order 存在，为每个任务创建 TaskStatus
            if workflow_plan.execution_order:
                for task_id in workflow_plan.execution_order:
                    task_spec = TaskSpec(
                        task_id=task_id,
                        description=f"Task: {task_id}",
                        output_format="Python code file"
                    )
                    tasks.append(TaskStatus(
                        task_spec=task_spec,
                        status="Planned"
                    ))
            # 如果 workflow_plan 是字典格式，尝试从其中提取 tasks
            elif isinstance(workflow_plan, dict):
                # 这个分支不应该到达，因为 ensure_workflow_plan 已经转换了
                pass
            
            if tasks:
                workflow_plan.tasks = tasks
        
        # 如果仍然没有tasks，返回错误提示
        if not workflow_plan.tasks:
            return ToolResponse(
                metadata={"success": False, "error": "tasks为空"},
                content=[
                    TextBlock(
                        type="text",
                        text=(
                            f"❌ 错误：任务列表为空（0个任务）！\n\n"
                            f"原因：`analyze_requirement_and_decompose` 方法需要你提供包含 `tasks` 的 `workflow_plan` 参数。\n\n"
                            f"解决方案：\n"
                            f"1. 首先分析用户需求：'{user_query}'\n"
                            f"2. 根据需求创建包含任务的 `workflow_plan`，例如：\n"
                            f"   - 对于'多agent的对话系统，需要两个老师一个学生'，应该创建至少3-4个任务：\n"
                            f"     * task1: 创建Teacher1 agent\n"
                            f"     * task2: 创建Teacher2 agent\n"
                            f"     * task3: 创建Student agent\n"
                            f"     * task4: 创建对话流程，连接所有agents\n"
                            f"3. 然后调用 `analyze_requirement_and_decompose(user_query=..., workflow_plan=workflow_plan)`\n\n"
                            f"请重新分析需求并创建包含任务的workflow_plan。"
                        )
                    )
                ]
            )
        
        self.planning_notebook.user_input.append(user_query)
        self.planning_notebook.requirement = workflow_requirement
        self.planning_notebook.workflow_plan = workflow_plan
        
        return ToolResponse(
            metadata={"success": True},
            content=[
                TextBlock(
                    type="text",
                    text=(
                        f"✅ 成功分析需求并分解为 {len(workflow_plan.tasks)} 个任务。\n"
                        f"工作流类型: {workflow_requirement.workflow_type}\n"
                        f"复杂度: {workflow_requirement.complexity}\n"
                        f"任务列表:\n" + "\n".join([
                            f"  - {i+1}. {task.task_spec.task_id}: {task.task_spec.description}"
                            for i, task in enumerate(workflow_plan.tasks)
                        ])
                    )
                )
            ]
        )
    
    async def get_next_unfinished_task(self) -> ToolResponse:
        """获取下一个未完成的任务"""
        if not self.planning_notebook.workflow_plan:
            return ToolResponse(
                metadata={"success": False},
                content=[
                    TextBlock(
                        type="text",
                        text="尚未创建workflow规划，请先调用analyze_requirement_and_decompose"
                    )
                ]
            )
        
        # 确保workflow_plan是Pydantic模型对象
        self.planning_notebook.workflow_plan = ensure_workflow_plan(
            self.planning_notebook.workflow_plan
        )
        
        idx, task = self.planning_notebook.workflow_plan.next_unfinished_task()
        
        if idx is None or task is None:
            return ToolResponse(
                metadata={"success": False},
                content=[
                    TextBlock(
                        type="text",
                        text="所有任务已完成 ✓"
                    )
                ]
            )
        
        return ToolResponse(
            metadata={"success": True, "task_index": idx, "task": task},
            content=[
                TextBlock(
                    type="text",
                    text=(
                        f"下一个未完成任务 (索引: {idx}):\n"
                        f"{task.model_dump_json(indent=2)}"
                    )
                )
            ]
        )
    
    async def update_task_status(
        self,
        task_id: str,
        status: Literal["Planned", "In-process", "Done", "Failed"],
        workflow_file_path: Optional[str] = None,
        execution_result: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> ToolResponse:
        """更新任务状态（类似revise_roadmap）
        
        Args:
            task_id: 任务ID
            status: 新状态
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
                task.status = status
                if workflow_file_path:
                    task.workflow_file_path = workflow_file_path
                if execution_result and task.execution_result:
                    task.execution_result.output = execution_result
                if error_message:
                    task.error_message = error_message
                
                return ToolResponse(
                    metadata={"success": True},
                    content=[
                        TextBlock(
                            type="text",
                            text=(
                                f"任务 {task_id} 状态已更新为 {status}\n"
                                f"{task.model_dump_json(indent=2)}"
                            )
                        )
                    ]
                )
        
        return ToolResponse(
            metadata={"success": False},
            content=[TextBlock(type="text", text=f"任务 {task_id} 不存在")]
        )

