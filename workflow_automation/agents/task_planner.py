# -*- coding: utf-8 -*-
"""
Task Planner agent class for workflow automation system.
"""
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

# Import planning tools - handle both relative and absolute imports
try:
    from ..planning_tools import (
        PlanningNotebook,
        TaskDecompositionManager,
        WorkflowGeneratorManager,
        ExecutionManager,
    )
except ImportError:
    import sys
    from pathlib import Path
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
                if hasattr(m, 'content') and isinstance(m.content, str):
                    self.planning_notebook.user_input.append(m.content)
                elif isinstance(m, str):
                    self.planning_notebook.user_input.append(m)
        elif isinstance(msg, str):
            # Handle string input directly
            self.planning_notebook.user_input.append(msg)
        elif hasattr(msg, 'content') and isinstance(msg.content, str):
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
            f"state-reasoning-{time_str}.json",
        )
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.state_dict(), f, ensure_ascii=False, indent=4)


async def planner_compose_reasoning_msg_pre_reasoning_hook(
    self: "TaskPlanner",
    *args: Any,
    **kwargs: Any,
) -> None:
    """Hook func for composing msg for reasoning step"""
    if not self.planning_notebook:
        return
    
    reasoning_info = (
        "## All User Input\n{all_user_input}\n\n"
        "## Session Context\n"
        "```json\n{notebook_string}\n```\n\n"
    ).format_map({
        "notebook_string": self.planning_notebook.model_dump_json(
            exclude={"user_input", "full_tool_list"},
            indent=2,
        ),
        "all_user_input": "\n".join(self.planning_notebook.user_input),
    })
    
    reasoning_msg = Msg("user", content=reasoning_info, role="user")
    await self.memory.add(reasoning_msg)


async def planner_remove_reasoning_msg_post_reasoning_hook(
    self: "TaskPlanner",
    *args: Any,
    **kwargs: Any,
) -> None:
    """Hook func for removing msg for reasoning step"""
    num_msgs = await self.memory.size()
    if num_msgs > 1:
        # remove the msg added by planner_compose_reasoning_pre_reasoning_hook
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
    
    def _create_code_generation_model(self) -> ChatModelBase:
        """创建专门用于代码生成和修复的模型
        
        Returns:
            ChatModelBase: 代码生成模型实例
        """
        from config import CODE_GENERATION_MODEL, OPENROUTER_API_KEY, OPENROUTER_BASE_URL
        from agentscope.model import OpenAIChatModel
        
        # 使用专门的代码生成模型
        code_model = OpenAIChatModel(
            model_name=CODE_GENERATION_MODEL,
            api_key=OPENROUTER_API_KEY,
            stream=False,  # 禁用streaming以避免API兼容性问题
            client_args={
                "base_url": OPENROUTER_BASE_URL,
                "default_headers": {
                    "HTTP-Referer": "https://github.com/agentscope-ai/agentscope",
                    "X-Title": "AgentScope Code Generation",
                },
                "timeout": 300.0,
                "max_retries": 3,
            }
        )
        
        return code_model
    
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
        
        # 为代码生成和修复创建专门的模型
        code_generation_model = self._create_code_generation_model()
        
        self.workflow_generator_manager = WorkflowGeneratorManager(
            planning_notebook=self.planning_notebook,
            output_dir=output_dir,
            code_generation_model=code_generation_model,
            formatter=self.formatter,
        )
        
        self.execution_manager = ExecutionManager(
            planning_notebook=self.planning_notebook,
            model=code_generation_model,
            formatter=self.formatter,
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
            self.workflow_generator_manager.update_workflow_code,
            group_name="planning",
        )
        self.toolkit.register_tool_function(
            self.execution_manager.review_code,
            group_name="planning",
        )
        self.toolkit.register_tool_function(
            self.execution_manager.review_and_execute_workflow,
            group_name="planning",
        )
        self.toolkit.register_tool_function(
            self.execution_manager.execute_complete_workflow,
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
            planner_compose_reasoning_msg_pre_reasoning_hook,
        )
        
        # Post-reasoning hook: 移除临时消息
        self.register_instance_hook(
            "post_reasoning",
            "remove_reasoning_msg_hook",
            planner_remove_reasoning_msg_post_reasoning_hook,
        )
        
        # Post-reasoning hook: 保存状态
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
            
            # 只替换 {tool_list} 占位符，使用 replace 避免误解析代码示例中的大括号
            tool_list_str = json.dumps(tool_list, ensure_ascii=False, indent=2)
            sys_prompt = sys_prompt.replace("{tool_list}", tool_list_str)
            
            self._sys_prompt = sys_prompt
    
    def resume_planner_tools(self) -> None:
        """恢复规划工具（参考MetaPlanner.resume_planner_tools）"""
        self.prepare_planner_tools(self.planner_mode)
        if self.in_planner_mode:
            self._update_sys_prompt()

