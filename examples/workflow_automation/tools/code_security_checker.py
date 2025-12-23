# -*- coding: utf-8 -*-
"""Code security checker"""
import re
from typing import Dict, List

DANGEROUS_PATTERNS = [
    (r"eval\s*\(", "eval()函数可能执行任意代码"),
    (r"exec\s*\(", "exec()函数可能执行任意代码"),
    (r"__import__\s*\(", "__import__()可能导入危险模块"),
    (r"subprocess\.", "subprocess可能执行系统命令"),
    (r"os\.system", "os.system可能执行系统命令"),
]

def check_code_security(code: str) -> Dict[str, any]:
    """检查代码安全性
    
    Args:
        code: 要检查的Python代码
        
    Returns:
        包含安全检查结果的字典
    """
    warnings = []
    
    for pattern, description in DANGEROUS_PATTERNS:
        matches = re.findall(pattern, code)
        if matches:
            warnings.append(f"{description} (发现: {len(matches)}处)")
    
    return {
        "safe": len(warnings) == 0,
        "warnings": warnings,
    }

