# -*- coding: utf-8 -*-
"""Code validator for AgentScope workflow code"""
import ast
import re
from typing import Dict, List, Any

from agentscope.tool import ToolResponse
from agentscope.message import TextBlock


class AgentScopeCodeValidator:
    """验证代码是否正确使用AgentScope API"""
    
    REQUIRED_IMPORTS = [
        "from agentscope.agent import",
        "from agentscope.model import",
        "from agentscope.message import",
    ]
    
    WRONG_IMPORTS = [
        ("from agentscope.agents import", "from agentscope.agent import"),
        ("from agentscope.models import", "from agentscope.model import"),
        ("from agentscope.pipelines import", "from agentscope.pipeline import"),
    ]
    
    REQUIRED_PATTERNS = [
        (r"ReActAgent\s*\(", "应该使用ReActAgent创建agent"),
        (r"async def", "应该使用async函数"),
        (r"await.*\(.*\)", "应该使用await调用异步函数"),
    ]
    
    WRONG_PATTERNS = [
        (r"\.run\s*\(", "❌ 错误：不要使用 agent.run()，应该使用 await agent(msg)"),
        (r"\.process\s*\(", "❌ 错误：不要使用 agent.process()，应该使用 await agent(msg)"),
        (r"\.execute\s*\(", "❌ 错误：不要使用 agent.execute()，应该使用 await agent(msg)"),
    ]
    
    OPTIONAL_PATTERNS = [
        (r"MsgHub", "建议使用MsgHub管理多agent协作"),
        (r"sequential_pipeline|fanout_pipeline", "建议使用pipeline进行workflow编排"),
    ]
    
    def validate(self, code: str) -> Dict[str, Any]:
        """验证代码
        
        Args:
            code: 要验证的Python代码
            
        Returns:
            包含验证结果的字典
        """
        errors = []
        warnings = []
        
        # 1. 检查错误的导入路径
        wrong_imports = []
        for wrong_imp, correct_imp in self.WRONG_IMPORTS:
            if wrong_imp in code:
                wrong_imports.append(f"{wrong_imp} (应该是 {correct_imp})")
        
        if wrong_imports:
            errors.append(f"错误的导入路径: {'; '.join(wrong_imports)}")
        
        # 2. 检查必要的imports
        missing_imports = []
        for imp in self.REQUIRED_IMPORTS:
            if imp not in code:
                missing_imports.append(imp)
        
        if missing_imports:
            errors.append(f"缺少必要的导入: {', '.join(missing_imports)}")
        
        # 3. 检查ReActAgent参数
        if "ReActAgent" in code:
            # 检查是否有model参数
            if "ReActAgent(" in code and "model=" not in code:
                errors.append("ReActAgent缺少必需的model参数")
            if "ReActAgent(" in code and "formatter=" not in code:
                errors.append("ReActAgent缺少必需的formatter参数")
            if "ReActAgent(" in code and "memory=" not in code:
                errors.append("ReActAgent缺少必需的memory参数")
        
        # 4. 语法检查
        try:
            ast.parse(code)
        except SyntaxError as e:
            errors.append(f"语法错误: {e.msg} (line {e.lineno})")
        
        # 5. 检查AgentScope模式
        for pattern, message in self.REQUIRED_PATTERNS:
            if not re.search(pattern, code):
                warnings.append(message)
        
        # 6. 检查可选的最佳实践
        optional_found = False
        for pattern, message in self.OPTIONAL_PATTERNS:
            if re.search(pattern, code):
                optional_found = True
                break
        
        if not optional_found and ("agent" in code.lower() or "Agent" in code):
            warnings.append("建议使用pipeline或MsgHub进行多agent协作")
        
        # 7. 检查是否使用了错误的agent调用方法
        for pattern, message in self.WRONG_PATTERNS:
            if re.search(pattern, code):
                errors.append(message)
        
        # 8. 检查是否正确使用Msg
        if "Msg(" not in code and "Msg\(" not in code:
            if "agent" in code.lower():
                warnings.append("建议使用Msg对象进行消息传递")
        
        # 9. 检查是否正确调用agent（应该使用 await agent(msg) 而不是 agent.run()）
        # 这个检查必须非常严格，因为 agent.run() 不存在会导致 OpenAI API 错误
        if "ReActAgent" in code:
            # 检查是否有错误的调用方式
            if re.search(r"\.run\s*\(", code):
                # 检查是否有正确的调用方式
                if not re.search(r"await\s+\w+\s*\([^)]*\)", code):
                    errors.append("❌ 严重错误：使用了 agent.run(msg)，这个方法不存在！应该使用 await agent(msg)")
                else:
                    # 即使有正确的调用，也警告错误的调用
                    errors.append("❌ 错误：代码中同时使用了 agent.run() 和 await agent()，请移除所有 agent.run() 调用")
            
            # 检查是否有正确的调用模式
            if "await" in code and re.search(r"await\s+\w+\s*\([^)]*\)", code):
                # 如果有 await 调用，确保不是 .run()
                if re.search(r"await\s+\w+\.run\s*\(", code):
                    errors.append("❌ 错误：await agent.run(msg) 是错误的，应该使用 await agent(msg)")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
        }
    
    async def validate_tool_response(self, code: str) -> ToolResponse:
        """返回ToolResponse格式的验证结果"""
        result = self.validate(code)
        
        if result["valid"]:
            message = "代码验证通过"
            if result["warnings"]:
                message += f"\n警告: {'; '.join(result['warnings'])}"
        else:
            message = f"代码验证失败:\n" + "\n".join(result["errors"])
            if result["warnings"]:
                message += f"\n警告: {'; '.join(result['warnings'])}"
        
        return ToolResponse(
            metadata=result,
            content=[TextBlock(type="text", text=message)]
        )


def validate_agentscope_code(code: str) -> bool:
    """快速验证代码是否使用AgentScope
    
    Args:
        code: Python代码字符串
        
    Returns:
        如果代码符合基本要求返回True
    """
    validator = AgentScopeCodeValidator()
    result = validator.validate(code)
    return result["valid"]

