# -*- coding: utf-8 -*-
"""
Workflow Executor Agent for reviewing and executing generated workflows.
"""
from agentscope.agent import ReActAgent
from agentscope.model import ChatModelBase
from agentscope.formatter import FormatterBase
from agentscope.tool import Toolkit
from agentscope.message import Msg
from agentscope.tool import execute_python_code, view_text_file


class WorkflowExecutor(ReActAgent):
    """Workflow执行Agent - 审核并执行生成的代码"""
    
    def __init__(
        self,
        name: str = "WorkflowExecutor",
        model: ChatModelBase | None = None,
        formatter: FormatterBase | None = None,
        **kwargs
    ):
        sys_prompt = """你是一个专业的代码审核和执行专家。你的任务是：
1. 审核生成的workflow代码，检查：
   - 语法正确性
   - 逻辑完整性
   - 安全性问题
   - AgentScope API使用是否正确
2. 如果发现问题，提供修复建议
3. 如果代码通过审核，执行代码并收集结果
4. 提供执行报告

请先审核代码，再决定是否执行。"""
        
        toolkit = Toolkit()
        toolkit.register_tool_function(execute_python_code)
        toolkit.register_tool_function(view_text_file)
        
        super().__init__(
            name=name,
            sys_prompt=sys_prompt,
            model=model,
            formatter=formatter,
            toolkit=toolkit,
            **kwargs
        )
    
    async def review_and_execute(self, code_file_path: str) -> dict:
        """审核并执行代码
        
        Args:
            code_file_path: 代码文件路径
            
        Returns:
            dict: 包含审核和执行结果的字典
        """
        review_prompt = f"""
请审核以下文件中的代码：{code_file_path}

审核步骤：
1. 使用 view_text_file 读取代码文件
2. 检查代码的语法、逻辑和安全性
3. 检查AgentScope API的使用是否正确
4. 如果发现问题，提供修复建议
5. 如果代码合格，使用 execute_python_code 执行代码
6. 收集执行结果和输出

请提供完整的审核报告和执行结果。
"""
        
        msg = Msg("user", review_prompt, "user")
        response = await self.reply(msg)
        
        # 返回响应（实际实现中可以从memory中提取详细信息）
        return {
            "response": response,
            "file_path": code_file_path,
        }

