"""Voice turns use a smaller token budget without changing text chat."""
import asyncio
from unittest.mock import AsyncMock, patch
from backend.agents import chat


def test_voice_uses_bounded_context_and_output():
    history = [{"role": "user", "content": f"turn-{i} " + "x" * 1200} for i in range(10)]
    with patch.object(chat, "build_advisory_chain", return_value=object()) as build, patch.object(chat, "run_prompt", new_callable=AsyncMock, return_value="Short response.") as run:
        assert asyncio.run(chat.chat_agent("Help my shop", chat_history=history, voice=True)) == "Short response."
        assert build.call_args.kwargs["max_tokens"] == 220
        assert run.call_args.kwargs["max_tokens"] == 220
        prompt = run.call_args.args[1]
        assert "turn-0" not in prompt and "turn-9" in prompt
        assert "x" * 1000 not in prompt
        assert "CURATED INDIAN MSME SCHEMES" in build.call_args.args[0]
    with patch.object(chat, "build_advisory_chain", return_value=object()) as build, patch.object(chat, "run_prompt", new_callable=AsyncMock, return_value="Normal response.") as run:
        asyncio.run(chat.chat_agent("Help my shop", chat_history=history))
        assert build.call_args.kwargs["max_tokens"] == 500
        assert "turn-0" in run.call_args.args[1]
