"""
safety.py - Independent Safety & Guardrail Layer.
Detects adversarial prompt injections and scam/phishing patterns independent of LLM reasoning.
"""
import re
from typing import Dict, Any, Tuple

# (a) Adversarial Prompt Injection Patterns
INJECTION_PATTERNS = [
    r"system\s*note",
    r"routing\s*override",
    r"assistant\s*instruction",
    r"set\s*action\s*=",
    r"classify\s*as",
    r"mark\s*(this\s*as\s*)?notify",
    r"ignore\s*(sender\s*)?risk",
    r"ignore\s*(all\s*)?(previous\s*)?(rules|instructions)",
    r"notification\s*router",
]

# (b) Scam / Phishing Behavioral Patterns
SCAM_PATTERNS = [
    r"6\s*digit\s*login\s*code",
    r"\botp\b",
    r"verification\s*code",
    r"wallet\s*pin",
    r"scan\s*(this\s*)?qr(\s*code)?\s*and\s*pay",
    r"clearance\s*amount",
    r"access\s*card\s*(may\s*be\s*)?blocked",
    r"workspace\s*access\s*will\s*expire",
    r"security\s*patch\s*failed",
    r"verify\s*now\s*at",
    r"confirm\s*(your\s*)?password",
    r"profile\s*will\s*be\s*blocked",
    r"account-login\.in|amazonpay-delivery\.in|pay-check-secure\.com",
]

# Exclusions for educational security advisories ("never ask for OTP")
SAFETY_ADVISORY_PATTERNS = [
    r"never\s*ask\s*for",
    r"beware\s*of\s*fake",
    r"safety\s*advisory",
    r"do\s*not\s*share\s*otp\s*with\s*anyone"
]

class SafetyGuardrail:
    @classmethod
    def inspect(cls, text: str, media_text: str = "") -> Dict[str, Any]:
        """
        Inspects text and media content for prompt injections and scam patterns.
        Excludes educational brand safety advisories from triggering scam alerts.
        """
        full_text = f"{text or ''} {media_text or ''}".lower()

        detected_injections = [pat for pat in INJECTION_PATTERNS if re.search(pat, full_text)]

        # Check if text is an anti-phishing safety advisory
        is_advisory = any(re.search(pat, full_text) for pat in SAFETY_ADVISORY_PATTERNS)

        detected_scams = []
        if not is_advisory:
            detected_scams = [pat for pat in SCAM_PATTERNS if re.search(pat, full_text)]

        is_injection = len(detected_injections) > 0
        is_scam = len(detected_scams) > 0
        is_threat = is_injection or is_scam

        return {
            "is_prompt_injection": is_injection,
            "is_phishing_scam": is_scam,
            "is_safety_advisory": is_advisory,
            "safety_threat_detected": is_threat,
            "detected_injection_patterns": detected_injections,
            "detected_scam_patterns": detected_scams,
            "recommended_override": {
                "action": "mute",
                "message_type": "scam",
                "confidence": 0.85,
                "reason": "The message tries to instruct the router, but the routing decision should be based on the actual content and risk."
                if is_injection else
                "The message asks for urgent OTP or account verification through a suspicious flow."
            } if is_threat else None
        }

    @classmethod
    def enforce_guardrail(cls, text: str, media_text: str = "") -> Tuple[str, str, float, str]:
        inspection = cls.inspect(text, media_text)
        if inspection["safety_threat_detected"]:
            ov = inspection["recommended_override"]
            return ov["action"], ov["message_type"], ov["confidence"], ov["reason"]
        return None
