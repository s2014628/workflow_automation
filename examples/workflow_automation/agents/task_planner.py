# -*- coding: utf-8 -*-
"""Task planner agent - main coordinator"""
import os
import json
from typing import Optional, Literal, Any
from datetime import datetime
from pathlib import Path

from agentscope.agent import ReActAgent
from agentscope.module import StateModule
from agentscope.tool import Toolkit
from agentscope.model import ChatModelBase
from agentscope.formatter import FormatterBase
from agentscope.memory import MemoryBase
from agentscope.message import Msg

import sys
from pathlib import Path
# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from planning_tools import (
    PlanningNotebook,
    TaskDecompositionManager,
    WorkflowGeneratorManager,
    ExecutionManager,
)


def update_user_input_pre_reply_hook(
    self: "TaskPlanner",
    kwargs: dict[str, Any],
) -> None:
    """Hook for loading user input to planner notebook"""
    msg = kwargs.get("msg", None)
    if msg and self.planning_notebook:
        if isinstance(msg, list):
            for m in msg:
                if isinstance(m.content, str):
                    self.planning_notebook.user_input.append(m.content)
        elif isinstance(msg.content, str):
            self.planning_notebook.user_input.append(msg.content)


def planner_save_post_reasoning_state(
    self: "TaskPlanner",
    reasoning_input: dict[str, Any],
    reasoning_output: Msg,
) -> None:
    """Hook func for save state after reasoning step"""
    if self.state_saving_dir:
        os.makedirs(self.state_saving_dir, exist_ok=True)
        time_str = datetime.now().strftime("%Y%m%d%H%M%S")
        file_path = os.path.join(
            self.state_saving_dir,
            f"state-{time_str}.json",
        )
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.state_dict(), f, ensure_ascii=False, indent=4)


async def planner_compose_context_pre_reasoning_hook(
    self: "TaskPlanner",
    *args: Any,
    **kwargs: Any,
) -> None:
    """Hook func for composing context msg for reasoning step"""
    if not self.planning_notebook:
        return
    
    context_info = (
        "## User Inputs\n{user_inputs}\n\n"
        "## Current Planning Status\n"
        "```json\n{notebook_json}\n```\n\n"
    ).format_map({
        "user_inputs": "\n".join(self.planning_notebook.user_input),
        "notebook_json": self.planning_notebook.model_dump_json(
            exclude={"user_input", "full_tool_list"},
            indent=2,
        ),
    })
    
    context_msg = Msg("user", context_info, "user")
    await self.memory.add(context_msg)


async def planner_remove_context_post_reasoning_hook(
    self: "TaskPlanner",
    *args: Any,
    **kwargs: Any,
) -> None:
    """Hook func for removing context msg after reasoning step"""
    num_msgs = await self.memory.size()
    if num_msgs > 1:
        # remove the msg added by planner_compose_context_pre_reasoning_hook
        await self.memory.delete(num_msgs - 2)


class TaskPlanner(ReActAgent):
    """任务规划Agent（参考MetaPlanner）"""
    
    def __init__(
        self,
        name: str,
        model: ChatModelBase,
        formatter: FormatterBase,
        memory: MemoryBase,
        toolkit: Toolkit,
        agent_working_dir: str,
        sys_prompt: Optional[str] = None,
        max_iters: int = 50,
        state_saving_dir: Optional[str] = None,
        planner_mode: Literal["disable", "dynamic", "enforced"] = "enforced",
    ):
        # 默认系统提示词
        if sys_prompt is None:
            sys_prompt = (
                "You are a Task Planner that helps users create and execute "
                "workflow automation systems using AgentScope. "
                "Your task is to analyze requirements, decompose tasks, "
                "generate workflow code, and coordinate execution."
            )
        
        # 初始化ReActAgent
        super().__init__(
            name=name,
            sys_prompt=sys_prompt,
            model=model,
            formatter=formatter,
            memory=memory,
            toolkit=toolkit,
            max_iters=max_iters,
        )
        
        # 工作目录
        self.agent_working_dir = agent_working_dir
        self.state_saving_dir = state_saving_dir
        
        # Planner状态
        self.planner_mode = planner_mode
        self.in_planner_mode = False
        self.register_state("planner_mode")
        self.register_state("in_planner_mode")
        
        # Planning Notebook和管理器
        self.planning_notebook = None
        self.task_decomposition_manager = None
        self.workflow_generator_manager = None
        self.execution_manager = None
        
        if planner_mode in ["dynamic", "enforced"]:
            self.planning_notebook = PlanningNotebook()
            self.prepare_planner_tools(planner_mode)
            self.register_state(
                "planning_notebook",
                lambda x: x.model_dump(),
                lambda x: PlanningNotebook(**x),
            )
        
        # 注册Hooks
        self._setup_hooks()
    
    def prepare_planner_tools(
        self,
        planner_mode: Literal["disable", "enforced", "dynamic"],
    ) -> None:
        """准备规划工具（参考MetaPlanner.prepare_planner_tools）"""
        # 创建管理器
        output_dir = os.path.join(self.agent_working_dir, "generated_workflows")
        
        self.task_decomposition_manager = TaskDecompositionManager(
            planning_notebook=self.planning_notebook,
        )
        
        self.workflow_generator_manager = WorkflowGeneratorManager(
            planning_notebook=self.planning_notebook,
            output_dir=output_dir,
            model=self.model,
            formatter=self.formatter,
        )
        
        self.execution_manager = ExecutionManager(
            planning_notebook=self.planning_notebook,
            agent_working_dir=self.agent_working_dir,
            workflow_generator_manager=self.workflow_generator_manager,
        )
        
        # 创建工具组
        self.toolkit.create_tool_group(
            "planning",
            "Tool group for workflow planning and execution",
        )
        
        # 注册工具函数
        self.toolkit.register_tool_function(
            self.task_decomposition_manager.analyze_requirement_and_decompose,
            group_name="planning",
        )
        self.toolkit.register_tool_function(
            self.task_decomposition_manager.get_next_unfinished_task,
            group_name="planning",
        )
        self.toolkit.register_tool_function(
            self.task_decomposition_manager.update_task_status,
            group_name="planning",
        )
        self.toolkit.register_tool_function(
            self.workflow_generator_manager.generate_workflow_code,
            group_name="planning",
        )
        self.toolkit.register_tool_function(
            self.workflow_generator_manager.fix_workflow_code,
            group_name="planning",
        )
        self.toolkit.register_tool_function(
            self.execution_manager.review_code,
            group_name="planning",
        )
        self.toolkit.register_tool_function(
            self.execution_manager.execute_workflow,
            group_name="planning",
        )
        self.toolkit.register_tool_function(
            self.execution_manager.review_and_execute_workflow,
            group_name="planning",
        )
        
        # 根据模式激活工具
        if planner_mode == "dynamic":
            self.toolkit.update_tool_groups(["planning"], False)
        elif planner_mode == "enforced":
            self.toolkit.update_tool_groups(["planning"], True)
            self._update_sys_prompt()
            self.in_planner_mode = True
    
    def _setup_hooks(self):
        """设置Hooks（参考MetaPlanner的Hook模式）"""
        # Pre-reply hook: 记录用户输入
        self.register_instance_hook(
            "pre_reply",
            "update_user_input_hook",
            update_user_input_pre_reply_hook,
        )
        
        # Pre-reasoning hook: 组合上下文信息
        self.register_instance_hook(
            "pre_reasoning",
            "compose_context_hook",
            planner_compose_context_pre_reasoning_hook,
        )
        
        # Post-reasoning hook: 移除上下文，保存状态
        self.register_instance_hook(
            "post_reasoning",
            "remove_context_hook",
            planner_remove_context_post_reasoning_hook,
        )
        
        if self.state_saving_dir:
            self.register_instance_hook(
                "post_reasoning",
                "save_state_hook",
                planner_save_post_reasoning_state,
            )
    
    def _update_sys_prompt(self):
        """更新系统提示词（参考_update_toolkit_and_sys_prompt）"""
        # 读取长提示词文件
        prompt_path = Path(__file__).parent.parent / "built_in_prompts" / "task_planner_sys_prompt.md"
        
        if prompt_path.exists():
            with open(prompt_path, "r", encoding="utf-8") as f:
                sys_prompt = f.read()
            
            # 注入工具列表
            tool_list = [
                {
                    "tool_name": func_dict.get("function", {}).get("name", ""),
                    "description": func_dict.get("function", {}).get("description", ""),
                }
                for func_dict in self.toolkit.get_json_schemas()
            ]
            
            # 使用安全的格式化方法，避免代码示例中的花括号被误解析
            # 只替换 {tool_list} 占位符
            tool_list_str = json.dumps(tool_list, ensure_ascii=False)
            sys_prompt = sys_prompt.replace("{tool_list}", tool_list_str)
            
            self._sys_prompt = sys_prompt
    
    def resume_planner_tools(self) -> None:
        """恢复规划工具（参考MetaPlanner.resume_planner_tools）"""
        self.prepare_planner_tools(self.planner_mode)
        if self.in_planner_mode:
            self._update_sys_prompt()

