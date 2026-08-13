"""
evaluate.py - Standalone evaluation runner.
Executes the full pipeline over dataset/sample_messages.csv and exports evaluation/report.md.
"""
import os
import sys

# Add code directory to path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from modules.evaluate import PipelineEvaluator

def main():
    repo_root = os.path.dirname(current_dir)
    dataset_dir = os.path.join(repo_root, "dataset")
    report_path = os.path.join(current_dir, "evaluation", "report.md")

    evaluator = PipelineEvaluator(dataset_dir)
    evaluator.run_evaluation(report_path=report_path)

if __name__ == "__main__":
    main()
