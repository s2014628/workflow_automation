# -*- coding: utf-8 -*-
"""
Dependency management for generated workflow code.
"""
import importlib
from typing import List, Dict
from agentscope.tool import ToolResponse
from agentscope.message import TextBlock
try:
    from .code_validator import AgentScopeCodeValidator
except ImportError:
    from tools.code_validator import AgentScopeCodeValidator


class DependencyManager:
    """管理代码依赖"""
    
    # Python标准库，不需要安装
    STD_LIBRARY = {
        "os", "sys", "json", "asyncio", "typing", "datetime", "time",
        "pathlib", "collections", "dataclasses", "abc", "enum", "functools",
        "itertools", "copy", "pickle", "base64", "hashlib", "uuid",
        "random", "math", "re", "string", "io", "tempfile", "shutil",
    }
    
    def __init__(self):
        self.validator = AgentScopeCodeValidator()
    
    def extract_imports(self, code: str) -> List[str]:
        """提取代码中的import语句"""
        return self.validator.extract_imports(code)
    
    async def check_dependencies(
        self,
        code: str,
        required_packages: List[str] = None,
    ) -> ToolResponse:
        """检查代码依赖
        
        Args:
            code: Python代码字符串
            required_packages: 额外需要的包列表
            
        Returns:
            ToolResponse包含依赖检查结果
        """
        imports = self.extract_imports(code)
        
        # 过滤标准库
        needs_check = [
            imp for imp in imports 
            if imp not in self.STD_LIBRARY and not imp.startswith("_")
        ]
        
        if required_packages:
            needs_check.extend(required_packages)
        
        # 去重
        needs_check = list(set(needs_check))
        
        # 检查是否已安装
        missing = []
        installed = []
        
        for pkg in needs_check:
            try:
                importlib.import_module(pkg)
                installed.append(pkg)
            except ImportError:
                missing.append(pkg)
        
        result_text = ""
        if installed:
            result_text += f"已安装的包: {', '.join(installed)}\n"
        
        if missing:
            result_text += f"缺失的包: {', '.join(missing)}\n"
            requirements = "\n".join(missing)
            result_text += f"\n需要安装，可以运行: pip install {' '.join(missing)}"
        else:
            result_text += "所有依赖已满足 ✓"
        
        return ToolResponse(
            metadata={
                "needs_install": len(missing) > 0,
                "missing_packages": missing,
                "installed_packages": installed,
                "requirements": "\n".join(missing) if missing else "",
            },
            content=[TextBlock(type="text", text=result_text)]
        )

