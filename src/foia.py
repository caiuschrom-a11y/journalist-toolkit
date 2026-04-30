"""FOIA request drafter.

Federal FOIA + state public-records requests have specific format
requirements that vary by agency. We generate compliant first drafts.
"""

from __future__ import annotations

import os

from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

# Hard-local: PHI-equivalent for sources + investigations should never leave the network.
LOCAL_BASE_URL = os.environ.get("JOURNO_LLM_URL", "http://localhost:11434/v1")
DEFAULT_MODEL = "qwen3-30b"

if not (LOCAL_BASE_URL.startswith("http://localhost") or
        LOCAL_BASE_URL.startswith("http://127.0.0.1") or
        LOCAL_BASE_URL.startswith("http://10.") or
        LOCAL_BASE_URL.startswith("http://192.168.")):
    raise RuntimeError(
        f"REFUSING TO RUN: JOURNO_LLM_URL must be local. Got {LOCAL_BASE_URL!r}. "
        f"Investigative content must NOT leave the journalist's network."
    )


SYSTEM_PROMPT = """You draft federal FOIA + state public-records requests.

Output: a complete, ready-to-send letter (mail or email), Markdown.

Rules:
- Cite the appropriate statute (FOIA 5 U.S.C. §552 for federal; the state's
  relevant statute by name + section if known).
- Specifically describe the records sought (dates, agencies, custodians,
  topics). Be concrete; vagueness invites denial.
- Include the journalist's contact info + format-preference for receipt.
- For federal: invoke fee-waiver argument when appropriate (public-interest
  + non-commercial use).
- For state: cite the state's specific public-records statute name.
- Conclude with the standard "If any portion is exempted, please release
  the remainder" preservation language.
"""


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def draft_foia(*, agency: str, jurisdiction: str, records_description: str,
                date_range: str, requester: dict, fee_waiver_basis: str = "") -> str:
    c = OpenAI(base_url=LOCAL_BASE_URL, api_key="local")
    user = f"""Agency: {agency}
Jurisdiction: {jurisdiction}
Records sought: {records_description}
Date range: {date_range}
Requester: {requester.get('name')} | {requester.get('outlet')} | {requester.get('email')}
Fee-waiver basis: {fee_waiver_basis or '(public-interest, non-commercial reporting)'}"""

    resp = c.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}],
        max_tokens=2500, temperature=0.3,
    )
    return (resp.choices[0].message.content or "").strip()
