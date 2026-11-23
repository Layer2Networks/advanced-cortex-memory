"""Credential detection and redaction applied before persistence, indexing, logging and export.

Defense in depth only: patterns are conservative and cannot catch every secret.
Callers must still never submit raw credentials. Raw matched values are never
returned, logged or counted by content; only the number of redactions is exposed.
"""
from __future__ import annotations

import re
from collections.abc import Callable

MARKER = "[REDACTED]"

_KEY_NAMES = (
    r"password|passwd|pwd|passphrase|api[_-]?key|apikey|access[_-]?key|secret[_-]?key|"
    r"access[_-]?token|auth[_-]?token|refresh[_-]?token|id[_-]?token|session[_-]?token|token|"
    r"client[_-]?secret|secret|private[_-]?key|aws[_-]?secret[_-]?access[_-]?key|credentials?"
)

# key = value / "key": "value" / key: 'value with spaces'
_KEY_VALUE = re.compile(
    r"(?i)(?P<k>[\"']?\b(?:" + _KEY_NAMES + r")\b[\"']?\s*[:=]\s*)"
    r"(?!\[REDACTED\])(?P<v>\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\s\"',;}\]]+)"
)

_URL_CREDENTIALS = re.compile(
    r"(?i)\b(?P<k>[a-z][a-z0-9+.-]*://[^\s:/@]+:)(?!\[REDACTED\])(?P<v>[^\s@/]+)(?=@)")

_AUTH_HEADERS = (
    # Bearer value must contain a digit to avoid prose such as "Bearer tokens are ..."
    re.compile(r"(?i)\b(?P<k>Bearer\s+)(?P<v>(?=[A-Za-z0-9._~+/=-]*\d)[A-Za-z0-9._~+/=-]{6,})"),
    re.compile(r"(?i)\b(?P<k>Authorization\s*:\s*(?:Basic|Digest|Token)\s+)(?P<v>\S+)"),
)

# Whole-match patterns for well-known credential formats.
_WHOLE = (
    re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----[\s\S]*?(?:-----END (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|\Z)"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\b(?:sk|rk|pk)_(?:live|test)_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bnpm_[A-Za-z0-9]{36}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
)


def _keep_key(match: re.Match[str]) -> str:
    value = match.group("v")
    quote = value[0] if value[:1] in ("'", '"') else ""
    return f"{match.group('k')}{quote}{MARKER}{quote}"


def redact(text: str) -> tuple[str, int]:
    """Return (redacted_text, number_of_redactions). Never exposes matched values."""
    count = 0

    def sub(pattern: re.Pattern[str], repl: str | Callable[[re.Match[str]], str], value: str) -> str:
        nonlocal count
        value, n = pattern.subn(repl, value)
        count += n
        return value

    for pattern in _WHOLE:
        text = sub(pattern, MARKER, text)
    text = sub(_URL_CREDENTIALS, _keep_key, text)
    for pattern in _AUTH_HEADERS:
        text = sub(pattern, _keep_key, text)
    text = sub(_KEY_VALUE, _keep_key, text)
    return text, count


def redact_secrets(text: str) -> str:
    """Backward-compatible wrapper returning only the redacted text."""
    return redact(text)[0]
