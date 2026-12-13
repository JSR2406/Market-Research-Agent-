"""Regression test for the optional LiveKit adapter (no network or models)."""
from types import SimpleNamespace

import pytest


def test_voice_chat_context_keeps_plain_text_blocks():
    pytest.importorskip("livekit.agents")
    from backend.voice_agent.llm import _as_chat_messages

    context = SimpleNamespace(items=[
        SimpleNamespace(role="user", content=["Hello", "Saathi"]),
        SimpleNamespace(role="assistant", content=["नमस्ते"]),
    ])
    messages = _as_chat_messages(context)
    assert messages[-2:] == [
        {"role": "user", "content": "Hello Saathi"},
        {"role": "assistant", "content": "नमस्ते"},
    ]
