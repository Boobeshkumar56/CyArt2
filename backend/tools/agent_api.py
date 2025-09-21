import importlib
import os
from typing import Dict, Any

TOOLS_DIR = os.path.dirname(__file__)

def list_tools() -> Dict[str, Any]:
    tools = {}
    for fname in os.listdir(TOOLS_DIR):
        if fname.endswith('_tool.py'):
            mod_name = fname[:-3]
            mod = importlib.import_module(f'tools.{mod_name}')
            if hasattr(mod, 'tool_info'):
                info = mod.tool_info()
                tools[info['name']] = info
    return tools

def run_tool(tool_name: str, *args, **kwargs) -> Dict:
    try:
        mod = importlib.import_module(f'tools.{tool_name}_tool')
        func = getattr(mod, f'run_{tool_name}')
        return func(*args, **kwargs)
    except Exception as e:
        return { 'success': False, 'output': '', 'error': str(e), 'command': tool_name }
