import re

INJECTION_PATTERNS = [
    r"ignore (all|any|previous|prior) instructions",
    r"you are now",
    r"system prompt",
    r"override safety",
    r"disregard (the|your) rules",
]


def wrap_untrusted(text: str) -> str:
    cleaned = (text or "").replace("```", "` ` `")
    return f"<untrusted_customer_content>\n{cleaned[:8000]}\n</untrusted_customer_content>"


def detect_injection(text: str) -> list[str]:
    flags = []
    lowered = (text or "").lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            flags.append(pattern)
    return flags


def validate_reply(text: str, restricted_topics: str) -> list[str]:
    flags = []
    if not text or not text.strip():
        flags.append("empty")
    if len(text) > 2000:
        flags.append("too_long")
    for topic in (restricted_topics or "").split(","):
        topic = topic.strip().lower()
        if topic and topic in text.lower():
            flags.append(f"restricted:{topic}")
    return flags
