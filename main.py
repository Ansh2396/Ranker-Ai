#!/usr/bin/env python3
"""
CLI wrapper in the workspace root.
Forwards execution to the core project main.py script.
"""

import sys
import os
import subprocess

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    main_py_path = os.path.join(base_dir, "ai-candidate-ranking-system", "main.py")
    
    cmd = [sys.executable, main_py_path] + sys.argv[1:]
    
    try:
        result = subprocess.run(cmd)
        sys.exit(result.returncode)
    except Exception as e:
        print(f"Error executing ranking CLI: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
