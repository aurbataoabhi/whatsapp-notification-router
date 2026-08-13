"""
main.py - Main Pipeline Orchestrator for Hackerrank Orchestrate August 26 Challenge.
Executes end-to-end processing over dataset/messages.csv and exports dataset/output.csv.

Usage:
  python code/main.py [--limit N] [--output output.csv] [--all]
"""
import os
import sys
import json
import argparse
import pandas as pd

# Add current directory to python path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from modules.ingest import DatasetLoader
from modules.signals import SignalBuilder
from modules.media import MediaProcessor
from modules.safety import SafetyGuardrail
from modules.retrieval import EvidenceRetriever
from modules.router import NotificationRouter
from modules.overrides import RuleOverrides
from modules.postprocess import PostProcessor

def run_pipeline(dataset_dir: str, limit: int = None, output_csv: str = None, process_all: bool = False) -> pd.DataFrame:
    """
    Executes the 8-stage notification routing pipeline over dataset/messages.csv.
    """
    code_dir = current_dir
    prompt_file = os.path.join(code_dir, "prompts", "router_prompt.txt")
    cache_file = os.path.join(code_dir, "cache", "media_cache.json")

    # Stage 1: Load Dataset
    print(f"[Stage 1] Loading dataset from '{dataset_dir}'...")
    loader = DatasetLoader(dataset_dir).load_all()

    # Stage 2: Initialize Modules
    print("[Stage 2] Initializing SignalBuilder, MediaProcessor, SafetyGuardrail, Retriever, Router, Overrides...")
    signal_builder = SignalBuilder(loader)
    media_processor = MediaProcessor(dataset_dir, cache_file)
    retriever = EvidenceRetriever(loader)
    router = NotificationRouter(prompt_file)
    overrides = RuleOverrides()

    messages_df = loader.messages

    if process_all or limit is None or limit <= 0 or limit >= len(messages_df):
        target_rows = messages_df
    else:
        # Default to 15 hand-picked messages if specified limit=15
        target_ids = [
            "sample_msg_041", "sample_msg_042", "msg_023", "sample_msg_015", "msg_040",
            "msg_091", "msg_048", "msg_109", "msg_110", "msg_005",
            "msg_060", "sample_msg_003", "sample_msg_001", "sample_msg_013", "sample_msg_049"
        ]
        sample_df_path = os.path.join(dataset_dir, "sample_messages.csv")
        sample_df = pd.read_csv(sample_df_path) if os.path.exists(sample_df_path) else None
        
        rows_to_concat = []
        for msg_id in target_ids[:limit]:
            m_match = messages_df[messages_df["message_id"] == msg_id]
            if len(m_match) > 0:
                rows_to_concat.append(m_match.iloc[0])
            elif sample_df is not None:
                s_match = sample_df[sample_df["message_id"] == msg_id]
                if len(s_match) > 0:
                    rows_to_concat.append(s_match.iloc[0])
        target_rows = pd.DataFrame(rows_to_concat)

    processed_decisions = []
    print(f"\n[Stage 3-7] Processing {len(target_rows)} messages through full pipeline...\n")

    for i, (_, row) in enumerate(target_rows.iterrows()):
        msg_id = row["message_id"]

        # Stage 2: Signal Bundle
        signal_bundle = signal_builder.build_signal_bundle(row)

        # Stage 3: Media Extraction
        media_text = ""
        if pd.notna(row.get("media_type")) and pd.notna(row.get("media_id")):
            media_text = media_processor.process_media(row["media_type"], row["media_id"])

        full_untrusted_content = f"{row.get('message_text', '') or ''} {media_text}".strip()

        # Stage 4: Pre-LLM Safety Inspection
        safety_flags = SafetyGuardrail.inspect(full_untrusted_content)

        # Stage 5: Historical Evidence Retrieval
        ev_ids_str, _ = retriever.retrieve_evidence(row, full_untrusted_content)

        # Stage 6: Router Inference
        llm_decision = router.route_message(
            message_id=msg_id,
            conversation_type=row["conversation_type"],
            untrusted_content=full_untrusted_content,
            signal_bundle=signal_bundle,
            safety_flags=safety_flags,
            retrieved_evidence=ev_ids_str
        )

        # Stage 7: Rule Overrides
        final_decision = overrides.apply_overrides(llm_decision, signal_bundle, safety_flags)
        processed_decisions.append(final_decision)

    # Stage 8: Postprocessing
    print("[Stage 8] Postprocessing and formatting decisions...")
    df_result = PostProcessor.to_dataframe(processed_decisions)

    if output_csv:
        PostProcessor.export_csv(processed_decisions, output_csv)
        print(f"Exported pipeline predictions for {len(df_result)} messages to '{output_csv}'")

    return df_result

def main():
    parser = argparse.ArgumentParser(description="Notification Router End-to-End Execution")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit on number of messages")
    parser.add_argument("--output", type=str, default=None, help="Optional output CSV path")
    parser.add_argument("--all", action="store_true", help="Process all 110 messages in messages.csv")
    args = parser.parse_args()

    repo_root = os.path.dirname(current_dir)
    dataset_dir = os.path.join(repo_root, "dataset")
    output_path = args.output or os.path.join(dataset_dir, "output.csv")

    df_out = run_pipeline(dataset_dir, limit=args.limit, output_csv=output_path, process_all=True)

    print("\n=========================================================================================")
    print(f"PIPELINE RUN COMPLETE: {len(df_out)} MESSAGES PROCESSED -> {output_path}")
    print("=========================================================================================\n")

if __name__ == "__main__":
    main()
