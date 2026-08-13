"""
signals.py - Feature engineering and signal extraction module.
Joins incoming messages with user, group, business, history, and event tables.
"""
import re
import pandas as pd
from typing import Dict, Any, Optional

class SignalBuilder:
    def __init__(self, loader):
        self.loader = loader

    def build_signal_bundle(self, message_row: pd.Series) -> Dict[str, Any]:
        user_id = message_row["user_id"]
        conv_type = message_row["conversation_type"]
        group_id = message_row.get("group_id")
        business_id = message_row.get("business_id")
        sender_user_id = message_row.get("sender_user_id")
        msg_text = str(message_row.get("message_text", "")) if pd.notna(message_row.get("message_text")) else ""

        # 1. Recipient Behavior Signals
        recipient_behavior = self._extract_recipient_behavior(user_id, message_row.get("created_at"))

        # 2. Sender / Business Trust Signals
        sender_business_trust = self._extract_sender_trust(user_id, business_id, sender_user_id)

        # 3. Group Context Signals
        group_context = self._extract_group_context(user_id, group_id, sender_user_id, msg_text)

        # 4. Content / Heuristic Flags
        content_flags = self._extract_content_flags(msg_text)

        return {
            "recipient_behavior": recipient_behavior,
            "sender_business_trust": sender_business_trust,
            "group_context": group_context,
            "content_flags": content_flags
        }

    def _extract_recipient_behavior(self, user_id: str, created_at: Any) -> Dict[str, Any]:
        user_row = self.loader.users[self.loader.users["user_id"] == user_id]
        if len(user_row) == 0:
            return {}
        u = user_row.iloc[0]

        dnd_start = u.get("dnd_start_time", "22:00")
        dnd_end = u.get("dnd_end_time", "07:00")
        
        is_dnd = False
        if pd.notna(created_at):
            try:
                msg_time = pd.to_datetime(created_at).time()
                t_start = pd.to_datetime(dnd_start).time()
                t_end = pd.to_datetime(dnd_end).time()
                if t_start > t_end:  # Overnight DND window (e.g. 23:00 to 07:00)
                    is_dnd = (msg_time >= t_start) or (msg_time <= t_end)
                else:
                    is_dnd = t_start <= msg_time <= t_end
            except Exception:
                is_dnd = False

        return {
            "dnd_window": f"{dnd_start}-{dnd_end}",
            "is_dnd_active": is_dnd,
            "user_messages_opened_30d": int(u.get("user_messages_opened_30d", 0)),
            "user_messages_replied_30d": int(u.get("user_messages_replied_30d", 0)),
            "user_notifications_dismissed_30d": int(u.get("user_notifications_dismissed_30d", 0)),
            "user_messages_reported_30d": int(u.get("user_messages_reported_30d", 0))
        }

    def _extract_sender_trust(self, user_id: str, business_id: Optional[str], sender_user_id: Optional[str]) -> Dict[str, Any]:
        res = {}
        if pd.notna(business_id):
            biz_row = self.loader.business_accounts[self.loader.business_accounts["business_id"] == business_id]
            if len(biz_row) > 0:
                b = biz_row.iloc[0]
                res["business_display_name"] = b.get("display_name")
                res["category"] = b.get("category")
                res["verified"] = bool(b.get("verified", False))
                res["official_domain"] = b.get("official_domain")
                res["domain_used_by_sender"] = b.get("domain_used_by_sender")
                res["domain_match"] = bool(b.get("official_domain") == b.get("domain_used_by_sender"))
                res["account_age_days"] = int(b.get("account_age_days", 0))
                res["domain_age_days"] = int(b.get("domain_age_days", 0))
                res["user_reports_30d"] = int(b.get("user_reports_30d", 0))

            hist_row = self.loader.user_business_history[
                (self.loader.user_business_history["user_id"] == user_id) &
                (self.loader.user_business_history["business_id"] == business_id)
            ]
            if len(hist_row) > 0:
                h = hist_row.iloc[0]
                res["why_user_knows_account"] = h.get("why_user_knows_account")
                res["allows_promotions"] = bool(h.get("allows_promotions", True))
                res["activity_count_180d"] = int(h.get("activity_count_180d", 0))
                res["user_biz_opened_30d"] = int(h.get("user_messages_opened_30d", 0))
                res["user_biz_dismissed_30d"] = int(h.get("user_notifications_dismissed_30d", 0))
                res["user_biz_replied_30d"] = int(h.get("user_messages_replied_30d", 0))

        return res

    def _extract_group_context(self, user_id: str, group_id: Optional[str], sender_user_id: Optional[str], text: str) -> Dict[str, Any]:
        if not pd.notna(group_id):
            return {}

        res = {}
        grp_row = self.loader.groups[self.loader.groups["group_id"] == group_id]
        if len(grp_row) > 0:
            g = grp_row.iloc[0]
            res["group_name"] = g.get("group_name")
            res["group_type"] = g.get("group_type")
            res["member_count"] = int(g.get("member_count", 0))
            res["admin_count"] = int(g.get("admin_count", 0))

        mem_row = self.loader.group_members[
            (self.loader.group_members["group_id"] == group_id) &
            (self.loader.group_members["user_id"] == user_id)
        ]
        if len(mem_row) > 0:
            m = mem_row.iloc[0]
            res["recipient_role"] = m.get("role")
            res["group_muted_by_user"] = bool(m.get("group_muted_by_user", False))
            res["recipient_messages_sent_30d"] = int(m.get("messages_sent_30d", 0))
            res["recipient_messages_read_30d"] = int(m.get("messages_read_30d", 0))

        if pd.notna(sender_user_id):
            sender_mem = self.loader.group_members[
                (self.loader.group_members["group_id"] == group_id) &
                (self.loader.group_members["user_id"] == sender_user_id)
            ]
            if len(sender_mem) > 0:
                res["sender_role"] = sender_mem.iloc[0].get("role")
                res["is_sender_group_admin"] = bool(sender_mem.iloc[0].get("role") == "admin")

        res["is_user_directly_mentioned"] = bool(f"@{user_id}" in text)
        return res

    def _extract_content_flags(self, text: str) -> Dict[str, Any]:
        text_lower = text.lower()

        has_url = bool(re.search(r"https?://|\bwww\.\b|\.com\b|\.in\b", text_lower))
        has_otp = bool(re.search(r"\botp\b|\blogin code\b|\bverification code\b|\bpin\b", text_lower))
        
        # Explicit financial payment wording (cards, bills, QR, due dates)
        has_payment = bool(re.search(r"\b(card payment|credit card|clearance amount|bill due|pay before|scan qr|payment update|amount due|pay now)\b", text_lower))
        
        fwd_match = re.search(r"fwd\s*(\d+)", text_lower)
        fwd_count = int(fwd_match.group(1)) if fwd_match else (1 if "forwarded" in text_lower or "fwd as received" in text_lower else 0)

        lang = "english"
        if re.search(r"[\u0900-\u097F]", text):
            lang = "hindi"

        return {
            "has_url": has_url,
            "has_otp_wording": has_otp,
            "has_payment_qr_wording": has_payment,
            "forwarded_count": fwd_count,
            "detected_language": lang
        }
