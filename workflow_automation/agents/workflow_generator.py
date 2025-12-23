# -*- coding: utf-8 -*-
"""
Workflow Generator Agent for generating workflow code.
"""
from agentscope.agent import ReActAgent
from agentscope.model import ChatModelBase
from agentscope.formatter import FormatterBase
from agentscope.tool import Toolkit
from agentscope.message import Msg
from agentscope.tool import view_text_file, write_text_file

# Import planning tools
try:
    from ..planning_tools import WorkflowPlan, WorkflowRequirement
except ImportError:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from planning_tools import WorkflowPlan, WorkflowRequirement


class WorkflowGenerator(ReActAgent):
    """Workflow生成Agent - 使用AgentScope编写workflow代码"""
    
    def __init__(
        self,
        name: str = "WorkflowGenerator",
        model: ChatModelBase | None = None,
        formatter: FormatterBase | None = None,
        output_dir: str = "./generated_workflows",
        **kwargs
    ):
        sys_prompt = """你是一个专业的代码生成专家，专门使用AgentScope框架生成workflow代码。

你的任务是根据任务规划，生成完整的Python代码文件。代码应该：
1. 使用AgentScope的agents、pipeline、tools等组件
2. 正确导入所需的模块
3. 实现完整的workflow逻辑
4. 包含错误处理和日志
5. 代码格式规范，可以直接执行

生成代码时请遵循AgentScope的最佳实践：
- 使用async/await模式
- 使用MsgHub进行多agent通信
- 使用pipeline进行workflow编排
- 合理使用tools和memory
- 所有agent创建都应该在async函数中"""
        
        # 创建toolkit，包含文件操作工具
        toolkit = Toolkit()
        toolkit.register_tool_function(write_text_file)
        toolkit.register_tool_function(view_text_file)
        
        super().__init__(
            name=name,
            sys_prompt=sys_prompt,
            model=model,
            formatter=formatter,
            toolkit=toolkit,
            **kwargs
        )
        
        self.output_dir = output_dir
    
    async def generate(
        self,
        task_plan: WorkflowPlan,
        requirement: WorkflowRequirement,
        task_id: str,
    ) -> str:
        """根据任务规划生成workflow代码
        
        Args:
            task_plan: 任务规划
            requirement: 需求分析结果
            task_id: 任务ID
            
        Returns:
            str: 生成的文件路径
        """
        generation_prompt = f"""
根据以下任务规划生成完整的AgentScope workflow代码：

## 需求信息
工作流类型：{requirement.workflow_type}
关键组件：{requirement.key_components}
复杂度：{requirement.complexity}

## 任务规划
{task_plan.model_dump_json(indent=2)}

## 代码生成要求
1. 生成一个完整的Python文件
2. 使用AgentScope框架的所有必要组件
3. 实现任务规划中定义的所有任务
4. 使用正确的pipeline模式（sequential/fanout/MsgHub）
5. 包含完整的import语句
6. 添加适当的错误处理和日志
7. 代码应该可以直接运行
8. 使用async/await模式
9. 使用Msg类创建消息
10. 使用ReActAgent或其他Agent类

请使用 write_text_file 工具将生成的代码写入文件。
文件路径应该是：{self.output_dir}/workflow_{task_id}.py
"""
        
        msg = Msg("user", generation_prompt, "user")
        response = await self.reply(msg)
        
        # 返回预期的文件路径
        return f"{self.output_dir}/workflow_{task_id}.py"

