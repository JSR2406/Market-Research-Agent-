"""Offline regressions: genuine model or cited public evidence, never voice heuristics."""
import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from backend.agents import chat
from backend.core import voice_advisor_llm, llm_client
from backend.core.public_voice_evidence import retrieve_public_voice_evidence


def test_public_retrieval_relevant_and_abstains():
    found = retrieve_public_voice_evidence("How can I track shop expenses?")
    assert found
    assert all("https://" in row["url"] and "expenses" in row["quote"] for row in found)
    assert not retrieve_public_voice_evidence("How can I repair a bicycle tyre?")
    assert not retrieve_public_voice_evidence("Help my shop")


def test_voice_success_preserves_model_reply():
    with patch.object(voice_advisor_llm, "call_llm", new_callable=AsyncMock, return_value="Record each expense in a ledger.") as run, patch.object(chat, "_heuristic_reply", side_effect=AssertionError("no voice heuristic")):
        assert asyncio.run(chat.chat_agent("How can I track shop expenses?", voice=True)) == "Record each expense in a ledger."
        assert run.call_args.kwargs["agent_hint"] == "voice_chat"


def test_voice_provider_down_returns_only_document_excerpt():
    with patch.object(voice_advisor_llm, "call_llm", new_callable=AsyncMock, side_effect=RuntimeError("provider unavailable")), patch.object(chat, "_heuristic_reply", side_effect=AssertionError("no voice heuristic")):
        reply = asyncio.run(chat.chat_agent("How can I track shop expenses?", voice=True))
        assert "language model is unavailable" in reply
        assert "not a generated recommendation" in reply
        assert "https://" in reply and "income and expenses" in reply
        with pytest.raises(chat.VoiceAdvisorUnavailable):
            asyncio.run(chat.chat_agent("How can I repair a bicycle tyre?", voice=True))


def test_empty_voice_reply_abstains():
    with patch.object(voice_advisor_llm, "call_llm", new_callable=AsyncMock, return_value=""), patch.object(chat, "_heuristic_reply", side_effect=AssertionError("no voice heuristic")):
        with pytest.raises(chat.VoiceAdvisorUnavailable):
            asyncio.run(chat.chat_agent("How can I repair a bicycle tyre?", voice=True))


def test_voice_openrouter_uses_only_pinned_free_candidate():
    with patch.object(llm_client, "LLM_PROVIDER_PRIORITY", ["openrouter"]), patch.object(llm_client, "OPENROUTER_API_KEY", "test-only"), patch.object(llm_client, "OPENROUTER_API_KEY_2", ""), patch.object(llm_client, "_openrouter_ordered_keys", None), patch.object(llm_client, "_model_blacklist", set()), patch.object(llm_client, "_response_cache", llm_client.OrderedDict()), patch.object(llm_client, "_call_openrouter", new_callable=AsyncMock, return_value="Model reply") as provider:
        reply = asyncio.run(llm_client.call_llm([{"role":"user","content":"synthetic test"}], max_tokens=220, agent_hint="voice_chat"))
        assert reply == "Model reply"
        assert provider.await_count == 1
        assert provider.call_args.args[3] == "z-ai/glm-5.3:free"


def test_voice_route_503_without_fake_reply_or_history():
    from fastapi import HTTPException
    from backend.api import chat as route
    from backend.api.schemas import ChatRequest
    request = ChatRequest(message="Unknown question", session_id="synthetic-test", voice=True)
    with patch.object(route, "load_last_session", return_value=None), patch.object(route, "load_chat_history", return_value=[]), patch.object(route, "chat_agent", new_callable=AsyncMock, side_effect=chat.VoiceAdvisorUnavailable("no evidence")), patch.object(route, "save_chat_message") as save:
        with pytest.raises(HTTPException) as exc:
            asyncio.run(route.chat(request))
        assert exc.value.status_code == 503
        save.assert_not_called()


def test_sarvam_voice_path_is_explicit_opt_in(monkeypatch):
    monkeypatch.setenv("SAARTHI_ENABLE_SARVAM_VOICE_LLM", "1")
    with patch.object(llm_client, "LLM_PROVIDER_PRIORITY", []), patch.object(llm_client, "_response_cache", llm_client.OrderedDict()), patch.object(llm_client, "_call_sarvam_conversations", new_callable=AsyncMock, return_value="Real multilingual model reply") as provider:
        assert asyncio.run(llm_client.call_llm([{"role":"user","content":"synthetic"}], max_tokens=220, agent_hint="voice_chat")) == "Real multilingual model reply"
        provider.assert_awaited_once()
    monkeypatch.delenv("SAARTHI_ENABLE_SARVAM_VOICE_LLM")
    with patch.object(llm_client, "LLM_PROVIDER_PRIORITY", []):
        with pytest.raises(ValueError):
            asyncio.run(llm_client.call_llm([{"role":"user","content":"synthetic"}], max_tokens=220, agent_hint="voice_chat"))


def test_pinned_openrouter_request_enforces_endpoint_and_privacy():
    import httpx
    import json

    def handler(request):
        payload = json.loads(request.content)
        assert payload["model"] == "z-ai/glm-5.3:free"
        assert payload["provider"]["only"] == ["decart/fp4"]
        assert payload["provider"]["max_price"] == {"prompt": 0, "completion": 0, "request": 0}
        assert payload["provider"]["zdr"] is True
        assert payload["provider"]["data_collection"] == "deny"
        assert payload["provider"]["allow_fallbacks"] is False
        assert payload["reasoning"] == {"effort": "low", "exclude": True}
        assert payload["max_tokens"] == 220
        return httpx.Response(200, json={"choices":[{"message":{"content":"Real model response"}}]})

    original = httpx.AsyncClient
    with patch.object(llm_client.httpx, "AsyncClient", side_effect=lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs)):
        reply = asyncio.run(llm_client._call_openrouter([{"role":"user","content":"synthetic test"}], 0.6, 220, "z-ai/glm-5.3:free", "dummy"))
        assert reply == "Real model response"
