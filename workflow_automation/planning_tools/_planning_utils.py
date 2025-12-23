# -*- coding: utf-8 -*-
"""Utility functions for planning tools"""
from typing import Any, Dict, List, Optional, Union

from agentscope import logger

from ._planning_notebook import (
    AgentNode,
    ExecutionResult,
    PlanningNotebook,
    TaskSpec,
    TaskStatus,
    WorkflowPlan,
    WorkflowRequirement,
)


def ensure_workflow_plan(
    workflow_plan_data: Union[WorkflowPlan, Dict[str, Any], str, None],
) -> Optional[WorkflowPlan]:
    """Ensures that the workflow_plan_data is a WorkflowPlan object.

    If the input is a dictionary, it recursively converts it and its nested
    Pydantic-model-like structures into actual Pydantic model instances.
    If the input is a string, it tries to parse it as JSON.
    """
    if workflow_plan_data is None:
        return None

    if isinstance(workflow_plan_data, WorkflowPlan):
        return workflow_plan_data
    
    # Handle string input (JSON string)
    if isinstance(workflow_plan_data, str):
        try:
            import json
            workflow_plan_data = json.loads(workflow_plan_data)
        except (json.JSONDecodeError, TypeError):
            logger.warning(
                f"Failed to parse workflow_plan as JSON string: {workflow_plan_data[:100] if len(str(workflow_plan_data)) > 100 else workflow_plan_data}"
            )
            return None

    if isinstance(workflow_plan_data, dict):
        # Recursively convert nested dictionary structures
        workflow_plan_dict = workflow_plan_data.copy()

        # 处理 original_requirement（必需字段）
        if "original_requirement" in workflow_plan_dict:
            if isinstance(workflow_plan_dict["original_requirement"], dict):
                workflow_plan_dict["original_requirement"] = WorkflowRequirement(
                    **workflow_plan_dict["original_requirement"],
                )
        else:
            # 如果没有 original_requirement，尝试从 requirement 字段获取
            if "requirement" in workflow_plan_dict:
                if isinstance(workflow_plan_dict["requirement"], dict):
                    workflow_plan_dict["original_requirement"] = WorkflowRequirement(
                        **workflow_plan_dict["requirement"],
                    )
                else:
                    workflow_plan_dict["original_requirement"] = workflow_plan_dict["requirement"]
            else:
                # 如果都没有，创建一个默认的
                workflow_plan_dict["original_requirement"] = WorkflowRequirement(
                    workflow_type="unknown",
                    description="No requirement provided",
                    complexity="medium",
                    key_components=[],
                )

        # 处理 workflow_structure（必需字段）
        if "workflow_structure" not in workflow_plan_dict:
            workflow_plan_dict["workflow_structure"] = "Workflow structure not specified"

        # 处理agent_nodes
        if "agent_nodes" in workflow_plan_dict:
            agent_nodes = []
            for agent_node_dict in workflow_plan_dict["agent_nodes"]:
                if isinstance(agent_node_dict, dict):
                    agent_nodes.append(AgentNode(**agent_node_dict))
                else:
                    agent_nodes.append(agent_node_dict)
            workflow_plan_dict["agent_nodes"] = agent_nodes
        
        # 处理 tasks - 可能在不同的位置
        tasks = []
        
        # 首先检查顶层是否有 tasks
        if "tasks" in workflow_plan_dict:
            tasks_data = workflow_plan_dict["tasks"]
        else:
            # 检查是否在 agent_nodes 中（错误的结构）
            tasks_data = None
            for agent_node in workflow_plan_dict.get("agent_nodes", []):
                if isinstance(agent_node, dict) and "tasks" in agent_node:
                    tasks_data = agent_node["tasks"]
                    # 从 agent_node 中移除 tasks（不应该在那里）
                    if isinstance(agent_node, dict):
                        agent_node.pop("tasks", None)
                    break
        
        # 如果找到了 tasks 数据，处理它们
        if tasks_data:
            for task_item in tasks_data:
                if isinstance(task_item, str):
                    # 如果是字符串，直接创建 TaskStatus
                    task_spec = TaskSpec(
                        task_id=task_item,
                        description=f"Task: {task_item}",
                        output_format="Python code file"
                    )
                    tasks.append(TaskStatus(
                        task_spec=task_spec,
                        status="Planned"
                    ))
                elif isinstance(task_item, dict):
                    task_dict_copy = task_item.copy()
                    
                    # 处理 task_spec（必需字段）
                    if "task_spec" in task_dict_copy:
                        if isinstance(task_dict_copy["task_spec"], dict):
                            task_spec_dict = task_dict_copy["task_spec"].copy()
                            # 如果只有name没有task_id，使用name作为task_id
                            if "name" in task_spec_dict and "task_id" not in task_spec_dict:
                                task_spec_dict["task_id"] = task_spec_dict["name"]
                            # 确保有必需的字段
                            if "task_id" not in task_spec_dict:
                                task_spec_dict["task_id"] = f"task_{len(tasks)}"
                            if "description" not in task_spec_dict:
                                task_spec_dict["description"] = "No description"
                            if "output_format" not in task_spec_dict:
                                task_spec_dict["output_format"] = "Python code file"
                            task_dict_copy["task_spec"] = TaskSpec(**task_spec_dict)
                    else:
                        # 如果没有 task_spec，尝试从 task_dict 直接创建
                        # 检查是否有 task_id 或 name
                        task_id = task_dict_copy.get("task_id") or task_dict_copy.get("name") or f"task_{len(tasks)}"
                        task_dict_copy["task_spec"] = TaskSpec(
                            task_id=task_id,
                            description=task_dict_copy.get("description", "No description"),
                            output_format=task_dict_copy.get("output_format", "Python code file"),
                        )
                    
                    # 处理 execution_result
                    if "execution_result" in task_dict_copy and isinstance(
                        task_dict_copy["execution_result"],
                        dict,
                    ):
                        task_dict_copy["execution_result"] = ExecutionResult(
                            **task_dict_copy["execution_result"],
                        )
                    
                    tasks.append(TaskStatus(**task_dict_copy))
                else:
                    # 其他类型，尝试转换为字符串
                    task_id = str(task_item)
                    task_spec = TaskSpec(
                        task_id=task_id,
                        description=f"Task: {task_id}",
                        output_format="Python code file"
                    )
                    tasks.append(TaskStatus(
                        task_spec=task_spec,
                        status="Planned"
                    ))
        
        # 如果没有找到 tasks，但 execution_order 存在，创建默认 tasks
        if not tasks and "execution_order" in workflow_plan_dict:
            execution_order = workflow_plan_dict.get("execution_order", [])
            for task_id in execution_order:
                task_spec = TaskSpec(
                    task_id=task_id,
                    description=f"Task: {task_id}",
                    output_format="Python code file"
                )
                tasks.append(TaskStatus(
                    task_spec=task_spec,
                    status="Planned"
                ))
        
        workflow_plan_dict["tasks"] = tasks
        
        # 确保 execution_order 存在
        if "execution_order" not in workflow_plan_dict:
            workflow_plan_dict["execution_order"] = [
                task.task_spec.task_id for task in tasks if isinstance(task, TaskStatus)
            ]

        return WorkflowPlan(**workflow_plan_dict)

    raise TypeError(
        f"Expected WorkflowPlan or dict, got {type(workflow_plan_data)}",
    )

