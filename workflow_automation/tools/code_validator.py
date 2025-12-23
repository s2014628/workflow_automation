# -*- coding: utf-8 -*-
"""
Code validation tools for AgentScope workflow generation.
"""
import ast
import re
from typing import Dict, List


class AgentScopeCodeValidator:
    """验证代码是否正确使用AgentScope API"""
    
    # 基础必需的导入（总是需要）
    REQUIRED_IMPORTS = [
        "from agentscope.agent import",
        "from agentscope.model import",
    ]
    
    # 条件必需的导入（如果代码中使用了相关类，则需要）
    CONDITIONAL_IMPORTS = {
        "from agentscope.message import": [r"Msg\s*\(", "MsgHub", "TextBlock", "ToolUseBlock"],
        "from agentscope.pipeline import": ["MsgHub", "sequential_pipeline", "fanout_pipeline"],
        "from agentscope.tool import": ["Toolkit", "ToolResponse"],
    }
    
    RECOMMENDED_IMPORTS = [
        "from agentscope.pipeline import",
        "from agentscope.tool import",
        "from agentscope.memory import",
    ]
    
    REQUIRED_PATTERNS = [
        (r"ReActAgent\s*\(", "必须使用ReActAgent或其他Agent类"),
        (r"Msg\s*\(", "必须使用Msg类创建消息"),
        (r"async def", "必须使用async函数"),
        (r"await.*\(.*\)", "必须使用await调用异步函数"),
    ]
    
    DANGEROUS_PATTERNS = [
        (r"eval\s*\(", "eval()函数存在安全风险"),
        (r"exec\s*\(", "exec()函数存在安全风险"),
        (r"__import__\s*\(", "__import__()存在安全风险"),
        (r"subprocess\.[^.]*\([^)]*shell\s*=\s*True", "shell=True存在安全风险"),
        (r"os\.system\s*\(", "os.system()存在安全风险"),
    ]
    
    def validate(self, code: str) -> Dict[str, any]:
        """验证代码
        
        Args:
            code: 要验证的Python代码字符串
            
        Returns:
            包含验证结果的字典：
            - valid: 是否通过验证
            - errors: 错误列表
            - warnings: 警告列表
            - suggestions: 建议列表
        """
        errors: List[str] = []
        warnings: List[str] = []
        suggestions: List[str] = []
        
        # 1. 检查必要的imports
        missing_imports = []
        for imp in self.REQUIRED_IMPORTS:
            if imp not in code:
                missing_imports.append(imp)
        
        # 检查条件必需的导入（如果代码中使用了相关类，则需要导入）
        for imp, patterns in self.CONDITIONAL_IMPORTS.items():
            # 检查代码中是否使用了这些模式
            uses_pattern = any(re.search(pattern, code) for pattern in patterns)
            if uses_pattern and imp not in code:
                missing_imports.append(imp)
        
        if missing_imports:
            errors.append(f"缺少必要的导入: {', '.join(missing_imports)}")
        
        # 检查推荐的imports
        missing_recommended = []
        for imp in self.RECOMMENDED_IMPORTS:
            if imp not in code:
                missing_recommended.append(imp)
        
        if missing_recommended:
            suggestions.append(
                f"建议添加以下导入: {', '.join(missing_recommended)}"
            )
        
        # 2. 语法检查
        try:
            ast.parse(code)
        except SyntaxError as e:
            errors.append(f"语法错误 (行{e.lineno}): {e.msg}")
        
        # 3. 检查AgentScope模式
        for pattern, message in self.REQUIRED_PATTERNS:
            if not re.search(pattern, code):
                warnings.append(message)
        
        # 4. 检查安全性
        for pattern, message in self.DANGEROUS_PATTERNS:
            if re.search(pattern, code):
                warnings.append(f"安全性警告: {message}")
        
        # 5. 检查pipeline使用
        if "sequential_pipeline" in code or "fanout_pipeline" in code:
            if "MsgHub" not in code:
                suggestions.append(
                    "使用pipeline时建议使用MsgHub管理多agent通信"
                )
        
        # 6. 检查异步使用
        if "ReActAgent" in code or "AgentBase" in code:
            if "async def" not in code:
                warnings.append("创建Agent的函数应该是async函数")
            if "await" not in code:
                warnings.append("调用Agent应该使用await")
        
        # 7. 检查可执行入口点
        if "__name__" not in code or "__main__" not in code:
            errors.append("代码必须包含可执行入口点: if __name__ == '__main__':")
        
        # 8. 检查是否有启动方式（asyncio.run 或 web服务）
        has_async_run = "asyncio.run" in code
        has_web_service = any(x in code for x in ["gradio", "streamlit", "flask", "FastAPI", ".launch("])
        if not has_async_run and not has_web_service:
            warnings.append("建议添加启动方式: asyncio.run(main()) 或 Web服务接口")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "suggestions": suggestions,
        }
    
    def extract_imports(self, code: str) -> List[str]:
        """提取代码中的import语句"""
        imports = []
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name.split('.')[0])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module.split('.')[0])
        except SyntaxError:
            pass
        return list(set(imports))

