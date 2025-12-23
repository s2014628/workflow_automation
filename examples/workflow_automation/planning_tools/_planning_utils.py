# -*- coding: utf-8 -*-
"""Utility functions for planning tools"""
from typing import Any

from ._planning_notebook import (
    WorkflowRequirement,
    WorkflowPlan,
    TaskStatus,
    TaskSpec,
    ExecutionResult,
)


def dict_to_workflow_plan(workflow_plan_dict: dict) -> WorkflowPlan:
    """将字典转换为WorkflowPlan对象，递归处理嵌套结构"""
    workflow_plan_dict = workflow_plan_dict.copy()
    
    # 转换original_requirement
    if "original_requirement" in workflow_plan_dict:
        if isinstance(workflow_plan_dict["original_requirement"], dict):
            workflow_plan_dict["original_requirement"] = WorkflowRequirement(
                **workflow_plan_dict["original_requirement"]
            )
    
    # 转换tasks列表
    if "tasks" in workflow_plan_dict:
        tasks = []
        for task_dict in workflow_plan_dict["tasks"]:
            if isinstance(task_dict, dict):
                task_dict_copy = task_dict.copy()
                # 转换task_spec
                if "task_spec" in task_dict_copy:
                    if isinstance(task_dict_copy["task_spec"], dict):
                        task_dict_copy["task_spec"] = TaskSpec(**task_dict_copy["task_spec"])
                # 转换execution_result
                if "execution_result" in task_dict_copy:
                    if isinstance(task_dict_copy["execution_result"], dict):
                        task_dict_copy["execution_result"] = ExecutionResult(
                            **task_dict_copy["execution_result"]
                        )
                tasks.append(TaskStatus(**task_dict_copy))
            else:
                tasks.append(task_dict)
        workflow_plan_dict["tasks"] = tasks
    
    return WorkflowPlan(**workflow_plan_dict)


def ensure_workflow_plan(workflow_plan: Any) -> WorkflowPlan:
    """确保workflow_plan是WorkflowPlan对象，如果是字典则转换"""
    if isinstance(workflow_plan, dict):
        return dict_to_workflow_plan(workflow_plan)
    return workflow_plan

