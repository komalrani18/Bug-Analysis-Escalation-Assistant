import re

_MASK = "[REDACTED]"
_KV = re.compile(
    r"(?i)\b([A-Z0-9_\-]*(?:PASSWORD|PASSWD|SECRET|TOKEN|API[_-]?KEY|PRIVATE[_-]?KEY)[A-Z0-9_\-]*)(\s*[:=]\s*)(['\"]?)([^\s'\"]+)(['\"]?)"
)
_PATTERNS = [
    re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"(?i)\b(?:postgres(?:ql)?(?:\+\w+)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^\s'\"]+"),
]


def redact(text: str) -> tuple[str, int]:
    """Mask obvious secrets. Returns (clean_text, number_of_redactions)."""
    count = 0

    def kv(m: re.Match) -> str:
        nonlocal count
        count += 1
        return f"{m.group(1)}{m.group(2)}{m.group(3)}{_MASK}{m.group(5)}"

    text = _KV.sub(kv, text)
    for p in _PATTERNS:
        text, n = p.subn(_MASK, text)
        count += n
    return text, count
