import subprocess
from typing import Dict

def run_ps(options: str = "aux") -> Dict:
    cmd = f"ps {options}".strip()
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=15)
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
        "name": "ps",
        "description": "Process listing. Usage: run_ps(options)",
        "example": "run_ps('aux')"
    }
