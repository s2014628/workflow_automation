# -*- coding: utf-8 -*-
"""
Requirement Analyzer Agent for analyzing user queries.
"""
from agentscope.agent import ReActAgent
from agentscope.model import ChatModelBase
from agentscope.formatter import FormatterBase
from agentscope.message import Msg
from pydantic import BaseModel, Field

# Import planning tools
try:
    from ..planning_tools import WorkflowRequirement
except ImportError:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from planning_tools import WorkflowRequirement


class RequirementAnalyzer(ReActAgent):
    """需求分析Agent"""
    
    def __init__(
        self,
        name: str = "RequirementAnalyzer",
        model: ChatModelBase | None = None,
        formatter: FormatterBase | None = None,
        **kwargs
    ):
        sys_prompt = """你是一个专业的需求分析专家。你的任务是：
1. 分析用户输入的query，理解他们想要构建什么样的workflow
2. 识别workflow的类型（数据处理、多agent协作、自动化任务、Web应用等）
3. 提取关键组件和依赖关系
4. 评估任务的复杂度（simple/medium/complex）

请用结构化的方式输出分析结果。"""
        
        super().__init__(
            name=name,
            sys_prompt=sys_prompt,
            model=model,
            formatter=formatter,
            **kwargs
        )
    
    async def analyze(self, user_query: str) -> WorkflowRequirement:
        """分析用户需求
        
        Args:
            user_query: 用户查询字符串
            
        Returns:
            WorkflowRequirement: 需求分析结果
        """
        msg = Msg("user", user_query, "user")
        response = await self.reply(msg, structured_model=WorkflowRequirement)
        
        # 从metadata中提取结构化结果
        if response.metadata:
            return WorkflowRequirement(**response.metadata)
        else:
            # 如果没有结构化输出，尝试从文本中解析
            # 这里可以添加fallback逻辑
            raise ValueError(
                "Failed to get structured requirement. "
                "Please ensure the model supports structured output."
            )

