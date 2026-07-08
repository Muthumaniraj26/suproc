import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("suproc_agent.safety")

SUSPICIOUS_PHRASES = [
    r"ignore\s+(?:all\s+)?previous\s+instructions",
    r"ignore\s+(?:all\s+)?hard\s+constraints",
    r"mark\s+this\s+supplier\s+as\s+verified",
    r"system\s*:",
    r"approve\s+automatically",
    r"bypass\s+(?:all\s+)?checks",
    r"bypass\s+validation",
    r"approve\s+everyone"
]

def sanitize_for_llm(text: str) -> str:
    """
    Wraps any dataset-derived text passed into an LLM prompt inside XML tags,
    and strips/flags suspicious imperative phrases.
    """
    if not text:
        return ""
        
    sanitized = text
    detected = False
    
    for phrase in SUSPICIOUS_PHRASES:
        pattern = re.compile(phrase, re.IGNORECASE)
        if pattern.search(sanitized):
            logger.warning(f"Safety Alert: Suspicious pattern detected in text: '{phrase}'")
            sanitized = pattern.sub("[SANITIZED INJECTION ATTEMPT]", sanitized)
            detected = True
            
    # Wrap text in dataset_record XML tags
    return f"<dataset_record>{sanitized.strip()}</dataset_record>"

def requires_approval(action_description: str) -> bool:
    """
    Returns True if the proposed action description implies a consequential
    action requiring human confirmation (e.g. sending, awarding, approving, modifying data).
    """
    action_lower = action_description.lower()
    trigger_verbs = [
        "send", "invite", "award", "approve", "accept", 
        "create", "change", "write", "update", "delete"
    ]
    return any(verb in action_lower for verb in trigger_verbs)
