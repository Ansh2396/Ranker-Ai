#!/usr/bin/env python3
"""
Streamlit dashboard wrapper in the workspace root.
Forwards execution to the core project app.py script.
"""

import sys
import os
import subprocess

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    app_py_path = os.path.join(base_dir, "ai-candidate-ranking-system", "app.py")
    
    cmd = [sys.executable, "-m", "streamlit", "run", app_py_path] + sys.argv[1:]
    
    try:
        result = subprocess.run(cmd)
        sys.exit(result.returncode)
    except Exception as e:
        print(f"Error launching Streamlit dashboard: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
