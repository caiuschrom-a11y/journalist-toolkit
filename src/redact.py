"""PII redaction for source-protected reporting.

Common targets:
- Names (especially of confidential sources)
- Phone numbers
- Email addresses
- Addresses
- SSN / financial-account numbers
- Specific employer names (when source is anonymous)

Two modes:
1. Auto-detect via regex + Qwen (NER-style)
2. User-provided custom-term list (highest priority)
"""

from __future__ import annotations

import re

from .foia import LOCAL_BASE_URL, DEFAULT_MODEL  # reuse the local-only enforcement

PHONE_RE = re.compile(r"\b(?:\+?1[-.\s]?)?\(?([2-9]\d{2})\)?[-.\s]?([2-9]\d{2})[-.\s]?(\d{4})\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
URL_RE = re.compile(r"https?://[^\s]+")


def redact_text(text: str, *, custom_terms: list[str] | None = None) -> str:
    """First-pass redaction via regex + custom-term list."""
    out = text
    for term in (custom_terms or []):
        # Case-insensitive whole-token substitution
        out = re.sub(rf"\b{re.escape(term)}\b", "[REDACTED]", out, flags=re.IGNORECASE)
    out = PHONE_RE.sub("[PHONE]", out)
    out = EMAIL_RE.sub("[EMAIL]", out)
    out = SSN_RE.sub("[SSN]", out)
    return out


def find_names_via_qwen(text: str) -> list[str]:
    """Use Qwen NER to find personal names not caught by regex."""
    from openai import OpenAI
    c = OpenAI(base_url=LOCAL_BASE_URL, api_key="local")
    resp = c.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=[
            {"role": "system",
             "content": ("Extract the personal names of individuals mentioned in the text. "
                         "Output one name per line. Skip company / organization names. "
                         "Skip names of public figures unless explicitly discussed as private actors.")},
            {"role": "user", "content": text[:6000]},
        ],
        max_tokens=500, temperature=0.0,
    )
    text_out = resp.choices[0].message.content or ""
    return [line.strip("-• ").strip() for line in text_out.splitlines() if line.strip() and len(line) < 100]
