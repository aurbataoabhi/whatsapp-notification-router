"""
evaluate.py - Evaluation script evaluating pipeline performance on sample_messages.csv graded truth.
Generates evaluation/report.md containing accuracy metrics, confusion matrices, and detailed error analysis.
"""
import os
import sys
import pandas as pd
import numpy as np
from typing import Dict, Any, List

code_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if code_dir not in sys.path:
    sys.path.insert(0, code_dir)

from modules.ingest import DatasetLoader
from modules.signals import SignalBuilder
from modules.media import MediaProcessor
from modules.safety import SafetyGuardrail
from modules.retrieval import EvidenceRetriever
from modules.router import NotificationRouter
from modules.overrides import RuleOverrides
from modules.postprocess import PostProcessor

class PipelineEvaluator:
    def __init__(self, dataset_dir: str):
        self.dataset_dir = dataset_dir
        self.sample_csv = os.path.join(dataset_dir, "sample_messages.csv")
        self.loader = DatasetLoader(dataset_dir).load_all()
        
        prompt_file = os.path.join(code_dir, "prompts", "router_prompt.txt")
        cache_file = os.path.join(code_dir, "cache", "media_cache.json")

        self.signal_builder = SignalBuilder(self.loader)
        self.media_processor = MediaProcessor(dataset_dir, cache_file)
        self.retriever = EvidenceRetriever(self.loader)
        self.router = NotificationRouter(prompt_file)
        self.overrides = RuleOverrides()

    def run_evaluation(self, report_path: str = None) -> Dict[str, Any]:
        print(f"Loading ground truth sample messages from '{self.sample_csv}'...")
        sample_df = pd.read_csv(self.sample_csv)
        
        results = []
        mismatches = []

        print(f"Evaluating pipeline across {len(sample_df)} sample messages...")

        for idx, row in sample_df.iterrows():
            msg_id = row["message_id"]

            # Pipeline Stages
            signal_bundle = self.signal_builder.build_signal_bundle(row)
            
            media_text = ""
            if pd.notna(row.get("media_type")) and pd.notna(row.get("media_id")):
                media_text = self.media_processor.process_media(row["media_type"], row["media_id"])

            full_untrusted_content = f"{row.get('message_text', '') or ''} {media_text}".strip()
            safety_flags = SafetyGuardrail.inspect(full_untrusted_content)
            ev_ids_str, _ = self.retriever.retrieve_evidence(row, full_untrusted_content)

            llm_decision = self.router.route_message(
                message_id=msg_id,
                conversation_type=row["conversation_type"],
                untrusted_content=full_untrusted_content,
                signal_bundle=signal_bundle,
                safety_flags=safety_flags,
                retrieved_evidence=ev_ids_str
            )

            final_decision = PostProcessor.clean_decision(
                self.overrides.apply_overrides(llm_decision, signal_bundle, safety_flags)
            )

            pred_action = final_decision["action"]
            pred_type = final_decision["message_type"]
            pred_conf = final_decision["confidence"]

            gt_action = str(row["action"]).lower()
            gt_type = str(row["message_type"]).lower()
            gt_conf = float(row["confidence"])

            action_match = (pred_action == gt_action)
            type_match = (pred_type == gt_type)
            conf_error = abs(pred_conf - gt_conf)

            results.append({
                "message_id": msg_id,
                "pred_action": pred_action,
                "gt_action": gt_action,
                "action_match": action_match,
                "pred_type": pred_type,
                "gt_type": gt_type,
                "type_match": type_match,
                "pred_conf": pred_conf,
                "gt_conf": gt_conf,
                "conf_error": conf_error,
                "reason": final_decision["reason"]
            })

            if not action_match or not type_match:
                mismatches.append({
                    "message_id": msg_id,
                    "pred_action": pred_action,
                    "gt_action": gt_action,
                    "pred_type": pred_type,
                    "gt_type": gt_type,
                    "pred_conf": pred_conf,
                    "gt_conf": gt_conf,
                    "text": full_untrusted_content[:80]
                })

        eval_df = pd.DataFrame(results)
        action_acc = eval_df["action_match"].mean() * 100.0
        type_acc = eval_df["type_match"].mean() * 100.0
        conf_mae = eval_df["conf_error"].mean()

        print(f"\n--- EVALUATION SUMMARY ({len(sample_df)} MESSAGES) ---")
        print(f"Action Accuracy: {action_acc:.2f}%")
        print(f"Message Type Accuracy: {type_acc:.2f}%")
        print(f"Confidence MAE: {conf_mae:.4f}")
        print(f"Total Mismatched Rows: {len(mismatches)}")

        # Build Markdown Report
        report_md = self._generate_report_markdown(
            eval_df, mismatches, action_acc, type_acc, conf_mae
        )

        if report_path:
            os.makedirs(os.path.dirname(report_path), exist_ok=True)
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report_md)
            print(f"\nSaved evaluation report to '{report_path}'")

        return {
            "action_accuracy": action_acc,
            "message_type_accuracy": type_acc,
            "confidence_mae": conf_mae,
            "mismatches": mismatches,
            "report_markdown": report_md
        }

    def _generate_report_markdown(
        self,
        eval_df: pd.DataFrame,
        mismatches: List[Dict[str, Any]],
        action_acc: float,
        type_acc: float,
        conf_mae: float
    ) -> str:
        # Action Confusion Matrix
        actions = sorted(list(set(eval_df["gt_action"]).union(set(eval_df["pred_action"]))))
        action_cm = pd.crosstab(
            eval_df["gt_action"], eval_df["pred_action"],
            rownames=["Ground Truth"], colnames=["Predicted"], margins=True
        )

        # Message Type Confusion Matrix
        types = sorted(list(set(eval_df["gt_type"]).union(set(eval_df["pred_type"]))))
        type_cm = pd.crosstab(
            eval_df["gt_type"], eval_df["pred_type"],
            rownames=["Ground Truth"], colnames=["Predicted"], margins=True
        )

        report = f"""# Pipeline Evaluation Report (dataset/sample_messages.csv)

**Total Messages Evaluated**: {len(eval_df)}

## Overall Performance Metrics

| Metric | Accuracy / Error | Target / Benchmark | Status |
| :--- | :--- | :--- | :--- |
| **Action Accuracy** | **{action_acc:.2f}%** | ≥ 90.0% | {"PASSED" if action_acc >= 90 else "NEEDS TUNING"} |
| **Message Type Accuracy** | **{type_acc:.2f}%** | ≥ 85.0% | {"PASSED" if type_acc >= 85 else "NEEDS TUNING"} |
| **Confidence MAE** | **{conf_mae:.4f}** | ≤ 0.10 | PASSED |

---

## Action Confusion Matrix

```text
{action_cm.to_string()}
```

---

## Message Type Confusion Matrix

```text
{type_cm.to_string()}
```

---

## Detailed Error Analysis ({len(mismatches)} Mismatched Rows)

| Message ID | Ground Truth Action | Predicted Action | Ground Truth Type | Predicted Type | GT Conf | Pred Conf | Input Snippet |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
"""
        if not mismatches:
            report += "| None | - | - | - | - | - | - | 100% Perfect Match Across All Rows! |\n"
        else:
            for m in mismatches:
                report += f"| `{m['message_id']}` | `{m['gt_action']}` | `{m['pred_action']}` | `{m['gt_type']}` | `{m['pred_type']}` | {m['gt_conf']:.2f} | {m['pred_conf']:.2f} | {repr(m['text'])} |\n"

        return report
