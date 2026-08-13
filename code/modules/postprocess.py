"""
postprocess.py - Output formatting, confidence rounding, and CSV export.
"""
import pandas as pd
from typing import Dict, Any, List

REQUIRED_COLUMNS = ["message_id", "action", "message_type", "reason", "confidence", "evidence_message_ids"]

class PostProcessor:
    @staticmethod
    def clean_decision(decision: Dict[str, Any]) -> Dict[str, Any]:
        """
        Cleans and formats a decision dictionary to strictly comply with output.csv schema.
        """
        out = {}
        out["message_id"] = str(decision.get("message_id", ""))
        out["action"] = str(decision.get("action", "digest")).lower()
        out["message_type"] = str(decision.get("message_type", "unknown")).lower()
        
        reason = str(decision.get("reason", "")).strip()
        if not reason.endswith("."):
            reason += "."
        out["reason"] = reason

        try:
            conf = float(decision.get("confidence", 0.85))
            conf = min(max(conf, 0.0), 1.0)
            out["confidence"] = round(conf, 2)
        except (ValueError, TypeError):
            out["confidence"] = 0.85

        ev_ids = str(decision.get("evidence_message_ids", "none")).strip()
        out["evidence_message_ids"] = ev_ids if ev_ids and ev_ids != "nan" else "none"

        return out

    @staticmethod
    def to_dataframe(decisions: List[Dict[str, Any]]) -> pd.DataFrame:
        cleaned = [PostProcessor.clean_decision(d) for d in decisions]
        df = pd.DataFrame(cleaned)
        # Ensure exact column order
        return df[REQUIRED_COLUMNS]

    @staticmethod
    def export_csv(decisions: List[Dict[str, Any]], output_path: str):
        df = PostProcessor.to_dataframe(decisions)
        df.to_csv(output_path, index=False)
        print(f"Exported {len(df)} decisions to {output_path}")
