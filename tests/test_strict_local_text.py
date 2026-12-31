"""Isolated strict local text contract tests (no actual LLM or network)."""
import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.core import llm_client


class LocalOnlyTextTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.settings = patch.multiple(
            llm_client,
            SAATHI_LOCAL_LLM_ONLY=True,
            OLLAMA_BASE_URL="http://127.0.0.1:11434",
            OLLAMA_MODEL="qwen2.5:1.5b",
            LLM_PROVIDER_PRIORITY=["openrouter", "huggingface"],
            OPENROUTER_API_KEY="fixture-not-a-credential",
            HF_API_TOKEN="fixture-not-a-credential",
        )
        self.settings.start()
        self.addCleanup(self.settings.stop)
        self.cloud = patch.multiple(llm_client, _call_openrouter=AsyncMock(), _call_huggingface=AsyncMock())
        self.cloud.start()
        self.addCleanup(self.cloud.stop)
        self.messages = [{"role": "user", "content": "fictional shop seeks a checklist"}]

    def _client(self, result):
        response = MagicMock()
        response.raise_for_status.return_value = None
        response.json.return_value = {"message": {"content": result}}
        client = MagicMock()
        client.post = AsyncMock(return_value=response)
        manager = MagicMock()
        manager.__aenter__ = AsyncMock(return_value=client)
        manager.__aexit__ = AsyncMock(return_value=None)
        return manager, client

    def _assert_no_cloud(self):
        llm_client._call_openrouter.assert_not_awaited()
        llm_client._call_huggingface.assert_not_awaited()

    async def test_local_only_with_cloud_keys_and_cap(self):
        manager, client = self._client("local fixture")
        with patch.object(llm_client.httpx, "AsyncClient", return_value=manager) as create:
            result = await llm_client.call_llm(self.messages, max_tokens=2000)
        self.assertEqual(result, "local fixture")
        self.assertFalse(create.call_args.kwargs["trust_env"])
        self.assertFalse(create.call_args.kwargs["follow_redirects"])
        self.assertEqual(client.post.call_args.args[0], "http://127.0.0.1:11434/api/chat")
        self.assertEqual(client.post.call_args.kwargs["json"]["options"]["num_predict"], 600)
        self._assert_no_cloud()

    async def test_local_unavailable_does_not_fall_back_to_cloud(self):
        manager, client = self._client("unused")
        client.post.side_effect = llm_client.httpx.ConnectError("fixture failure")
        with patch.object(llm_client.httpx, "AsyncClient", return_value=manager):
            with self.assertRaisesRegex(ValueError, "offline heuristics"):
                await llm_client.call_llm(self.messages)
        self._assert_no_cloud()

    async def test_invalid_output_fails_closed(self):
        manager, _ = self._client(" ")
        with patch.object(llm_client.httpx, "AsyncClient", return_value=manager):
            with self.assertRaisesRegex(ValueError, "offline heuristics"):
                await llm_client.call_llm(self.messages)
        self._assert_no_cloud()

    async def test_remote_endpoint_and_cloud_tag_rejected_before_io(self):
        for setting in ({"OLLAMA_BASE_URL": "https://example.invalid"}, {"OLLAMA_MODEL": "qwen3:cloud"}, {"OLLAMA_MODEL": "qwen2.5:3b"}):
            with patch.multiple(llm_client, **setting), patch.object(llm_client.httpx, "AsyncClient") as create:
                with self.assertRaises(ValueError):
                    await llm_client.call_llm(self.messages)
                create.assert_not_called()
        self._assert_no_cloud()

    async def test_oversized_input_rejected_before_io(self):
        with patch.object(llm_client.httpx, "AsyncClient") as create:
            with self.assertRaisesRegex(ValueError, "input limit"):
                await llm_client.call_llm([{"role": "user", "content": "x"*12001}])
            create.assert_not_called()

    async def test_shared_cache_bypassed(self):
        manager, client = self._client("local fixture")
        with patch.object(llm_client.httpx, "AsyncClient", return_value=manager):
            await llm_client.call_llm(self.messages)
            await llm_client.call_llm(self.messages)
        self.assertEqual(client.post.await_count, 2)

    async def test_total_deadline(self):
        manager, client = self._client("unused")
        async def slow(*args, **kwargs):
            await asyncio.sleep(.2)
        client.post.side_effect = slow
        with patch.object(llm_client, "_LOCAL_TEXT_TIMEOUT", .01), patch.object(llm_client.httpx, "AsyncClient", return_value=manager):
            with self.assertRaisesRegex(ValueError, "offline heuristics"):
                await llm_client.call_llm(self.messages)
        self._assert_no_cloud()
