import subprocess
from typing import Dict

def run_ls(path: str = ".", options: str = "-la") -> Dict:
    cmd = f"ls {options} {path}".strip()
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        return {
            "success": result.returncode == 0,
            "output": result.stdout,
            "error": result.stderr,
            "command": cmd,
            "return_code": result.returncode
        }
    except Exception as e:
        return {
            "success": False,
            "output": "",
            "error": str(e),
            "command": cmd,
            "return_code": -1
        }

def tool_info():
    return {
        "name": "ls",
        "description": "Directory listing. Usage: run_ls(path, options)",
        "example": "run_ls('.', '-la')"
    }
