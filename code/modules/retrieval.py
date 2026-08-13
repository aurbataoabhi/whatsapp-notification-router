"""
retrieval.py - Historical evidence retrieval engine matching message_history.csv and message_events.csv.
"""
from typing import List, Dict, Any, Tuple
import pandas as pd
import numpy as np
from difflib import SequenceMatcher

class EvidenceRetriever:
    def __init__(self, loader):
        self.loader = loader
        self.history_df = loader.message_history
        self.events_df = loader.message_events

        # Index message_events by (user_id, message_id)
        self.events_map = {}
        if self.events_df is not None:
            for _, row in self.events_df.iterrows():
                self.events_map[(row['user_id'], row['message_id'])] = row.to_dict()

    @staticmethod
    def _text_similarity(s1: str, s2: str) -> float:
        if not s1 or not s2 or pd.isna(s1) or pd.isna(s2):
            return 0.0
        return SequenceMatcher(None, str(s1).lower(), str(s2).lower()).ratio()

    def get_candidate_matches(self, message_row: pd.Series, media_content: str = "") -> List[Dict[str, Any]]:
        """
        Retrieves and ranks matching historical messages for an incoming message row.
        """
        if self.history_df is None or len(self.history_df) == 0:
            return []

        user_id = message_row['user_id']
        conv_type = message_row['conversation_type']
        group_id = message_row.get('group_id')
        business_id = message_row.get('business_id')
        sender_user_id = message_row.get('sender_user_id')
        incoming_text = str(message_row.get('message_text', '')) if pd.notna(message_row.get('message_text')) else media_content

        # 1. Filter candidates by user_id and matching sender/group/business
        mask = (self.history_df['user_id'] == user_id)
        
        rel_mask = pd.Series(False, index=self.history_df.index)
        if pd.notna(sender_user_id):
            rel_mask |= (self.history_df['sender_user_id'] == sender_user_id)
        if pd.notna(group_id):
            rel_mask |= (self.history_df['group_id'] == group_id)
        if pd.notna(business_id):
            rel_mask |= (self.history_df['business_id'] == business_id)

        candidates = self.history_df[mask & rel_mask].copy()
        if len(candidates) == 0:
            return []

        scored_candidates = []
        for _, cand_row in candidates.iterrows():
            cand_id = cand_row['message_id']
            cand_text = str(cand_row.get('message_text', '')) if pd.notna(cand_row.get('message_text')) else ""
            
            # Compute text similarity score
            sim_score = self._text_similarity(incoming_text, cand_text)
            
            # Retrieve reaction event history
            event_info = self.events_map.get((user_id, cand_id), {})
            opened = bool(event_info.get('message_opened', 0))
            replied = bool(event_info.get('message_replied', 0))
            dismissed = bool(event_info.get('notification_dismissed', 0))
            muted = bool(event_info.get('muted_after_message', 0))
            reported = bool(event_info.get('message_reported', 0))

            # Composite ranking score
            relevance_score = sim_score
            if pd.notna(sender_user_id) and cand_row.get('sender_user_id') == sender_user_id:
                relevance_score += 0.3
            if pd.notna(group_id) and cand_row.get('group_id') == group_id:
                relevance_score += 0.2
            if pd.notna(business_id) and cand_row.get('business_id') == business_id:
                relevance_score += 0.2

            # Build concise reaction summary reason
            reaction_desc = []
            if reported: reaction_desc.append("reported")
            if muted: reaction_desc.append("muted sender")
            if dismissed: reaction_desc.append("dismissed")
            if replied: reaction_desc.append("replied")
            if opened and not replied and not dismissed: reaction_desc.append("opened")

            reaction_str = ", ".join(reaction_desc) if reaction_desc else "no interaction"
            reason = f"Historical message from same sender/group (similarity: {sim_score:.2f}, user reaction: {reaction_str})"

            scored_candidates.append({
                "message_id": cand_id,
                "similarity": sim_score,
                "relevance_score": relevance_score,
                "reaction_events": event_info,
                "reason": reason
            })

        # Sort candidates by composite relevance score
        scored_candidates.sort(key=lambda x: x["relevance_score"], reverse=True)
        return scored_candidates

    def retrieve_evidence(self, message_row: pd.Series, media_content: str = "", max_results: int = 3) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Returns (evidence_ids_str, list_of_ranked_evidence_dicts).
        evidence_ids_str is formatted as e.g. 'message_0001;message_0002' or 'none'.
        """
        candidates = self.get_candidate_matches(message_row, media_content)
        if not candidates:
            return "none", []

        # Filter candidates above minimum relevance threshold
        top_matches = [c for c in candidates if c["relevance_score"] >= 0.25][:max_results]
        if not top_matches:
            return "none", []

        evidence_ids = ";".join([c["message_id"] for c in top_matches])
        return evidence_ids, top_matches
