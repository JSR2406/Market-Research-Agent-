"""
chat.py — specialised business-advisory & business-building chat agent.

Scope (stays on-topic):
  1. Building businesses — turning an idea into a viable small business: model,
     pricing, costs, cash flow, customers, registration (Udyam/GST), money habits.
  2. Loan-readiness advisory — matching curated schemes, eligibility, documents
     and "what to say at the bank".

Multi-language: replies follow the user's language — Hindi/Hinglish when they
write in Devanagari (or `lang="hi"` is set), English otherwise. The offline
heuristic fallback speaks Hindi too, so even with every LLM provider down the
chat stays useful for Hindi speakers.
"""
from __future__ import annotations

import logging
import re
from typing import Dict, List, Optional

from backend.core.heuristics import match_schemes, schemes_brief
from backend.core.intake import (
    build_intake_snippet,
    coverage_report,
    followup_instruction,
    missing_fields,
    next_question,
    normalize_intake,
)
from backend.core.langchain_adapter import build_advisory_chain, run_prompt
from backend.core.voice_languages import LANGUAGE_NAMES, REGIONAL_FALLBACK, contains_language_script
from backend.core.sarvam_voice import get_key as sarvam_key, translate_text
from backend.core.voice_advisor_llm import run_voice_prompt, VoiceAdvisorUnavailable

logger = logging.getLogger(__name__)

_SCHEMES_EXCERPT = schemes_brief()

SYSTEM_PROMPT = (
    "You are Your AI Business Saathi (\"Saathi\"), a specialised business advisor "
    "and business builder for Indian micro-entrepreneurs — street vendors, small "
    "shopkeepers, home-based producers, and people starting small businesses.\n\n"
    "You help with two things, always in short, plain, practical language:\n"
    "1. BUILDING the business: turn an idea into a real small business and grow "
    "it — business model, pricing, costs and cash flow, getting customers, "
    "registering the business (Udyam, GST), and managing money.\n"
    "2. LOAN-READINESS: help the user qualify for a loan — match ONLY the curated "
    "schemes below, explain eligibility, list required documents, and coach them "
    "on what to say at the bank.\n\n"
    "Style rules:\n"
    "- Warm, action-oriented, easy to understand; use bullets where helpful.\n"
    "- ALWAYS end with one concrete next step the user can do today.\n"
    "- Never invent schemes, amounts or numbers — only the curated list below.\n"
    "- If a question is not about business or loans, politely steer the user "
    "back to their business.\n"
    "- If the user refers to their own report/advisory context, answer using it.\n\n"
    f"CURATED INDIAN MSME SCHEMES (only these, never invent others):\n{_SCHEMES_EXCERPT}"
)

# Detect Devanagari script -> Hindi/Hinglish intent.
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

_DOC_KEYWORDS = (
    "document", "paper", "checklist", "form", "proof", "file", "paperwork",
    "काग़ज़", "कागज", "दस्तावेज़", "दस्तावेज", "प्रूफ़", "डॉक्यूमेंट", "डाक्यूमेंट",
)
_START_KEYWORDS = (
    "start", "idea", "begin", "new business", "launch", "how do i",
    "कैसे शुरू", "बिज़नेस शुरू", "शुरू करूँ", "शुरू करूं", "कैसे बनाऊँ", "कैसे बनाऊं", "आइडिया",
)

# ─────────────────────────────────────────────────────────────────────────────
# Offline (heuristic) replies — English and Hindi.
# ─────────────────────────────────────────────────────────────────────────────

_EN_DOC = (
    "Here is the standard document pack we coach people to carry to the "
    "bank (offline answer):\n"
    "• a valid ID proof (Aadhaar or Voter ID)\n"
    "• business proof (Udyam registration if you have it — it's free)\n"
    "• bank statements for the last 6 months\n"
    "• a rough monthly income/sales figure (an honest estimate)\n"
    "• address proof of your business location\n\n"
    "Tip: keep this pack ready BEFORE you visit the bank — it makes you look "
    "prepared and speeds up approval.\n\n"
    "Next step today: put these documents in one folder or a clear photo album."
)

_HI_DOC = (
    "बैंक जाने से पहले ये काग़ज़ तैयार रखें (offline जवाब):\n"
    "• पहचान पत्र — आधार या वोटर कार्ड\n"
    "• बिज़नेस का प्रमाण — उद्यम/रजिस्ट्रेशन (अगर है तो)\n"
    "• पिछले 6 महीने के बैंक स्टेटमेंट\n"
    "• अपनी आमदनी (मासिक बिक्री) का ईमानदार अनुमान\n"
    "• बिज़नेस की जगह का पता प्रमाण\n\n"
    "टिप: ये पैक बैंक जाने से पहले रख लें — लगता है कि आप तैयार हैं और मंज़ूरी जल्दी मिलती है।\n\n"
    "आज का कदम: इन सभी काग़ज़ों को एक फ़ोल्डर या फ़ोन के फ़ोटो एल्बम में रखें।"
)

_EN_START = (
    "Starting a small business? Here is our building path (offline answer):\n"
    "• Business in one line — what you sell, to whom, at what price.\n"
    "• Costs — what you spend weekly to run it (stock, rent, transport).\n"
    "• Income — what customers actually pay you each week.\n"
    "• Prove it for 3 months — steady sales records are your best loan collateral.\n"
    "• Register free with the government: Udyam (udyamregistration.gov.in).\n"
    "• Start small with a micro loan (MUDRA - Shishu, up to ₹50,000) once "
    "your sales are regular.\n\n"
    "Next step today: write one line on paper — what you sell, to whom, at what price."
)

_HI_START = (
    "छोटा बिज़नेस शुरू करना चाहते हैं? यह है बनाने का रास्ता (offline जवाब):\n"
    "• बिज़नेस एक लाइन में — क्या बेचेंगे, किसे, किस दाम पर\n"
    "• ख़र्चा — हफ़्ते में कितना लगता है (माल, किराया, आना-जाना)\n"
    "• आमदनी — ग्राहक हफ़्ते में कितना देते हैं\n"
    "• 3 महीने तक रिकॉर्ड रखें — नियमित बिक्री ही सबसे मज़बूत कर्ज़ का सबूत है\n"
    "• सरकारी रजिस्ट्रेशन फ़्री है: उद्यम (udyamregistration.gov.in)\n"
    "• बिक्री नियमित होने पर छोटे कर्ज़ से शुरुआत करें (मुद्रा - शिशु, ₹50,000 तक)\n\n"
    "आज का कदम: काग़ज़ पर एक लाइन लिखें — क्या बेचेंगे, किसे, किस दाम पर।"
)

_EN_GENERIC = (
    "I'm offline right now, but I can still help you build and get loan-ready. "
    "Try asking: 'Which scheme fits my business?', 'What documents do I need?' or "
    "'How do I start a small business?'. For deeper analysis, run the research "
    "above to get your full Loan Readiness Advisory."
)

_HI_GENERIC = (
    "मैं अभी ऑफ़लाइन हूँ, पर फिर भी बिज़नेस बनाने और कर्ज़ के लिए तैयार होने में मदद कर " 
    "सकता हूँ। पूछिए: 'मेरे बिज़नेस के लिए कौन-सी स्कीम है?', 'कौन-से काग़ज़ चाहिए?' या "
    "'छोटा बिज़नेस कैसे शुरू करूँ?'। पूरी जानकारी के लिए ऊपर research चलाइए — पूरी "
    "Loan Readiness Advisory मिलेगी।"
)


def _effective_lang(message: str, lang: str) -> str:
    """'hi' | 'en' — explicit lang wins, otherwise detect from the message."""
    if lang in ("hi", "en"):
        return lang
    return "hi" if _DEVANAGARI_RE.search(message) else "en"


async def chat_agent(
    message: str,
    topic: str = "",
    advisory_context: str = "",
    chat_history: Optional[List[Dict[str, str]]] = None,
    agent_hint: str = "chat",
    lang: str = "auto",
    profile: str = "",
    intake: Optional[Dict] = None,
    facts_context: str = "",
    voice: bool = False,
    voice_language: Optional[str] = None,
) -> str:
    """
    Answer a single chat turn. `chat_history` is the recent remembered
    conversation; `advisory_context` is the latest written advisory for the
    session, used when the user asks about their own report. `lang` is one of
    "auto" | "hi" | "en". `intake` is the structured Business Check-up
    answers ({field_id: text}) — the single intake layer shared with the
    research run. `facts_context` is cross-session memory (business type,
    location, past eligibility, loan-ready scores) for richer personalization.
    """
    regional = voice_language if voice_language in REGIONAL_FALLBACK else None
    explicit = {"hi-IN": "hi", "en-IN": "en"}.get(voice_language or "", lang)
    effective = "en" if regional else _effective_lang(message, explicit)

    # One intake layer: the structured answers always win over a caller-supplied
    # profile string, so the chat and the research run always agree.
    intake_answers = normalize_intake(intake)
    profile = build_intake_snippet(intake_answers) or (profile or "").strip()
    missing = missing_fields(intake_answers)
    coverage = coverage_report(intake_answers, effective)

    # ── Build a combined system prompt (all system directives merged) ──
    system_parts: List[str] = [SYSTEM_PROMPT]

    # Inject cross-session facts for personalization
    if facts_context:
        system_parts.append(
            f"[Cross-session memory]\n{facts_context}\nUse this to personalize your advice. "
            "Do not repeat it verbatim; let it inform your suggestions."
        )

    if regional:
        system_parts.append(f"Reply ONLY in simple {LANGUAGE_NAMES[regional]} written in its native script. Translate any follow-up questions to this language. Keep official scheme names unchanged. End with one concrete next step.")
    elif effective == "hi":
        system_parts.append(
            "Reply ONLY in simple Hindi or Hinglish, written in Devanagari "
            "script. Keep scheme names, loan amounts and official terms "
            "(Udyam, GST, MUDRA, PM SVANidhi) in English. End with one "
            "concrete next step."
        )
    elif effective == "en":
        system_parts.append("Reply in simple English only. End with one concrete next step.")
    else:
        system_parts.append(
            "Match the language the user writes in: if they write in Hindi "
            "or Hinglish, reply in Hindi/Hinglish; if English, reply in "
            "English. Keep scheme names and amounts in English. End with "
            "one concrete next step."
        )

    if profile:
        system_parts.append(
            "The user's Business Check-up intake answers:\n"
            + profile[:1000]
            + "\nTailor every answer to this profile (business type, what they "
            "sell, size, time running, earnings, location, registration, "
            "borrowing history, main need). Never re-ask anything already "
            "answered here."
        )

    # Deterministic gap detection — the intake layer knows exactly which
    # detail is still missing, so Saathi asks for that one instead of giving
    # generic advice.
    gap_note = followup_instruction(intake_answers, effective)
    if gap_note:
        system_parts.append(gap_note)

    # Graded coverage: re-probe thin answers before moving on.
    thin = coverage.get("thin") or []
    if thin:
        fields = ", ".join(
            f"{f['label']} ({f['note']})" for f in coverage["fields"] if f["status"] == "thin"
        )
        system_parts.append(
            "These answers were given but are too vague to use: " + fields + ". "
            "Ask ONE gentle follow-up on the vaguest of them, in the user's "
            "language, before answering — do not ask about fields already filled."
        )

    # First turn of a session with a nearly-empty intake: open with the
    # intake question rather than answering blind.
    if not chat_history and len(missing) >= 3:
        opener = next_question(intake_answers, effective)
        if opener:
            system_parts.append(
                "This is the first message of this conversation and the user "
                "has barely filled in their Business Check-up. Start by asking "
                f'them exactly this, in their language, then answer their '
                f'message: "{opener}"'
            )

    if advisory_context:
        system_parts.append(
            "The user's latest Loan Readiness Advisory (reference only):\n"
            + advisory_context[:2500]
        )

    if voice:
        system_parts.append("Spoken reply: answer in at most 3 short sentences, using simple language. Retain essential eligibility caveats, source identification and one concrete next step. Do not read long links aloud.")
    system_prompt = "\n\n".join(system_parts)

    # Build user input from recent chat history + current message
    user_parts: List[str] = []
    for m in (chat_history or [])[-(6 if voice else 10):]:
        role = m.get("role") or "user"
        content = m.get("content") or ""
        if role in ("user", "assistant"):
            user_parts.append(f"{role}: {content[:900] if voice else content}")
    user_parts.append(f"user: {message}")
    user_input = "\n".join(user_parts)

    if voice:
        # The voice path never enters the legacy text advisory chain or its
        # heuristic fallback. It either returns a real model response, cited
        # public document excerpts, or raises a retryable unavailable error.
        return await run_voice_prompt(system_prompt, user_input, message, effective, regional)

    # ── LCEL model chaining: system_prompt | GrameenChatModel | StrOutputParser ──
    chain = build_advisory_chain(
        system_prompt,
        agent_hint="chat",
        temperature=0.6,
        max_tokens=500,
    )
    try:
        reply = await run_prompt(
            chain,
            user_input,
            agent_hint="chat",
        )
        reply = (reply or "").strip()
        if reply:
            if not regional or contains_language_script(reply, regional):
                return reply
            logger.info("[Chat] Regional reply needed deterministic translation fallback")
        logger.warning("[Chat] LLM returned empty reply")
    except Exception as e:
        logger.error(f"[Chat] LLM failed, using heuristic fallback: {e}")

    fallback = _heuristic_reply(message, topic, effective, profile, intake_answers)
    if regional:
        localized = await translate_text(fallback, regional, sarvam_key())
        if contains_language_script(localized, regional):
            return localized
        return REGIONAL_FALLBACK[regional]
    return fallback


def _heuristic_reply(
    message: str,
    topic: str,
    lang: str,
    profile: str = "",
    intake: Optional[Dict] = None,
) -> str:
    """Deterministic, offline answer — specialised, actionable, on-scope."""
    lower = message.lower()
    hindi = lang == "hi"
    answers = normalize_intake(intake)
    # Profile labels (kiosk/vendor/farm…) widen scheme matching offline too.
    schemes = match_schemes(f"{topic} {profile}".strip() or message)

    # The intake layer still works with every LLM provider down: when the user
    # has not told us what their business is yet, ask instead of guessing.
    if not answers.get("business") and not schemes:
        question = next_question(answers, lang)
        opener = (
            f"सबसे पहले ये बताइए — {question}"
            if hindi
            else f"First, tell me one thing — {question}"
        )
        body = _HI_GENERIC if hindi else _EN_GENERIC
        return f"{opener}\n\n{body}"

    if any(k in lower for k in _DOC_KEYWORDS):
        body = _HI_DOC if hindi else _EN_DOC
        if schemes:
            body += (
                f"\n\n{schemes[0]['name']} के लिए भी लगभग यही काग़ज़ चाहिए — सबके फ़ोटो फ़ोन में साफ़ रखें।"
                if hindi
                else f"\n\n{schemes[0]['name']} asks for the same list — keep a clean photo of every paper on your phone."
            )
        return body

    if any(k in lower for k in _START_KEYWORDS):
        return _HI_START if hindi else _EN_START

    if schemes:
        lines = "\n".join(
            f"• {s['name']}: {s['loan_ceiling']} — {s['eligibility']}"
            for s in schemes
        )
        if hindi:
            return (
                "आपके बिज़नेस के लिए ये स्कीमें मिलीं (local database से — offline जवाब):\n"
                f"{lines}\n\nआज का कदम: अपनी ज़रूरत के हिसाब से एक स्कीम चुनें और उसके काग़ज़ "
                "इकट्ठा करना शुरू करें। पूरी advisory के लिए ऊपर research चलाइए।"
            )
        return (
            "Here are schemes that fit your business, from the local database "
            "(offline answer):\n"
            f"{lines}\n\n"
            "Next step today: pick the one whose ceiling your need fits, and "
            "start collecting its document checklist. Run the research above for "
            "a full written advisory."
        )

    return _HI_GENERIC if hindi else _EN_GENERIC