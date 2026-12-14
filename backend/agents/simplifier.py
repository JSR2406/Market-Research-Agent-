import json
import logging
from typing import Optional

from backend.core.voice_languages import UI_LANGUAGE_NAMES
from backend.core.heuristics import build_simplified_summary
from backend.core.langchain_adapter import build_advisory_chain, run_prompt

logger = logging.getLogger(__name__)


async def simplifier_agent(
    advisory_json: str,
    topic: str = "",
    agent_hint: Optional[str] = "simplifier",
    lang: str = "en",
) -> str:
    """
    Convert a finalized advisory JSON into a low-literacy, print-friendly plain
    document. Short numbered lines, no jargon — readable aloud to a first-time
    borrower. Falls back to a deterministic summary when the LLM is unavailable.

    `lang` follows the language the user is reading the site in, so the
    read-aloud version matches the interface. Official scheme names stay in
    English either way — the user must recognise them on a bank form.
    """
    language_rule = (
        "Write in very simple Hindi (Devanagari script). Keep official scheme "
        "names and amounts (Udyam, GST, MUDRA, PM SVANidhi) in English."
        if lang == "hi"
        else f"Write in very simple {UI_LANGUAGE_NAMES.get(lang, 'English')} in its native script; preserve scheme names and amounts."
    )
    chain = build_advisory_chain(
        (
            "You write for a first-time borrower with basic literacy. Convert the "
            "advisory JSON into a short plain-language document: 4-6 numbered lines, "
            "very simple words, no jargon, no abbreviations like CGTMSE/marginal. "
            f"{language_rule} "
            "Return plain text only — no markdown, no JSON."
        ),
        agent_hint=agent_hint or "simplifier",
        temperature=0.3,
        max_tokens=200,
    )
    try:
        return await run_prompt(
            chain,
            f"Topic: {topic}\n\nAdvisory JSON:\n{advisory_json}",
            agent_hint=agent_hint or "simplifier",
        )
    except Exception as e:
        logger.error(f"Simplifier agent LLM failed: {e}")
        try:
            data = json.loads(advisory_json)
        except json.JSONDecodeError:
            data = {}
        return build_simplified_summary(data, topic)
