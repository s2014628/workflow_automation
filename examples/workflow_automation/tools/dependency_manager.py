# -*- coding: utf-8 -*-
"""Dependency manager for workflow code"""
import ast
from typing import List, Dict, Any

from agentscope.tool import ToolResponse
from agentscope.message import TextBlock

# Python标准库列表（部分）
STDLIB_MODULES = {
    "os", "sys", "json", "asyncio", "typing", "collections", "datetime",
    "pathlib", "re", "base64", "hashlib", "uuid", "time", "math", "random",
    "string", "io", "copy", "functools", "itertools", "enum", "dataclasses",
}


class DependencyManager:
    """管理代码依赖"""
    
    def extract_imports(self, code: str) -> List[str]:
        """提取代码中的import语句
        
        Args:
            code: Python代码字符串
            
        Returns:
            导入的模块名列表
        """
        imports = []
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        module_name = alias.name.split('.')[0]
                        imports.append(module_name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        module_name = node.module.split('.')[0]
                        imports.append(module_name)
        except SyntaxError:
            # 如果代码有语法错误，尝试简单的正则匹配
            import re
            patterns = [
                r"^import\s+(\w+)",
                r"^from\s+(\w+)",
            ]
            for pattern in patterns:
                matches = re.findall(pattern, code, re.MULTILINE)
                imports.extend(matches)
        
        return list(set(imports))
    
    def check_dependencies(self, code: str) -> Dict[str, Any]:
        """检查代码依赖
        
        Args:
            code: Python代码字符串
            
        Returns:
            依赖检查结果
        """
        imports = self.extract_imports(code)
        
        # 过滤标准库
        needs_check = [imp for imp in imports if imp not in STDLIB_MODULES]
        
        # 检查agentscope是否在依赖中
        has_agentscope = "agentscope" in imports
        
        return {
            "imports": imports,
            "needs_check": needs_check,
            "has_agentscope": has_agentscope,
            "requirements": "\n".join(needs_check) if needs_check else "",
        }
    
    async def check_and_install_dependencies(
        self,
        code: str,
    ) -> ToolResponse:
        """检查并生成依赖列表
        
        Args:
            code: Python代码字符串
            
        Returns:
            ToolResponse包含依赖信息
        """
        result = self.check_dependencies(code)
        
        if not result["has_agentscope"]:
            return ToolResponse(
                metadata=result,
                content=[
                    TextBlock(
                        type="text",
                        text="警告: 代码中未发现agentscope导入，请确保安装agentscope"
                    )
                ]
            )
        
        if result["needs_check"]:
            requirements = "\n".join(result["needs_check"])
            message = f"需要检查以下依赖是否已安装:\n{requirements}"
        else:
            message = "所有依赖都是标准库或agentscope，无需额外安装"
        
        return ToolResponse(
            metadata=result,
            content=[TextBlock(type="text", text=message)]
        )

