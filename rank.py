#!/usr/bin/env python3
"""
Evaluation entrypoint for Redrob Hackathon.
Maps 'python rank.py --candidates ./candidates.jsonl --out ./submission.csv' 
to the core ranking system main runner.
"""

import sys
import os
import subprocess
import argparse

def main():
    parser = argparse.ArgumentParser(description="Redrob Ranker Submission Entrypoint")
    parser.add_argument("--candidates", type=str, required=True, help="Path to candidates pool file")
    parser.add_argument("--out", type=str, required=True, help="Path to output CSV")
    
    # Ignore other arguments if passed
    args, unknown = parser.parse_known_args()
    
    candidates_path = os.path.abspath(args.candidates)
    output_path = os.path.abspath(args.out)
    
    # Get path to main.py
    base_dir = os.path.dirname(os.path.abspath(__file__))
    main_py_path = os.path.join(base_dir, "ai-candidate-ranking-system", "main.py")
    
    cmd = [
        sys.executable,
        main_py_path,
        "--candidates", candidates_path,
        "--output", output_path
    ]
    
    print(f"Running core ranker CLI: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=True)
        sys.exit(result.returncode)
    except subprocess.CalledProcessError as e:
        print(f"Error during ranker execution: {e}", file=sys.stderr)
        sys.exit(e.returncode)
    except Exception as e:
        print(f"Failed to run ranking system: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
